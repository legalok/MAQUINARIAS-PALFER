"""
FastAPI backend for Maquinarias PalFer.
Exposes the same endpoints the original Express server did:
  GET    /api/config         -> read site-content.json
  POST   /api/config         -> write site-content.json
  GET    /api/media          -> list media files in PUBLIC_DIR
  POST   /api/upload         -> upload file to PUBLIC_DIR (auto-optimised)
  DELETE /api/media/{name}   -> delete file from PUBLIC_DIR
  GET    /api/health         -> health check
  POST   /api/optimize       -> re-optimise all videos in PUBLIC_DIR
  POST   /api/chat           -> AI chat that answers ONLY based on site content

Static media (videos / images / logo) are served from the frontend's
/public folder. The frontend is hosted by Vite on port 3000 and serves
those files itself, so this backend does NOT need to serve them.
"""
import json
import os
import re
import shutil
import subprocess
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import List, Optional

from dotenv import load_dotenv
from fastapi import FastAPI, File, Header, HTTPException, Request, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from motor.motor_asyncio import AsyncIOMotorClient
from pydantic import BaseModel, EmailStr, Field

from i18n import (
    SUPPORTED_LANGS,
    UI_STRINGS_ES,
    LANG_NAMES_FOR_LLM,
    cache_get,
    cache_put,
    detect_lang_from_request,
    translate_payload,
    _content_hash,
)

load_dotenv()

# Lazy import so the backend still starts if the package is missing
try:
    from emergentintegrations.llm.chat import LlmChat, UserMessage  # type: ignore
    _LLM_AVAILABLE = True
except Exception:  # noqa: BLE001
    _LLM_AVAILABLE = False

ROOT_DIR = Path(__file__).resolve().parent
CONFIG_PATH = ROOT_DIR / "site-content.json"
# Media lives in the frontend's /public folder so that Vite can serve it directly
PUBLIC_DIR = (ROOT_DIR.parent / "frontend" / "public").resolve()
PUBLIC_DIR.mkdir(parents=True, exist_ok=True)

ALLOWED_EXTS = {".mp4", ".jpg", ".jpeg", ".png", ".webp", ".gif"}
FFMPEG = shutil.which("ffmpeg")
FFPROBE = shutil.which("ffprobe")

# Hard-coded admin password (matches the frontend modal). Replace with a hashed
# secret when migrating to a real auth provider.
ADMIN_PASSWORD = os.environ.get("ADMIN_PASSWORD", "palfer2024")

# MongoDB connection (used for storing purchase-ready leads)
MONGO_URL = os.environ.get("MONGO_URL", "mongodb://localhost:27017")
DB_NAME = os.environ.get("DB_NAME", "palfer")
_mongo_client = AsyncIOMotorClient(MONGO_URL)
_db = _mongo_client[DB_NAME]
leads_collection = _db["leads"]

