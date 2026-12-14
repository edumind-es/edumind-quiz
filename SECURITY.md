# Seguridad

## Avisar de un fallo de seguridad

**No abras una incidencia pública** ni publiques el fallo, credenciales o datos
personales. Escribe a **contacto@edumind.es** con:

- qué versión de la app (aparece en el pie y en `/api/health`),
- cómo se reproduce, paso a paso,
- qué permite hacer.

Si el repositorio tiene activados los avisos privados de GitHub («Security» → «Report a
vulnerability»), también valen.

Lo mantiene una sola persona en su tiempo libre: recibirás respuesta en cuanto sea
posible, normalmente en una semana. Se corregirá, se publicará una versión y se te
reconocerá en el registro de cambios si quieres.

## Versiones con correcciones

Solo la última versión publicada recibe correcciones. Si administras una instalación,
mantenla al día: [docs/INSTALACION.md](docs/INSTALACION.md), apartado «Actualizar».

## Qué protege la app por sí sola

- La respuesta correcta de cada pregunta no sale del servidor hasta que el equipo contesta.
- Todas las rutas de datos exigen sesión y comprueban de quién es lo que se toca.
- Límite de intentos fallidos de PIN, contraseña y código de instalación.
- Contraseñas con bcrypt; clave de firma propia de cada instalación (obligatoria).
- Política de contenido que solo admite recursos propios; sin marcos; sin referente.
- Todo texto que entra tiene longitud máxima.
- El contenedor no corre como administrador y tiene el sistema de ficheros de solo lectura.

## Qué depende de quien instala

- **HTTPS** si la app sale de la red del centro.
- Sacar las **copias de seguridad** del servidor y protegerlas: no van cifradas.
- Mantener el sistema operativo y Docker actualizados.
- No dejar abierto el registro de docentes (`ALLOW_TEACHER_REGISTRATION`).

## Límites conocidos

- El límite de intentos es por dirección IP y vive en memoria: se pone a cero al reiniciar
  y, detrás de un proxy mal configurado, toda la red cuenta como una sola dirección.
- Las sesiones no se pueden revocar una a una; caducan solas (12 h docente, 8 h equipo).
  Cambiar la contraseña no cierra las sesiones ya abiertas.
- El PIN de un equipo da acceso a escribir y jugar en su nombre. No protege datos
  personales, porque no los hay, pero conviene no proyectarlo.
- No hay recuperación de contraseña.

Este repositorio no contiene secretos, bases de datos ni configuración de ningún
servidor en producción.
