# Decisiones de diseño — EDUmind Quiz

*Registro redactado a posteriori el 2026-09-26, al corregir la app tras la evaluación VCER
del 2026-09-25. A partir de aquí se añade una entrada por cada decisión nueva.*

## Cómo funciona ahora y por qué

**El alumnado escribe las preguntas.** La idea pedagógica es que formular una buena
pregunta (con distractores y explicación) exige más comprensión que contestarla. El
docente no es quien redacta el banco: revisa, devuelve con comentario o aprueba. Por eso
no hay banco de preguntas en el repositorio ni se verifica la veracidad de las preguntas:
esa revisión es del docente.

**Equipos con PIN y sin nombres.** Los equipos entran con un PIN de 6 cifras que reparte
el docente. No se pide ningún dato del alumnado: ni nombres, ni curso, ni correo. El
nombre del equipo lo elige el docente. La columna `players` del modelo existe desde la
primera versión pero la interfaz no la usa y no se prevé usarla.

**Cliente-servidor con SQLite, no local-first.** A diferencia de otras apps EDUmind, aquí
hace falta un servidor porque varios equipos y el docente trabajan sobre los mismos datos
a lo largo de días. Se mantiene lo más simple posible: un SQLite en el servidor, sin
servicios externos.

**Corrección en el servidor (0.2.0).** Hasta la 0.1 la partida daba «¡Correcto!» si se
elegía la opción A («Mock evaluation»), un resto del prototipo. Ahora
`POST /api/game/answer/{id}` compara con `correct_option_index` y devuelve acierto,
opción correcta y explicación; la pregunta que recibe el navegador no lleva la respuesta.
Así no se puede hacer trampa leyendo el JSON y la explicación escrita por el alumnado se
muestra por fin a quien falla.

**Token obligatorio y papeles separados (0.2.0).** Antes ningún endpoint comprobaba el
token y el «docente actual» era el primero de la tabla. Ahora todas las rutas de datos
exigen JWT: el docente solo toca sus aulas y partidas; el equipo solo sus propuestas y su
partida. El PIN va en el cuerpo de la petición (no en la URL, para que no quede en
historiales ni registros) y el formulario de acceso se codifica con `URLSearchParams`.

**Registro de docentes cerrado por defecto (0.2.0).** Como el servidor es del autor y
la app está pensada para menores, no tiene sentido que cualquiera abra cuentas por
Internet. `ALLOW_TEACHER_REGISTRATION=false` salvo que quien administre lo abra de forma
temporal. La pantalla de registro lo indica y desactiva el formulario.

**Sin analítica ni recursos externos (0.2.0).** Se retiró Matomo (aunque era sin cookies
y en servidor propio, se cargaba también en pantallas de alumnado) y la fuente Poppins se
sirve en local con su licencia OFL. Al abrir la app no sale ninguna petición fuera del
dominio.

**Contraseñas con bcrypt directo (0.2.0).** `passlib` no funciona con `bcrypt >= 4.1`
(que Dependabot había subido a 5.0) y rompía registro e inicio de sesión. Se usa la
librería `bcrypt` directamente; los hashes `$2b$` son los mismos, así que las cuentas
existentes siguen valiendo.

**Modo «Express» retirado (0.2.0).** La portada anunciaba «carga tu fichero de preguntas
y juega», pero era un stub de diez líneas. Se retira hasta que exista; si se implementa,
se hará con las preguntas en el navegador, sin subir ficheros al servidor.

**Licencia doble AGPL-3.0-or-later / EUPL-1.2.** Como el resto de apps EDUmind: AGPL
obliga a publicar el código de quien lo despliegue modificado como servicio; EUPL es
compatible con la administración pública española. La marca EDUmind® no se cede.

**Código y documentación en español; interfaz en varios idiomas.** Código, comentarios,
commits y documentación siguen en español: quien enseña en España debe poder leer lo que
usa en clase. Desde la 1.0.0-rc.2 los textos de pantalla están además en galego, inglés,
catalán y euskera.

**Las opciones viajan sin la respuesta (0.2.1).** La 0.2.0 corrigió que todas las
opciones se guardasen con `correcta: false`, y al hacerlo la marca `correcta: true`
empezó a llegar al navegador dentro de `options_json` antes de contestar. Ahora las
opciones se guardan y se envían como lista de textos; la correcta está solo en
`correct_option_index`, que no sale del servidor hasta que el equipo responde. Las filas
con el formato anterior se limpian al servirlas.

