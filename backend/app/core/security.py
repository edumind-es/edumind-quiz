"""Contraseñas (bcrypt) y tokens de sesión (JWT firmado con la SECRET_KEY)."""
import hashlib
import hmac
from datetime import datetime, timedelta, timezone

import bcrypt
import jwt

from app.core.config import SECRET_KEY, ALGORITHM

# bcrypt solo usa los primeros 72 bytes de la contraseña; se limita al registrarse
MAX_BYTES_CONTRASENA = 72


class TokenNoValido(Exception):
    """El token no está bien firmado, está caducado o no se entiende."""


# Se usa bcrypt directamente (passlib no funciona con bcrypt >= 4.1).
# Los hashes son los mismos $2b$ que generaba passlib, así que las cuentas existentes siguen valiendo.

def verify_password(plain_password: str, hashed_password: str) -> bool:
    try:
        return bcrypt.checkpw(plain_password.encode("utf-8"), hashed_password.encode("utf-8"))
    except (ValueError, AttributeError):
        return False


def get_password_hash(password: str) -> str:
    return bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")


def create_access_token(data: dict, minutos: int) -> str:
    """Firma un token que caduca pasados `minutos`."""
    caduca = datetime.now(timezone.utc) + timedelta(minutes=minutos)
    return jwt.encode({**data, "exp": caduca}, SECRET_KEY, algorithm=ALGORITHM)


def decode_access_token(token: str) -> dict:
    """Devuelve el contenido del token o lanza TokenNoValido."""
    try:
        return jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
    except jwt.PyJWTError as error:
        raise TokenNoValido(str(error))


def huella_pin(pin: str) -> str:
    """Huella del PIN que viaja en el token del equipo (el PIN no se puede sacar de ella).

    Liga la sesión al PIN con el que se entró y no solo al número del equipo: SQLite
    reutiliza los números al borrar, y sin esto la sesión de un equipo borrado valdría
    para el equipo nuevo que recibe su número. Dos equipos nunca comparten PIN."""
    return hmac.new(SECRET_KEY.encode("utf-8"), f"pin:{pin}".encode("utf-8"), hashlib.sha256).hexdigest()[:32]


def misma_huella(a: object, b: str) -> bool:
    """Compara dos huellas sin dar pistas por el tiempo que tarda."""
    return isinstance(a, str) and hmac.compare_digest(a, b)
