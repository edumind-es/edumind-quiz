# Auditoría integral y plan de mejora — EDUmind Quiz

*Fecha: 2026-11-24 · Versión auditada: 0.2.0 (commit `84c1244`) · Alcance: código del
repositorio, configuración de nginx y systemd de quiz.edumind.es (solo lectura).*

**Cómo se hizo.** Lectura completa del backend (≈ 900 líneas) y del frontend (≈ 1 500),
de la documentación y de la configuración de producción. **No se ejecutaron las pruebas**:
el entorno del servidor no tiene `pytest` ni `httpx` instalados y no se instaló nada. Los
hallazgos salen de leer el código; los marcados «por confirmar» necesitan una prueba.

---

## 1. Veredicto

La app tiene una idea pedagógica valiosa y bien documentada (el alumnado escribe las
preguntas; el docente revisa) y una base de privacidad mejor que la media: sin datos de
alumnado, sin analítica, sin terceros, licencia AGPL/EUPL. La 0.2.0 cerró los agujeros
más graves.

Pero hoy **no es una app que otro centro pueda instalar y usar**:

1. El docente no puede crear aula, partida, áreas ni equipos desde la interfaz; el panel
   lee la partida con id 1.
2. El `docker-compose.yml` del repositorio no arranca una instancia funcional.
3. Quedan fallos de seguridad y de juego (uno de ellos reintroducido en la 0.2.0).
4. No hay exportación, borrado ni caducidad de datos.

Sobre **«sin servidor»**: la decisión registrada en `DECISIONES.md` sigue siendo correcta.
Varios equipos y un docente trabajan sobre los mismos datos durante días; eso exige un
punto común. Lo alcanzable, y lo que propone este plan, es el modelo de Liga de Valores:
**servidor propio del centro, instalable con una orden, y cliente que aguanta cortes de
red**, más un modo Express que sí vive solo en el navegador.

---

## 2. Hallazgos

Gravedad: **A** = corregir antes de cualquier otra cosa · **B** = necesario para publicar
como autoalojable · **C** = calidad y mantenimiento.

### 2.1 Seguridad

| # | G | Hallazgo | Dónde |
|---|---|---|---|
| S1 | A | **El navegador recibe la respuesta correcta antes de contestar.** El formulario guarda cada opción como `{texto, correcta}` y `/game/question` devuelve `options_json` tal cual. La 0.2.0 corrigió que `correcta` fuese siempre `false`, y con ello abrió la fuga. El README y `DECISIONES.md` afirman lo contrario. | `QuestionBuilder.jsx:19`, `quiz/router.py:188` |
| S2 | A | **`SECRET_KEY` con valor por defecto.** Si falta en `.env`, el servidor arranca con una clave pública en el código y solo imprime un aviso: cualquiera puede fabricar tokens de docente. Debe negarse a arrancar. | `core/security.py:7` |
| S3 | A | **Registro con rol elegido por el cliente.** `POST /auth/register` acepta `role: "admin"`. Hoy `admin` no da permisos extra, pero es una escalada latente. | `auth/router.py:42`, `auth/schemas.py:11` |
| S4 | A | **PIN de 4 cifras, único en todo el servidor, sin límite de intentos en la app.** Son 9 000 combinaciones; con varios equipos activos, acertar uno al azar es cuestión de minutos. En quiz.edumind.es lo frena solo el `limit_req` de nginx; una instancia de otro centro no tendría ni eso. Además, al agotarse los PIN libres `create_team` entra en bucle infinito. | `team/router.py:19-21,32` |
| S5 | B | Se puede responder la misma pregunta las veces que se quiera: `/game/answer` devuelve la opción correcta y no recuerda nada. La puntuación vive solo en el navegador. | `quiz/router.py:192`, `GameEngine.jsx:77` |
| S6 | B | Aprobar dos veces una propuesta crea dos preguntas iguales; rechazar una ya aprobada no retira la pregunta del juego. | `quiz/router.py:109-131` |
| S7 | B | Sin validación de longitud ni forma: enunciados y opciones sin tope, `options_json` es una cadena libre (cualquier JSON), contraseñas sin mínimo y, con `bcrypt 5`, una de más de 72 bytes provoca error 500. | `quiz/schemas.py`, `auth/schemas.py` |
| S8 | B | El token del docente se emite siempre a 24 h (ignora `ACCESS_TOKEN_EXPIRE_MINUTES`); el del equipo usa la variable (60 min en `.env.example`): puede caducar a mitad de sesión y la interfaz no lo avisa. No hay forma de revocar un token ni de regenerar un PIN. | `auth/router.py:62` |
| S9 | B | CORS con `allow_credentials` y dominios antiguos fijos en el código (`trivial`, `auth`, `panel`). En el mismo dominio no hace falta CORS; debe salir de configuración. | `main.py:25-40` |
| S10 | C | `python-jose` arrastra `ecdsa` y tiene poco mantenimiento; `PyJWT` es el sustituto habitual. `datetime.utcnow()` está obsoleto. | `core/security.py` |
| S11 | C | No vi cabeceras `Content-Security-Policy`, HSTS ni `X-Content-Type-Options` en la respuesta de quiz.edumind.es. nginx conserva rutas a `/ws` y `/api/metrics/prometheus` que la app no tiene. | nginx (no tocado) |

