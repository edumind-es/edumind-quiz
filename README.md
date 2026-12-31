# Quiz EDUmind

[![Quiz EDUmind. Ellos preguntan. Tú das el visto bueno.](docs/capturas/portada.jpg)](https://quiz.edumind.es)

Un juego de preguntas en el que las preguntas las escribe el alumnado, por equipos.
Tú las revisas y después juegan con ellas. Es gratis y se abre en el navegador.

**[Abrir Quiz](https://quiz.edumind.es)** · [Tus datos](#dónde-están-los-datos) · [Escribir a Luis](mailto:contacto@edumind.es)

## Escribir, revisar y jugar

![Un equipo escribe una pregunta, el docente la aprueba y otro equipo juega](docs/capturas/escribir-aprobar-jugar.gif)

Un equipo escribe una pregunta y explica la respuesta. Tú la apruebas, y otro equipo juega.
En la imagen va acelerado.

## Así es por dentro

| | |
|---|---|
| [![Formulario con una pregunta y cuatro respuestas](docs/capturas/escribir.png)](docs/capturas/escribir.png)<br>**Escriben**<br>La pregunta, las respuestas y por qué es esa. | [![Pregunta pendiente con los botones aprobar, devolver y rechazar](docs/capturas/revisar.png)](docs/capturas/revisar.png)<br>**Revisas**<br>Apruebas, rechazas o devuelves con un comentario. |
| [![Pregunta con cuatro respuestas y tres niveles de seguridad](docs/capturas/jugar.png)](docs/capturas/jugar.png)<br>**Juegan**<br>Antes de responder, dicen si están seguros. | [![Respuesta correcta con su explicación](docs/capturas/porque.png)](docs/capturas/porque.png)<br>**Entienden por qué**<br>Leen la explicación del equipo que la escribió. |
| [![Tablero de treinta casillas con cuatro fichas](docs/capturas/tablero.png)](docs/capturas/tablero.png)<br>**Tablero**<br>Avanzan al acertar, compitiendo o todos juntos. | [![Marcador con cuatro equipos](docs/capturas/marcador.png)](docs/capturas/marcador.png)<br>**Marcador**<br>Para proyectarlo mientras juegan. |

Los nombres y los datos de las capturas son inventados.

## Qué más hace

- **Partida Express**: cargas o escribes unas preguntas y juegas proyectando, sin crear cuenta.
- **Cada equipo entra con un PIN.** El alumnado no necesita cuenta ni correo.
- **Guarda lo que están escribiendo** si se corta la conexión, y lo envía cuando vuelve.
- **Está en castellano, gallego e inglés.** El catalán y el euskera están sin revisar por una persona hablante.
- **Te llevas tus preguntas** en un archivo y puedes usar las de otro centro.

## Antes de usarlo en clase

No consta que se haya usado todavía con alumnado real. Haz antes una prueba con dos dispositivos.

Escribir preguntas lleva tiempo: cuenta con una sesión para escribir y otra para jugar. Pide que no pongan nombres ni datos de personas en las preguntas.

## Dónde están los datos

Hay dos formas de usarlo:

- **Partida Express**: todo ocurre en tu navegador y no se envía nada. Al cerrar la pestaña, se pierde.
- **Con cuenta de docente**: se guarda en el servidor de quien ofrece Quiz. En quiz.edumind.es, ese servidor es el del autor. Guarda tu usuario, tu contraseña cifrada y tu correo si lo pones, los equipos con su PIN, las preguntas y las partidas jugadas. No pide el nombre de ningún alumno.

El riesgo es que lo que se escriba en una pregunta llega al servidor: **si alguien pone el nombre de un compañero, queda guardado** hasta que lo borres.

**Las partidas que no archives se borran solas el 31 de agosto.** Descárgalas antes si quieres conservarlas. No hay estadísticas de uso ni anuncios. El detalle está en [Privacidad](PRIVACY.md).

## ¿Qué necesitas?

| Tu caso | Ve aquí |
|---|---|
| Quiero probarlo ahora | [Abre Quiz](https://quiz.edumind.es) y elige «Partida Express» |
| Quiero que escriban ellos | Entra como docente, crea tu cuenta y después los equipos |
| Solo tengo un proyector | «Partida Express»: proyectas y contestan en voz alta |
| Quiero los datos en mi centro | [Cómo instalarlo](docs/INSTALACION.md), para quien lleva la informática |
| Tengo que explicarlo en el centro | [Privacidad](PRIVACY.md) |
| Algo falla o no se entiende | [Cuéntalo aquí](https://github.com/edumind-es/edumind-quiz/issues), sin datos de alumnado |

## ¿Puedo usarla en mi clase?

Sí. Es gratis y no tienes que pedir permiso. Úsala con tu alumnado y compártela con tu claustro y con quien quieras.

**¿Puedo adaptarla?** También. Si publicas tu versión, mantén la misma licencia libre y cita el original.

**¿Y el logo de EDUmind?** Déjalo tal cual. Puedes usar la app y compartirla gratis con su nombre y su logo, sin pedir permiso ni deber nada. Si la modificas y publicas tu versión, ponle [otro nombre y otro logo](TRADEMARKS.md), para que se sepa que es tuya. Si quieres vender algo con la marca EDUmind, escríbeme antes.

Quiz es un proyecto personal, no un producto oficial de ninguna administración.

**EDUmind® · Luis Vilela Acuña**

<sub>[Software libre](LICENSE): AGPL-3.0 o posterior, o EUPL-1.2, a tu elección. EDUmind® es marca registrada; puedes compartir gratis la app original con su nombre y su logo.</sub>

<details>
<summary><b>Para quien programa</b></summary>

Versión del código: 1.5.1 · [Cambios](CHANGELOG.md) · [Instalar](docs/INSTALACION.md) · [Decisiones](DECISIONES.md) · [Privacidad](PRIVACY.md) · [Colaborar](CONTRIBUTING.md)

Backend FastAPI (Python) y frontend React (Vite). Este repositorio no contiene secretos, bases de datos ni configuración de ningún servidor.

### Qué hace, qué guarda y con qué se comunica

**Tres papeles.**
- *Docente*: entra con usuario y contraseña. Desde su panel crea aulas y, en cada aula,
  partidas: define las áreas, el mínimo de preguntas por área, cuántas opciones lleva cada
  pregunta y cuántas preguntas tiene una ronda. Crea los equipos (cada uno con un PIN de
  6 cifras, que puede imprimir o regenerar) y revisa lo que escriben: aprueba, devuelve
  con un comentario o rechaza. Puede archivar o borrar una partida.
- *Equipo*: entra con el PIN. Escribe preguntas marcando la respuesta correcta y una
  explicación opcional, ve el estado de cada una y corrige las devueltas.
- *Partida*: cuando todas las áreas llegan al mínimo de preguntas aprobadas, cada equipo
  juega **rondas** en su dispositivo: N preguntas sin repetir, preferentemente escritas
  por otros equipos. El navegador recibe solo el texto de las respuestas, nunca cuál es
  la correcta: el servidor corrige cada pregunta una sola vez y guarda el resultado. El
  docente proyecta el marcador.

**Partida Express, sin servidor.** Desde la portada, cualquiera puede cargar o escribir un
banco de preguntas y jugar proyectando, sin cuenta: todo ocurre en la pestaña y nada se
envía a ningún sitio.

**Funciona con mala conexión.** La app se instala y abre sin red; lo que un equipo está
escribiendo se guarda en su navegador y, si no hay conexión al enviarlo, sale solo cuando
vuelve.

**Cinco idiomas.** Castellano, galego e inglés; catalán y euskera incluidos y marcados
«en revisión» hasta que los lea una persona hablante
([docs/TRADUCCIONES.md](docs/TRADUCCIONES.md)).

**Los datos son de quien los crea.** El docente puede descargar una partida o toda su
cuenta en un formato abierto ([docs/FORMATO_DE_INTERCAMBIO.md](docs/FORMATO_DE_INTERCAMBIO.md)),
importar un banco de preguntas de otro centro, cambiar su contraseña y borrar su cuenta
con todo lo que contiene. Las partidas que no se archivan **se borran solas a fin de
curso** (31 de agosto por defecto). El servidor hace una copia de seguridad diaria
([docs/COPIAS_DE_SEGURIDAD.md](docs/COPIAS_DE_SEGURIDAD.md)).

**Qué guarda el servidor (SQLite, en el servidor de quien despliega la app):** usuarios
docentes (nombre de usuario, contraseña cifrada con bcrypt y correo opcional), aulas,
partidas, áreas, equipos (nombre y PIN), preguntas propuestas con su historial de
revisión, las preguntas aprobadas y las rondas jugadas (qué respondió cada equipo y si
acertó). No se piden nombres de alumnado.

**Qué guarda el navegador (`localStorage`):** el token de sesión y el nombre de usuario
o de equipo, hasta pulsar «Salir».

**Con qué se comunica:** solo con su propia API (`/api/...`) en el mismo dominio. No hay
analítica, no se cargan fuentes ni scripts de terceros; los enlaces legales y de licencia
del pie abren páginas externas solo al pulsarlos. Detalle en [PRIVACY.md](PRIVACY.md).

**Acceso a la API:** todas las rutas de datos exigen un token JWT y distinguen docente
(solo sus aulas y partidas) de equipo (solo sus propuestas y su partida). El PIN viaja en
el cuerpo de la petición, no en la URL. El registro de docentes está **cerrado por
defecto** (`ALLOW_TEACHER_REGISTRATION=false`) y crea siempre cuentas de docente. Tras 20
intentos fallidos de PIN o de contraseña desde una misma IP en 5 minutos, el servidor
bloquea nuevos intentos hasta que pase ese tiempo. El backend **no arranca** sin una
`SECRET_KEY` propia de al menos 32 caracteres. La sesión del docente dura 12 horas y la
del equipo 8 (configurable); al caducar, la app vuelve a la pantalla de entrada con un aviso.

### Instalarla en tu centro

Un solo contenedor, un solo puerto y los datos en tu servidor:

```bash
docker compose up -d --build
```

```bash
docker compose logs quiz
```

El registro muestra el código de la primera instalación; con él creas tu cuenta desde el
navegador en `http://127.0.0.1:8080`. No hay que editar ningún fichero para probarla.
Guía completa (red del centro, HTTPS con Caddy o nginx, sin Docker, actualizar, copias):
**[docs/INSTALACION.md](docs/INSTALACION.md)**.

### Desarrollo

```bash
# Backend
cd backend
python3 -m venv venv && source venv/bin/activate
pip install -r requirements-dev.txt
cp .env.example .env   # y rellenar SECRET_KEY; ALLOW_TEACHER_REGISTRATION=true para crear la primera cuenta
uvicorn main:app --reload --port 8003   # crea o actualiza las tablas al arrancar (Alembic)
python -m pytest -q                     # pruebas de la API

# Frontend (en otra terminal)
cd frontend
npm ci
npm run dev      # sirve en :5173 y redirige /api al backend local (:8003)
npm run build    # genera frontend/dist
```

Si existe `frontend/dist`, el backend lo sirve él mismo: la app entera queda en un solo
puerto (así funciona la imagen Docker). En quiz.edumind.es el frontend compilado lo sirve
nginx y `/api` se redirige al backend (puerto 8003); las dos formas valen.

### Cómo modificarlo

- **Opciones por pregunta, mínimo por área y preguntas por ronda**: se eligen al crear cada
  partida desde el panel. Sus límites (2-6, 1-50, 1-50) están en
  `backend/app/domains/classroom/schemas.py`.
- **Qué preguntas entran en una ronda**: `_elegir_preguntas` en
  `backend/app/domains/quiz/router.py` (hoy: primero las de otros equipos, al azar).
- **Cómo se ordena el marcador**: `_marcador`, en el mismo fichero (hoy: mejor porcentaje de aciertos).
- **Textos de la interfaz**: todos en `frontend/src/i18n/` (un fichero por idioma). Para
  añadir uno, copia `es.js`, tradúcelo, regístralo en `index.js` y pasa `npm run i18n`,
  que comprueba que no falta ni sobra nada. Ver `docs/TRADUCCIONES.md`.
- **Pantallas**: docente en `frontend/src/features/docente/`, equipos en
  `frontend/src/features/equipo/`.
- **Abrir o cerrar el registro de docentes**: `ALLOW_TEACHER_REGISTRATION` en `backend/.env`.
- **Cambiar la base de datos**: `DATABASE_URL` en `backend/.env` (cualquier URL de SQLAlchemy).
- **Cambiar una tabla**: edita el modelo y crea la migración con
  `alembic revision --autogenerate -m "qué cambia"` desde `backend/`; se aplica sola al arrancar.
- **Límites de texto** (nombres, enunciados, comentarios): `backend/app/core/texto.py`.
- **Duración de las sesiones**: `ACCESS_TOKEN_EXPIRE_MINUTES` (docente) y
  `TEAM_TOKEN_EXPIRE_MINUTES` (equipo) en `backend/.env`.
- **Comprobar que el servicio responde**: `GET /api/health`.
- **Quién responde de los datos y enlaces legales del pie**: `INSTANCE_NAME`,
  `DATA_CONTROLLER`, `CONTACT_EMAIL`, `PRIVACY_URL` y `LEGAL_URL` en `backend/.env`.
- **Cuándo caducan las partidas**: `PURGE_DAY` (día del año, `MM-DD`; `no` para que no caduquen).
- **Copias de seguridad**: `BACKUP_KEEP` y `BACKUP_DIR`.
- **Aspecto**: `frontend/src/quiz.css` (hoja propia, clases `.qz-*`) sobre
  `frontend/public/vendor/lamina-v1.css` (Sistema Lámina, no editar). Docente en papel y
  tinta; equipos con la variante `.lm-alumno`; marcador en tema nocturno.
- **Tipografía**: `frontend/public/fonts/` + `@font-face` en `index.css`. Si no la quieres,
  borra ambos y la app usará la fuente del sistema.
- **Servicios opcionales**: no hay ninguno; la app no usa analítica ni servicios externos.

### Prueba de extremo a extremo

`e2e/flujo.cjs` recorre en un navegador real todo el uso: el docente crea aula, partida,
área y equipos; un equipo escribe y corrige preguntas; el docente revisa; otro equipo
juega una ronda; se proyecta el marcador. No es una dependencia del proyecto: necesita
[Playwright](https://playwright.dev) instalado aparte y la app arrancada con el registro
de docentes abierto y una base vacía (o, contra una instalación recién hecha, con
`CODIGO=` y el código de instalación).

```bash
PW=/ruta/a/node_modules/playwright BASE=http://127.0.0.1:5173 API=http://127.0.0.1:8003 \
  CAPTURAS=/tmp/capturas node e2e/flujo.cjs
```

`e2e/herencia.cjs` comprueba aparte, con la app arrancada igual (no hace falta la base
vacía), que un equipo nuevo que recibe el número de uno borrado no hereda en el navegador
su borrador ni sus envíos pendientes, y que el mismo equipo sí los conserva:

```bash
PW=/ruta/a/node_modules/playwright BASE=http://127.0.0.1:5173 node e2e/herencia.cjs
```

### Hecho con IA

Este recurso se ha desarrollado con vibe coding con asistencia de IA (Claude Code y
ChatGPT). Lo que ha comprobado el autor:

- Las pruebas automáticas del backend (`backend/tests/`, 58 en la 1.0.0-rc.2) cubren acceso
  y permisos, validación, migraciones, gestión del docente, revisión, partida por rondas,
  envíos simultáneos, exportar e importar, cuenta, caducidad, copias de seguridad, servir
  la app y primera instalación. Pasan dentro de la imagen Docker, con las versiones fijadas.
- El frontend pasa el lint y compila (`npm run lint`, `npm run build`).
- La prueba de extremo a extremo (`e2e/flujo.cjs`) pasó en Chromium contra el contenedor de la
  1.0.0-rc.2, desde la primera instalación, sin errores de consola ni de red. Incluye
  cambio de idioma, borrador recuperado, envío diferido sin conexión y apertura sin red.
- En la 1.1.0 (servidor de desarrollo con Python 3.12, sin Docker): 62 pruebas del backend,
  el flujo de extremo a extremo con el semáforo y la Brújula, y el analizador de accesibilidad
  sin fallos en ninguna pantalla.
- En la 1.2.0 (igual que la 1.1.0): 64 pruebas del backend, el flujo de extremo a extremo
  con las valoraciones (en la ronda, en la sala del equipo autor y en el panel del docente)
  y el analizador de accesibilidad sin fallos en 29 pantallas y estados.
- En la 1.3.0 (igual que la 1.1.0): 69 pruebas del backend; el flujo de extremo a extremo
  con la pista y los dos comodines; una prueba del reloj en el navegador (recargar no lo
  reinicia, al acabarse envía lo elegido o deja la pregunta sin responder); las hojas de
  los equipos impresas a PDF en gallego; y el analizador de accesibilidad sin fallos en
  31 pantallas y estados.
- En la 1.4.0 (igual que la 1.1.0): 76 pruebas del backend (7 del tablero: camino,
  permisos, turnos y sesiones, carrera, cooperativo, fichas de ayuda y equipos nuevos); el
  flujo de extremo a extremo sin errores; una prueba en el navegador de las casillas de
  Pausa y de Ayuda, también al recargar con la ayuda pendiente; y el analizador de
  accesibilidad sin fallos en 38 pantallas y estados.
- En la 1.5.0 (igual que la 1.1.0): 83 pruebas del backend (7 nuevas de Duelo, Rebote y
  Explica, incluido borrar un equipo con duelos abiertos); el flujo de extremo a extremo
  sin errores; un recorrido en el navegador por las tres casillas con tres equipos (retar,
  responder como retador y como retado, coger un rebote, escribir y validar una
  explicación) con el analizador de accesibilidad sin fallos en sus 11 pantallas; y el
  analizador general sin fallos en 38 pantallas y estados.
- Accesibilidad: contraste de todos los pares de color medido por cálculo, y el analizador
  axe-core (`e2e/accesibilidad.cjs`, WCAG 2.0-2.2 A y AA) sin fallos en 24 pantallas y
  estados. No sustituye a una prueba con personas que usen lector de pantalla.
- Revisión de las licencias del material ajeno ([CREDITS.md](CREDITS.md)); el repositorio
  cumple la especificación REUSE (licencia y autoría de cada archivo en `REUSE.toml`).
- Revisión de todos los textos que ve el alumnado (en español, sin `alert()`).
- No consta uso en aula con alumnado real: la base de datos de producción estaba vacía
  en la evaluación de 2026-09-25.

Política de IA de EDUmind: <https://edumind.es/es/legal/ia>.

### Colaborar

Se puede colaborar **sin programar**: contar cómo te ha ido en clase, reportar un fallo, revisar los textos o traducir. Todo el proyecto está en español. Empieza por [CONTRIBUTING.md](CONTRIBUTING.md) y el [código de conducta](CODE_OF_CONDUCT.md).

¿Un fallo de seguridad? No abras un issue público: ver [SECURITY.md](SECURITY.md).

Decisiones de diseño y su porqué: [DECISIONES.md](DECISIONES.md). Créditos del material ajeno: [CREDITS.md](CREDITS.md).

### Licencia

Licencia doble **AGPL-3.0-or-later** *o* **EUPL-1.2**. Ver [LICENSE](LICENSE) y [NOTICE](NOTICE). El material ajeno está acreditado en [CREDITS.md](CREDITS.md).

</details>
