# Diseño del juego — EDUmind Quiz 1.x

*Fecha: 2026-12-13 · Estado: **decisiones cerradas, pendiente de revisión final** · Parte de la versión 1.0.0-rc.2.*

Este documento fija las reglas y la forma del juego antes de programarlo. Las decisiones
tomadas están en la sección 10.

---

## 1. Por qué

La partida por rondas funciona, pero en pantalla parece un formulario: elegir, pulsar
un botón gris, siguiente. Lo más valioso de la app (las preguntas las escribe el
alumnado) no se ve mientras se juega. Este diseño convierte el quiz en un **juego de aula
EDUmind** con tres piezas nuevas:

1. **Brújula**: el equipo dice cómo de seguro está antes de responder y se valora lo bien
   que se conoce (metacognición).
2. **Piel EDUmind-Alumno** en todas las pantallas que usa el alumnado.
3. **Tablero de los Cinco Mundos**: un modo de juego con fichas, casillas e interacción
   entre equipos, en tablets de forma asíncrona o en directo en la PDI, con pulsadores.

## 2. Principios

- **Nada de azar ni de apuestas.** Ni en la mecánica ni en las palabras: no se arriesgan
  puntos, no se «apuesta», no se pierde lo ganado. La seguridad del equipo se usa para
  aprender de sí mismo, nunca como moneda.
- **Nunca se resta.** Ningún error quita puntos ni casillas.
- **Ser sincero es la mejor estrategia.** Las reglas no se pueden «trucar» marcando algo
  distinto de lo que se siente (ver 3.3).
- **La autoría se ve.** Toda pregunta en juego dice qué equipo la escribió.
- **La respuesta sigue sin salir del servidor** hasta que se responde (como ahora).
- **Accesible por defecto:** teclado, lector de pantalla, movimiento reducido, contraste
  ≥ 4,5:1, objetivos táctiles de 44 px (64 px en PDI). El tiempo, si se activa, es
  opcional y lo decide el docente.
- **Sin datos personales nuevos.** Todo sigue siendo por equipo.

## 3. Brújula

### 3.1 El semáforo de seguridad

Antes de responder, el equipo marca:

| Color | Texto en pantalla |
|---|---|
| 🟢 Verde | **Lo sabemos** |
| 🟡 Amarillo | **Creemos que sí** |
| 🔴 Rojo | **No estamos seguros** |

El emoji va con `aria-hidden`; el texto siempre está. Sin marcar el semáforo no se puede
responder.

### 3.2 Matriz de valoración

| Seguridad | Aciertan | Fallan |
|---|---|---|
| 🟢 Lo sabemos | **8** | 0 |
| 🟡 Creemos que sí | **6** | 2 |
| 🔴 No estamos seguros | **4** | 3 |

- Acertar siempre vale más que fallar con el mismo color.
- Entre aciertos, más seguridad vale más (8 > 6 > 4): saber y saber que se sabe.
- Entre fallos, menos seguridad vale más (3 > 2 > 0): se premia la honestidad.
- Rojo y fallo (3) vale mucho menos que verde y acierto (8).
- El mínimo es 0: nunca se resta.

La matriz es **fija** en la primera versión. Más adelante se valorará si el docente puede
cambiarla.

### 3.3 Por qué estos números

Con números «obvios» (por ejemplo 4/0 · 3/1 · 2/1) al equipo **nunca le conviene el
amarillo**: siempre gana más con verde o con rojo, y el semáforo se queda en dos colores.

Con esta matriz, si el equipo cree que tiene una probabilidad *p* de acertar, lo que
espera ganar con cada color es:

- verde: 8*p*
- amarillo: 6*p* + 2(1 − *p*) = 2 + 4*p*
- rojo: 4*p* + 3(1 − *p*) = 3 + *p*

Así le conviene **rojo si *p* < 1/3**, **amarillo entre 1/3 y 1/2** y **verde si *p* > 1/2**.
Cada color es la mejor opción justo cuando se siente esa seguridad: decir la verdad es lo
que más rinde. Cualquier cambio futuro de la matriz debe mantener esta propiedad
(comprobarlo con una prueba automática).

### 3.4 Dos marcadores

- **Aciertos**: lo que el equipo sabe. Igual que ahora.
- **Brújula**: lo bien que se conoce. Suma de la matriz.

