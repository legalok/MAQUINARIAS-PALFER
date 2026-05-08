"""
i18n helpers for the Maquinarias PalFer backend.

Pipeline:
  1) Detect a default language from the visitor's country (Cloudflare
     `cf-ipcountry` header) or `Accept-Language` header.
  2) Translate the in-memory base catalogue (UI strings, in Spanish) plus
     the editable `site-content.json` to the requested language using
     Claude Haiku 4.5 via emergentintegrations.
  3) Cache the result in process memory keyed by (lang, content_hash) so we
     only call the LLM once per language per content version.
  4) Persist the cache to disk so language translations survive backend
     restarts (no need to re-pay for the LLM call after reboots).
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import threading
from pathlib import Path
from typing import Any, Dict, Tuple

# --- Country -> language mapping --------------------------------------------
COUNTRY_TO_LANG: Dict[str, str] = {
    # English
    "US": "en", "GB": "en", "UK": "en", "CA": "en", "AU": "en", "NZ": "en",
    "IE": "en", "IN": "en", "ZA": "en", "PH": "en", "SG": "en", "MY": "en",
    "NG": "en", "KE": "en", "GH": "en",
    # Portuguese
    "BR": "pt", "PT": "pt", "MZ": "pt", "AO": "pt", "CV": "pt", "GW": "pt",
    # German
    "DE": "de", "AT": "de", "LI": "de",
    # French
    "FR": "fr", "BE": "fr", "MC": "fr", "LU": "fr", "SN": "fr", "CI": "fr",
    # Italian
    "IT": "it", "SM": "it", "VA": "it",
    # Japanese
    "JP": "ja",
    # Chinese (simplified by default; sites usually serve simplified)
    "CN": "zh", "TW": "zh", "HK": "zh", "MO": "zh",
    # Korean
    "KR": "ko", "KP": "ko",
    # Vietnamese
    "VN": "vi",
    # Russian
    "RU": "ru", "BY": "ru", "KZ": "ru", "UA": "ru", "KG": "ru",
    # Arabic
    "SA": "ar", "AE": "ar", "EG": "ar", "MA": "ar", "DZ": "ar", "TN": "ar",
    "JO": "ar", "QA": "ar", "KW": "ar", "BH": "ar", "OM": "ar", "LB": "ar",
    "IQ": "ar", "YE": "ar", "SY": "ar", "LY": "ar",
    # Amharic (Ethiopia)
    "ET": "am",
    # Turkish
    "TR": "tr",
    # Dutch
    "NL": "nl",
    # Spanish (default)
    "ES": "es", "MX": "es", "AR": "es", "CO": "es", "CL": "es", "PE": "es",
    "EC": "es", "UY": "es", "PY": "es", "BO": "es", "VE": "es",
    "DO": "es", "GT": "es", "HN": "es", "SV": "es", "NI": "es", "CR": "es",
    "PA": "es", "PR": "es", "CU": "es",
    # Switzerland default to German (most common)
    "CH": "de",
}

SUPPORTED_LANGS = {
    "es", "en", "pt", "fr", "de", "it", "ja", "zh", "ko", "ar",
    "vi", "am", "ru", "tr",
}

LANG_NAMES_FOR_LLM: Dict[str, str] = {
    "es": "Spanish (es)",
    "en": "English (en)",
    "pt": "Brazilian Portuguese (pt-BR)",
    "fr": "French (fr)",
    "de": "German (de)",
    "it": "Italian (it)",
    "ja": "Japanese (ja)",
    "zh": "Simplified Chinese (zh-CN)",
    "ko": "Korean (ko)",
    "ar": "Modern Standard Arabic (ar)",
    "vi": "Vietnamese (vi)",
    "am": "Amharic (am)",
    "ru": "Russian (ru)",
    "tr": "Turkish (tr)",
}


def detect_lang_from_request(headers: Dict[str, str]) -> Tuple[str, str]:
    """Returns (country, lang)."""
    norm = {k.lower(): v for k, v in headers.items()}
    country = (norm.get("cf-ipcountry") or norm.get("x-country") or "").upper()
    if country in COUNTRY_TO_LANG:
        return country, COUNTRY_TO_LANG[country]
    accept = norm.get("accept-language", "")
    if accept:
        primary = accept.split(",")[0].split("-")[0].strip().lower()
        if primary in SUPPORTED_LANGS:
            return country, primary
    return country, "es"


# --- UI strings catalogue (Spanish source of truth) -------------------------
UI_STRINGS_ES: Dict[str, str] = {
    "nav.inicio": "Inicio",
    "nav.maquinaria": "Maquinaria",
    "nav.ingenieria": "Ingeniería",
    "nav.contacto": "Contacto",
    "cta.consultar": "Consultar Ahora",
    "hero.badge": "High-End Coffee Engineering",
    "hero.cta1": "Explorar Catálogo",
    "hero.cta2": "Nuestra Historia",
    "hero.scroll": "Scroll",
    "section.subtitle": "Ingeniería de Vanguardia",
    "section.title": "EQUIPOS INDUSTRIALES",
    "section.description": "Cada componente es diseñado para maximizar el rendimiento y preservar la pureza sensorial del café.",
    "category.serie": "Serie",
    "category.cotizar": "Cotizar Proyecto",
    "category.detalles": "Ver Detalles",
    "category.nomedia": "Contenido multimedia en preparación para",
    "category.media_status": "Estado: Operativo",
    "media.error_title": "Multimedia no detectable",
    "media.error_help": "Verifica el nombre del archivo en el panel de administrador.",
    "media.retry": "Reintentar carga",
    "trust.guarantee.title": "Garantía Industrial",
    "trust.guarantee.text": "Soporte técnico y repuestos originales con cobertura nacional completa.",
    "trust.thermal.title": "Sistemas Térmicos",
    "trust.thermal.text": "Eficiencia energética líder en la industria con aislamiento de fibra cerámica.",
    "trust.global.title": "Alcance Global",
    "trust.global.text": "Maquinaria diseñada bajo estándares internacionales para exportadores de café.",
    "footer.copyright": "© 2024 Palfer Maquinarias. Ingeniería del Café.",
    "footer.instagram": "Instagram",
    "footer.linkedin": "Linkedin",
    "footer.catalog": "Catálogo",
    "lang.label": "IDIOMA",
    "lang.region": "Seleccionar Región",
    "lang.auto": "AUTO",
    "lang.reset_auto": "Volver a auto-detectar",
    "lang.manual_active": "Tu elección manual tiene prioridad",
    "login.title": "Acceso Administrador",
    "login.password_label": "Contraseña Maestra",
    "login.submit": "Entrar al Panel",
    "login.wrong": "Contraseña incorrecta",
    "chat.welcome": "¡Hola! Soy el asistente virtual de Maquinarias PalFer. Pregúntame sobre nuestras tostadoras, trilladoras, selectores o molinos de café y te respondo al instante.",
    "chat.title": "Asistente PalFer",
    "chat.online": "En línea · Responde al instante",
    "chat.placeholder": "Escribe tu pregunta…",
    "chat.thinking": "Pensando…",
    "chat.footer": "Respuestas basadas en información oficial PalFer",
    "chat.error": "Disculpa, tuve un problema para responder. Por favor inténtalo de nuevo o escríbenos al WhatsApp +57 313 337 4499.",
    "chat.close": "Cerrar",
    "chat.open": "Abrir chat",
    "chat.ready_button": "He solucionado mis dudas, estoy listo para comprar",
    "lead.title": "¡Excelente! Cuéntanos tus datos",
    "lead.subtitle": "Un asesor de PalFer te contactará para concretar tu compra.",
    "lead.name": "Nombre completo",
    "lead.address": "Dirección",
    "lead.email": "Correo electrónico",
    "lead.phone": "Teléfono / WhatsApp",
    "lead.note": "¿Algo más que debamos saber? (opcional)",
    "lead.submit": "Enviar mis datos",
    "lead.cancel": "Cancelar",
    "lead.success": "¡Gracias! Hemos recibido tus datos. Un asesor te contactará pronto.",
    "lead.error": "No pudimos enviar tus datos. Por favor inténtalo de nuevo.",
    "admin.leads_tab": "Listos para comprar",
    "admin.leads_title": "Personas listas para comprar",
    "admin.leads_empty": "Todavía no hay leads. Cuando un visitante complete el formulario aparecerá aquí.",
    "admin.lead_contact_whatsapp": "Contactar por WhatsApp",
    "admin.lead_delete": "Eliminar",
    "whatsapp.cta": "Para una cotización personalizada escribe a nuestro WhatsApp: +57 313 337 4499",
}


# --- Translation cache (in-process + on-disk) -------------------------------
CACHE_FILE = Path(__file__).resolve().parent / ".i18n_cache.json"
_cache_lock = threading.Lock()
_i18n_cache: Dict[Tuple[str, str], Dict[str, Any]] = {}


def _cache_load_from_disk() -> None:
    if not CACHE_FILE.exists():
        return
    try:
        with CACHE_FILE.open("r", encoding="utf-8") as f:
            raw = json.load(f)
        for k, v in raw.items():
            try:
                lang, h = k.split("|", 1)
                _i18n_cache[(lang, h)] = v
            except ValueError:
                continue
    except Exception:  # noqa: BLE001
        pass


def _cache_persist_to_disk() -> None:
    """Persist cache atomically. Fire-and-forget; failures are silent."""
    try:
        with _cache_lock:
            payload = {f"{k[0]}|{k[1]}": v for k, v in _i18n_cache.items()}
        tmp = CACHE_FILE.with_suffix(".json.tmp")
        with tmp.open("w", encoding="utf-8") as f:
            json.dump(payload, f, ensure_ascii=False)
        tmp.replace(CACHE_FILE)
    except Exception:  # noqa: BLE001
        pass


# Load any previously translated languages on import
_cache_load_from_disk()


def _content_hash(payload: Dict[str, Any]) -> str:
    return hashlib.md5(
        json.dumps(payload, sort_keys=True, ensure_ascii=False).encode()
    ).hexdigest()


def cache_get(lang: str, content_hash: str) -> Dict[str, Any] | None:
    return _i18n_cache.get((lang, content_hash))


def cache_put(lang: str, content_hash: str, value: Dict[str, Any]) -> None:
    _i18n_cache[(lang, content_hash)] = value
    _cache_persist_to_disk()


async def translate_payload(payload: Dict[str, Any], lang: str) -> Dict[str, Any] | None:
    """Translate the {strings, config} payload to `lang` using the LLM.
    Returns the translated dict or None on failure.
    """
    api_key = os.environ.get("EMERGENT_LLM_KEY")
    if not api_key:
        return None
    try:
        from emergentintegrations.llm.chat import LlmChat, UserMessage  # type: ignore
    except Exception:  # noqa: BLE001
        return None

    target_lang = LANG_NAMES_FOR_LLM.get(lang, lang)
    system = (
        f"You are a professional translator for a premium coffee machinery website. "
        f"Translate ALL the string VALUES of the given JSON object into {target_lang}.\n"
        "Strict rules:\n"
        "- Output MUST be a single valid JSON object with the EXACT same structure, keys and ordering.\n"
        "- Do NOT translate JSON keys, IDs, machine technical IDs, URLs, phone numbers, file names ending in .mp4 / .jpg / .png / .webp.\n"
        "- Preserve numbers, units (kg/h, kg, %), trademarks, brand names ('PalFer', 'Maquinarias PalFer').\n"
        "- Keep punctuation, emoji and HTML tags as-is.\n"
        "- For Arabic / Hebrew respect natural writing direction inside strings.\n"
        "- Use natural marketing language, concise and professional.\n"
        "- Return ONLY the JSON, no commentary, no markdown fences."
    )
    chat = LlmChat(
        api_key=api_key,
        session_id=f"i18n-{lang}-{_content_hash(payload)[:8]}",
        system_message=system,
    ).with_model("anthropic", "claude-haiku-4-5-20251001")

    raw = await chat.send_message(UserMessage(text=json.dumps(payload, ensure_ascii=False)))

    # Try to extract JSON from possible markdown fences
    text = raw.strip()
    text = re.sub(r"^```(?:json)?\s*|\s*```$", "", text, flags=re.MULTILINE).strip()
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        m = re.search(r"\{.*\}", text, re.DOTALL)
        if not m:
            return None
        try:
            return json.loads(m.group(0))
        except json.JSONDecodeError:
            return None
