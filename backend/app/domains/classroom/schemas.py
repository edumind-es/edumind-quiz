from typing import Literal, Optional

from pydantic import BaseModel, ConfigDict, Field

from app.core.texto import NombreCorto


class ClassroomIn(BaseModel):
    name: NombreCorto

class AreaCreate(BaseModel):
    name: NombreCorto
    proposal_id: int

class AreaUpdate(BaseModel):
    name: NombreCorto

class Area(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    proposal_id: int

# Tiempo por pregunta que puede elegir el docente: 0 = sin tiempo
Segundos = Literal[0, 30, 60, 90]


class ProposalCreate(BaseModel):
    """Una partida nueva dentro de un aula."""
    name: NombreCorto
    classroom_id: int
    min_questions: int = Field(default=5, ge=1, le=50)
    num_options: int = Field(default=4, ge=2, le=6)
    questions_per_round: int = Field(default=10, ge=1, le=50)
    seconds_per_question: Segundos = 0

class ProposalUpdate(BaseModel):
    """Cambios en una partida. El número de opciones no se puede cambiar una vez
    creada: las preguntas ya escritas dejarían de encajar."""
    name: Optional[NombreCorto] = None
    min_questions: Optional[int] = Field(default=None, ge=1, le=50)
    questions_per_round: Optional[int] = Field(default=None, ge=1, le=50)
    seconds_per_question: Optional[Segundos] = None
    archived: Optional[bool] = None

class Proposal(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    classroom_id: int
    min_questions: int
    num_options: int
    questions_per_round: int
    seconds_per_question: int
    archived: bool
