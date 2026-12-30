"""Equipos: los crea y gestiona el docente; entran con su PIN."""
import secrets

from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy.orm import Session

from app.core.auth import require_teacher
from app.core.config import MINUTOS_SESION_EQUIPO
from app.core.database import get_db
from app.core.limite import anotar_fallo, comprobar_bloqueo
from app.core.security import create_access_token, huella_pin
from app.domains.auth.models import User
from app.domains.classroom.models import Classroom, Proposal
from app.domains.classroom.router import get_owned_proposal
from .models import Team
from .schemas import TeamCreate, TeamLogin, TeamUpdate

router = APIRouter(tags=["team"])

CIFRAS_PIN = 6
INTENTOS_PIN_LIBRE = 50
MAX_EQUIPOS_POR_PARTIDA = 40


def _pin_libre(db: Session) -> str:
    """Genera un PIN de 6 cifras que no esté en uso; desiste tras varios intentos."""
    for _ in range(INTENTOS_PIN_LIBRE):
        pin = f"{secrets.randbelow(10 ** CIFRAS_PIN):0{CIFRAS_PIN}d}"
        if not db.query(Team).filter(Team.access_pin == pin).first():
            return pin
    raise HTTPException(status_code=503, detail="No se ha podido generar un PIN libre. Borra equipos antiguos y vuelve a intentarlo.")


def get_owned_team(team_id: int, teacher: User, db: Session) -> Team:
    """Devuelve el equipo solo si su partida es del docente."""
    equipo = (
        db.query(Team)
        .join(Proposal).join(Classroom)
        .filter(Team.id == team_id, Classroom.teacher_id == teacher.id)
        .first()
    )
    if not equipo:
        raise HTTPException(status_code=404, detail="Equipo no encontrado")
    return equipo


def _publico(equipo: Team) -> dict:
    return {"id": equipo.id, "name": equipo.name, "pin": equipo.access_pin, "proposal_id": equipo.proposal_id}


@router.post("/teacher/teams", status_code=201)
def create_team(datos: TeamCreate, teacher: User = Depends(require_teacher), db: Session = Depends(get_db)):
    partida = get_owned_proposal(datos.proposal_id, teacher, db)
    if len(partida.teams) >= MAX_EQUIPOS_POR_PARTIDA:
        raise HTTPException(status_code=409, detail=f"Una partida admite como máximo {MAX_EQUIPOS_POR_PARTIDA} equipos.")
    equipo = Team(name=datos.name, access_pin=_pin_libre(db), proposal_id=partida.id)
    db.add(equipo)
    db.commit()
    db.refresh(equipo)
    return _publico(equipo)


@router.put("/teacher/teams/{team_id}")
def rename_team(team_id: int, datos: TeamUpdate, teacher: User = Depends(require_teacher), db: Session = Depends(get_db)):
    equipo = get_owned_team(team_id, teacher, db)
    equipo.name = datos.name
    db.commit()
    return _publico(equipo)


@router.post("/teacher/teams/{team_id}/pin")
def regenerate_pin(team_id: int, teacher: User = Depends(require_teacher), db: Session = Depends(get_db)):
    """Cambia el PIN del equipo (por ejemplo, si lo ha visto otro equipo).
    El PIN anterior deja de valer para entrar y las sesiones abiertas con él se cierran:
    el equipo vuelve a entrar con el PIN nuevo."""
    equipo = get_owned_team(team_id, teacher, db)
    equipo.access_pin = _pin_libre(db)
    db.commit()
    return _publico(equipo)


@router.delete("/teacher/teams/{team_id}", status_code=204)
def delete_team(team_id: int, teacher: User = Depends(require_teacher), db: Session = Depends(get_db)):
    """Borra el equipo con sus propuestas, las preguntas que salieron de ellas y sus rondas."""
    db.delete(get_owned_team(team_id, teacher, db))
    db.commit()


@router.post("/auth/team/login")
def team_login(datos: TeamLogin, request: Request, db: Session = Depends(get_db)):
    comprobar_bloqueo(request, "equipo")
    team = db.query(Team).filter(Team.access_pin == datos.pin).first()
    if not team:
        anotar_fallo(request, "equipo")
        raise HTTPException(status_code=401, detail="PIN incorrecto")
    if team.proposal.archived:
        raise HTTPException(status_code=403, detail="Esta partida está archivada. Preguntad a vuestro maestro o maestra.")

    access_token = create_access_token(
        {"sub": f"team:{team.id}", "role": "team", "team_id": team.id, "pin": huella_pin(team.access_pin)}, MINUTOS_SESION_EQUIPO
    )
    return {"access_token": access_token, "token_type": "bearer", "team_id": team.id, "team_name": team.name, "proposal_id": team.proposal_id}
