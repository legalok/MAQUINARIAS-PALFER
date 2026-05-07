# Maquinarias PalFer — PRD

## Original Problem Statement
"ya conecte con github. abre el proyecto de maquinarias palfer" → "quiero abrir mi web aqui y poder compartirla con el mundo"

The user connected the GitHub repo `legalok/MAQUINARIAS-PALFER` and wants the project running on Emergent's public preview so it can be shared.

## Architecture (after adaptation)

The repo originally used a single Express + Vite middleware server on port 3000 handling both frontend and `/api`. To work with Emergent's ingress (which routes `/api/*` → port 8001 and the rest → port 3000), the project was restructured:

```
/app
├── backend/                # FastAPI on :8001
│   ├── server.py           # Replicates the Express API endpoints
│   ├── site-content.json   # Editable site content (read/written by API)
│   ├── requirements.txt
│   └── .env                # MONGO_URL, DB_NAME (kept for env contract)
├── frontend/               # Vite + React + TS on :3000 (yarn start)
│   ├── src/                # App.tsx, components/Hero.tsx, main.tsx, index.css
│   ├── public/             # Logo + videos (LOGO.jpg, hero/hero_main.mp4, etc.)
│   ├── index.html
│   ├── vite.config.ts      # Proxies /api → http://localhost:8001 in dev
│   ├── tailwind.config.js  # Tailwind v4
│   ├── postcss.config.js
│   ├── package.json        # `start` script runs Vite on 0.0.0.0:3000
│   └── .env                # REACT_APP_BACKEND_URL = public preview URL
├── README.md, AGENTS.md, metadata.json
└── .git/
```

### API endpoints (FastAPI — `backend/server.py`)
- `GET    /api/health`              → `{ status: "ok" }`
- `GET    /api/config`              → returns `site-content.json`
- `POST   /api/config`              → overwrites `site-content.json`
- `GET    /api/media`               → lists files in `frontend/public`
- `POST   /api/upload`              → multipart upload to `frontend/public`
- `DELETE /api/media/{filename}`    → removes a file from `frontend/public`

### Frontend
- React 18 + TypeScript + Tailwind v4 + Framer Motion + Lucide
- Public landing for coffee machinery (tostadoras, trilladoras, zarandas, molinos)
- Admin panel (double-click logo, password `palfer2024`) with content + media editor
- Static media is served by Vite directly out of `frontend/public/`

## What's been implemented (2026-05)
- [2026-05-07] Repo cloned from GitHub, restructured into `frontend/` + `backend/`
- [2026-05-07] Express → FastAPI port (same routes, same JSON shape)
- [2026-05-07] Vite config: `host 0.0.0.0`, port 3000, `/api` proxy, allow public host, HMR over wss:443
- [2026-05-07] `.env` files created (`REACT_APP_BACKEND_URL`, `MONGO_URL`, `DB_NAME`)
- [2026-05-07] Supervisor `backend` + `frontend` running; public URL serves UI + API + media
- [2026-05-07] Video instant-play optimisation:
  - Installed `ffmpeg`; backend `/api/upload` now auto-applies `+faststart` and generates `.jpg` poster on upload
  - One-off run: faststart applied + posters generated for all existing valid videos
  - Re-encoded the 2 tostadora videos (1080p @ 6.7 Mbps, 26 MB each) → 720p @ ~1.5 Mbps (5.6 MB and 14 MB)
  - `MediaPlayer` rewritten: lazy-mount via `IntersectionObserver` (rootMargin 600 px), poster `.jpg` shown as background instantly, `<video>` fades in once `loadeddata`/`playing` fires
  - Hero: poster `/hero/hero_main.jpg` set as `<section>` background and `<video poster>` so first frame appears before video buffers
  - 3 corrupt uploads detected (`selector_1.mp4`, `trilla1.mp4`, `trilla_v1.mp4` – moov atom missing) — left untouched, NOT used by current tostadoras config
  - Backend exposes `POST /api/optimize` to re-process all videos on demand
