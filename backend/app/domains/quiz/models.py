from sqlalchemy import Boolean, Column, Integer, String, Text, ForeignKey, DateTime, false
from sqlalchemy.orm import relationship
from datetime import datetime, timezone
from app.core.database import Base
import enum

class ProposalStatus(str, enum.Enum):
    PENDING = "pending"
    VALIDATED = "validated"
    RETURNED = "returned"
    REJECTED = "rejected"

class QuestionProposal(Base):
    __tablename__ = "question_proposals"

    id = Column(Integer, primary_key=True, index=True)
    question_text = Column(Text)
    options_json = Column(Text) # JSON string of options
    correct_option_index = Column(Integer)
    explanation = Column(Text, nullable=True)
    hint = Column(Text, nullable=True)   # pista opcional del equipo autor (comodín «pista»)
    
    status = Column(String, default=ProposalStatus.PENDING)
    teacher_feedback = Column(Text, nullable=True)
    
    team_id = Column(Integer, ForeignKey("teams.id"))
    area_id = Column(Integer, ForeignKey("areas.id"))

    team = relationship("Team", back_populates="proposals_submitted")
    area = relationship("Area", back_populates="question_proposals")
    history = relationship("QuestionHistory", back_populates="proposal", cascade="all, delete-orphan")
    # Si se borra la propuesta, su pregunta aprobada deja de existir con ella
    questions = relationship("Question", back_populates="origin_proposal", cascade="all, delete-orphan")

class QuestionHistory(Base):
    __tablename__ = "question_history"
    
    id = Column(Integer, primary_key=True, index=True)
    question_proposal_id = Column(Integer, ForeignKey("question_proposals.id"))
    status_changed_to = Column(String)
    comment = Column(Text, nullable=True)
    timestamp = Column(DateTime, default=lambda: datetime.now(timezone.utc))
    
    proposal = relationship("QuestionProposal", back_populates="history")
    
class Question(Base):
    __tablename__ = "questions"

    id = Column(Integer, primary_key=True, index=True)
    text = Column(Text)
    options_json = Column(Text)
    correct_option_index = Column(Integer)
    explanation = Column(Text, nullable=True)
    hint = Column(Text, nullable=True)
    
    area_id = Column(Integer, ForeignKey("areas.id"))
    proposal_id = Column(Integer, ForeignKey("proposals.id"))
    origin_proposal_id = Column(Integer, ForeignKey("question_proposals.id"), nullable=True)

    proposal = relationship("Proposal", back_populates="questions")
    area = relationship("Area", back_populates="questions")  # da el nombre del área en /game/question
    origin_proposal = relationship("QuestionProposal", back_populates="questions")
    # Si la pregunta se retira, desaparece también de las rondas en las que estaba
    round_entries = relationship("RoundQuestion", back_populates="question", cascade="all, delete-orphan")
    # Igual en el tablero: si la pregunta se retira, sus turnos desaparecen
    board_turns = relationship("BoardTurn", back_populates="question", cascade="all, delete-orphan")
    board_duels = relationship("BoardDuel", back_populates="question", cascade="all, delete-orphan")
    board_rebounds = relationship("BoardRebound", back_populates="question", cascade="all, delete-orphan")
    board_explains = relationship("BoardExplain", back_populates="question", cascade="all, delete-orphan")


def _ahora():
    return datetime.now(timezone.utc)


class GameRound(Base):
    """Una ronda de la partida jugada por un equipo: N preguntas sin repetir.

    La puntuación no se guarda aparte: se calcula contando las respuestas
    correctas, así no puede quedar desfasada."""
    __tablename__ = "game_rounds"

    id = Column(Integer, primary_key=True, index=True)
    team_id = Column(Integer, ForeignKey("teams.id"), nullable=False, index=True)
    proposal_id = Column(Integer, ForeignKey("proposals.id"), nullable=False, index=True)
    started_at = Column(DateTime, nullable=False, default=_ahora)
    finished_at = Column(DateTime, nullable=True)

    team = relationship("Team", back_populates="rounds")
    proposal = relationship("Proposal", back_populates="rounds")
    entries = relationship("RoundQuestion", back_populates="round", cascade="all, delete-orphan", order_by="RoundQuestion.position")


class RoundQuestion(Base):
    """Una pregunta dentro de una ronda, con la respuesta que dio el equipo."""
    __tablename__ = "round_questions"

    id = Column(Integer, primary_key=True, index=True)
    round_id = Column(Integer, ForeignKey("game_rounds.id"), nullable=False, index=True)
    question_id = Column(Integer, ForeignKey("questions.id"), nullable=False, index=True)
    position = Column(Integer, nullable=False)
    selected_index = Column(Integer, nullable=True)   # ninguno hasta que se responde
    correct = Column(Boolean, nullable=True)
    confidence = Column(String, nullable=True)        # semáforo de la Brújula; vacío en rondas antiguas
    rating = Column(String, nullable=True)            # valoración del equipo: clear, confusing o easy (opcional)
    shown_at = Column(DateTime, nullable=True)        # cuándo se mostró: de aquí cuenta el tiempo, si la partida lo usa
    fifty_removed = Column(Text, nullable=True)       # comodín 50/50: opciones descartadas (lista JSON)
    hint_used = Column(Boolean, nullable=False, default=False, server_default=false())   # comodín «pista»
    answered_at = Column(DateTime, nullable=True)

    round = relationship("GameRound", back_populates="entries")
    question = relationship("Question", back_populates="round_entries")