### 2.2 Funcionalidad y lógica

| # | G | Hallazgo |
|---|---|---|
| F1 | A | **No hay interfaz de gestión para el docente**: aula, partida, áreas y equipos solo se crean contra la API, y tampoco existen rutas para listarlos, editarlos o borrarlos. El panel usa `activeProposalId = 1`. |
| F2 | B | Si en el mismo navegador hay sesión de docente y de equipo, `api.js` envía siempre el token del docente y las pantallas de equipo fallan con 403. Los dos contextos pisan además la misma cabecera por defecto. |
| F3 | B | Ningún manejo de sesión caducada (401): las pantallas se quedan vacías con el error solo en consola. |
| F4 | B | La partida no tiene principio ni fin: preguntas al azar con repetición, sin rondas, sin resultado guardado, sin vista para proyectar. |
| F5 | B | El progreso del equipo cuenta sus propias preguntas aprobadas; la disponibilidad de la partida cuenta las de todos los equipos. El alumnado ve dos cifras distintas para lo mismo. |
| F6 | B | Una propuesta devuelta no se puede corregir: hay que escribirla entera otra vez. `ProposalUpdate` tiene campos de edición que el servidor ignora. |
| F7 | C | La revisión del docente usa `prompt()` y `confirm()` del navegador; «Rechazar y eliminar» no elimina nada. |
| F8 | C | `num_options` existe en el modelo y la interfaz fija cuatro. Columna `players` sin uso. |

### 2.3 Privacidad y datos

| # | G | Hallazgo |
|---|---|---|
| P1 | B | Sin exportar, sin borrar y sin caducidad: los datos quedan hasta que alguien edita el SQLite a mano. Para un centro que autoaloja es un requisito de RGPD, no una mejora. |
| P2 | B | Sin copias de seguridad ni procedimiento de restauración documentado. |
| P3 | B | Las claves ajenas no se aplican en SQLite (falta `PRAGMA foreign_keys=ON`) y no hay borrado en cascada: borrar una partida dejaría filas huérfanas. |
| P4 | C | El pie enlaza a las páginas legales de edumind.es. Una instancia de otro centro necesita **sus** textos y su responsable de tratamiento, configurables. |
| P5 | C | El texto libre del alumnado puede contener datos personales; solo lo advierte `PRIVACY.md`, no la pantalla donde escriben. |

### 2.4 Despliegue y autoalojamiento