**PIN de 6 cifras y límite de intentos en la propia app (0.2.1).** Con 4 cifras y sin
límite, acertar el PIN de algún equipo probando al azar era cuestión de minutos. El límite
(20 fallos en 5 minutos por IP) va dentro de la app y no solo en nginx, porque quien
instale la suya puede no tener un proxy que lo haga. Se cuenta por IP, no por equipo: en
un aula todos salen por la misma dirección, así que el margen es amplio para los errores
de tecleo de una clase y corto para probar combinaciones. El contador vive en memoria.

**Sin clave secreta propia, el servidor no arranca (0.2.1).** Antes arrancaba con una
clave escrita en el código y un aviso en consola; con ella cualquiera podía fabricarse un
token de docente. Un fallo al arrancar se ve; un aviso en un registro, no.

**El registro crea siempre docentes (0.2.1).** El cliente podía enviar `role: "admin"`.
El papel `admin` no da hoy ningún permiso, pero no debe poder elegirse desde fuera.

**Aprobar no duplica y retirar la aprobación retira la pregunta (0.2.1).** Aprobar dos
veces creaba dos preguntas iguales, y devolver o rechazar una propuesta ya aprobada la
dejaba en la partida.

**Migraciones que se aplican solas al arrancar (0.3.0).** Quien instala la app en su
centro no debería ejecutar órdenes de base de datos. Al arrancar, la app crea las tablas
si no existen, adopta sin tocarla una base anterior a la 0.3.0 y aplica lo que falte.
Los scripts sueltos `migrate_auth.py` y `migrate_phase3.py` (el segundo borraba tablas)
se retiraron en la 0.4.0.

**Todo texto que entra tiene tope (0.3.0).** Nombres, enunciados, opciones, comentarios y
contraseñas se recortan y se limitan en el servidor (`app/core/texto.py`), no solo en el
formulario: la API es pública para quien tenga un PIN. Los errores de validación devuelven
un mensaje legible en español, no la estructura técnica.

**Sesiones: 12 horas el docente, 8 el equipo (0.3.0).** Antes el docente tenía 24 h fijas
y el equipo 60 minutos, que caducaban a mitad de una sesión de trabajo. Las dos sesiones
se guardan por separado y cada petición usa la suya, así que pueden convivir en el mismo
navegador (el ordenador del aula). Al caducar se avisa y se vuelve a la pantalla de entrada.

**Clave de al menos 32 caracteres y algoritmo fijo (0.3.0).** Es el mínimo que recomienda
la RFC 7518 para HS256. El algoritmo ya no se lee del entorno: una variable mal puesta no
debe poder rebajar la firma. `python-jose` se sustituye por `PyJWT`, mantenida y sin la
dependencia `ecdsa`; los tokens son compatibles.

**Sin CORS por defecto (0.3.0).** El frontend y la API se sirven desde el mismo dominio.
La lista de dominios fija en el código (con algunos ya en desuso) se sustituye por
`CORS_ORIGINS`, vacía salvo que alguien separe frontend y API.

**Claves ajenas activas y borrado en cascada (0.3.0).** SQLite no las aplica si no se le
pide en cada conexión. Ahora no se pueden guardar filas huérfanas y borrar un aula se
lleva sus partidas, áreas, equipos, propuestas y preguntas: es la base del «borrar mis
datos» de la Fase 3.

**Versiones fijadas (0.3.0).** `requirements.txt` fija cada versión: dos instalaciones en
fechas distintas dan la misma app. La CI de GitHub pasa pruebas, lint y compilación, y
audita las dependencias en un trabajo aparte.

**Partida por rondas, con el estado en el servidor (0.4.0).** Antes la partida era una
sucesión sin fin de preguntas al azar, con los puntos contados en el navegador y la
posibilidad de responder la misma pregunta varias veces. Ahora una ronda son N preguntas
sin repetir que elige el servidor; cada una se responde una sola vez y el resultado queda
guardado. La puntuación no se almacena aparte: se calcula contando aciertos, así no
puede quedar desfasada. Se juega por equipos, cada uno a su ritmo; el modo en directo
dirigido por el docente queda para después de la 1.0.

**En una ronda salen primero las preguntas de otros equipos (0.4.0).** Quien escribió una
pregunta ya sabe la respuesta. Las propias solo completan la ronda si no hay suficientes.

**El marcador ordena por la mejor ronda, en porcentaje (0.4.0).** No por la suma de
puntos: así no gana quien más veces juega, sino quien mejor lo hace, y un equipo puede
mejorar su puesto repitiendo.

**Devolver exige comentario y el equipo corrige sobre la misma pregunta (0.4.0).** Una
devolución sin explicación no enseña nada. Antes el equipo tenía que reescribir la
pregunta entera; ahora la abre, la corrige y vuelve a «pendiente», con el historial completo.

**El número de opciones lo fija la partida y no se puede cambiar después (0.4.0).** Si
se cambiara, las preguntas ya escritas dejarían de encajar.

