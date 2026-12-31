# Registro de cambios

Formato basado en [Keep a Changelog](https://keepachangelog.com/es/1.1.0/).

## [Sin publicar]

### Cambiado
- **La imagen Docker pasa a Python 3.15** (antes 3.12). Las pruebas del backend y la
  auditoría de dependencias se ejecutan ahora con esa misma versión. Sin Docker sigue
  valiendo Python 3.11 o superior.
- **El frontend de la imagen Docker se compila con Node 26** (antes 22). El lint, la
  comprobación de traducciones, la compilación y `npm audit` del CI usan esa misma versión.

### Corregido
- **Nombres de área largos en el tablero.** En las casillas, una palabra que no cabía se
  partía por cualquier letra («Alimentació / n y descanso»). Ahora el nombre parte por
  palabras y, si una palabra no cabe, la letra de esa casilla encoge lo justo para que quepa
  entera. Si aun así no cabe (palabras de unas 16 letras o más), parte por sílabas con guion
  según el idioma de la página, en los navegadores que lo admiten. Vale para el tablero del
  equipo y para el del docente.
- **Colores de estado en la zona de equipo.** «Devuelta» y «Error» salían en verde,
  «Aprobada» y «Correcta» en ámbar y «Pendiente» en rosa, porque los estados se pintaban
  con los colores de los mundos y la zona de equipo los cambia. Ahora los estados tienen
  variables propias (`--qz-estado-bien`, `--qz-estado-mal`, `--qz-estado-pendiente`): verde,
  rojo y ámbar en la zona de equipo; la zona docente se ve igual que antes.
- **Botones de peligro en la zona de equipo.** «Descartar» (en los envíos pendientes) se
  veía como un botón cualquiera, con texto negro y borde gris, porque el estilo de los
  botones de esa zona pesaba más que el de peligro; y este apuntaba a un color de mundo,
  que allí es verde. Ahora `.qz-peligro` y `.qz-btn-peligro` usan `--qz-estado-mal`: rojo
  en la zona de equipo (contraste medido 6,47:1; 5,30:1 al pasar el ratón). La zona docente
  se ve igual que antes.

### Seguridad
- **La sesión de un equipo borrado ya no vale para el equipo nuevo que recibe su número.**
  Al borrar un aula, una partida o un equipo, SQLite reutiliza los números, y la sesión
  antigua entraba sin PIN en el equipo nuevo, también si era de otra cuenta docente. La
  sesión del equipo queda ligada al PIN con el que se entró y se comprueba en cada petición.
  Como consecuencia, «PIN nuevo» cierra además las sesiones abiertas con el PIN anterior.
- **Lo mismo para la sesión de una cuenta docente borrada**: además del número se comprueba
  el nombre de usuario que va firmado en la sesión.
- **El borrador y los envíos pendientes de un equipo borrado ya no pasan al equipo nuevo
  que recibe su número.** Se guardaban en el navegador solo por número de equipo
  (`borrador_<equipo>`, `bandeja_<equipo>`): en un ordenador donde no se pulsó «Salir», el
  equipo nuevo veía la pregunta a medio escribir del anterior y, al volver la red, enviaba
  como suyas sus preguntas pendientes. Ahora el navegador guarda al lado una marca del
  equipo real (`marca_<equipo>`, la huella del PIN que va firmada en la sesión) y, al entrar
  con el PIN, borra lo que no sea de ese equipo. El mismo equipo que recarga o vuelve a
  entrar lo conserva todo. Como consecuencia, tras «PIN nuevo» el equipo empieza sin
  borrador ni pendientes en ese navegador. Prueba: `e2e/herencia.cjs`.

### Al actualizar
- Sin cambios en la base de datos. Las sesiones de equipo abiertas dejan de valer: los
  equipos vuelven a entrar con su PIN. Las de docente siguen valiendo.

## [1.5.1] — 2026-12-16

### Cambiado
- **Vuelve el panel de código al escribir una pregunta.** Mientras el equipo escribe, a la
  derecha del formulario (debajo en el móvil) se va construyendo la fila tal como quedará
  guardada en la tabla `question_proposals`: las respuestas juntas en el texto
  `options_json`, la correcta aparte en `correct_option_index` y `status` en `pending`.
  Es la función didáctica de las primeras versiones, que había quedado escondida en un
  desplegable cerrado bajo el botón «Enviar» y que enseñaba lo que se envía, no lo que se
  guarda. El panel sigue a la vista al bajar por el formulario en pantallas anchas.

### Al actualizar
- Solo cambia el frontend: basta con compilarlo. El backend no cambia salvo el número de
  versión.

## [1.5.0] — 2026-12-15

Fase 4b del juego (ver [docs/DISENO_JUEGO.md](docs/DISENO_JUEGO.md), 5.4 y 5.5): las casillas
de **Duelo**, **Rebote** y **Explica** en el tablero asíncrono. Con ellas, el camino tiene
ya una casilla especial de cada uno de los cinco mundos.

### Añadido
- **Duelo** (mundo físico): el equipo que cae en la casilla puede retar a otro equipo o
  pasar. Los dos responden la misma pregunta, escrita por un tercer equipo, y cada uno que
  acierte avanza una casilla. El retado responde la próxima vez que entre, sin gastar
  turno. El retador no ve la respuesta correcta hasta que responde el retado. Si el retado
  no ha respondido cuando el docente marca una sesión nueva, el duelo caduca y el retador
  avanza una casilla.
- **Rebote** (mental): si un equipo falla la pregunta de un turno que empieza en una
  casilla de Rebote, esa pregunta pasa a la **bandeja de rebotes**. Cualquier otro equipo
  que no la escribiera puede cogerla (una por sesión y sin gastar turno) y, si acierta,
  avanza una casilla.
- **Explica** (emocional): el equipo recibe una de sus propias preguntas aprobadas y
  escribe una explicación breve para la clase. El docente la valida en el panel: si la da
  por buena, el equipo avanza una casilla. Si no, no pasa nada: nunca se resta.
- Antes de jugar otro turno hay que terminar lo pendiente (responder el duelo o el rebote,
  escribir la explicación).
- Avisos en el tablero de cada equipo: duelos en espera y sus resultados, y en qué quedó
  cada explicación.
- En el panel del docente: explicaciones por validar, duelos abiertos y rebotes en la
  bandeja.

### Cambiado
- Los tableros nuevos reparten las cinco casillas especiales. Los que ya existían conservan
  su camino.

### Al actualizar
- La migración 0008 crea las tablas de duelos, rebotes y explicaciones y añade una columna
  a los turnos. No toca los datos que ya había.

## [1.4.0] — 2026-12-14

Fase 4a del juego (ver [docs/DISENO_JUEGO.md](docs/DISENO_JUEGO.md), sección 5): el
**Tablero de los Cinco Mundos** en modo asíncrono, para jugar desde las tablets.

### Añadido
- **Tablero** por partida, que crea el docente en la nueva sección 03 del panel. Elige el
  modo (**carrera**: gana el primero en llegar; **cooperativo**: gana la clase si llegan
  todas las fichas antes del límite de turnos, 15 por equipo por defecto), cuántas casillas
  se avanzan al acertar (1, 2 o 3; 2 por defecto), el largo del camino (30 por defecto) y
  los turnos de cada equipo por sesión.
- **Turnos**: cada turno es una pregunta del área de la casilla, escrita por otro equipo y
  sin repetir mientras se pueda. Se marca el semáforo y se anota la Brújula como en las
  rondas. Al acertar se avanza; al fallar, la ficha se queda: nunca retrocede. El avance no
  depende del semáforo. El turno se gasta al empezar, así que recargar no da turnos de más.
- **Sesiones**: el docente marca «Nueva sesión» al empezar cada clase y cada equipo
  recupera sus turnos. Nadie avanza más solo por estar más rato conectado.
- **Casillas especiales** de esta versión: **Ayuda** (mundo social), donde el equipo puede
  regalar una ficha de ayuda a un equipo que va por detrás y avanzan los dos, y **Pausa**
  (mundo interior), con una respiración guiada de unos 20 segundos que no cambia nada del
  juego.
- **Fichas de ayuda**: una por cada 3 respuestas bien calibradas seguidas (verde con
  acierto o rojo con fallo).
- El camino se lee también con lector de pantalla: es una lista numerada y cada casilla
  dice qué es y qué equipos están en ella.

### Al actualizar
- La migración 0007 crea las tablas del tablero (`boards`, `board_pieces`, `board_turns`).
  No toca los datos que ya había. El tablero no entra todavía en la exportación de datos.

## [1.3.0] — 2026-12-14

Fase 3 del juego (ver [docs/DISENO_JUEGO.md](docs/DISENO_JUEGO.md), 4.10 y 4.11): comodines y
tiempo opcional. Además, hojas imprimibles para los equipos.

### Añadido
- **Pista del autor**: campo opcional al escribir una pregunta. El docente la ve al revisar.
- **Comodines** en cada ronda: un **50/50**, que quita en el servidor la mitad de las
  respuestas incorrectas (solo en preguntas de 3 opciones o más), y la **pista** del equipo
  autor (solo si la escribió). Cada uno se usa una vez por ronda; si no se puede usar, se
  ve desactivado y se dice por qué.
- **Tiempo por pregunta**, opcional, en los ajustes de la partida: sin tiempo (por
  defecto), 30, 60 o 90 segundos. El reloj lo lleva el servidor: recargar no lo reinicia y
  la siguiente pregunta no empieza a contar hasta que se pasa a ella. Al acabarse se envía
  lo que el equipo tenga marcado; si falta la opción o el semáforo, la pregunta queda sin
  responder y suma 0. Nunca resta. El lector de pantalla avisa a los 10 segundos y al final.
- **Hojas de los equipos** para imprimir: una por equipo, con su PIN, cómo entrar, las
  áreas de la partida y lo que se pide (incluidos comodines y tiempo), en el idioma que
  elige el docente aunque use la app en otro.

### Cambiado
- El formato de intercambio admite `hint` (opcional) en cada pregunta y la exportación
  completa incluye `seconds_per_question`. Los ficheros anteriores siguen valiendo.

### Corregido
- La hoja de PIN no salía al imprimir: estaba dentro de una sección que se oculta en la
  impresión. La sustituyen las hojas de los equipos.

### Al actualizar
- La migración 0006 añade la pista, el tiempo de la partida y el registro de comodines y
  de cuándo se muestra cada pregunta. Las partidas existentes quedan sin tiempo.

## [1.2.0] — 2026-12-14

Fase 2 del juego (ver [docs/DISENO_JUEGO.md](docs/DISENO_JUEGO.md), 4.9): valorar las preguntas.

### Añadido
- **Valorar la pregunta** después de responderla: «Clara», «Confusa» o «Muy fácil». Es
  opcional, se puede cambiar y no frena el juego. Un equipo no valora sus propias preguntas.
- **«Qué opinan de vuestras preguntas»** en la sala del equipo: por cada pregunta aprobada,
  veces que ha salido, aciertos y valoraciones. No se ve qué equipo valoró.
- **Valoraciones de las preguntas** en el panel de la partida del docente (sección 02),
  con la autoría y las más señaladas como confusas primero.

### Al actualizar
- La migración 0005 añade la valoración a las respuestas al arrancar el servidor. Las
  respuestas anteriores quedan sin valorar.

## [1.1.0] — 2026-12-13

Fase 1 del juego (ver [docs/DISENO_JUEGO.md](docs/DISENO_JUEGO.md)): la ronda renovada,
la Brújula y la autoría de las preguntas.

### Añadido
- **Brújula**: antes de responder, el equipo marca en un semáforo cómo de seguro está
  («Lo sabemos», «Creemos que sí», «No estamos seguros»). Cada respuesta suma puntos de
  Brújula según la matriz 8/0 · 6/2 · 4/3 (acierto/fallo): ser sincero es lo que más
  puntúa. Nunca resta y va aparte de los aciertos. No hay mecánicas de azar.
- **Ronda renovada** en modo EDUmind-Alumno: opciones en 2 × 2, avance por casillas,
  color de área, «Pregunta de {equipo}», corrección con la frase de la casilla de la
  matriz y el «Por qué», y pantalla final con aciertos, Brújula, resumen por colores,
  repaso de las falladas con su explicación y comparación con la mejor ronda.
- **Modo EDUmind-Alumno** en toda la zona de equipo: Fraunces y Space Grotesk servidas en
  local, color vivo de los Cinco Mundos, radios y sombras suaves. Las pantallas del
  docente siguen en Lámina.
- Botón visible **«Menos movimiento»** en la zona de equipo (además de la preferencia del
  sistema).
- Columna de **Brújula** en el marcador (equipo y proyección).

### Cambiado
- **El servidor necesita Python 3.11 o superior** (se prueba con 3.12). Python 3.10 dejó
  de recibir parches de seguridad en octubre de 2026 y las versiones nuevas de FastAPI,
  Starlette, Uvicorn, SQLAlchemy y python-multipart ya no lo admiten.
- Dependencias del servidor actualizadas: FastAPI, Starlette, Uvicorn, SQLAlchemy 2.1,
  Alembic, pydantic, bcrypt, python-multipart, pytest y httpx.
- Dependencias del frontend actualizadas, ESLint 10 y acciones de GitHub al día.
- **La explicación es obligatoria** al proponer una pregunta. En la revisión, las
  preguntas anteriores sin explicación se señalan para poder devolverlas.
- Las preguntas guardadas sin conexión antes de este cambio y sin explicación no se
  envían: la sala del equipo avisa y el botón «Completar» las devuelve al formulario.

### Corregido
- Avisos de seguridad nuevos en `react-router` y `cross-spawn` (frontend).

### Al actualizar
- Crear el entorno de Python de nuevo con 3.11 o superior y
  `pip install -r requirements.txt`.
- La migración `0004` (columna `confidence` en `round_questions`) se aplica sola al
  arrancar. Recompilar el frontend.

## [1.0.0-rc.2] — 2026-11-29

Fase 5 de la auditoría: idiomas, accesibilidad, uso sin conexión y Partida Express.

### Añadido
- **Cinco idiomas** con selector en la barra superior: castellano, galego, inglés, catalán
  y euskera (los dos últimos marcados «en revisión»). Todos los textos de la interfaz
  salen del diccionario; `npm run i18n` comprueba que no falta ni sobra ninguno.
- **Partida Express**: sin cuenta ni servidor. Se carga o se escribe un banco de preguntas
  y se juega proyectando; todo vive en la pestaña.
- **Uso sin conexión**: la app es instalable y abre sin red. Lo que un equipo escribe se
  guarda como borrador en su navegador y, si no hay conexión al enviarlo, queda en una
  bandeja de salida que se envía sola.
- Enlace «Saltar al contenido», título de pestaña por pantalla y foco al contenido al
  cambiar de pantalla.
- Análisis de accesibilidad automático: `e2e/accesibilidad.cjs`.

### Cambiado
- Bordes de campos y botones, texto de ejemplo y barra de avance más oscuros: no llegaban
  al contraste mínimo de 3:1. Enlaces dentro de un texto, subrayados.
- La barra superior se adapta a pantallas estrechas.
- El registro de docentes ya no dice que el correo sirve para recuperar la contraseña
  (la app no envía correos).

### Corregido
- La sala del equipo podía quedarse repintando sin parar y, a veces, no completar el paso
  a la partida al pulsar «Jugar» (introducido en esta misma versión y detectado por la
  prueba en navegador antes de publicarla).
- Dependencias de desarrollo del frontend actualizadas: `npm audit` sin avisos.
- **Dependencias del servidor con vulnerabilidades conocidas**, detectadas por la CI en su
  primera ejecución: `PyJWT` 2.13.0 → 2.15.1, `starlette` 0.50.0 → 1.7.0 (con `fastapi`
  0.162.5), `python-multipart` 0.0.22 → 0.0.32 y `python-dotenv` 1.2.1 → 1.2.4; `uvicorn`
  0.54.0. Son las más recientes que funcionan desde Python 3.10, que es el del servidor
  de quiz.edumind.es; las versiones antiguas son las que tenía instaladas.

### Publicación abierta (Fase 6)
- `CONTRIBUTING.md`, `SECURITY.md` y `CODE_OF_CONDUCT.md`; plantillas de incidencias y de
  *pull request*; Dependabot.
- `publiccode.yml` para catálogos de software público. Licencia y autoría de cada archivo
  en `REUSE.toml`: el repositorio cumple la especificación REUSE, y la CI lo comprueba.
- Al crear una etiqueta `v*` se publica la imagen (x86 y ARM) en el registro de GitHub.
  Pasos para publicar una versión: `docs/PUBLICAR.md`.
- `CREDITS.md` revisado contra las dependencias reales.

### Al actualizar
- `pip install -r requirements.txt`: corrige vulnerabilidades conocidas del servidor.
- Recompilar el frontend. El navegador de cada persona renovará sola su copia de la app.

## [1.0.0-rc.1] — 2026-11-26

Fase 4 de la auditoría: instalable por cualquier centro. Candidata a 1.0.

### Añadido
- **Una sola imagen Docker**: el backend sirve también el frontend. `docker compose up -d
  --build` da una instalación completa en un puerto, con los datos en un volumen. Sin
  root, con el sistema de ficheros de solo lectura y sin privilegios.
- **Primera instalación guiada**: la primera cuenta de docente se crea desde el navegador
  con un código que el servidor escribe en su registro. Sin editar ficheros.
- **Clave secreta autogenerada** cuando hay carpeta de datos (`DATA_DIR`): se crea en el
  primer arranque y se conserva entre reinicios.
- **Cabeceras de seguridad** servidas por la app: política de contenido que solo permite
  recursos propios, sin marcos, sin referente y sin caché en los datos.
- Guía de instalación para coordinación TIC: `docs/INSTALACION.md`.
- La CI construye la imagen y comprueba que arranca.

### Cambiado
- Si existe `frontend/dist`, el backend lo sirve (antes solo servía la API).
- Las páginas `/docs` y `/redoc` se retiran: cargaban scripts de un servicio externo. La
  descripción de la API sigue en `/api/openapi.json`.
- El `.service` de ejemplo usa rutas genéricas, carpeta de datos propia y endurecimiento.

### Corregido
- **Con varios equipos escribiendo a la vez, alguna petición podía fallar** con «database
  is locked» (SQLite solo admite un escritor). Las peticiones se ponen ahora en fila.
  Apareció al pasar las pruebas con las versiones fijadas dentro de la imagen.
- Al borrar la última cuenta, la instalación vuelve a ofrecer un código de instalación.

### Retirado
- `backend/Dockerfile` y `frontend/Dockerfile` (sustituidos por el `Dockerfile` de la raíz).

### Al actualizar una instalación sin Docker (como quiz.edumind.es)
- Nada obligatorio: sigue valiendo servir el frontend con nginx y redirigir `/api`.
- La app envía ahora sus propias cabeceras de seguridad; si el proxy ya ponía alguna
  igual, se mantiene la de la app en lo que ella sirve.

## [0.5.0] — 2026-11-26

Fase 3 de la auditoría: privacidad operativa.

### Añadido
- **Exportar**: partida completa (JSON), banco de preguntas aprobadas (JSON y CSV) y
  todos los datos de la cuenta. Formato abierto documentado en
  `docs/FORMATO_DE_INTERCAMBIO.md`. Sin PIN ni contraseñas.
- **Importar** un banco de preguntas en una partida; lista y borrado de las importadas.
- **Mi cuenta**: qué se guarda, cambiar la contraseña y borrar la cuenta con todo su contenido.
- **Caducidad**: las partidas no archivadas se borran solas a fin de curso (`PURGE_DAY`,
  por defecto 31 de agosto). El panel muestra la fecha de cada partida.
- **Copias de seguridad** diarias de la base SQLite con rotación (`BACKUP_KEEP`,
  `BACKUP_DIR`) y guía de restauración en `docs/COPIAS_DE_SEGURIDAD.md`.
- **Instalación configurable**: nombre, responsable de los datos, contacto y enlaces
  legales propios (`INSTANCE_NAME`, `DATA_CONTROLLER`, `CONTACT_EMAIL`, `PRIVACY_URL`,
  `LEGAL_URL`), visibles en el pie. `GET /api/instance`.

### Cambiado
- El pie ya no enlaza a los textos legales de edumind.es: muestra los de la instalación.
- «Salir» recarga la portada desde cero.

### Al actualizar
- La base se migra sola (añade la fecha de creación de las partidas; las existentes
  cuentan como creadas hoy).
- **Desde el primer arranque habrá purga y copias.** Si no quieres que las partidas se
  borren solas, pon `PURGE_DAY=no` en `backend/.env` antes de reiniciar. Las copias se
  guardan en `backend/backups/` (ya excluida de git).
- Para que el pie muestre el responsable y los enlaces legales, rellena las variables
  de instalación en `backend/.env` (ver `.env.example`).

## [0.4.0] — 2026-11-26

Fase 2 de la auditoría: la app ya se puede usar entera desde la interfaz.

### Añadido
- **Panel del docente**: aulas y partidas; en cada partida, áreas, equipos (con su PIN,
  hoja de PIN para imprimir y «PIN nuevo»), revisión de preguntas con filtro por estado
  y ajustes. Archivar y borrar partida; borrar aula, área y equipo.
- **Partida por rondas**: N preguntas sin repetir, una respuesta por pregunta, resultado
  guardado en el servidor; se puede retomar tras recargar. Las preguntas de otros equipos
  salen primero.
- **Marcador**: vista para proyectar (tema nocturno, se actualiza sola) y vista para el equipo.
- El equipo puede corregir y reenviar una pregunta devuelta, o cambiar una pendiente.
- Diccionario de textos (`frontend/src/i18n/es.js`) listo para traducir.
- Prueba de extremo a extremo en navegador (`e2e/flujo.cjs`).

### Cambiado
- **API rehecha** (rompe compatibilidad con la 0.3.0): rutas de gestión bajo
  `/api/teacher/…`, `/api/student/panel`, `/api/student/proposals` y `/api/game/round`.
  Las opciones viajan como lista (`options`), ya no como texto JSON.
- Devolver una pregunta exige comentario. El número de opciones lo fija cada partida.
- Las pantallas de docente y de equipo se han rehecho sobre el Sistema Lámina; las de
  equipo usan la variante Alumno. Direcciones nuevas: `/team`, `/team/game`,
  `/teacher/game/:id`.
- La versión se escribe en un solo sitio por lado: `backend/app/version.py` y
  `frontend/package.json`.

### Corregido
- El panel del docente leía siempre la partida con id 1.
- El avance del equipo y la disponibilidad de la partida daban cifras distintas para lo mismo.
- Se podía responder la misma pregunta varias veces; la puntuación vivía solo en el navegador.
- Dos peticiones simultáneas para empezar a jugar podían crear dos rondas.

### Retirado
- `backend/migrate_auth.py` y `backend/migrate_phase3.py` (obsoletos; el segundo borraba tablas).
- Las pantallas anteriores (`student-lobby`, `game-session`, `teacher-dashboard`) y la
  dependencia `lucide-react`.

### Al actualizar
- La base se migra sola al arrancar (añade las tablas de rondas y dos ajustes por partida).
- Recompilar el frontend (`npm ci && npm run build`).

## [0.3.0] — 2026-11-26

Fase 1 de la auditoría (`docs/AUDITORIA_2026-11-24.md`): cimientos. Sin cambios en lo que
ve el alumnado salvo los avisos de sesión caducada.

### Añadido
- Migraciones con Alembic que se aplican solas al arrancar; una base anterior se adopta
  sin tocar sus datos.
- `GET /api/health`: estado del servicio y de la base de datos, y versión.
- Integración continua en GitHub: pruebas del backend, lint y compilación del frontend, y
  auditoría de dependencias.
- Aviso de sesión caducada: la app vuelve a la pantalla de entrada en vez de quedarse vacía.
- Proxy de desarrollo: `npm run dev` redirige `/api` al backend local.

### Cambiado
- Validación estricta de todo lo que entra: longitudes de nombres, enunciados, opciones y
  comentarios; nombre de usuario de 3 a 50 caracteres sin espacios; contraseña de 8
  caracteres como mínimo y 72 bytes como máximo; correo con forma de correo.
- Los errores de validación devuelven un mensaje legible en `detail` (antes, una lista técnica).
- Sesión del docente: 12 h (`ACCESS_TOKEN_EXPIRE_MINUTES`, antes 24 h fijas). Sesión del
  equipo: 8 h (`TEAM_TOKEN_EXPIRE_MINUTES`, antes compartía la variable del docente).
- Las sesiones de docente y de equipo ya no se pisan en el mismo navegador.
- `python-jose` sustituida por `PyJWT`; los tokens ya emitidos siguen valiendo.
- CORS desactivado por defecto; se configura con `CORS_ORIGINS`.
- Dependencias del backend con versión fijada. Imágenes Docker en Python 3.12 y Node 22.
- El `.service` de ejemplo escucha solo en `127.0.0.1:8003`.

### Seguridad
- `SECRET_KEY` de al menos 32 caracteres (antes 16); el algoritmo de firma es fijo (HS256).
- Claves ajenas activas en SQLite y borrado en cascada: no quedan filas huérfanas.
- Una contraseña enorme en el acceso ya no puede provocar un error 500.

### Retirado
- Dependencias del frontend sin uso: `framer-motion`, `clsx` y `@edumind/footer` (esta
  última se descargaba de GitHub al instalar).
- La variable `ALGORITHM` de `.env` ya no se lee.

### Al actualizar
- `pip install -r requirements.txt` (entran `PyJWT` y `alembic`; sale `python-jose`).
- Comprobar que `SECRET_KEY` tiene **al menos 32 caracteres** antes de reiniciar: si no,
  el servicio no arranca.
- Si `backend/.env` tiene `ACCESS_TOKEN_EXPIRE_MINUTES=60`, la sesión del docente pasará a
  durar una hora: súbelo a 720 o quita la línea.
- `npm ci` en `frontend/` antes de compilar.

### Pendiente conocido
- `npm audit` informa de 5 avisos de gravedad alta en dependencias de desarrollo (entre
  ellas `vite`); el trabajo «Dependencias» de la CI saldrá en rojo hasta actualizarlas.
- `docker-compose.yml` sigue sin dar una instancia funcional (Fase 4).

## [0.2.1] — 2026-11-24

Fase 0 de la auditoría del 2026-11-24 (`docs/AUDITORIA_2026-11-24.md`).

### Seguridad
- **La respuesta correcta llegaba al navegador antes de contestar**, dentro de
  `options_json` (marca `correcta`). Las opciones se guardan y se envían ahora como lista
  de textos; las filas con el formato anterior se limpian al servirlas.
- El backend no arranca sin una `SECRET_KEY` propia (mínimo 16 caracteres, distinta de
  las de ejemplo).
- El registro crea siempre cuentas de docente: se ignora el `role` que envíe el cliente.
- PIN de equipo de 6 cifras (antes 4). Los PIN de 4 cifras ya repartidos siguen valiendo.
- Límite de intentos en la propia app: 20 fallos de PIN o de contraseña en 5 minutos
  desde una IP devuelven 429 hasta que pase ese tiempo.

### Corregido
- Crear un equipo ya no puede quedarse en bucle si no hay PIN libres (responde 503).
- Aprobar dos veces una propuesta no duplica la pregunta; devolverla o rechazarla
  después de aprobada la retira de la partida.
- Se rechazan las propuestas con menos de 2 o más de 6 opciones, con opciones vacías o
  de más de 200 caracteres.
- README y `DECISIONES.md` afirmaban que el navegador no recibía la respuesta; ahora es cierto.

### Al actualizar
- Comprobar que `SECRET_KEY` en `backend/.env` tiene al menos 16 caracteres **antes** de
  reiniciar el servicio: si no, no arrancará.

## [0.2.0] — 2026-09-26

Corrección tras la evaluación VCER del 2026-09-25 (35 %, «No recomendable»).

### Corregido
- Doble prefijo `/api/api`: `quiz/router.py` ya no lleva `prefix="/api"`; proponer,
  revisar y jugar vuelven a funcionar en producción.
- La partida corregía como acierto cualquier respuesta «A»: ahora la comprueba el
  servidor (`POST /api/game/answer/{id}`) y muestra la explicación al fallar.
- `Question` no tenía relación con `Area` y `/game/question` fallaba.
- `passlib` incompatible con `bcrypt 5`: se usa `bcrypt` directamente (mismos hashes).
- `options_json` guardaba todas las opciones con `correcta: false`.
- «Didáctica 101» describe ahora exactamente el JSON que se envía.
- Errata `test-sm`; textos en inglés de pantallas de alumnado pasados al español; sin `alert()`.

### Seguridad
- Todas las rutas de datos exigen token JWT y separan docente (solo sus aulas) de equipo
  (solo sus propuestas y su partida).
- PIN de equipo en el cuerpo de la petición; formulario de acceso codificado con
  `URLSearchParams`.
- Registro de docentes cerrado por defecto (`ALLOW_TEACHER_REGISTRATION`).

### Privacidad
- Retirado Matomo. Poppins servida en local con `OFL.txt`; ninguna petición externa al abrir.
- `PRIVACY.md` en español con qué guarda el navegador, qué guarda el servidor y cuánto tiempo.

### Accesibilidad
- `<main>` único y `h1` en cada pantalla; `aria-label` en el icono Inicio y en los
  botones de icono; etiquetas asociadas en el PIN y en el constructor de preguntas;
  enlaces de texto subrayados; errores con `role="alert"`.

### Añadido
- Pruebas del backend (`backend/tests`, pytest) ejecutadas en la CI.
- `CREDITS.md`, `DECISIONES.md`, `CHANGELOG.md`, `frontend/README.md` real y sección
  «Hecho con IA» y «Cómo modificarlo» en el README.
- `DATABASE_URL` configurable.

### Eliminado
- Modo «Express» (stub sin implementar), `GameCanvas.jsx`, `CodeHud.jsx`, `App.css`,
  `init_db.py`, `app/database.py` duplicado, `vite.svg`, `react.svg` y el endpoint
  `/api/metrics/prometheus` vacío.
- Rutas absolutas del servidor del autor en `migrate_auth.py` y `migrate_phase3.py`.

## [0.1.0] — 2026-09-06

Primera release pública saneada (commit `24c2c2b`), sin etiqueta.
