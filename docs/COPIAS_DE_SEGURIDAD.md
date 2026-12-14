# Copias de seguridad y restauración

## Qué hace la app sola

Con SQLite (la opción por defecto), el servidor hace **una copia de la base de datos al
arrancar y después una vez al día**. Es una copia coherente aunque haya equipos
escribiendo en ese momento.

- **Dónde:** carpeta `backups/` junto a la base de datos, o la que indique `BACKUP_DIR`.
- **Nombre:** `edumind_quiz-AAAAMMDD.db` (una por día; si el servicio se reinicia el mismo
  día, se sobrescribe la de ese día).
- **Cuántas:** las 14 más recientes (`BACKUP_KEEP`). Con `BACKUP_KEEP=0` no se hacen copias.
- **Permisos:** la carpeta solo es accesible para el usuario del servicio (700) y cada
  copia solo es legible por él (600).

La copia se hace **antes** de la purga de fin de curso: lo que se borre ese día sigue en
la copia de ese día.

Con otra base de datos (PostgreSQL, etc.) la app no hace copias: usa las herramientas de
esa base.

## Qué no hace

- **No saca las copias del servidor.** Si el disco se estropea, se pierden la base y sus
  copias. Copia la carpeta `backups/` a otro equipo o a un disco externo con la frecuencia
  que necesites (por ejemplo, con `rsync` o con la herramienta de copias del centro).
- **No cifra las copias.** Contienen lo mismo que la base: nombres de usuario de docentes,
  contraseñas cifradas, PIN de equipos y preguntas. Trátalas como datos del centro.

## Privacidad: las copias también caducan

Lo que un docente borra (una partida, su cuenta) desaparece de la base al momento, pero
**sigue en las copias hasta que rotan**: como máximo `BACKUP_KEEP` días (14 por defecto).
Si necesitas un borrado inmediato y completo, borra también los ficheros de `backups/`.
Tenlo en cuenta al informar de los plazos de conservación.

## Comprobar que hay copias

```bash
ls -l backend/backups/
```

Debe aparecer un fichero con la fecha de hoy. Si no aparece, mira el registro del
servicio: los fallos de copia se anotan como «No se pudo hacer la copia de seguridad».

## Restaurar

1. **Para el servicio.**
   ```bash
   sudo systemctl stop edumind_quiz_backend
   ```
2. **Guarda la base actual**, por si la copia resulta no ser la que querías.
   ```bash
   cd backend
   mv edumind_quiz.db edumind_quiz.db.antes-de-restaurar
   rm -f edumind_quiz.db-wal edumind_quiz.db-shm
   ```
3. **Copia el fichero elegido** como base de datos.
   ```bash
   cp backups/edumind_quiz-20270115.db edumind_quiz.db
   ```
4. **Arranca el servicio.** Si la copia es de una versión anterior de la app, las
   migraciones se aplican solas al arrancar.
   ```bash
   sudo systemctl start edumind_quiz_backend
   ```
5. **Comprueba** que responde y entra con tu cuenta.
   ```bash
   curl http://127.0.0.1:8003/api/health
   ```

Para comprobar una copia sin restaurarla:

```bash
sqlite3 backups/edumind_quiz-20270115.db "PRAGMA integrity_check;"
```

Debe responder `ok`.

## Otra forma de conservar: exportar

Cada docente puede descargar sus datos desde la app sin intervención de quien administra
el servidor: una partida («Datos de la partida») o todo («Mi cuenta y mis datos»). Ver
[FORMATO_DE_INTERCAMBIO.md](FORMATO_DE_INTERCAMBIO.md).