Ninguno de los dos se mezcla con el otro. El marcador de la clase muestra ambos.

### 3.5 Lo que ve el equipo

- Al responder: la casilla de la matriz que le ha tocado y una frase breve:
  - verde y acierto: «¡Lo sabíais y sabíais que lo sabíais!»
  - rojo y fallo: «Buena autoevaluación: dudabais y teníais razón en dudar.»
  - verde y fallo: «Estabais seguros… ¿qué os despistó?»
  - (una frase por cada una de las seis casillas, en el diccionario de idiomas)
- Al final de la ronda, el resumen por colores: «Cuando estabais seguros acertasteis 7 de
  8. Cuando dudabais, 2 de 4».

## 4. Rondas: cambios en la pantalla de juego

1. **Opciones en rejilla de 2×2**, grandes y táctiles (hoy salen 3 + 1).
2. **Elegir y confirmar** se mantiene, porque el equipo tiene que ponerse de acuerdo, pero
   el paso se ve intencionado: semáforo → opción → «Responder».
3. **Corrección con impacto:** la opción correcta se ilumina; si fallan, se ven las dos.
   La explicación aparece destacada. Con movimiento reducido, solo cambia el color.
4. **Progreso en casillas** (una por pregunta) que se pintan de acierto o fallo, en vez de
   la barra.
5. **Color por área**, con etiqueta visible.
6. **Autoría:** «Pregunta de Las Águilas» sobre el enunciado.
7. **Explicación obligatoria:** el equipo la escribe al proponer la pregunta y sin ella no
   se puede enviar. Las preguntas importadas sin explicación se señalan en la revisión del
   docente.
8. **Pantalla final:** resultado, Brújula, resumen por colores, repaso de las falladas
   con su explicación y comparación con la mejor ronda.

Después (fases 2 y 3):

9. **Valorar la pregunta** tras responderla: «clara», «confusa» o «muy fácil». Le llega
   al equipo autor y al panel del docente.
10. **Comodines por ronda:** 50/50 y «pista del autor» (una pista que escribe el equipo al
    proponer la pregunta).
11. **Tiempo opcional** por pregunta, desactivado por defecto.

## 5. Tablero de los Cinco Mundos

### 5.1 Qué es

Un camino de casillas que recorren las fichas de los equipos. Las casillas normales
llevan el color de un área de la partida; las especiales, el de un mundo. Se juega con las
mismas preguntas aprobadas que las rondas.

### 5.2 Modos

El docente elige al crear el tablero:

- **Carrera:** gana el primer equipo que llega a la meta.
- **Cooperativo:** la clase gana si **todas las fichas** llegan a la meta antes de que se
  acabe el número de turnos que fija el docente (**15 por equipo** por defecto). Ayudar a
  quien va atrás es la clave.

### 5.3 Un turno

1. El equipo recibe una pregunta del **área de su casilla**, escrita por **otro** equipo.
2. Marca el semáforo y responde. La Brújula se anota igual que en las rondas.
3. **Si acierta, avanza las casillas que haya fijado el docente** al crear el tablero: 1, 2
   o 3 (**2** por defecto). **Si falla, se queda donde está.** Nunca retrocede.
4. Si cae en una casilla especial, se aplica su efecto.

El avance **no depende del semáforo**: la seguridad no se usa para correr más.

### 5.4 Casillas especiales

| Casilla | Mundo | Efecto |
|---|---|---|
| **Duelo** | Físico | El equipo reta a otro. Los dos responden la misma pregunta; quien acierte avanza 1. Si aciertan los dos, avanzan los dos. |
| **Rebote** | Mental | La pregunta va primero al equipo. Si falla, otro equipo puede responderla y, si acierta, avanza 1. |
| **Ayuda** | Social | El equipo puede regalar una **ficha de ayuda** a un equipo que va por detrás: los dos avanzan 1. |
| **Explica** | Emocional | Si la pregunta es del propio equipo, la explica a la clase en vez de responderla; el docente la da por buena y el equipo avanza 1. |
| **Pausa** | Interior | Respiración guiada breve (unos 20 s). Luego el turno sigue con normalidad. Sin efecto sobre la puntuación. |

- **Fichas de ayuda:** se ganan con buena Brújula: una cada 3 respuestas bien calibradas
  seguidas (verde con acierto o rojo con fallo). Solo se pueden usar en una casilla de
  Ayuda.
