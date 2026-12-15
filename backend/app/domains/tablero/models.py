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
    duels = relationship("BoardDuel", back_populates="board", cascade="all, delete-orphan", order_by="BoardDuel.id")
    rebounds = relationship("BoardRebound", back_populates="board", cascade="all, delete-orphan", order_by="BoardRebound.id")
    explains = relationship("BoardExplain", back_populates="board", cascade="all, delete-orphan", order_by="BoardExplain.id")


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
    # Casilla de Duelo: el equipo elige a quién retar (pendiente hasta que decide)
    duel_pending = Column(Boolean, nullable=False, default=False)

    board = relationship("Board", back_populates="turns")
    team = relationship("Team", back_populates="board_turns")
    question = relationship("Question", back_populates="board_turns")


class BoardDuel(Base):
    """Duelo (mundo físico): retador y retado responden la misma pregunta; quien acierta avanza 1.

    status: open (falta alguna respuesta), done (respondido por los dos) o expired (el
    retado no respondió antes de la sesión siguiente: el retador avanza 1)."""
    __tablename__ = "board_duels"

    id = Column(Integer, primary_key=True, index=True)
    board_id = Column(Integer, ForeignKey("boards.id"), nullable=False, index=True)
    session = Column(Integer, nullable=False)
    challenger_team_id = Column(Integer, ForeignKey("teams.id"), nullable=False, index=True)
    rival_team_id = Column(Integer, ForeignKey("teams.id"), nullable=False, index=True)
    question_id = Column(Integer, ForeignKey("questions.id"), nullable=False, index=True)
    challenger_index = Column(Integer, nullable=True)
    challenger_confidence = Column(String, nullable=True)
    challenger_correct = Column(Boolean, nullable=True)
    rival_index = Column(Integer, nullable=True)
    rival_confidence = Column(String, nullable=True)
    rival_correct = Column(Boolean, nullable=True)
    status = Column(String, nullable=False, default="open")
    created_at = Column(DateTime, nullable=False, default=_ahora)
    resolved_at = Column(DateTime, nullable=True)

    board = relationship("Board", back_populates="duels")
    challenger = relationship("Team", foreign_keys=[challenger_team_id], back_populates="duels_sent")
    rival = relationship("Team", foreign_keys=[rival_team_id], back_populates="duels_received")
    question = relationship("Question", back_populates="board_duels")


class BoardRebound(Base):
    """Rebote (mundo mental): pregunta fallada desde una casilla de Rebote que otro equipo puede coger."""
    __tablename__ = "board_rebounds"

    id = Column(Integer, primary_key=True, index=True)
    board_id = Column(Integer, ForeignKey("boards.id"), nullable=False, index=True)
    question_id = Column(Integer, ForeignKey("questions.id"), nullable=False, index=True)
    from_team_id = Column(Integer, ForeignKey("teams.id"), nullable=False, index=True)
    created_at = Column(DateTime, nullable=False, default=_ahora)
    taken_by_team_id = Column(Integer, nullable=True)     # sin clave ajena: si se borra el equipo, el rebote queda gastado
    taken_session = Column(Integer, nullable=True)
    taken_at = Column(DateTime, nullable=True)
    selected_index = Column(Integer, nullable=True)
    confidence = Column(String, nullable=True)
    correct = Column(Boolean, nullable=True)
    answered_at = Column(DateTime, nullable=True)

    board = relationship("Board", back_populates="rebounds")
    from_team = relationship("Team", back_populates="rebounds_sent")
    question = relationship("Question", back_populates="board_rebounds")


class BoardExplain(Base):
    """Explica (mundo emocional): el equipo explica una de sus preguntas y el docente la valida.

    status: writing (por escribir), pending (por validar), accepted (avanza 1),
    rejected (no avanza; nunca resta) o skipped (el equipo prefirió no explicar)."""
    __tablename__ = "board_explains"

    id = Column(Integer, primary_key=True, index=True)
    board_id = Column(Integer, ForeignKey("boards.id"), nullable=False, index=True)
    team_id = Column(Integer, ForeignKey("teams.id"), nullable=False, index=True)
    question_id = Column(Integer, ForeignKey("questions.id"), nullable=False, index=True)
    text = Column(Text, nullable=True)
    status = Column(String, nullable=False, default="writing")
    created_at = Column(DateTime, nullable=False, default=_ahora)
    written_at = Column(DateTime, nullable=True)
    reviewed_at = Column(DateTime, nullable=True)

    board = relationship("Board", back_populates="explains")
    team = relationship("Team", back_populates="board_explains")
    question = relationship("Question", back_populates="board_explains")
