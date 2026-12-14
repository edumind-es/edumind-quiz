# Traducciones

Los textos de la interfaz están en `frontend/src/i18n/`, un fichero por idioma. El
castellano (`es.js`) es el original; los demás se tradujeron con asistencia de IA el
2026-11-29.

| Idioma | Fichero | Estado |
|---|---|---|
| Castellano | `es.js` | Original |
| Galego | `gl.js` | Traducido con IA. Pendiente de lectura por el autor |
| English | `en.js` | Traducido con IA |
| Català | `ca.js` | Traducido con IA. **En revisión**: falta que lo lea una persona hablante |
| Euskara | `eu.js` | Traducido con IA. **En revisión**: falta que lo lea una persona hablante |

Mientras un idioma esté «en revisión», el selector lo indica junto a su nombre. Para
quitar la marca, borra `revision: true` de ese idioma en `frontend/src/i18n/index.js`.

## Cómo revisar o corregir una traducción

1. Abre el fichero del idioma. Cada línea es `'clave': 'texto'`. **Solo se cambia el
   texto de la derecha.**
2. No cambies lo que va entre llaves (`{n}`, `{nombre}`…): la app lo sustituye por un
   número o un nombre. Sí puedes moverlo dentro de la frase.
3. Tratamiento: al docente, de tú; a los equipos, en plural (vosotros / vós / vosaltres /
   zuek). Las pantallas de equipo las leen niños de 6 a 12 años: palabras sencillas.
4. Comprueba que no falta ni sobra nada:
   ```bash
   cd frontend && npm run i18n
   ```
5. Mira el resultado en la app eligiendo el idioma en la barra superior.

Para añadir un idioma nuevo: copia `es.js` con el código del idioma (por ejemplo
`pt.js`), tradúcelo y añádelo en `index.js` (una línea de `import`, una en `DICCIONARIOS`
y una en `IDIOMAS`).

## Qué no está traducido

- **Los motivos de error del servidor.** El servidor explica cada error en castellano. En
  los demás idiomas se muestra un mensaje general según el tipo de error (por ejemplo,
  «algún dato falta o no tiene el formato permitido»).
- **La documentación** (este repositorio) está solo en castellano.
- **Las fechas** se escriben con el formato del idioma elegido, según el navegador.

## Dudas que dejaron las traducciones

Para ahorrar trabajo a quien revise. Son decisiones tomadas al traducir, no errores
conocidos.

### Euskara

- **«jugar» → «jokatu»** en todo el fichero (no «jolastu»), por ser una partida con
  reglas. Si para niños suena mejor «jolastu», cambiar en bloque.
- **«X de Y» → «{n} / {total}»**, con barra, para no declinar los huecos. Afecta a
  `equipos.propuestasDato`, `equipo.avanceArea`, `ronda.aciertosDe` y `ronda.preguntaN`.
- **«maestro o maestra» → «irakasle»**. En Primaria también se usa «maisu-maistra» o
  «andereño/maisu».
- **«aciertos» → «Asmatuak»** (alternativa: «Zuzenak»). **«Pendiente(s)» → «Zain»**.
- **«IA» → «adimen artifiziala»**, desarrollado. «vibe coding» queda sin traducir.
- `nav.enRevision`: «berrikusteko zain» (alternativa: «berrikuspenean»).
- `pie.licencia` lleva dos puntos que el original no tiene; `pie.hechoConIa` y
  `pie.comprobado` son dos piezas que se leen seguidas: revisar la unión en el pie.
- `cuenta.purga` y `datos.caduca`: reformuladas («egun honetan: {dia}») para no declinar
  la fecha, que además puede salir con formato castellano.
- `equipos.hojaInstruccion`, `express.equipoN` («{n}. taldea»), `pregunta.opcionN`
  («{letra} erantzuna»), `express.laCorrecta` y `ronda.fallo` («Erantzun zuzena:
  {letra}.»), `equipo.hola` («{nombre} taldea»): reformuladas para no declinar el hueco.
- **«sala del equipo» → «taldearen gunea»**, para reservar «gela» a «aula».
- `bandeja.descartar`: «Kendu» (y no «Baztertu», que es el «rechazar» del docente).
- `acceso.registrate`: «Eman izena» (alternativa: «Erregistratu»). `registro.maxima`:
  «Gehienekoa». `comun.cancelar`: «Utzi».
- `acceso.titulo` y `acceso.entrar` dicen «Saioa hasi»; `registro.entra`, «Hasi saioa».
  Unificar si se prefiere.
- `ronda.correcto`: «Zuzen!». `ronda.pleno`: «Denak zuzen! Talde-lan ona.»
- `marcador.jugando`: «orain jokatzen». **«pestaña» → «fitxa»** (alternativa: «erlaitza»).
- Ejemplos adaptados: «6. A», «Tximistak»; «guion bajo» → «azpimarra», «guion» → «marratxoa».

### Català

- **Guardar → «Desar»**; **Descargar → «Baixar»**; **Ajustes → «Configuració»**.
- **«Cargando…» → «S'està carregant…»** (forma recomendada en interfaces; más larga).
- Las preguntas de confirmación empiezan por «Vols…?». Sin signos de apertura.
- **«vuestro maestro o maestra» → «el vostre mestre o la vostra mestra»**.
- **Puesto → «Posició»**; **Lista para jugar → «A punt per jugar»**; **Faltan → «En falten»**.
- **Quitar → «Treure»**; **Vaciar → «Buidar»**; **Software libre → «Programari lliure»**.
- Ejemplos adaptados: «Els Llamps», «6è A».

### Galego

- Sin signos de apertura «¿» y «¡» (la norma los considera opcionales).
- **«pestaña» → «lapela»**; **«fichero» → «ficheiro»** (para no chocar con «arquivar»).
- **«contrasinal»** en masculino. **«terminar» → «rematar»**, **«empezar» → «comezar»**.
- **«intentos fallidos» → «intentos errados»**; **«a propósito» → «á mantenta»**.
- «volver a + infinitivo» sin «a» («volve tentalo», «volvede probar»).
- Ejemplos adaptados: «Os Raios», «O corpo humano».

### English

- **área → «topic»**; **aula → «class»**; **partida → «game»**; **devolver → «send back»**.
- **«proyectar» → «show on screen» / «big screen»**.
- `docente.nombreAulaEj`: «Year 6 A». 6.º de Primaria equivale más bien a Year 7 británico;
  «Class 6A» puede ser más neutro.
- `entrada.caducada` para equipos: «Your time has run out…», simplificado para niños.
- `entrada.entrar`: «Go in» (equipos) frente a «Log in» (docente); `nav.salir`: «Log out».
- `bandeja.descartar`: «Throw away». `instalar.usuarioAyuda`: «full stop» por «punto».