- **Camino:** **30 casillas** por defecto, con una casilla especial cada 4 o 5 normales
  (unas 6), repartidas para que aparezcan los cinco mundos.

### 5.5 Asíncrono (tablets)

- Cada equipo juega sus turnos desde su dispositivo cuando le toca trabajar.
- El docente fija **cuántos turnos por sesión** tiene cada equipo, para que nadie avance
  solo por estar más rato conectado.
- **Sesiones:** el docente marca «nueva sesión» desde su panel. Eso renueva los turnos de
  cada equipo.
- **Duelo:** queda pendiente hasta que el equipo retado entra. Si no ha respondido cuando
  el docente marca la siguiente sesión, el duelo caduca y el retador avanza 1.
- **Rebote:** la pregunta fallada pasa a una bandeja de rebotes; el primer equipo que la
  coja puede responderla.
- **Explica:** el equipo escribe una explicación breve; el docente la valida desde su
  panel.

**Cómo quedó en la 1.5.0 (asíncrono):**

- **Rebote:** el efecto lo tiene la pregunta del turno que se juega **desde** una casilla de
  Rebote. Puede coger el rebote cualquier otro equipo que no escribiera la pregunta: uno por
  sesión y sin gastar turno.
- **Explica:** como el tablero da a cada equipo preguntas de otros, al caer en la casilla se
  le da una de sus **propias** preguntas aprobadas para explicarla. Si no tiene ninguna, la
  casilla no hace nada.
- **Duelo:** la pregunta la escribió un tercer equipo. El retador no ve la respuesta correcta
  hasta que responde el retado, para que no pueda decírsela.
- En el Duelo y el Rebote también se marca el semáforo, y la calibración cuenta para las
  fichas de ayuda.

### 5.6 En directo (PDI)

El docente proyecta el tablero. Los turnos van en orden y la clase ve todo a la vez.
Tres formas de responder, a elegir en cada sesión:

1. **Tocando la PDI:** el equipo sale a la pizarra en su turno. Botones de 64 px.
2. **Con tablets:** la PDI muestra tablero y pregunta; el equipo responde desde su
   dispositivo.
3. **Con pulsadores:** para el Rebote y las preguntas «para todos», el primer pulsador
   que suena se queda el turno (ver 6).

Este modo cubre el «modo en directo» que quedó pendiente tras la auditoría.

## 6. Pulsadores

### 6.1 Idea

La vista de PDI escucha el teclado. **Cualquier pulsador que actúe como una tecla** sirve:

- botones USB que envían una tecla configurable;
- **Makey Makey** (papel de aluminio, plastilina, fruta…);
- pulsadores fabricados por el alumnado con **micro:bit o ESP32** que el ordenador ve como
  un teclado Bluetooth (enlaza con *edumind_robotics*);
- en último caso, el propio teclado del ordenador.

No necesita servidor ni red y es justo: el primero que pulsa es el primero que llega.

### 6.2 En la app

- **Configurar pulsadores:** cada equipo pulsa el suyo y la app lo asigna
  («Los Rayos → A»). La asignación se guarda en ese navegador.
- Cuando se abre una pregunta «para todos», el primer pulsador gana el turno: sonido,
  destello con el color del equipo y el resto bloqueados hasta la siguiente.
- Teclas reservadas que no se pueden asignar: Tab, Intro, Escape y las de navegación,
  para no romper el manejo por teclado.

### 6.3 Más adelante

El **móvil como pulsador** (un botón gigante en el dispositivo del equipo) necesita
comunicación en tiempo real con el servidor, y la red añade retrasos que hacen injusta la
carrera. Queda para después.

## 7. Piel EDUmind-Alumno

Todas las pantallas que usa el alumnado (entrada de equipo, panel, propuestas, ronda,
tablero, marcador) pasan al modo **EDUmind-Alumno**. Las del docente siguen en Lámina.

- Tokens del modo: papel claro, tarjetas blancas, radios de 20 px, sombras suaves.
- **Cinco Mundos en su versión viva:** físico `#10b981`, mental `#3b82f6`, emocional
  `#f59e0b`, social `#ec4899`, interior `#8b5cf6`. Nunca como color de texto de cuerpo.
- **Tipografías Fraunces (titulares) y Space Grotesk (texto)**, alojadas en el propio
  servidor como ya se hace con Poppins: la app solo carga recursos propios. Licencia OFL;
  se añaden a `REUSE.toml` y a `CREDITS.md`.