**Borrar es borrar (0.4.0).** Borrar un aula, una partida, un área o un equipo se lleva
todo lo que cuelga de ellos. No hay papelera: es lo que espera quien pide que sus datos
desaparezcan. Para conservar sin usar está «archivar», que además cierra la entrada de
los equipos. Las acciones que no se pueden deshacer piden confirmación en dos pasos.

**Pantallas en el Sistema Lámina y textos en un diccionario (0.4.0).** El docente trabaja
en papel y tinta; los equipos, en la variante Alumno (botones grandes, lenguaje directo,
«vosotros»); el marcador se proyecta en tema nocturno. Se retiran los degradados, el
efecto vidrio y la librería de iconos. Todos los textos nuevos salen de
`frontend/src/i18n/es.js` para poder traducir la app sin tocar las pantallas.

**«¿Cómo viaja vuestra pregunta?» se conserva (0.4.0).** El panel que enseña al alumnado
el JSON que se envía era una idea didáctica de la primera versión. Pasa a ser un
desplegable dentro del formulario y explica por qué la respuesta correcta va separada.

**Los nombres de las rutas mezclan inglés y una herencia confusa.** La tabla `proposals`
es la *partida* y `question_proposals` son las *preguntas propuestas*. Se mantiene para
no migrar tablas sin necesidad; el código y la interfaz hablan siempre de «partida».

**Las partidas caducan a fin de curso salvo que se archiven (0.5.0).** Minimizar datos
no puede depender de que alguien se acuerde de borrar. Cada partida no archivada se borra
el 31 de agosto siguiente a su creación; el panel avisa de la fecha y ofrece archivar o
exportar. El día es configurable y se puede desactivar, porque el calendario escolar no
es igual en todas partes. Las que existían al actualizar cuentan como creadas ese día,
para que ninguna caduque por sorpresa.

**Copia de seguridad antes de purgar, y las copias también caducan (0.5.0).** El servidor
copia la base una vez al día y conserva 14 copias. La copia va antes que la purga para
poder recuperar un borrado erróneo. A cambio, lo borrado sigue hasta 14 días en las
copias: se documenta en `PRIVACY.md` en vez de ocultarlo.

**Formato de intercambio propio, abierto y pequeño (0.5.0).** Un JSON documentado
(`docs/FORMATO_DE_INTERCAMBIO.md`) con lo mínimo: área, enunciado, respuestas, cuál es la
correcta y explicación. Se prefirió a formatos existentes (GIFT, QTI) porque estos cubren
muchos tipos de pregunta que la app no tiene y obligarían a traducir con pérdidas. El CSV
es solo de salida, para hojas de cálculo, con las celdas protegidas contra fórmulas.

**Lo importado entra aprobado (0.5.0).** Quien importa un banco es el docente, que es
quien aprueba. Las preguntas importadas no pertenecen a ningún equipo y se gestionan
aparte, en «Datos de la partida».

**Las exportaciones no llevan PIN ni contraseñas (0.5.0).** Un fichero descargado acaba
en carpetas compartidas y correos; no debe servir para entrar.

**Borrar la cuenta y cambiar la contraseña piden la contraseña (0.5.0).** Una sesión
abierta en el ordenador del aula no debe bastar para borrarlo todo. Comparten el límite
de intentos del acceso.

**«Salir» recarga la portada desde cero (0.5.0).** Así no queda en memoria nada de lo
que se estaba viendo, que importa en ordenadores compartidos.

**El pie dice quién responde de los datos de cada instalación (0.5.0).** Antes enlazaba
siempre a los textos legales de edumind.es, que no valen para otro centro. Ahora salen
de la configuración; si no se ha puesto nada, el pie lo dice.

**Un solo contenedor que lo sirve todo (1.0.0-rc.1).** Quien instala la app en un centro
no debería montar un proxy para que la interfaz hable con la API. El backend sirve el
frontend compilado: una imagen, un puerto, un volumen. El proxy pasa a ser opcional y solo
para poner HTTPS. La instalación de quiz.edumind.es (nginx delante, sin Docker) sigue
funcionando igual.

**Primera cuenta con un código que solo ve quien tiene el servidor (1.0.0-rc.1).** Entre
el arranque y la creación de la primera cuenta, la app está abierta. Para que no se la
quede quien llegue antes, la primera cuenta exige un código que el servidor escribe en su
registro. Se prefirió a una contraseña inicial en la configuración porque no deja ningún
secreto por defecto ni obliga a editar ficheros.

**La clave secreta se genera sola si hay carpeta de datos (1.0.0-rc.1).** Mantiene la
regla de la 0.2.1 (nunca una clave conocida) sin pedir a nadie que invente una: se crea
en el primer arranque, se guarda junto a los datos con permisos mínimos y se reutiliza.

