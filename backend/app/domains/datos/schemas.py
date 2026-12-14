from typing import List, Literal, Optional

from pydantic import BaseModel, Field, field_validator

from app.core.security import MAX_BYTES_CONTRASENA
from app.core.texto import Enunciado, NombreCorto, TextoLargo, Texto
from app.domains.auth.schemas import MIN_CONTRASENA

FORMATO = "edumind-quiz"
VERSION_FORMATO = 1
MAX_PREGUNTAS_IMPORTADAS = 500


class PreguntaImportada(BaseModel):
    """Una pregunta de un banco. Los campos de más (equipo, historial…) se ignoran."""
    area: NombreCorto
    text: Enunciado
    options: List[Texto(1, 200)] = Field(min_length=2, max_length=6)
    correct_option_index: int = Field(ge=0, le=5)
    explanation: Optional[TextoLargo] = None
    hint: Optional[Texto(1, 300)] = None   # opcional desde la 1.3.0; los bancos anteriores no la llevan
    # Solo presente en una exportación completa: de ahí se importan las aprobadas
    status: Optional[str] = None

    @field_validator("explanation", "hint", mode="before")
    @classmethod
    def _vacio_es_ninguno(cls, valor):
        return None if isinstance(valor, str) and not valor.strip() else valor


class BancoImportado(BaseModel):
    """Fichero de intercambio «edumind-quiz» versión 1."""
    format: Literal["edumind-quiz"]
    version: Literal[1]
    questions: List[PreguntaImportada] = Field(min_length=1, max_length=MAX_PREGUNTAS_IMPORTADAS)


class CambioDeContrasena(BaseModel):
    current_password: str = Field(max_length=1000)
    new_password: str

    @field_validator("new_password")
    @classmethod
    def _contrasena_valida(cls, valor: str) -> str:
        if len(valor) < MIN_CONTRASENA:
            raise ValueError(f"la contraseña debe tener al menos {MIN_CONTRASENA} caracteres")
        if len(valor.encode("utf-8")) > MAX_BYTES_CONTRASENA:
            raise ValueError(f"la contraseña no puede pasar de {MAX_BYTES_CONTRASENA} bytes")
        return valor


class BorradoDeCuenta(BaseModel):
    password: str = Field(max_length=1000)
