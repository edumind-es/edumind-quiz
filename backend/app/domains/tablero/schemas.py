from typing import Literal, Optional

from pydantic import BaseModel, Field

from app.core.texto import Texto
from app.domains.quiz.brujula import Confianza


class BoardIn(BaseModel):
    """Tablero nuevo para una partida (lo crea el docente)."""
    mode: Literal["race", "coop"] = "race"
    length: int = Field(default=30, ge=10, le=60)
    advance: Literal[1, 2, 3] = 2
    turns_per_session: int = Field(default=3, ge=1, le=20)
    turn_limit: int = Field(default=15, ge=1, le=100)     # solo cuenta en cooperativo


class BoardAnswerIn(BaseModel):
    turn_id: int
    selected_index: int = Field(ge=0, le=5)
    confidence: Confianza


class BoardHelpIn(BaseModel):
    """Casilla de Ayuda: a qué equipo se regala la ficha; ninguno = no regalarla."""
    turn_id: int
    team_id: Optional[int] = None


class BoardDuelIn(BaseModel):
    """Casilla de Duelo: a qué equipo se reta; ninguno = no retar."""
    turn_id: int
    team_id: Optional[int] = None


class RespuestaIn(BaseModel):
    selected_index: int = Field(ge=0, le=5)
    confidence: Confianza


class BoardDuelAnswerIn(RespuestaIn):
    duel_id: int


class BoardReboundAnswerIn(RespuestaIn):
    rebound_id: int


class BoardExplainIn(BaseModel):
    """Casilla de Explica: el texto para la clase; sin texto = no explicar esta vez."""
    explain_id: int
    text: Optional[Texto(10, 500)] = None


class ExplainReviewIn(BaseModel):
    accept: bool
