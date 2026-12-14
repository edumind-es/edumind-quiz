from datetime import datetime, timezone

from sqlalchemy import Boolean, Column, DateTime, Integer, String, ForeignKey, false
from sqlalchemy.orm import relationship
from app.core.database import Base

class Classroom(Base):
    __tablename__ = "classrooms"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, index=True)
    teacher_id = Column(Integer, ForeignKey("users.id"))
    
    teacher = relationship("User", back_populates="classrooms")
    # Borrar un aula borra sus partidas, y con ellas áreas, equipos y preguntas
    proposals = relationship("Proposal", back_populates="classroom", cascade="all, delete-orphan")

class Proposal(Base):
    __tablename__ = "proposals"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String)
    classroom_id = Column(Integer, ForeignKey("classrooms.id"))
    min_questions = Column(Integer, default=5)
    num_options = Column(Integer, default=4)
    # Preguntas que responde un equipo en cada ronda de la partida
    questions_per_round = Column(Integer, nullable=False, default=10, server_default="10")
    # Tiempo por pregunta en segundos; 0 = sin tiempo (lo normal)
    seconds_per_question = Column(Integer, nullable=False, default=0, server_default="0")
    # Archivada: se conserva para consulta, pero los equipos ya no pueden entrar
    archived = Column(Boolean, nullable=False, default=False, server_default=false())
    # Fecha de creación: de ella sale cuándo caduca la partida (ver app/core/mantenimiento.py)
    created_at = Column(DateTime, nullable=True, default=lambda: datetime.now(timezone.utc))

    classroom = relationship("Classroom", back_populates="proposals")
    # El orden importa al borrar: primero preguntas y equipos (con sus propuestas), después áreas
    questions = relationship("Question", back_populates="proposal", cascade="all, delete-orphan")
    teams = relationship("Team", back_populates="proposal", cascade="all, delete-orphan")
    areas = relationship("Area", back_populates="proposal", cascade="all, delete-orphan")
    rounds = relationship("GameRound", back_populates="proposal", cascade="all, delete-orphan")
    boards = relationship("Board", back_populates="proposal", cascade="all, delete-orphan")

class Area(Base):
    __tablename__ = "areas"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String)
    proposal_id = Column(Integer, ForeignKey("proposals.id"))

    proposal = relationship("Proposal", back_populates="areas")
    # Declaradas para que, al borrar un área, antes se borren sus propuestas y preguntas
    question_proposals = relationship("QuestionProposal", back_populates="area", cascade="all, delete-orphan")
    questions = relationship("Question", back_populates="area", cascade="all, delete-orphan")