| # | G | Hallazgo |
|---|---|---|
| D1 | A | **`docker-compose.yml` no produce una instancia que funcione**: el contenedor del frontend no redirige `/api` al backend ni resuelve las rutas de la SPA; monta `edumind_quiz.db` como fichero (si no existe, Docker crea un directorio); no pasa `SECRET_KEY`; usa el puerto 8000 y producción el 8003. Producción no usa Docker. |
| D2 | B | Imágenes sin soporte: `python:3.9` y `node:18` (Vite 8 pide Node 20 o superior, así que la imagen del frontend probablemente ni compila — por confirmar). Contenedores como root, `npm install` en vez de `npm ci`. |
| D3 | B | `requirements.txt` sin versiones fijadas (salvo `bcrypt==4.0.1`, mientras producción tiene `bcrypt 5.0.0`). Dos instalaciones en fechas distintas dan apps distintas. |
| D4 | B | Sin migraciones: `create_all` al arrancar y dos scripts sueltos, uno de los cuales **borra tablas** (`migrate_phase3.py`). Hace falta Alembic, como en Liga. |
| D5 | B | El fichero `.service` del repositorio escucha en `0.0.0.0:8000`; el real está corregido con un *override* (`127.0.0.1:8003`). El del repo es el que copiaría otro centro. |
| D6 | B | El frontend depende de `git+https://github.com/edumind-es/edumind-footer.git` (que el código no importa: usa una copia local) y `.npmrc` apunta a un registro en `localhost:4873`. Fuera de este servidor, `npm ci` puede fallar. |
| D7 | C | Sin ruta de salud (`/api/health`), sin registro estructurado, sin primer arranque guiado (crear la cuenta de docente exige abrir el registro a mano). |

### 2.5 Calidad, interfaz y accesibilidad

| # | G | Hallazgo |
|---|---|---|
| Q1 | B | Sin integración continua: no hay `.github/`. Seis pruebas de backend, ninguna de frontend. El lint del frontend falla (reconocido en `DECISIONES.md`). |
| Q2 | B | **Solo castellano.** Para Galicia hace falta gallego; para un proyecto abierto, estructura de traducciones. |
| Q3 | B | Interfaz oscura con degradados y sombras de neón, ajena al sistema Lámina que ya está vendorizado; la variante Alumno figura como pendiente en `App.jsx`. Contraste de `text-slate-500` sobre fondo oscuro por debajo de AA (por confirmar con medición). |
| Q4 | C | Dependencias instaladas sin uso: `framer-motion`, `clsx`, `@edumind/footer`. Sin división de código ni PWA. |
| Q5 | C | Esquemas Pydantic con `orm_mode` heredado; versión de la API «2.0.0» frente a 0.2.0 de la app; el README cita `OPEN_SOURCE_RELEASE.md`, que no existe. |

### 2.6 Lo que está bien y hay que conservar

- Ningún dato personal del alumnado; equipos = nombre + PIN.
- Cero peticiones a terceros; tipografía local con su licencia.
- Autorización por propiedad bien resuelta en el servidor (`get_owned_proposal`, `require_team`).
- Historial de revisión de cada propuesta.
- Documentación honesta: `DECISIONES.md`, `PRIVACY.md`, `CHANGELOG.md`, licencias y marca.
- Código pequeño y legible: rehacer partes cuesta poco.

---

## 3. Arquitectura objetivo

**Un servidor por centro, un solo contenedor, un solo fichero de datos.**

- FastAPI sirve la API **y** el frontend compilado: una imagen, un puerto, sin nginx
  obligatorio dentro. `docker compose up -d` y funciona; también en una Raspberry Pi o
  un portátil en la red del aula.
- SQLite en un volumen (`/data`), con WAL, claves ajenas activas, migraciones Alembic y
  copia de seguridad automática diaria.
- Primer arranque guiado: la instancia genera su `SECRET_KEY` y pide crear la cuenta de
  administración. Sin editar ficheros.
- Cliente PWA: la interfaz carga sin red; lo que el equipo escribe se guarda en el
  navegador y se envía al volver la conexión (el WiFi de aula falla).
