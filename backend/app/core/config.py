"""Configuración del servidor, leída una sola vez de las variables de entorno.

Todas las opciones están descritas en `.env.example`. Si algo imprescindible
falta o no es válido, el servidor se niega a arrancar con un mensaje claro.
"""
import os

# --- Carpeta de datos ---------------------------------------------------------
# Si se define (lo hace la imagen Docker: /data), ahí viven la base de datos, las
# copias y la clave secreta, y el primer arranque no necesita configurar nada.
DATA_DIR = os.environ.get("DATA_DIR", "").strip()
if DATA_DIR:
    # Todo lo que el servicio cree ahí (base de datos, copias) solo lo puede leer él
    os.umask(0o077)

# --- Clave que firma los tokens de sesión -------------------------------------
# Con una clave conocida cualquiera podría fabricarse un token de docente.
# Por eso el servidor no arranca sin una propia.
_CLAVES_DE_EJEMPLO = {"SUPER_SECRET_KEY_CHANGE_ME", "cambia-esto-por-una-clave-aleatoria-larga"}
LONGITUD_MINIMA_CLAVE = 32  # lo que recomienda la RFC 7518 para HS256


def _clave_secreta() -> str:
    """La clave sale de SECRET_KEY. Si no está y hay carpeta de datos, se genera
    una al primer arranque y se guarda en ella (solo legible por el servicio)."""
    import secrets
    from pathlib import Path

    clave = os.environ.get("SECRET_KEY", "").strip()
    if not clave and DATA_DIR:
        fichero = Path(DATA_DIR) / "secret_key"
        if fichero.is_file():
            clave = fichero.read_text(encoding="utf-8").strip()
        else:
            fichero.parent.mkdir(parents=True, exist_ok=True)
            clave = secrets.token_urlsafe(48)
            fichero.touch(mode=0o600)
            fichero.write_text(clave, encoding="utf-8")
    if not clave or clave in _CLAVES_DE_EJEMPLO or len(clave) < LONGITUD_MINIMA_CLAVE:
        raise RuntimeError(
            "Falta una SECRET_KEY propia en backend/.env (mínimo "
            f"{LONGITUD_MINIMA_CLAVE} caracteres y distinta de la de ejemplo). "
            "Genera una con: python3 -c \"import secrets; print(secrets.token_urlsafe(48))\""
        )
    return clave


SECRET_KEY = _clave_secreta()

# Algoritmo fijo: no se lee del entorno para que nadie pueda rebajarlo por error.
ALGORITHM = "HS256"


def _minutos(nombre: str, por_defecto: int) -> int:
    """Lee una duración en minutos, entre 5 minutos y 7 días."""
    bruto = os.environ.get(nombre, "").strip()
    if not bruto:
        return por_defecto
    try:
        valor = int(bruto)
    except ValueError:
        raise RuntimeError(f"{nombre} debe ser un número de minutos (ahora vale «{bruto}»).")
    if not 5 <= valor <= 7 * 24 * 60:
        raise RuntimeError(f"{nombre} debe estar entre 5 y 10080 minutos (ahora vale {valor}).")
    return valor


# --- Duración de las sesiones -------------------------------------------------
# Docente: media jornada larga. Equipo: una jornada escolar completa, para que
# la sesión no caduque a mitad de clase.
MINUTOS_SESION_DOCENTE = _minutos("ACCESS_TOKEN_EXPIRE_MINUTES", 12 * 60)
MINUTOS_SESION_EQUIPO = _minutos("TEAM_TOKEN_EXPIRE_MINUTES", 8 * 60)

# --- Base de datos ------------------------------------------------------------
DATABASE_URL = os.environ.get("DATABASE_URL", "").strip() or (
    f"sqlite:///{DATA_DIR.rstrip('/')}/edumind_quiz.db" if DATA_DIR else "sqlite:///./edumind_quiz.db"
)

