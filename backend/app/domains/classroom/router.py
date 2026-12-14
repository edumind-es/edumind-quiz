"""Gestión del docente: aulas, partidas y áreas.

Jerarquía: un docente tiene aulas; un aula tiene partidas (tabla `proposals`,
nombre heredado de la primera versión); una partida tiene áreas y equipos.
Todas las rutas comprueban que lo que se toca pertenece al docente del token.
"""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.core.auth import require_teacher
from app.core.database import get_db
from app.core.mantenimiento import fecha_de_purga
from app.domains.auth.models import User
from app.domains.quiz.models import GameRound, ProposalStatus, Question, QuestionProposal
from app.domains.team.models import Team
from .models import Area, Classroom, Proposal
from .schemas import (
    Area as AreaSchema, AreaCreate, AreaUpdate, ClassroomIn,
    Proposal as ProposalSchema, ProposalCreate, ProposalUpdate,
)

router = APIRouter(prefix="/teacher", tags=["classroom"])

MAX_AULAS = 50
MAX_PARTIDAS_POR_AULA = 50
MAX_AREAS_POR_PARTIDA = 12


# ---------------- Comprobaciones de propiedad ---------------- #

def get_owned_classroom(classroom_id: int, teacher: User, db: Session) -> Classroom:
    """Devuelve el aula solo si es del docente."""
    aula = db.query(Classroom).filter(Classroom.id == classroom_id, Classroom.teacher_id == teacher.id).first()
    if not aula:
        raise HTTPException(status_code=404, detail="Aula no encontrada")
    return aula


def get_owned_proposal(proposal_id: int, teacher: User, db: Session) -> Proposal:
    """Devuelve la partida solo si pertenece a un aula del docente."""
    proposal = (
        db.query(Proposal)
        .join(Classroom)
        .filter(Proposal.id == proposal_id, Classroom.teacher_id == teacher.id)
        .first()
    )
    if not proposal:
        raise HTTPException(status_code=404, detail="Partida no encontrada")
    return proposal


def get_owned_area(area_id: int, teacher: User, db: Session) -> Area:
    """Devuelve el área solo si su partida es del docente."""
    area = (
        db.query(Area)
        .join(Proposal).join(Classroom)
        .filter(Area.id == area_id, Classroom.teacher_id == teacher.id)
        .first()
    )
    if not area:
        raise HTTPException(status_code=404, detail="Área no encontrada")
    return area


# ---------------- Recuentos compartidos ---------------- #

def estado_de_areas(partida: Proposal, db: Session) -> list[dict]:
    """Por cada área: preguntas aprobadas en el juego y mínimo exigido."""
    aprobadas = dict(
        db.query(Question.area_id, func.count(Question.id))
        .filter(Question.proposal_id == partida.id)
        .group_by(Question.area_id)
        .all()
    )
    return [
        {
            "id": area.id,
            "name": area.name,
            "approved": aprobadas.get(area.id, 0),
            "required": partida.min_questions,
            "ready": aprobadas.get(area.id, 0) >= partida.min_questions,
        }
        for area in sorted(partida.areas, key=lambda a: a.id)
    ]


def partida_lista(areas: list[dict]) -> bool:
    """Se puede jugar cuando hay al menos un área y todas llegan al mínimo."""
    return bool(areas) and all(a["ready"] for a in areas)


def _recuento_por_estado(partida_id: int, db: Session) -> dict:
    filas = (
        db.query(QuestionProposal.status, func.count(QuestionProposal.id))
        .join(Team)
        .filter(Team.proposal_id == partida_id)
        .group_by(QuestionProposal.status)
        .all()
    )
    recuento = {estado.value: 0 for estado in ProposalStatus}
    for estado, cuantas in filas:
        recuento[getattr(estado, "value", estado)] = cuantas
    return recuento


def _resumen_partida(partida: Proposal, db: Session) -> dict:
    return {
        "id": partida.id,
        "name": partida.name,
        "archived": partida.archived,
        "areas": len(partida.areas),
        "teams": len(partida.teams),
        "pending": _recuento_por_estado(partida.id, db)["pending"],
    }


# ---------------- Aulas ---------------- #

@router.get("/classrooms")
def list_classrooms(teacher: User = Depends(require_teacher), db: Session = Depends(get_db)):
    """Todas las aulas del docente con el resumen de sus partidas."""
    aulas = db.query(Classroom).filter(Classroom.teacher_id == teacher.id).order_by(Classroom.id).all()
    return [
        {
            "id": aula.id,
            "name": aula.name,
            "proposals": [_resumen_partida(p, db) for p in sorted(aula.proposals, key=lambda p: p.id)],
        }
        for aula in aulas
    ]


@router.post("/classrooms", status_code=201)
def create_classroom(datos: ClassroomIn, teacher: User = Depends(require_teacher), db: Session = Depends(get_db)):
    if db.query(Classroom).filter(Classroom.teacher_id == teacher.id).count() >= MAX_AULAS:
        raise HTTPException(status_code=409, detail=f"Has llegado al máximo de {MAX_AULAS} aulas. Borra alguna que ya no uses.")
    aula = Classroom(name=datos.name, teacher_id=teacher.id)
    db.add(aula)
    db.commit()
    db.refresh(aula)
    return {"id": aula.id, "name": aula.name, "proposals": []}


@router.put("/classrooms/{classroom_id}")
def rename_classroom(classroom_id: int, datos: ClassroomIn, teacher: User = Depends(require_teacher), db: Session = Depends(get_db)):
    aula = get_owned_classroom(classroom_id, teacher, db)
    aula.name = datos.name
    db.commit()
    return {"id": aula.id, "name": aula.name}


