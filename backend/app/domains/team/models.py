from sqlalchemy import Column, Integer, String, ForeignKey
from sqlalchemy.orm import relationship
from app.core.database import Base

class Team(Base):
    __tablename__ = "teams"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, index=True)
    access_pin = Column(String, unique=True, index=True) # Unique PIN for login
    players = Column(String, nullable=True) # Player names
    proposal_id = Column(Integer, ForeignKey("proposals.id"))

    proposal = relationship("Proposal", back_populates="teams")
    proposals_submitted = relationship("QuestionProposal", back_populates="team", cascade="all, delete-orphan")
    rounds = relationship("GameRound", back_populates="team", cascade="all, delete-orphan")
    board_pieces = relationship("BoardPiece", back_populates="team", cascade="all, delete-orphan")
    board_turns = relationship("BoardTurn", back_populates="team", cascade="all, delete-orphan")
    duels_sent = relationship("BoardDuel", foreign_keys="BoardDuel.challenger_team_id", back_populates="challenger", cascade="all, delete-orphan")
    duels_received = relationship("BoardDuel", foreign_keys="BoardDuel.rival_team_id", back_populates="rival", cascade="all, delete-orphan")
    rebounds_sent = relationship("BoardRebound", back_populates="from_team", cascade="all, delete-orphan")
    board_explains = relationship("BoardExplain", back_populates="team", cascade="all, delete-orphan")