# --- CORS ---------------------------------------------------------------------
# Vacío por defecto: el frontend se sirve desde el mismo dominio que la API y no
# hace falta. Solo se rellena si el frontend vive en otro origen.
CORS_ORIGINS = [o.strip().rstrip("/") for o in os.environ.get("CORS_ORIGINS", "").split(",") if o.strip()]


def registro_abierto() -> bool:
    """El alta de docentes está cerrada salvo que ALLOW_TEACHER_REGISTRATION=true."""
    return os.environ.get("ALLOW_TEACHER_REGISTRATION", "false").strip().lower() in ("1", "true", "yes", "si", "sí")


# --- Caducidad de las partidas ------------------------------------------------
# Día del año (MM-DD) en que se borran las partidas no archivadas de cursos
# anteriores. Por defecto, 31 de agosto: fin del curso escolar. Vacío o «no» = nunca.
def _dia_de_purga() -> "tuple[int, int] | None":
    from datetime import date
    bruto = os.environ.get("PURGE_DAY", "08-31").strip().lower()
    if bruto in ("", "no", "nunca", "off", "false", "0"):
        return None
    try:
        mes, dia = (int(parte) for parte in bruto.split("-"))
        date(2001, mes, dia)   # año no bisiesto: rechaza el 29 de febrero
    except ValueError:
        raise RuntimeError(f"PURGE_DAY debe tener la forma MM-DD, por ejemplo 08-31 (ahora vale «{bruto}»).")
    return mes, dia


DIA_DE_PURGA = _dia_de_purga()

# --- Copias de seguridad (solo SQLite) ----------------------------------------
# Una copia al día en BACKUP_DIR (por defecto, carpeta «backups» junto a la base).
# BACKUP_KEEP = cuántas se conservan; 0 = no hacer copias.
BACKUP_DIR = os.environ.get("BACKUP_DIR", "").strip()
try:
    BACKUP_KEEP = int(os.environ.get("BACKUP_KEEP", "14").strip() or "14")
except ValueError:
    raise RuntimeError("BACKUP_KEEP debe ser un número de copias (0 para no hacer copias).")
if not 0 <= BACKUP_KEEP <= 365:
    raise RuntimeError("BACKUP_KEEP debe estar entre 0 y 365.")

# --- Datos de la instancia ----------------------------------------------------
# Quien instala la app en su centro es el responsable de los datos: aquí pone su
# nombre, su contacto y sus propios textos legales. Se muestran en el pie.
def _texto(nombre: str, maximo: int = 120) -> str:
    return os.environ.get(nombre, "").strip()[:maximo]


def _enlace(nombre: str) -> str:
    """Solo se aceptan enlaces http(s): nada de «javascript:» ni rutas raras."""
    valor = os.environ.get(nombre, "").strip()
    return valor if valor.startswith(("https://", "http://")) and len(valor) <= 300 else ""


def datos_de_instancia() -> dict:
    return {
        "name": _texto("INSTANCE_NAME"),
        "controller": _texto("DATA_CONTROLLER"),
        "contact": _texto("CONTACT_EMAIL"),
        "privacy_url": _enlace("PRIVACY_URL"),
        "legal_url": _enlace("LEGAL_URL"),
    }


# --- Frontend servido por el propio backend -----------------------------------
# Carpeta con el frontend compilado (frontend/dist). Si existe, el backend la
# sirve y la app entera vive en un solo puerto. Si no, solo se sirve la API
# (y el frontend lo sirve aparte un nginx, como en quiz.edumind.es).
def _carpeta_del_frontend() -> str:
    from pathlib import Path
    indicada = os.environ.get("FRONTEND_DIR", "").strip()
    candidata = Path(indicada) if indicada else Path(__file__).resolve().parents[3] / "frontend" / "dist"
    return str(candidata.resolve()) if (candidata / "index.html").is_file() else ""


FRONTEND_DIR = _carpeta_del_frontend()
