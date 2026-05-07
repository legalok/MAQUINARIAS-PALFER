# Test Credentials — Maquinarias PalFer

## Admin panel (front-end)
- **Acceso:** doble-click sobre el logo (esquina superior izquierda o footer)
- **Password:** `palfer2024`
- Origen: hard-coded en `frontend/src/App.tsx` (handler de Login).
  Recomendado migrar a backend con hash + endpoint `/api/auth/login` en una próxima iteración.

## Backend
No requiere credenciales para los endpoints (`/api/config`, `/api/media`, `/api/upload`).
Se debería proteger antes de pasar a producción real.