- Modo Express sin servidor ni cuenta: el docente carga o escribe un banco de preguntas
  y juega en la pestaña. Es la única parte genuinamente *local-first*.
- Formato abierto de intercambio (JSON documentado) para exportar e importar bancos de
  preguntas entre centros.

Se descartan, por ahora, la sincronización entre navegadores sin servidor (WebRTC/CRDT):
las redes de centro la bloquean a menudo y multiplicaría la complejidad de una app de
2 900 líneas.

---

## 4. Plan de desarrollo

**Estado a 2026-11-29:** las seis fases están hechas (versión 1.0.0-rc.2). Balance final en la sección 7.

Cada fase termina en una versión publicable. Las estimaciones son de trabajo conversacional
con IA, en sesiones.

### Fase 0 — Cerrar lo urgente → 0.2.1 (hecha)

- S1: guardar las opciones como lista de textos; no enviar nunca `correcta`; migrar las
  filas existentes; prueba que lo impida.
- S2: negarse a arrancar sin `SECRET_KEY` propia.
- S3: el registro crea siempre `teacher`.
- S4: límite de intentos en la app y PIN de 6 cifras (como Liga), con salida si no quedan libres.
- S6: aprobar es idempotente; rechazar retira la pregunta.
- Corregir README y `DECISIONES.md` donde hoy afirman lo que no se cumple.

### Fase 1 — Cimientos → 0.3.0 (hecha)

- Versiones fijadas (backend y frontend), Python 3.12 y Node 22.
- Alembic con una migración inicial que adopte la base actual; retirar los scripts sueltos.
- Validación estricta de entradas (S7), `PyJWT`, caducidades coherentes (S8), CORS por
  configuración (S9), claves ajenas y cascadas (P3), `/api/health`.
- CI en GitHub: pruebas, lint, auditoría de dependencias. Dejar el lint en verde.
- Ampliar pruebas del backend a los casos de esta auditoría.

### Fase 2 — Producto completo para el docente → 0.4.0 (hecha)

- API y pantallas para aulas, partidas, áreas y equipos: crear, listar, editar, archivar,
  borrar; hoja de PIN imprimible; regenerar PIN (F1).
- Revisión con comentario en la propia tarjeta; corrección y reenvío de propuestas
  devueltas (F6, F7).
- Sesiones separadas de docente y equipo, y aviso de sesión caducada (F2, F3).
- Partida con estado en el servidor: rondas, una respuesta por pregunta, resultado
  guardado, vista para proyectar (F4, F5, S5).

### Fase 3 — Privacidad operativa → 0.5.0 (hecha)

- Exportar partida y banco de preguntas (JSON y CSV); importar.
- Borrar partida, aula y cuenta desde la interfaz; caducidad configurable con purga automática.
- Copias de seguridad y restauración documentadas.
- Textos legales y responsable de tratamiento configurables por instancia (P4); aviso
  «sin datos personales» en el formulario del alumnado (P5).

### Fase 4 — Autoalojamiento → 1.0.0-rc.1 (hecha)

- Imagen única, sin root, con volumen `/data`; `docker-compose.yml` real y probado desde cero.
- Primer arranque guiado; `.service` de ejemplo correcto; guía de instalación para
  coordinación TIC (Docker, sin Docker, detrás de nginx/Caddy) y guía de actualización.
- Eliminar dependencias externas de compilación (D6).

### Fase 5 — Interfaz premium → 1.0.0-rc.2 (hecha; falta la revisión humana de catalán y euskera)

- Rediseño sobre el sistema Lámina (docente) y la variante Alumno (equipos).
- Accesibilidad WCAG 2.2 AA verificada: contraste, teclado, lector de pantalla,
  movimiento reducido.
- Castellano y gallego, con estructura abierta a más idiomas.
- PWA con cola de envío sin conexión; modo Express local.
- Pruebas de extremo a extremo del flujo completo (Playwright).