- **Pictogramas SVG propios** (64×64, trazo 2,5) para áreas, casillas y semáforo.
- Contadores con puntos, no barras. Emoji solo en el semáforo y en las pantallas de
  celebración, siempre con texto equivalente.
- Botón visible de movimiento reducido, además de respetar la preferencia del sistema.
- Contraste comprobado por cálculo, como en la Fase 5 de la auditoría.

## 8. Cambios en el servidor (resumen)

- **Brújula:** la respuesta de una pregunta incluye la seguridad elegida (`confidence`:
  `high`, `medium`, `low`) y el servidor calcula los puntos con la matriz. Nueva columna en
  las preguntas de ronda; migración de Alembic.
- **Autoría:** la pregunta en juego incluye el nombre del equipo autor.
- **Explicación obligatoria:** el servidor rechaza las propuestas de equipo sin explicación.
  Las preguntas ya aprobadas o importadas sin ella siguen valiendo, pero se señalan.
- **Marcador:** añade la Brújula.
- **Tablero:** tablas nuevas para el tablero (modo, casillas, turnos por sesión), las
  posiciones de las fichas, el registro de turnos, los duelos y rebotes pendientes y las
  fichas de ayuda. Toda la lógica (qué casilla, quién avanza) vive en el servidor.
- **Exportar e importar:** el formato de intercambio no cambia en la fase 1; el tablero
  y la Brújula entran en la exportación completa (`full`) más adelante, sin romper la
  versión 1 del formato.

## 9. Fases

| Fase | Contenido | Versión |
|---|---|---|
| **1** | Piel EDUmind-Alumno, rondas renovadas (4.1-4.8), Brújula y autoría | 1.1.0 |
| **2** | Valorar preguntas (4.9), con resumen para el equipo autor y el docente | 1.2.0 |
| **3** | Comodines (4.10) y tiempo opcional (4.11) | 1.3.0 |
| **4a** | Tablero asíncrono en tablets (5.1-5.5): camino, turnos por sesión, carrera y cooperativo, casillas de Ayuda y Pausa, fichas de ayuda | 1.4.0 |
| **4b** | Casillas de Duelo, Rebote y Explica en asíncrono (5.4-5.5) | 1.5.0 |
| **5** | Tablero en directo en la PDI y pulsadores (5.6, 6) | 1.6.0 |

Cada fase se cierra como en la auditoría: pruebas del servidor, recorrido en navegador,
análisis de accesibilidad, registro de cambios y despliegue con confirmación.

## 10. Decisiones (2026-12-13)

| Tema | Decisión |
|---|---|
| Apuestas | Fuera el concepto y la mecánica. Seguridad como metacognición (Brújula). |
| Matriz de Brújula | 8/0 · 6/2 · 4/3, fija en la primera versión. Nombre: «Brújula». |
| Explicación | Obligatoria para proponer una pregunta. |
| Modo del tablero | Carrera y cooperativo; lo elige el docente. |
| Al fallar | El equipo se queda en su casilla. Nunca retrocede. |
| Avance por acierto | Lo elige el docente: 1, 2 o 3 casillas (2 por defecto). |
| Casillas especiales | Duelo, Rebote, Ayuda, Explica y Pausa. |
| Fichas de ayuda | Una cada 3 respuestas bien calibradas seguidas. |
| Camino y cooperativo | 30 casillas; 15 turnos por equipo en cooperativo. |
| Duelo asíncrono | Caduca al marcar el docente la sesión siguiente; el retador avanza 1. |
| PDI | Tocando la pizarra, con tablets o con pulsadores; se elige en cada sesión. |
| Pulsadores | Cualquier dispositivo que actúe como teclado. El móvil como pulsador, más adelante. |

## 11. Riesgos

- **El tablero es la pieza grande.** Si se alarga, las fases 1 a 3 ya dan valor solas.
- **El modo asíncrono necesita reglas claras** de turnos por sesión para que sea justo;
  conviene probarlo en un aula real antes de la fase 5.
- **Pulsadores:** cada modelo de botón USB se configura de forma distinta; la guía de uso
  tendrá que cubrir al menos el Makey Makey y un botón USB de los más comunes.
- **Tipografías nuevas:** suben el peso de la app; se cargan solo las variantes que se usan.
