"""Tablero de los Cinco Mundos (docs/DISENO_JUEGO.md, sección 5): modo asíncrono."""
from datetime import datetime, timezone

from sqlalchemy import Boolean, Column, DateTime, ForeignKey, Integer, String, Text
from sqlalchemy.orm import relationship

from app.core.database import Base


def _ahora():
    return datetime.now(timezone.utc)


class Board(Base):
    """El tablero de una partida. Hay como mucho uno por partida.

    El camino se guarda entero al crearlo (`cells_json`) para que no cambie si después
    se añaden o se borran áreas."""
    __tablename__ = "boards"

    id = Column(Integer, primary_key=True, index=True)
    proposal_id = Column(Integer, ForeignKey("proposals.id"), nullable=False, index=True)
    mode = Column(String, nullable=False)                 # race (carrera) o coop (cooperativo)
    length = Column(Integer, nullable=False)              # casillas hasta la meta
    advance = Column(Integer, nullable=False)             # casillas que se avanza al acertar
    turns_per_session = Column(Integer, nullable=False)   # turnos de cada equipo en cada sesión
    turn_limit = Column(Integer, nullable=False)          # cooperativo: turnos totales por equipo
    session = Column(Integer, nullable=False, default=1)  # sesión actual; el docente la avanza
    cells_json = Column(Text, nullable=False)
    created_at = Column(DateTime, nullable=False, default=_ahora)
    finished_at = Column(DateTime, nullable=True)
    result = Column(String, nullable=True)                # race: winner · coop: won o lost
    winner_team_id = Column(Integer, nullable=True)       # carrera: equipo que llegó primero

    proposal = relationship("Proposal", back_populates="boards")
    pieces = relationship("BoardPiece", back_populates="board", cascade="all, delete-orphan")
    turns = relationship("BoardTurn", back_populates="board", cascade="all, delete-orphan", order_by="BoardTurn.id")


class BoardPiece(Base):
    """La ficha de un equipo en el tablero."""
    __tablename__ = "board_pieces"

    id = Column(Integer, primary_key=True, index=True)
    board_id = Column(Integer, ForeignKey("boards.id"), nullable=False, index=True)
    team_id = Column(Integer, ForeignKey("teams.id"), nullable=False, index=True)
    position = Column(Integer, nullable=False, default=0)        # 0 = salida; length = meta
    # Turnos gastados en la sesión `turns_session`; si la sesión del tablero es otra, son 0
    session_turns = Column(Integer, nullable=False, default=0)
    turns_session = Column(Integer, nullable=False, default=1)
    total_turns = Column(Integer, nullable=False, default=0)
    help_tokens = Column(Integer, nullable=False, default=0)     # fichas de ayuda
    streak = Column(Integer, nullable=False, default=0)          # respuestas bien calibradas seguidas
    arrived_at = Column(DateTime, nullable=True)

    board = relationship("Board", back_populates="pieces")
    team = relationship("Team", back_populates="board_pieces")


class BoardTurn(Base):
    """Un turno de un equipo: la pregunta que le tocó, su respuesta y lo que avanzó."""
    __tablename__ = "board_turns"

    id = Column(Integer, primary_key=True, index=True)
    board_id = Column(Integer, ForeignKey("boards.id"), nullable=False, index=True)
    team_id = Column(Integer, ForeignKey("teams.id"), nullable=False, index=True)
    question_id = Column(Integer, ForeignKey("questions.id"), nullable=False, index=True)
    session = Column(Integer, nullable=False)
    start_position = Column(Integer, nullable=False)
    selected_index = Column(Integer, nullable=True)
    correct = Column(Boolean, nullable=True)
    confidence = Column(String, nullable=True)
    advanced = Column(Integer, nullable=False, default=0)
    started_at = Column(DateTime, nullable=False, default=_ahora)
    answered_at = Column(DateTime, nullable=True)
    # Casilla de Ayuda: el equipo decide si regala una ficha (pendiente hasta que decide)
    help_pending = Column(Boolean, nullable=False, default=False)
    help_to_team_id = Column(Integer, nullable=True)

    board = relationship("Board", back_populates="turns")
    team = relationship("Team", back_populates="board_turns")
    question = relationship("Question", back_populates="board_turns")