app = FastAPI(title="Maquinarias PalFer API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)


def _is_valid_video(path: Path) -> bool:
    if not FFPROBE or not path.exists():
        return False
    try:
        subprocess.run(
            [FFPROBE, "-v", "error", "-show_entries", "format=duration",
             "-of", "default=noprint_wrappers=1:nokey=1", str(path)],
            check=True, capture_output=True, timeout=15,
        )
        return True
    except Exception:  # noqa: BLE001
        return False


def _faststart_video(path: Path) -> bool:
    """Re-mux video so the moov atom is at the start (instant playback)."""
    if not FFMPEG or path.suffix.lower() != ".mp4" or not _is_valid_video(path):
        return False
    tmp = path.with_suffix(path.suffix + ".fast.mp4")
    try:
        subprocess.run(
            [FFMPEG, "-y", "-i", str(path), "-c", "copy",
             "-movflags", "+faststart", str(tmp)],
            check=True, capture_output=True, timeout=120,
        )
        tmp.replace(path)
        return True
    except Exception:  # noqa: BLE001
        if tmp.exists():
            tmp.unlink(missing_ok=True)
        return False


def _generate_poster(video: Path) -> bool:
    """Generate a poster .jpg next to the video (same basename)."""
    if not FFMPEG or video.suffix.lower() != ".mp4" or not _is_valid_video(video):
        return False
    poster = video.with_suffix(".jpg")
    try:
        subprocess.run(
            [FFMPEG, "-y", "-ss", "00:00:00.5", "-i", str(video),
             "-vframes", "1", "-vf", "scale=1280:-2", "-q:v", "4", str(poster)],
            check=True, capture_output=True, timeout=60,
        )
        return True
    except Exception:  # noqa: BLE001
        return False


@app.get("/api/health")
async def health():
    return {
        "status": "ok",
        "mode": os.environ.get("NODE_ENV", "production"),
        "ffmpeg": bool(FFMPEG),
    }


@app.get("/api/config")
async def get_config():
    if not CONFIG_PATH.exists():
        raise HTTPException(status_code=404, detail="Config not found")
    with CONFIG_PATH.open("r", encoding="utf-8") as f:
        return json.load(f)


@app.post("/api/config")
async def save_config(request: Request):
    try:
        body = await request.json()
        with CONFIG_PATH.open("w", encoding="utf-8") as f:
            json.dump(body, f, indent=2, ensure_ascii=False)
        return {"success": True}
    except Exception as exc:  # noqa: BLE001
        return JSONResponse(status_code=500, content={"error": f"Failed to save config: {exc}"})


@app.get("/api/media")
async def list_media():
    if not PUBLIC_DIR.exists():
        return []
    files = []
    for entry in sorted(PUBLIC_DIR.iterdir()):
        if entry.is_file() and entry.suffix.lower() in ALLOWED_EXTS:
            files.append(entry.name)
    return files


def _safe_filename(name: str) -> str:
    return re.sub(r"[^a-zA-Z0-9.\-_]", "_", name)


@app.post("/api/upload")
async def upload(file: UploadFile = File(...)):
    if not file or not file.filename:
        raise HTTPException(status_code=400, detail="No file uploaded")
    clean = _safe_filename(file.filename)
    target = PUBLIC_DIR / clean
    with target.open("wb") as out:
        while chunk := await file.read(1024 * 1024):
            out.write(chunk)

    optimised = False
    poster = False
    if target.suffix.lower() == ".mp4":
        optimised = _faststart_video(target)
        poster = _generate_poster(target)

    return {"filename": clean, "optimised": optimised, "poster": poster}


@app.delete("/api/media/{filename}")
async def delete_media(filename: str):
    clean = _safe_filename(filename)
    target = PUBLIC_DIR / clean
    if not target.exists() or not target.is_file():
        raise HTTPException(status_code=404, detail="File not found")
    target.unlink()
    # also remove generated poster, if any
    if target.suffix.lower() == ".mp4":
        poster = target.with_suffix(".jpg")
        if poster.exists():
            poster.unlink(missing_ok=True)
    return {"success": True}


@app.post("/api/optimize")
async def optimize_all():
    """Re-run faststart + poster generation across all videos."""
    if not FFMPEG:
        raise HTTPException(status_code=503, detail="ffmpeg not available")
    results = []
    for video in sorted(PUBLIC_DIR.glob("*.mp4")):
        results.append({
            "file": video.name,
            "valid": _is_valid_video(video),
            "faststart": _faststart_video(video),
            "poster": _generate_poster(video),
        })
    return {"results": results}


# ---------------------------------------------------------------------------
# AI chat — answers strictly based on the public site content
# ---------------------------------------------------------------------------

class ChatTurn(BaseModel):
    role: str  # "user" | "assistant"
    content: str


class ChatRequest(BaseModel):
    message: str
    session_id: Optional[str] = None
    history: Optional[List[ChatTurn]] = None
    lang: Optional[str] = "es"


def _build_site_context() -> str:
    """Build a compact factual brief about Maquinarias PalFer for the LLM."""
    try:
        with CONFIG_PATH.open("r", encoding="utf-8") as f:
            cfg = json.load(f)
    except Exception:  # noqa: BLE001
        cfg = {}

    cats = cfg.get("categories", [])
    cat_lines = []
    for c in cats:
        feats = " | ".join(c.get("features", []))
        cat_lines.append(
            f"- {c.get('name', '')}: {c.get('description', '')} "
            f"Características: {feats}."
        )
    categories_block = "\n".join(cat_lines) if cat_lines else "(sin categorías cargadas)"

    return f"""# Maquinarias PalFer — Información oficial del sitio

Empresa: {cfg.get('siteTitle', 'MAQUINARIAS')} {cfg.get('siteSubtitle', 'PalFer')}
Lema / Hero: {cfg.get('heroTitle', '')}
Descripción general: {cfg.get('heroSubtitle', '')}

Líneas de maquinaria disponibles:
{categories_block}

Canal de contacto comercial (WhatsApp): +57 313 337 4499
URL para cotizaciones: https://wa.me/573133374499
"""


SYSTEM_PROMPT_TEMPLATE = """Eres el asistente virtual oficial de **Maquinarias PalFer**, una empresa que diseña y fabrica maquinaria industrial para el procesamiento de café de especialidad.

REGLA ABSOLUTA: Responde ÚNICAMENTE usando la información oficial del sitio que te entrego abajo. Si la pregunta del usuario no se puede responder con esa información, responde con honestidad: "Esa información no está disponible en mi base de conocimiento. Te recomiendo escribir al WhatsApp +57 313 337 4499 para que un asesor humano te ayude." y NO inventes datos (precios, capacidades, plazos, garantías, etc. que no estén explícitamente listados).

IDIOMA DE LA RESPUESTA: Debes responder SIEMPRE en {response_language}. Aunque el usuario escriba en otro idioma, traduce mentalmente y responde en {response_language}, salvo que el usuario explícitamente te pida cambiar de idioma. Mantén nombres propios y marcas ("Maquinarias PalFer", "PalFer") sin traducir.

Estilo:
- Sé breve y directo: máximo 4-5 frases salvo que el usuario pida más detalle.
- Enfócate exclusivamente en la pregunta concreta. No agregues información irrelevante.
- Tono profesional, cercano y técnico cuando corresponda.
- Si la pregunta es claramente sobre cotización, capacidades específicas, precios o plazos, sugiere al final invitar al WhatsApp +57 313 337 4499 (formula esa invitación en {response_language}).

INFORMACIÓN OFICIAL DEL SITIO (única fuente válida):
{site_context}
"""


@app.post("/api/chat")
async def chat(req: ChatRequest):
    api_key = os.environ.get("EMERGENT_LLM_KEY")
    if not api_key:
        raise HTTPException(status_code=503, detail="EMERGENT_LLM_KEY no configurada")
    if not _LLM_AVAILABLE:
        raise HTTPException(status_code=503, detail="emergentintegrations no instalada")

    user_text = (req.message or "").strip()
    if not user_text:
        raise HTTPException(status_code=400, detail="message vacío")
    if len(user_text) > 1500:
        raise HTTPException(status_code=400, detail="message demasiado largo")

    lang = (req.lang or "es").lower()[:5]
    if lang not in SUPPORTED_LANGS:
        lang = "es"
    response_language = LANG_NAMES_FOR_LLM.get(lang, "Spanish (es)")

    session_id = req.session_id or f"palfer-{lang}-{uuid.uuid4().hex[:12]}"
    system_message = SYSTEM_PROMPT_TEMPLATE.format(
        site_context=_build_site_context(),
        response_language=response_language,
    )

    chat_client = LlmChat(
        api_key=api_key,
        session_id=session_id,
        system_message=system_message,
    ).with_model("anthropic", "claude-haiku-4-5-20251001")

    # Replay prior turns so the model has multi-turn memory within the same session
    if req.history:
        for turn in req.history[-12:]:  # cap to last 12 turns to control tokens
            if turn.role == "user" and turn.content:
                try:
                    await chat_client.send_message(UserMessage(text=turn.content))
                except Exception:  # noqa: BLE001
                    pass

    try:
        answer = await chat_client.send_message(UserMessage(text=user_text))
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(status_code=502, detail=f"LLM error: {exc}") from exc

    return {"session_id": session_id, "answer": answer}



# ---------------------------------------------------------------------------
# Internationalisation (i18n)
# ---------------------------------------------------------------------------

@app.get("/api/locale")
async def detect_locale(request: Request):
    """Auto-detect the visitor's preferred language from headers."""
    country, lang = detect_lang_from_request(dict(request.headers))
    return {
        "country": country or None,
        "lang": lang,
        "supported": sorted(SUPPORTED_LANGS),
    }


def _load_config_safe() -> dict:
    if not CONFIG_PATH.exists():
        return {}
    try:
        with CONFIG_PATH.open("r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:  # noqa: BLE001
        return {}


@app.get("/api/i18n")
async def get_i18n(lang: str = "es"):
    """Return the UI strings + the editable site config translated into `lang`.
    Falls back to Spanish if the LLM is unreachable or returns invalid JSON.
    """
    lang = (lang or "es").lower()[:5]
    if lang not in SUPPORTED_LANGS:
        lang = "es"
    config = _load_config_safe()
    base_payload = {"strings": UI_STRINGS_ES, "config": config}

    if lang == "es":
        return {"lang": "es", "strings": UI_STRINGS_ES, "config": config, "cached": False}

    h = _content_hash(base_payload)
    cached = cache_get(lang, h)
    if cached is not None:
        return {**cached, "cached": True}

    translated = await translate_payload(base_payload, lang)
    if not translated or "strings" not in translated or "config" not in translated:
        # Fallback: keep Spanish but tag it so frontend knows
        return {
            "lang": "es",
            "strings": UI_STRINGS_ES,
            "config": config,
            "cached": False,
            "fallback": True,
        }

    result = {
        "lang": lang,
        "strings": {**UI_STRINGS_ES, **translated["strings"]},  # missing keys fall back to ES
        "config": translated["config"],
    }
    cache_put(lang, h, result)
    return {**result, "cached": False}


# --- Pre-warm popular language caches in background on startup ---------------
PREWARM_LANGS = ["en", "pt", "fr", "de", "it", "ja", "zh", "ar", "ru", "tr", "nl", "ko"]


async def _prewarm_locale(lang: str) -> None:
    try:
        await get_i18n(lang)  # type: ignore[arg-type]
    except Exception:  # noqa: BLE001
        pass


@app.on_event("startup")
async def _prewarm_translations() -> None:
    import asyncio
    async def runner():
        for code in PREWARM_LANGS:
            await _prewarm_locale(code)
    # Fire-and-forget so startup is not blocked
    asyncio.create_task(runner())



# ---------------------------------------------------------------------------
# Purchase-ready leads ("Personas listas para comprar")
# ---------------------------------------------------------------------------

class LeadCreate(BaseModel):
    name: str = Field(min_length=2, max_length=120)
    address: str = Field(min_length=2, max_length=300)
    email: EmailStr
    phone: str = Field(min_length=5, max_length=40)
    lang: Optional[str] = "es"
    session_id: Optional[str] = None
    note: Optional[str] = Field(default=None, max_length=500)


def _check_admin(authorization: Optional[str], x_admin_password: Optional[str]) -> None:
    """Accept either the X-Admin-Password header or `Authorization: Bearer <pw>`."""
    pw = x_admin_password
    if not pw and authorization:
        if authorization.lower().startswith("bearer "):
            pw = authorization[7:].strip()
        else:
            pw = authorization.strip()
    if not pw or pw != ADMIN_PASSWORD:
        raise HTTPException(status_code=401, detail="Unauthorised")


@app.post("/api/leads")
async def create_lead(lead: LeadCreate, request: Request):
    doc = {
        "id": str(uuid.uuid4()),
        "name": lead.name.strip(),
        "address": lead.address.strip(),
        "email": str(lead.email).strip().lower(),
        "phone": lead.phone.strip(),
        "lang": (lead.lang or "es").lower()[:5],
        "session_id": lead.session_id,
        "note": (lead.note or "").strip() or None,
        "country": (request.headers.get("cf-ipcountry") or "").upper() or None,
        "user_agent": request.headers.get("user-agent"),
        "created_at": datetime.now(timezone.utc).isoformat(),
        "status": "new",
    }
    await leads_collection.insert_one(doc)
    # Strip the Mongo `_id` before returning so the response is JSON-clean.
    doc.pop("_id", None)
    return {"success": True, "lead": doc}


@app.get("/api/leads")
async def list_leads(
    authorization: Optional[str] = Header(default=None),
    x_admin_password: Optional[str] = Header(default=None, alias="X-Admin-Password"),
):
    _check_admin(authorization, x_admin_password)
    cursor = leads_collection.find({}, {"_id": 0}).sort("created_at", -1).limit(500)
    leads = await cursor.to_list(length=500)
    return {"count": len(leads), "leads": leads}


@app.delete("/api/leads/{lead_id}")
async def delete_lead(
    lead_id: str,
    authorization: Optional[str] = Header(default=None),
    x_admin_password: Optional[str] = Header(default=None, alias="X-Admin-Password"),
):
    _check_admin(authorization, x_admin_password)
    res = await leads_collection.delete_one({"id": lead_id})
    if res.deleted_count == 0:
        raise HTTPException(status_code=404, detail="Lead not found")
    return {"success": True}
