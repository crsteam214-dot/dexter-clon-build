# dexter-clon-build (privado)

Pipeline permanente del clon Dexter: cada push a `main` compila el instalador
`.exe` en GitHub Actions (windows-latest) y lo deja como artefacto
`DexterClon-Setup`, con logs en el artefacto `build-logs` (siempre, también
si falla).

## Qué hay en git

- `backend/` — backend clon vigente (Python stdlib + SQLite, router 311).
  Sin claves: los secretos van como GitHub Secrets / variables de entorno,
  nunca en el código. Escaneado antes del primer push (0 secretos).
- `build/build_exe.py` — montaje del instalador.
- `.github/workflows/build-exe.yml` — CI verboso con diagnóstico, health del
  backend, compilación, verificación de arranque (backend embebido +
  frontend vivo 15 s) y subida de artefactos.

## Frontend: diseño sin asar en git

El frontend real de Dexter **no** se sube a git (ni asar ni instalador).
El runner lo obtiene en tiempo de build:

1. Descarga el instalador oficial 3.5.7 del feed público de actualizaciones.
2. Extrae el payload NSIS y `app.asar` (+ `app.asar.unpacked`).
3. Extrae el asar con un extractor propio en Python (sin npm).
4. Parchea el host del backend:
   `https://dexter-backend-prod.up.railway.app` → `http://127.0.0.1:18080`
   (7 sustituciones en 3 JS; el build falla si no encuentra ninguna).
5. Monta Electron 30.5.1 stock + frontend parcheado + backend de este repo
   + Python embeddable 3.12.7 y empaqueta un SFX 7-Zip **sin firmar**
   (SmartScreen puede avisar; verificar el sha256 del artefacto).

Instalación: `%LOCALAPPDATA%\DexterClon`, acceso directo en escritorio,
arranque un clic (backend en 18080 + frontend; al cerrar el frontend se
para el backend).

## Notas

- AutoBlur: OBS >= 32 + Composite Blur 1.6.1 para Blur/Pixelate; Boxes sin
  plugin.
- Discord: el callback registrado es Railway; el clic válido se genera
  contra Railway (state 600 s), no desde el frontend local.
- Cada versión nueva del clon: actualizar `backend/`, push, y Actions
  compila solo. Sin pedir ZIPs.