- [2026-05-07] AI floating chat widget:
  - Backend `POST /api/chat` (FastAPI + emergentintegrations) using **Claude Haiku 4.5** with EMERGENT_LLM_KEY
  - System prompt is auto-generated from `site-content.json` so it always reflects the current admin-edited content; the model is instructed to refuse anything not in that source and to redirect to WhatsApp +57 313 337 4499
  - Multi-turn memory through `session_id` + last 12 turns replay
  - Frontend `ChatWidget.tsx` mounted in `App.tsx`: floating gold FAB bottom-right, slide-in chat window, typing indicator, auto-scroll, mobile responsive
  - Verified live: refuses to invent prices/specs, answers correctly using JSON config (e.g., trilladoras 120-400 kg/h)
- [2026-05-07] Internationalisation (i18n):
  - **Auto-detect:** `GET /api/locale` reads Cloudflare's `cf-ipcountry` header (or falls back to `Accept-Language`) and maps it to one of 15 supported languages: `es, en, pt, fr, de, it, ja, zh, ko, ar, vi, am, ru, tr, nl`.
  - **Translation:** `GET /api/i18n?lang=XX` returns the UI strings catalogue + the current `site-content.json` translated by Claude Haiku 4.5. Cached in process memory keyed by `(lang, content_hash)` — only one LLM call per language per content version.
  - **Frontend:** `src/i18n.tsx` provides `I18nProvider`, `useI18n()`, `t(key)` and translated `config`. `App.tsx`, `Hero.tsx`, `MediaPlayer` and `ChatWidget` are fully wired (titles, nav, CTA, footer, login form, error overlays, chat header/welcome/placeholder).
  - **User override:** the existing flag selector calls `setLang(...)`, persists choice to `localStorage` (`palfer-lang`), and immediately re-fetches translations. The choice survives reloads and **takes priority over the auto-detection** (verified end-to-end). When the dropdown is open the auto-detected option is tagged with an "AUTO" gold pill; once the user has overridden, a banner "Tu elección manual tiene prioridad" + a "Volver a auto-detectar" button appear so the visitor can revert.
  - `useI18n()` exposes `detectedLang`, `detectedCountry`, `isManualOverride` and `resetToAutoDetected()`.
  - **Chat localisation:** the chat widget passes the active `lang` to `/api/chat`, and the system prompt forces the model to respond in that language regardless of the user's input language.
  - **RTL support:** chat container uses `dir="rtl"` automatically when lang=ar.
  - **Mobile selector:** compact pill (flag + 2-letter code) visible in header on phones without opening the hamburger menu.
- [2026-05-07] "Personas listas para comprar" leads pipeline:
  - **Backend:** MongoDB collection `leads` (motor async); `POST /api/leads` (public, captures name/address/email/phone/note + lang + cf-ipcountry + UA + timestamp), `GET /api/leads` and `DELETE /api/leads/{id}` protected by `X-Admin-Password` header (matches frontend modal).
  - **ChatWidget:** new "He solucionado mis dudas, estoy listo para comprar" black-pill button under the input; opens a localised inline form (`LeadForm.tsx`) with success state and auto-close.
  - **AdminDashboard:** new sidebar tab "Listos para comprar" with badge counter; cards show name, timestamp, lang/country pills, phone/email/address/note + one-click WhatsApp deep-link (auto-strips non-digits, pre-filled greeting), Email mailto, and delete.
  - All lead form/admin strings added to both `backend/i18n.py` UI_STRINGS_ES and `frontend/src/i18n.tsx` ES_STRINGS so they translate automatically into the 15 supported languages.

## Verified working
- `GET /api/health` and `GET /api/config` via public URL ✅
- Static media (e.g. `/LOGO.jpg`) reachable ✅
- Hero, nav, language selector, and CTAs render correctly (screenshot OK) ✅

## Backlog (P1 / P2)
- P1 Replace plaintext admin password (`palfer2024`) with hashed credentials + login API
- P1 Persist `site-content.json` to MongoDB to survive container rebuilds
- P2 Per-language content (currently selector is UI-only, no i18n strings)
- P2 Contact form posting to backend / lead inbox
- P2 SEO: meta description, OG image, sitemap.xml, robots.txt
- P2 Image optimisation / WebP for video posters

## Test credentials
See `/app/memory/test_credentials.md`.
