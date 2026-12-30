"""Dependencias de autenticación: validan el JWT y distinguen docente de equipo.

Todas las rutas de datos deben usar `require_teacher` o `require_team`;
ninguna debe fiarse de un id que llegue en la URL sin contrastarlo con el token.
"""
from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import decode_access_token, huella_pin, misma_huella, TokenNoValido
from app.domains.auth.models import User
from app.domains.team.models import Team

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/auth/token")

_no_autorizado = HTTPException(
    status_code=status.HTTP_401_UNAUTHORIZED,
    detail="Sesión no válida o caducada",
    headers={"WWW-Authenticate": "Bearer"},
)


def decode_token(token: str = Depends(oauth2_scheme)) -> dict:
    """Devuelve el contenido del JWT o 401 si no es válido."""
    try:
        return decode_access_token(token)
    except TokenNoValido:
        raise _no_autorizado


def require_teacher(payload: dict = Depends(decode_token), db: Session = Depends(get_db)) -> User:
    """Exige un token de docente y devuelve su usuario."""
    if payload.get("role") != "teacher":
        raise HTTPException(status_code=403, detail="Solo el docente puede hacer esto")
    user = db.query(User).filter(User.id == payload.get("user_id")).first()
    # El nombre también debe coincidir: el número de una cuenta borrada puede pasar a otra nueva
    if not user or user.username != payload.get("sub"):
        raise _no_autorizado
    return user


def require_team(payload: dict = Depends(decode_token), db: Session = Depends(get_db)) -> Team:
    """Exige un token de equipo y devuelve el equipo."""
    if payload.get("role") != "team":
        raise HTTPException(status_code=403, detail="Solo un equipo puede hacer esto")
    team = db.query(Team).filter(Team.id == payload.get("team_id")).first()
    # La sesión vale mientras el equipo conserve el PIN con el que entró: el número de un
    # equipo borrado puede pasar a otro nuevo (incluso de otro docente), pero su PIN no
    if not team or not misma_huella(payload.get("pin"), huella_pin(team.access_pin)):
        raise _no_autorizado
    if team.proposal.archived:
        raise HTTPException(status_code=403, detail="Esta partida está archivada.")
    return team