### Fase 6 — Publicación abierta (hecha; falta subir y etiquetar, que lo hace el autor)

- `CONTRIBUTING`, `SECURITY.md`, plantillas de incidencias, etiquetas de versión e
  imagen publicada.
- Metadatos REUSE y `publiccode.yml` para catálogos de software público.
- Evaluación VCER de la 1.0.

---

## 5. Decisiones tomadas (2026-11-24)

| Tema | Decisión |
|---|---|
| Acceso de equipos | PIN de 6 cifras con límite de intentos en la app. |
| Despliegue | Un solo contenedor que sirve API y frontend. |
| quiz.edumind.es | Instancia del autor y demostración; registro cerrado. No se custodian datos de otros centros. |
| Rediseño | Cada pantalla se construye ya en Lámina (docente) o variante Alumno (equipos); no hay rediseño aparte al final. |
| Datos actuales | Son de prueba: la base se puede vaciar. La Fase 0 no necesita migración de datos (sí copia previa por prudencia). |
| Idiomas de la 1.0 | Castellano, galego, inglés, catalán y euskera. Catalán y euskera necesitan revisión por hablantes antes de publicarse. |
| Partida | Rondas por equipo con marcador común en la Fase 2; modo en directo dirigido por el docente después de la 1.0. |
| Caducidad | Las partidas terminadas se purgan a fin de curso (31 de agosto) salvo archivo o exportación; configurable por centro. |

Consecuencias sobre el plan: la Fase 5 pierde el rediseño (pasa a las fases 2 y 3) y
gana tres idiomas; la estructura de traducciones se monta en la Fase 2 para que las
pantallas nuevas nazcan traducibles.

## 6. Riesgos

- **Datos**: los actuales son de prueba y se pueden vaciar; aun así, copia de la base
  antes de la Fase 0.
- **Traducciones**: cinco idiomas multiplican el mantenimiento de cada texto nuevo;
  catalán y euskera dependen de revisores externos.
- **Alcance**: las fases 2 y 5 son las grandes. Publicar por fases evita otro ciclo de
  «todo a medias».
- **Mantenimiento**: una app autoalojada genera peticiones de soporte; la guía de
  instalación y `/api/health` reducen ese coste.

---

## 7. Cierre (2026-11-29)

Las seis fases están hechas. La versión del código es la **1.0.0-rc.2**. Nada de esto está
publicado ni desplegado: quiz.edumind.es sigue con la 0.2.0.

### Qué pasó con cada hallazgo

