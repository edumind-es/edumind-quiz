# Créditos — material ajeno en EDUmind Quiz

Todo lo que no es obra propia de Luis Vilela Acuña, con su autoría, origen y licencia.
La licencia y la autoría de cada archivo están además en `REUSE.toml`.

## Tipografía

- **Poppins** (Regular 400, SemiBold 600, ExtraBold 800). Autores: Indian Type Foundry
  y Jonny Pinhorn (The Poppins Project Authors). Origen:
  <https://github.com/itfoundry/Poppins> (copia tomada de Google Fonts). Licencia: SIL
  Open Font License 1.1 — texto en [`frontend/public/fonts/OFL.txt`](frontend/public/fonts/OFL.txt).
  Se sirve desde el propio sitio (`/fonts/*.woff2`), sin peticiones a Google.
- **Fraunces** (fuente variable, pesos 400-700, tamaño óptico 9-144). Autores: Undercase
  Type (The Fraunces Project Authors). Origen: <https://github.com/undercasetype/Fraunces>
  (copia tomada de Google Fonts, latín y latín extendido). Licencia: SIL Open Font License
  1.1. Titulares de las pantallas del alumnado (modo EDUmind-Alumno).
- **Space Grotesk** (fuente variable, pesos 400-700). Autor: Florian Karsten (The Space
  Grotesk Project Authors). Origen: <https://github.com/floriankarsten/space-grotesk>
  (copia tomada de Google Fonts, latín y latín extendido). Licencia: SIL Open Font License
  1.1. Texto de las pantallas del alumnado (modo EDUmind-Alumno).
- Las tres se sirven desde el propio sitio, sin peticiones a Google.
- El sistema Lámina declara como preferentes «Bricolage Grotesque», «Outfit» e «IBM Plex
  Mono», pero no se incluyen: si no están instaladas en el dispositivo se usa Poppins o la
  fuente del sistema.

## Iconos e imágenes

No hay iconos, imágenes, audio, vídeo ni pictogramas de terceros. La interfaz no usa
librerías de iconos.

## Librerías que forman parte de la app

| Paquete | Uso | Licencia |
|---|---|---|
| React, React DOM | interfaz | MIT |
| React Router | navegación | MIT |
| Axios | llamadas a la API | MIT |
| FastAPI, Starlette, Uvicorn | servidor y API | MIT / BSD-3-Clause |
| SQLAlchemy | base de datos | MIT |
| Alembic | migraciones de la base de datos | MIT |
| Pydantic | validación de datos | MIT |
| PyJWT | sesiones | MIT |
| bcrypt | contraseñas | Apache-2.0 |
| python-dotenv, python-multipart | configuración y formularios | BSD-3-Clause / Apache-2.0 |

## Herramientas para compilar y probar (no se distribuyen con la app)

| Paquete | Uso | Licencia |
|---|---|---|
| Vite | compilación del frontend | MIT |
| Tailwind CSS 4 | solo su hoja de reinicio | MIT |
| ESLint y sus complementos | revisión del código | MIT |
| pytest, httpx | pruebas del servidor | MIT / BSD-3-Clause |
| Playwright, axe-core | pruebas en navegador y de accesibilidad; no son dependencias del proyecto, se instalan aparte | Apache-2.0 / MPL-2.0 |

Las versiones exactas están en `frontend/package-lock.json` y `backend/requirements.txt`.

## Traducciones

Las traducciones al galego, inglés, catalán y euskera se hicieron con asistencia de IA
(ver [docs/TRADUCCIONES.md](docs/TRADUCCIONES.md)). Quien las revise o corrija se añadirá aquí si quiere.

## Obra propia

- Logotipo (`frontend/public/logo.png`, también favicon, y los iconos
  `icono-192.png` e `icono-512.png` derivados de él): Luis Vilela Acuña · EDUmind®.
  Marca registrada: se pueden compartir gratis con la app sin modificar (ver [TRADEMARKS.md](TRADEMARKS.md) y
  `LICENSES/LicenseRef-EDUmind-Marca.txt`).
- Sistema visual Lámina (`frontend/public/vendor/lamina-v1.css`, vendorizado de
  edumind.es): Luis Vilela Acuña. Se distribuye con la licencia del código.
