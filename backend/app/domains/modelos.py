"""Importa todos los modelos para que SQLAlchemy conozca todas las tablas.

Lo usan main.py y las migraciones. Al añadir un modelo nuevo, impórtalo aquí.
"""
from app.domains.auth.models import User  # noqa: F401
from app.domains.classroom.models import Classroom, Area, Proposal  # noqa: F401
from app.domains.team.models import Team  # noqa: F401
from app.domains.quiz.models import QuestionProposal, Question, QuestionHistory, GameRound, RoundQuestion  # noqa: F401
from app.domains.tablero.models import Board, BoardDuel, BoardExplain, BoardPiece, BoardRebound, BoardTurn  # noqa: F401