| # | Estado | Versión | Nota |
|---|---|---|---|
| S1 | Corregido | 0.2.1 | Las opciones viajan como lista de textos |
| S2 | Corregido | 0.2.1 | Además, la clave se genera sola si hay carpeta de datos (rc.1) |
| S3 | Corregido | 0.2.1 | |
| S4 | Corregido | 0.2.1 | PIN de 6 cifras y límite de intentos en la app |
| S5 | Corregido | 0.4.0 | Una respuesta por pregunta; el resultado se guarda en el servidor |
| S6 | Corregido | 0.2.1 | |
| S7 | Corregido | 0.3.0 | |
| S8 | **Parcial** | 0.3.0 / 0.4.0 | Caducidades coherentes y «PIN nuevo». Las sesiones siguen sin poder revocarse una a una |
| S9 | Corregido | 0.3.0 | |
| S10 | Corregido | 0.3.0 | |
| S11 | **Parcial** | rc.1 | La app envía sus cabeceras. HSTS depende del proxy. Las rutas sobrantes del nginx de quiz.edumind.es no se han tocado |
| F1 | Corregido | 0.4.0 | |
| F2 | Corregido | 0.3.0 | |
| F3 | Corregido | 0.3.0 | |
| F4 | Corregido | 0.4.0 | Rondas y marcador. El modo en directo queda para después de la 1.0 |
| F5 | Corregido | 0.4.0 | |
| F6 | Corregido | 0.4.0 | |
| F7 | Corregido | 0.4.0 | |
| F8 | **Parcial** | 0.4.0 | `num_options` se usa. La columna `players` sigue en la tabla, sin uso |
| P1 | Corregido | 0.5.0 | |
| P2 | Corregido | 0.5.0 | Las copias no salen solas del servidor ni van cifradas (documentado) |
| P3 | Corregido | 0.3.0 | |
| P4 | Corregido | 0.5.0 | |
| P5 | Corregido | 0.4.0 | |
| D1 | Corregido | rc.1 | Probado construyendo la imagen y recorriendo la app en el contenedor |
| D2 | Corregido | rc.1 | |
| D3 | Corregido | 0.3.0 | |
| D4 | Corregido | 0.3.0 | |
| D5 | Corregido | rc.1 | El `.service` de ejemplo no se ha probado en una instalación real |
| D6 | **Parcial** | 0.3.0 | Sin dependencias externas. Queda `frontend/.npmrc`, que ya no usa ningún paquete |
| D7 | **Parcial** | 0.3.0 / rc.1 | Salud y primer arranque guiado. Sin registro estructurado |
| Q1 | **Parcial** | 0.3.0 | CI y 58 pruebas de servidor. El frontend no tiene pruebas unitarias: se cubre con el recorrido en navegador |
| Q2 | **Parcial** | rc.2 | Cinco idiomas; catalán y euskera esperan revisión humana |
| Q3 | Corregido | 0.4.0 / rc.2 | Contraste medido por cálculo; axe sin fallos en 24 pantallas |
| Q4 | **Parcial** | 0.4.0 / rc.2 | Dependencias limpias y app instalable. Sin división de código (un solo paquete de ~110 kB comprimido) |
| Q5 | Corregido | 0.3.0 | |

### Fallos que aparecieron por el camino

Ninguno estaba en la auditoría inicial; los encontraron las pruebas.

- **Fase 2:** el formulario del equipo podía vaciarse mientras se escribía; dos peticiones
  simultáneas creaban una ronda fantasma.
- **Fase 3:** «Salir» y «borrar cuenta» acababan en la pantalla de acceso, no en la portada.
- **Fase 4:** con varios equipos escribiendo a la vez, SQLite podía rechazar una petición.
  Solo apareció al probar con las versiones exactas dentro de la imagen.
- **Fase 5:** un bucle de repintado en la sala del equipo, introducido en esa misma fase,
  impedía a veces abrir la partida.

- **Fase 6:** la primera ejecución de la CI en GitHub encontró vulnerabilidades conocidas en
  cuatro dependencias del servidor, fijadas en la Fase 1 con las versiones que tenía
  producción. Actualizadas y verificadas.

### Qué queda para la 1.0.0

Necesita a una persona, no más código:

1. Leer la traducción al galego y hacer revisar catalán y euskera ([TRADUCCIONES.md](TRADUCCIONES.md)).
2. Probar la app con alguien que use lector de pantalla.
3. Usarla en un aula real: no consta uso con alumnado desde la reescritura.
4. Subir la rama a GitHub: **la CI, la comprobación REUSE, Dependabot y la publicación de
   la imagen no se han ejecutado nunca** porque nada se ha subido.
5. Probar la instalación sin Docker y los ejemplos de proxy de la guía.
6. Decidir el despliegue en quiz.edumind.es (ver «Al actualizar» de cada versión en el
   registro de cambios).

### Qué queda para después

- Códigos de error en el servidor, para traducir cada motivo.
- Invitaciones para dar de alta a más docentes sin abrir el registro.
- Revocar sesiones; cerrar las abiertas al cambiar la contraseña.
- Modo de partida en directo dirigido por el docente.
- Recuperación de contraseña (exige que la app envíe correo: es una decisión de privacidad).
- Retirar la columna `players` y registro estructurado.
