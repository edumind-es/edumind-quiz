# Privacidad — EDUmind Quiz

## Qué guarda el navegador

En `localStorage`, hasta pulsar «Salir» (o borrar los datos del sitio):

| Clave | Contenido |
|---|---|
| `token`, `role`, `name` | sesión del docente: token JWT (caduca a las 12 h, configurable), papel y nombre de usuario |
| `team_token`, `team_name`, `team_id`, `proposal_id` | sesión del equipo: token JWT (caduca a las 8 h, configurable), nombre del equipo y sus identificadores |

Además, en el mismo `localStorage`:

| Clave | Contenido | Hasta cuándo |
|---|---|---|
| `idioma` | el idioma elegido en el selector | hasta que se cambie o se borren los datos del sitio |
| `borrador_<equipo>` | la pregunta que un equipo está escribiendo, para no perderla si se recarga la página o se corta la red | hasta enviarla, vaciar el formulario o pulsar «Salir» |
| `bandeja_<equipo>` | preguntas terminadas que no se pudieron enviar por falta de conexión | hasta que se envían solas al volver la red, se descartan o se pulsa «Salir» |
| `marca_<equipo>` | una huella que distingue al equipo de otro que reciba después su mismo número; no es el PIN ni permite deducirlo. Con ella, al entrar con el PIN se borra el borrador y la bandeja que dejó otro equipo | hasta pulsar «Salir» |

La app se puede instalar y abre sin conexión: para eso el navegador guarda una copia de
**los ficheros de la app** (páginas, estilos, tipografía), nunca datos. Las respuestas del
servidor no se guardan en esa copia.

La **Partida Express** no guarda nada: las preguntas, los nombres de los equipos y los
aciertos viven en la memoria de la pestaña y desaparecen al cerrarla. No envía nada al
servidor.

No se usan cookies.

## Qué guarda el servidor

Base de datos SQLite en el servidor de quien despliega la app (en quiz.edumind.es, el
servidor del autor). Tablas y contenido:

| Tabla | Contenido | Quién lo escribe |
|---|---|---|
| `users` | nombre de usuario, contraseña cifrada (bcrypt), correo (solo si el docente elige «con recuperación») | docente al registrarse |
| `classrooms`, `proposals`, `areas` | nombre del aula, de la partida y de sus áreas; mínimo de preguntas | docente |
| `teams` | nombre del equipo y PIN de 6 cifras (la columna `players` existe pero la interfaz no la rellena) | docente |
| `question_proposals`, `question_history` | enunciado, opciones, opción correcta, explicación, estado y comentarios del docente, con fecha de cada cambio de estado | equipo y docente |
| `questions` | copia de las propuestas aprobadas | se crea al aprobar |
| `game_rounds`, `round_questions` | rondas jugadas por cada equipo: qué preguntas le tocaron, qué opción eligió, si acertó y cuándo | se crea al jugar |

**No se piden ni guardan nombres, apellidos, cursos ni ningún dato del alumnado.** Los
equipos son un nombre elegido por el docente y un PIN. Lo que escribe el alumnado son
preguntas y opciones de respuesta; conviene indicarles que no incluyan datos personales
en ellas.

**Cuánto tiempo:**

- Las **partidas no archivadas se borran solas a fin de curso**: el 31 de agosto siguiente
  a su creación (día configurable con `PURGE_DAY`; quien administra puede desactivarlo).
  El panel del docente muestra la fecha exacta de cada partida. Con la partida se borran
  sus equipos, preguntas, historial y rondas.
- Las **partidas archivadas** se conservan hasta que el docente las borre.
- El docente puede **borrar** en cualquier momento un equipo, un área, una partida, un
  aula o **su cuenta entera**, desde la propia app y sin pedirlo a nadie. El borrado es
  inmediato y no tiene papelera.
- Las **copias de seguridad** del servidor (una al día, 14 por defecto) conservan lo
  borrado hasta que rotan. Ver `docs/COPIAS_DE_SEGURIDAD.md`.
- Las **cuentas de docente** no caducan solas.

**Llevarse los datos:** el docente puede descargar una partida o toda su cuenta en un
formato abierto (`docs/FORMATO_DE_INTERCAMBIO.md`). Las exportaciones no incluyen PIN ni
contraseñas.

**Quién responde de los datos:** quien instala la app. Su nombre, su contacto y sus
textos legales se configuran en `backend/.env` y se muestran en el pie de la app.

**En memoria, sin guardar en disco:** para frenar la fuerza bruta, el servidor recuerda
durante 5 minutos la IP desde la que llegan intentos fallidos de PIN o de contraseña. Ese
contador no se escribe en la base de datos y se pierde al reiniciar el servicio.

**Registros del servidor:** el servidor web anota la IP anonimizada y la ruta de cada
petición para diagnosticar fallos; el PIN y la contraseña viajan siempre en el cuerpo de la
petición, nunca en la URL, así que no aparecen en esos registros.

## Con qué se comunica

Solo con su propia API en el mismo dominio (`/api/...`). La app **no lleva analítica**
(Matomo se retiró en la versión 0.2.0), no carga fuentes ni scripts de terceros y no
envía nada a ningún otro servicio. Los enlaces del pie (aviso legal, licencias, código)
abren páginas externas únicamente al pulsarlos.

## Acceso

Todas las rutas de datos de la API exigen un token JWT firmado con la `SECRET_KEY` del
servidor. Un equipo solo puede leer y escribir sus propias propuestas y jugar su
partida; un docente solo ve y revisa las partidas de sus aulas. El registro de docentes
está cerrado por defecto.

## Sobre esta release pública

Este repositorio contiene código, documentación y pruebas con datos inventados. No
incluye bases de datos, copias de seguridad, ficheros subidos, registros de acceso ni
configuración privada. Quien despliegue su propia instancia es responsable de sus
obligaciones de protección de datos (RGPD/LOPDGDD): base jurídica, información a las
familias, plazos de conservación, derechos de las personas y borrado seguro.

Derechos ARCO sobre quiz.edumind.es: <https://edumind.es/es/legal/arco>.
