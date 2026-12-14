# Cómo colaborar

EDUmind Quiz lo mantiene una sola persona, un maestro, en su tiempo libre. Toda ayuda
cuenta y **no hace falta saber programar**. El proyecto está en español.

## Sin programar

- **Cuenta cómo te ha ido en clase.** Qué curso, cuántos equipos, qué funcionó y qué no.
  Es lo más valioso: abre una incidencia con la plantilla «Experiencia de aula».
- **Avisa de un fallo.** Qué hiciste, qué esperabas y qué pasó. Una captura ayuda. No
  pegues datos de alumnado ni PIN reales.
- **Revisa una traducción.** Catalán y euskera esperan a una persona hablante; galego e
  inglés agradecen otra lectura. Cómo hacerlo, paso a paso: [docs/TRADUCCIONES.md](docs/TRADUCCIONES.md).
- **Prueba la accesibilidad.** Si usas lector de pantalla, ampliación o solo teclado,
  dinos dónde te atascas.
- **Comparte un banco de preguntas.** El formato es abierto:
  [docs/FORMATO_DE_INTERCAMBIO.md](docs/FORMATO_DE_INTERCAMBIO.md).

¿Un fallo de seguridad? No abras una incidencia pública: mira [SECURITY.md](SECURITY.md).

## Con código

Cómo arrancar el proyecto en tu equipo: sección «Desarrollo» del [README](README.md).

Antes de proponer un cambio grande, abre una incidencia para hablarlo: evita trabajo que
luego no encaje. Los cambios pequeños (una errata, un texto, un fallo claro) pueden ir
directamente como *pull request*.

### Qué debe cumplir un cambio

1. **Las pruebas pasan.**
   ```bash
   cd backend && python -m pytest -q
   ```
   ```bash
   cd frontend && npm run lint && npm run i18n && npm run build
   ```
2. **Lo nuevo trae su prueba.** Si corriges un fallo, añade la prueba que lo habría detectado.
3. **Se anota.** Una línea en [CHANGELOG.md](CHANGELOG.md) y, si tomas una decisión de
   diseño, una entrada en [DECISIONES.md](DECISIONES.md) con el porqué.

### Las reglas de la casa

Son pocas y no se negocian, porque son lo que hace que un centro pueda fiarse de la app:

- **Ningún dato personal del alumnado.** Ni nombres, ni correos, ni identificadores.
- **Nada de terceros.** Ni analítica, ni fuentes, ni scripts, ni imágenes servidas desde
  otro sitio. La política de contenido de la app lo impide y debe seguir impidiéndolo.
- **La respuesta correcta no sale del servidor** antes de que el equipo conteste.
- **Todo texto que entra tiene tope** y toda ruta comprueba de quién es lo que toca.
- **Los textos van al diccionario** (`frontend/src/i18n/`), no escritos en las pantallas.
- **Accesible:** se puede usar con teclado, el contraste se mide y los controles tienen nombre.
- **Aspecto:** Sistema Lámina. Papel, tinta y filete; sin degradados, sin sombras, sin
  librerías de iconos. Pantallas de equipo con la variante Alumno.
- **Código, comentarios y *commits* en español**, con comentarios que expliquen el porqué.
- **Dependencias nuevas, las justas.** Cada una es algo más que mantener y auditar: explica
  por qué hace falta.

### Si has usado IA

Se puede, y el propio proyecto se ha hecho así. Dilo en el *pull request* y asegúrate de
dos cosas: que entiendes lo que propones y que lo has probado. Un cambio que «parece
correcto» no es un cambio comprobado.

## Licencia de lo que aportas

Al enviar una contribución aceptas que se publique con la misma licencia doble del
proyecto, **AGPL-3.0-or-later o EUPL-1.2** (ver [LICENSE](LICENSE)), y confirmas que es
obra tuya o que tienes derecho a aportarla. La marca EDUmind® y los logotipos no forman
parte de esa licencia ([TRADEMARKS.md](TRADEMARKS.md)).

## Trato

Este es un proyecto hecho por y para docentes. Se espera el trato que tendrías en un
claustro: [CODE_OF_CONDUCT.md](CODE_OF_CONDUCT.md).
