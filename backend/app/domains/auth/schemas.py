from typing import Annotated, Optional

from pydantic import BaseModel, ConfigDict, StringConstraints, field_validator

from app.core.security import MAX_BYTES_CONTRASENA
from .models import UserRole

# Nombre de usuario: letras, cifras y . _ - (sin espacios), de 3 a 50 caracteres
NombreUsuario = Annotated[str, StringConstraints(strip_whitespace=True, min_length=3, max_length=50, pattern=r"^[\w.\-]+$")]
# Correo: comprobación básica de forma, sin dependencias externas
Correo = Annotated[str, StringConstraints(strip_whitespace=True, to_lower=True, max_length=254, pattern=r"^[^@\s]+@[^@\s]+\.[^@\s]+$")]

MIN_CONTRASENA = 8


class UserBase(BaseModel):
    username: NombreUsuario
    email: Optional[Correo] = None

    @field_validator("email", mode="before")
    @classmethod
    def _correo_vacio_es_ninguno(cls, valor):
        return None if isinstance(valor, str) and not valor.strip() else valor


class UserCreate(UserBase):
    # Sin campo de rol: el registro crea siempre docentes (ver auth/router.py)
    password: str

    @field_validator("password")
    @classmethod
    def _contrasena_valida(cls, valor: str) -> str:
        if len(valor) < MIN_CONTRASENA:
            raise ValueError(f"la contraseña debe tener al menos {MIN_CONTRASENA} caracteres")
        if len(valor.encode("utf-8")) > MAX_BYTES_CONTRASENA:
            raise ValueError(f"la contraseña no puede pasar de {MAX_BYTES_CONTRASENA} bytes")
        return valor


class User(UserBase):
    model_config = ConfigDict(from_attributes=True)

    id: int
    role: UserRole


class Instalacion(UserCreate):
    """Primera cuenta de docente: los datos de la cuenta y el código del registro del servidor."""
    code: Annotated[str, StringConstraints(strip_whitespace=True, min_length=4, max_length=20)]