**Las peticiones a la base se ponen en fila (1.0.0-rc.1).** SQLite admite un solo
escritor. Con una clase entera enviando preguntas a la vez, dos peticiones que leían y
luego escribían podían chocar. Cada petición abre ahora su transacción reservando el
turno (`BEGIN IMMEDIATE`): la segunda espera unos milisegundos en vez de fallar. A la
escala de un centro no se nota; si algún día hiciera falta más, `DATABASE_URL` admite
otra base de datos.

**Cabeceras de seguridad desde la app, no desde el proxy (1.0.0-rc.1).** Por la misma
razón que el límite de intentos: quien instala puede no tener proxy. La política de
contenido solo permite recursos propios, lo que además convierte en norma técnica el
compromiso de no cargar nada de terceros. Por eso se retiran `/docs` y `/redoc`.

**Por defecto, solo escucha en el propio equipo (1.0.0-rc.1).** Abrirla a la red del
centro o a Internet es una decisión que toma quien instala, con la guía delante; no un
valor por defecto.

**Catalán y euskera se publican marcados «en revisión» (1.0.0-rc.2).** Las traducciones
se hicieron con IA. Castellano es el original; galego puede revisarlo el autor; inglés es
de uso amplio. Catalán y euskera necesitan que los lea una persona hablante, y hasta
entonces el selector lo dice. Se prefirió a no incluirlos: una traducción imperfecta y
señalada es más útil que ninguna, y la lista de dudas está en `docs/TRADUCCIONES.md`.

**Los errores del servidor solo se detallan en castellano (1.0.0-rc.2).** El servidor
explica cada error en castellano. En los demás idiomas la interfaz muestra un mensaje
general traducido según el tipo de error. Traducir los motivos uno a uno exige dar un
código a cada error del servidor: queda pendiente.

**El idioma se elige en el navegador, no en la cuenta (1.0.0-rc.2).** Así vale también
para los equipos, que no tienen cuenta, y no añade ningún dato al servidor.

**Sin conexión: se guarda lo que se escribe, no lo que se juega (1.0.0-rc.2).** Escribir
una pregunta no necesita al servidor hasta enviarla, así que el borrador y la bandeja de
salida viven en el navegador. Jugar una ronda sí lo necesita, porque la corrección está
en el servidor a propósito: sin red, la ronda espera. Al pulsar «Salir» se borra lo
guardado del equipo, pensando en ordenadores compartidos.

**La copia sin conexión se genera al compilar, sin dependencias (1.0.0-rc.2).** Un
service worker de treinta líneas con la lista exacta de ficheros de cada versión, en vez
de una librería. Guarda solo ficheros de la app; todo lo que empieza por `/api` va
siempre a la red.

**Partida Express: dirigida por el docente y sin guardar nada (1.0.0-rc.2).** Recupera la
idea que se retiró en la 0.2.0, hecha como se dijo entonces: con las preguntas en el
navegador. El docente proyecta, enseña la respuesta y marca qué equipos aciertan. Sirve
sin cuenta, sin servidor y sin red, y usa el mismo formato de banco que la exportación.

**El contraste se comprueba por cálculo y se corrige en la hoja propia (1.0.0-rc.2).** El
filete claro del Sistema Lámina no llega al 3:1 que se exige al borde de un campo o de un
botón; la app lo oscurece en `quiz.css` sin tocar la hoja del sistema. Los enlaces dentro
de un texto van subrayados.

**Licencia por archivo y ficha de software público (1.0.0-rc.2).** `REUSE.toml` dice de
quién es y con qué licencia va cada archivo, y `publiccode.yml` describe el proyecto para
los catálogos de las administraciones. El logotipo va con una licencia propia de marca:
se incluye para que la app funcione, pero no se cede con el código.

**Contribuir sin programar va primero (1.0.0-rc.2).** `CONTRIBUTING.md` empieza por lo que
puede hacer un docente: contar cómo le fue en clase, revisar una traducción, probar la
accesibilidad. Las reglas para el código son pocas y son las que sostienen la confianza
de un centro: sin datos del alumnado, sin terceros, la respuesta no sale del servidor.

## Pendiente conocido

- Plan completo por fases en `docs/AUDITORIA_2026-11-24.md`.
- Revisión de las traducciones al catalán y al euskera por personas hablantes.
- Códigos de error en el servidor para poder traducir cada motivo.
- Prueba de accesibilidad con personas que usen lector de pantalla.
- Modo de partida en directo dirigido por el docente (después de la 1.0).
- Invitaciones para dar de alta a más docentes sin abrir el registro.
- Recuperación de contraseña por correo (el correo se guarda pero no se usa aún).
