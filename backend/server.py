"""
FastAPI backend for Maquinarias PalFer.
Exposes the same endpoints the original Express server did:
  GET    /api/config         -> read site-content.json
  POST   /api/config         -> write site-content.json
  GET    /api/media          -> list media files in PUBLIC_DIR
  POST   /api/upload         -> upload file to PUBLIC_DIR
  DELETE /api/media/{name}   -> delete file from PUBLIC_DIR
  GET    /api/health         -> health check

Static media (videos / images / logo) are served from the frontend's
/public folder. The frontend is hosted by Vite on port 3000 and serves
those files itself, so this backend does NOT need to serve them.
"""
import json
import os
import re
from pathlib import Path

from fastapi import FastAPI, File, HTTPException, Request, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

ROOT_DIR = Path(__file__).resolve().parent
CONFIG_PATH = ROOT_DIR / "site-content.json"
# Media lives in the frontend's /public folder so that Vite can serve it directly
PUBLIC_DIR = (ROOT_DIR.parent / "frontend" / "public").resolve()
PUBLIC_DIR.mkdir(parents=True, exist_ok=True)

ALLOWED_EXTS = {".mp4", ".jpg", ".jpeg", ".png", ".webp", ".gif"}

app = FastAPI(title="Maquinarias PalFer API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/api/health")
async def health():
    return {"status": "ok", "mode": os.environ.get("NODE_ENV", "production")}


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
    return {"filename": clean}


@app.delete("/api/media/{filename}")
async def delete_media(filename: str):
    clean = _safe_filename(filename)
    target = PUBLIC_DIR / clean
    if not target.exists() or not target.is_file():
        raise HTTPException(status_code=404, detail="File not found")
    target.unlink()
    return {"success": True}