@router.delete("/classrooms/{classroom_id}", status_code=204)
def delete_classroom(classroom_id: int, teacher: User = Depends(require_teacher), db: Session = Depends(get_db)):
    """Borra el aula con todas sus partidas, equipos, preguntas y rondas."""
    db.delete(get_owned_classroom(classroom_id, teacher, db))
    db.commit()


# ---------------- Partidas ---------------- #

@router.post("/proposals", response_model=ProposalSchema, status_code=201)
def create_proposal(datos: ProposalCreate, teacher: User = Depends(require_teacher), db: Session = Depends(get_db)):
    aula = get_owned_classroom(datos.classroom_id, teacher, db)
    if len(aula.proposals) >= MAX_PARTIDAS_POR_AULA:
        raise HTTPException(status_code=409, detail=f"Esta aula ya tiene {MAX_PARTIDAS_POR_AULA} partidas. Borra alguna que ya no uses.")
    partida = Proposal(
        name=datos.name, classroom_id=aula.id, min_questions=datos.min_questions,
        num_options=datos.num_options, questions_per_round=datos.questions_per_round,
        seconds_per_question=datos.seconds_per_question,
    )
    db.add(partida)
    db.commit()
    db.refresh(partida)
    return partida


@router.get("/proposals/{proposal_id}")
def get_proposal(proposal_id: int, teacher: User = Depends(require_teacher), db: Session = Depends(get_db)):
    """Todo lo que el panel necesita de una partida: ajustes, áreas, equipos y recuentos."""
    partida = get_owned_proposal(proposal_id, teacher, db)
    areas = estado_de_areas(partida, db)

    propuestas = dict(
        db.query(QuestionProposal.team_id, func.count(QuestionProposal.id))
        .join(Team).filter(Team.proposal_id == partida.id)
        .group_by(QuestionProposal.team_id).all()
    )
    aprobadas = dict(
        db.query(QuestionProposal.team_id, func.count(QuestionProposal.id))
        .join(Team).filter(Team.proposal_id == partida.id, QuestionProposal.status == ProposalStatus.VALIDATED)
        .group_by(QuestionProposal.team_id).all()
    )
    rondas = dict(
        db.query(GameRound.team_id, func.count(GameRound.id))
        .filter(GameRound.proposal_id == partida.id, GameRound.finished_at.isnot(None))
        .group_by(GameRound.team_id).all()
    )
    return {
        "id": partida.id,
        "name": partida.name,
        "classroom_id": partida.classroom_id,
        "classroom_name": partida.classroom.name,
        "min_questions": partida.min_questions,
        "num_options": partida.num_options,
        "questions_per_round": partida.questions_per_round,
        "seconds_per_question": partida.seconds_per_question,
        "archived": partida.archived,
        "created_at": partida.created_at.date().isoformat() if partida.created_at else None,
        # Día en que se borrará sola; ninguno si está archivada o la purga está desactivada
        "purge_on": (lambda f: f.isoformat() if f else None)(
            None if partida.archived or not partida.created_at else fecha_de_purga(partida.created_at.date())
        ),
        "ready": partida_lista(areas),
        "areas": areas,
        "teams": [
            {
                "id": equipo.id,
                "name": equipo.name,
                "pin": equipo.access_pin,
                "proposed": propuestas.get(equipo.id, 0),
                "approved": aprobadas.get(equipo.id, 0),
                "rounds": rondas.get(equipo.id, 0),
            }
            for equipo in sorted(partida.teams, key=lambda e: e.id)
        ],
        "counts": _recuento_por_estado(partida.id, db),
    }


@router.put("/proposals/{proposal_id}", response_model=ProposalSchema)
def update_proposal(proposal_id: int, datos: ProposalUpdate, teacher: User = Depends(require_teacher), db: Session = Depends(get_db)):
    partida = get_owned_proposal(proposal_id, teacher, db)
    for campo, valor in datos.model_dump(exclude_none=True).items():
        setattr(partida, campo, valor)
    db.commit()
    db.refresh(partida)
    return partida


@router.delete("/proposals/{proposal_id}", status_code=204)
def delete_proposal(proposal_id: int, teacher: User = Depends(require_teacher), db: Session = Depends(get_db)):
    """Borra la partida con sus áreas, equipos, preguntas y rondas."""
    db.delete(get_owned_proposal(proposal_id, teacher, db))
    db.commit()


# ---------------- Áreas ---------------- #

@router.post("/areas", response_model=AreaSchema, status_code=201)
def create_area(datos: AreaCreate, teacher: User = Depends(require_teacher), db: Session = Depends(get_db)):
    partida = get_owned_proposal(datos.proposal_id, teacher, db)
    if len(partida.areas) >= MAX_AREAS_POR_PARTIDA:
        raise HTTPException(status_code=409, detail=f"Una partida admite como máximo {MAX_AREAS_POR_PARTIDA} áreas.")
    area = Area(name=datos.name, proposal_id=partida.id)
    db.add(area)
    db.commit()
    db.refresh(area)
    return area


@router.put("/areas/{area_id}", response_model=AreaSchema)
def rename_area(area_id: int, datos: AreaUpdate, teacher: User = Depends(require_teacher), db: Session = Depends(get_db)):
    area = get_owned_area(area_id, teacher, db)
    area.name = datos.name
    db.commit()
    db.refresh(area)
    return area


@router.delete("/areas/{area_id}", status_code=204)
def delete_area(area_id: int, teacher: User = Depends(require_teacher), db: Session = Depends(get_db)):
    """Borra el área con las preguntas que se hubieran escrito para ella."""
    db.delete(get_owned_area(area_id, teacher, db))
    db.commit()
