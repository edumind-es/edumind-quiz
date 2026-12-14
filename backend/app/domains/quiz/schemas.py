from typing import List, Literal, Optional

from pydantic import BaseModel, Field, field_validator

from app.core.texto import Enunciado, TextoLargo, Texto
from .models import ProposalStatus
from .brujula import Confianza

OpcionTexto = Texto(1, 200)
PistaTexto = Texto(1, 300)


def _vacio_es_ninguno(valor):
    return None if isinstance(valor, str) and not valor.strip() else valor


class QuestionIn(BaseModel):
    """Una pregunta escrita por un equipo (nueva o corregida)."""
    area_id: int
    question_text: Enunciado
    options: List[OpcionTexto] = Field(min_length=2, max_length=6)
    correct_option_index: int = Field(ge=0, le=5)
    # Obligatoria: el juego la muestra al corregir y es parte del aprendizaje del equipo autor
    explanation: TextoLargo
    # Opcional: la ve quien use el comodín «pista» en esta pregunta
    hint: Optional[PistaTexto] = None

    _explicacion = field_validator("explanation", "hint", mode="before")(_vacio_es_ninguno)


class ReviewIn(BaseModel):
    """Revisión del docente: nuevo estado y comentario opcional."""
    status: ProposalStatus
    teacher_feedback: Optional[TextoLargo] = None

    _comentario = field_validator("teacher_feedback", mode="before")(_vacio_es_ninguno)


class AnswerIn(BaseModel):
    """Respuesta del equipo a la pregunta actual de su ronda.
    `position` evita que un doble clic responda sin querer la pregunta siguiente."""
    position: int = Field(ge=0)
    # Ninguna = se acabó el tiempo sin elegir (solo en partidas con tiempo)
    selected_index: Optional[int] = Field(ge=0, le=5)
    # Semáforo de la Brújula: high (lo sabemos), medium (creemos que sí), low (no estamos seguros)
    confidence: Optional[Confianza] = None


# Cómo le ha parecido la pregunta al equipo que la ha respondido
Valoracion = Literal["clear", "confusing", "easy"]


class RatingIn(BaseModel):
    """Valoración opcional de una pregunta ya respondida de la ronda."""
    position: int = Field(ge=0)
    rating: Valoracion


class WildcardIn(BaseModel):
    """Comodín para la pregunta actual: fifty (50/50) o hint (pista del autor)."""
    position: int = Field(ge=0)
    kind: Literal["fifty", "hint"]
