"""Tablero de los Cinco Mundos, modo asíncrono (docs/DISENO_JUEGO.md, 5.1-5.5).

Toda la lógica vive aquí, en el servidor: qué pregunta toca, si se acierta, cuánto se
avanza, las fichas de ayuda y cuándo termina. La pantalla solo enseña el estado."""
import json
import random
from datetime import datetime, timezone
from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.core.auth import require_teacher, require_team
from app.core.database import get_db
from app.domains.auth.models import User
from app.domains.classroom.models import Proposal
from app.domains.classroom.router import get_owned_proposal
from app.domains.quiz import brujula
from app.domains.quiz.models import Question
from app.domains.quiz.router import textos_de_opciones
from app.domains.team.models import Team
from .models import Board, BoardPiece, BoardTurn
from .reglas import SEGUIDAS_PARA_FICHA, bien_calibrada, construir_camino
from .schemas import BoardAnswerIn, BoardHelpIn, BoardIn
from . import especiales

router = APIRouter(tags=["tablero"])


def _ahora() -> datetime:
    return datetime.now(timezone.utc)


def _casillas(tablero: Board) -> List[dict]:
    return json.loads(tablero.cells_json)


def tablero_de(partida: Proposal) -> Optional[Board]:
    return partida.boards[0] if partida.boards else None


def ficha_de(tablero: Board, equipo: Team, db: Session) -> BoardPiece:
    """La ficha del equipo; los equipos añadidos después de crear el tablero salen de la salida."""
    ficha = next((f for f in tablero.pieces if f.team_id == equipo.id), None)
    if ficha is None:
        ficha = BoardPiece(board_id=tablero.id, team_id=equipo.id, position=0, turns_session=tablero.session)
        tablero.pieces.append(ficha)
        db.flush()
    return ficha


def _fichas(tablero: Board, db: Session) -> List[BoardPiece]:
    """Una ficha por cada equipo de la partida, en orden de creación del equipo."""
    # Solo flush: quien llama decide cuándo guardar
    return [ficha_de(tablero, e, db) for e in sorted(tablero.proposal.teams, key=lambda e: e.id)]


def _turnos_libres(tablero: Board, ficha: BoardPiece) -> int:
    if tablero.finished_at is not None or ficha.position >= tablero.length:
        return 0
    usados = ficha.session_turns if ficha.turns_session == tablero.session else 0
    libres = tablero.turns_per_session - usados
    if tablero.mode == "coop":
        libres = min(libres, tablero.turn_limit - ficha.total_turns)
    return max(0, libres)


def _turno_abierto(tablero: Board, team_id: int) -> Optional[BoardTurn]:
    """Turno sin responder, o respondido con la casilla de Ayuda o de Duelo aún por decidir."""
    return next((t for t in reversed(tablero.turns)
                 if t.team_id == team_id and (t.answered_at is None or t.help_pending or t.duel_pending)), None)


def _por_detras(tablero: Board, ficha: BoardPiece, db: Session) -> List[BoardPiece]:
    return [f for f in _fichas(tablero, db) if f.position < ficha.position]


def _autor(pregunta: Question) -> Optional[str]:
    origen = pregunta.origin_proposal
    return origen.team.name if origen is not None and origen.team is not None else None


def pregunta_publica(q: Question) -> dict:
    """La pregunta sin la respuesta correcta: así sale del servidor antes de responder."""
    return {
        "text": q.text,
        "options": textos_de_opciones(q.options_json),
        "area": q.area.name if q.area else "",
        "area_id": q.area_id,
        "author": _autor(q),
    }


def _turno_publico(tablero: Board, turno: BoardTurn, ficha: BoardPiece, db: Session) -> dict:
    """El turno tal como lo ve el equipo: la pregunta va sin la respuesta correcta."""
    datos = {
        "id": turno.id,
        "answered": turno.answered_at is not None,
        "start_position": turno.start_position,
        "start_cell": _casillas(tablero)[min(turno.start_position, tablero.length)]["type"],
        "question": pregunta_publica(turno.question),
        "help_pending": turno.help_pending,
        "duel_pending": turno.duel_pending,
    }
    if turno.help_pending:
        datos["behind"] = [{"team_id": f.team_id, "team_name": f.team.name, "position": f.position} for f in _por_detras(tablero, ficha, db)]
    if turno.duel_pending:
        datos["rivals"] = [{"team_id": f.team_id, "team_name": f.team.name, "position": f.position} for f in rivales(tablero, ficha, db)]
    return datos


def rivales(tablero: Board, ficha: BoardPiece, db: Session) -> List[BoardPiece]:
    """Equipos a los que se puede retar en un Duelo: los demás que aún no han llegado a la meta."""
    return [f for f in _fichas(tablero, db) if f.team_id != ficha.team_id and f.position < tablero.length]


def _estado(tablero: Board, db: Session, equipo: Optional[Team] = None) -> dict:
    areas = {a.id: a.name for a in tablero.proposal.areas}
    fichas = _fichas(tablero, db)
    ganador = next((f.team.name for f in fichas if f.team_id == tablero.winner_team_id), None)
    estado = {
        "id": tablero.id,
        "mode": tablero.mode,
        "length": tablero.length,
        "advance": tablero.advance,
        "turns_per_session": tablero.turns_per_session,
        "turn_limit": tablero.turn_limit,
        "session": tablero.session,
        "cells": [{**c, "area": areas.get(c.get("area_id"))} if c["type"] == "area" else c for c in _casillas(tablero)],
        "pieces": [
            {
                "team_id": f.team_id,
                "team_name": f.team.name,
                "position": f.position,
                "total_turns": f.total_turns,
                "turns_left": _turnos_libres(tablero, f),
                "help_tokens": f.help_tokens,
                "arrived": f.arrived_at is not None,
            }
            for f in fichas
        ],
        "finished": tablero.finished_at is not None,
        "result": tablero.result,
        "winner": ganador,
    }
    if equipo is not None:
        ficha = ficha_de(tablero, equipo, db)
        abierto = _turno_abierto(tablero, equipo.id)
        estado["me"] = {
            "team_id": equipo.id,
            "position": ficha.position,
            "turns_left": _turnos_libres(tablero, ficha),
            "help_tokens": ficha.help_tokens,
            "streak": ficha.streak,
            "turn": _turno_publico(tablero, abierto, ficha, db) if abierto else None,
            **especiales.estado_equipo(tablero, equipo, ficha),
        }
    else:
        estado["teacher"] = especiales.estado_docente(tablero)
    return estado


def guardar_estado(tablero: Board, db: Session, equipo: Optional[Team] = None) -> dict:
    """Estado para devolver, guardando las fichas que se hayan creado al calcularlo."""
    estado = _estado(tablero, db, equipo)
    db.commit()
    return estado


def _elegir_pregunta(tablero: Board, equipo: Team, ficha: BoardPiece, db: Session) -> Question:
    """Pregunta del área de la casilla, escrita por otro equipo y, si se puede, sin repetir.

    Si no hay de esa área (o la casilla es la salida o una especial), vale de cualquier
    área; las propias solo si no queda otra."""
    todas = db.query(Question).filter(Question.proposal_id == tablero.proposal_id).all()
    if not todas:
        raise HTTPException(status_code=409, detail="Todavía no hay preguntas aprobadas para jugar.")
    casilla = _casillas(tablero)[min(ficha.position, tablero.length)]
    area = casilla.get("area_id") if casilla["type"] == "area" else None
    usadas = {t.question_id for t in tablero.turns if t.team_id == equipo.id}

    def ajena(q):
        return not (q.origin_proposal and q.origin_proposal.team_id == equipo.id)

    for filtro in (
        lambda q: q.area_id == area and ajena(q) and q.id not in usadas,
        lambda q: q.area_id == area and ajena(q),
        lambda q: ajena(q) and q.id not in usadas,
        ajena,
        lambda q: True,
    ):
        candidatas = [q for q in todas if filtro(q)]
        if candidatas:
            return random.choice(candidatas)
    return random.choice(todas)   # no se llega aquí: el último filtro acepta todas


def anotar_calibracion(ficha: BoardPiece, confianza: Optional[str], acierto: Optional[bool]) -> bool:
    """Fichas de ayuda: una cada 3 respuestas bien calibradas seguidas. Devuelve si se ganó una."""
    if not bien_calibrada(confianza, acierto):
        ficha.streak = 0
        return False
    ficha.streak += 1
    if ficha.streak >= SEGUIDAS_PARA_FICHA:
        ficha.help_tokens += 1
        ficha.streak = 0
        return True
    return False


def llegar(tablero: Board, ficha: BoardPiece, casillas: int) -> int:
    """Avanza la ficha sin pasarse de la meta. Devuelve lo que ha avanzado de verdad."""
    antes = ficha.position
    ficha.position = min(tablero.length, ficha.position + casillas)
    if ficha.position >= tablero.length and ficha.arrived_at is None:
        ficha.arrived_at = _ahora()
    return ficha.position - antes


def comprobar_final(tablero: Board, db: Session) -> None:
    if tablero.finished_at is not None:
        return
    fichas = _fichas(tablero, db)
    if not fichas:
        return
    en_meta = [f for f in fichas if f.position >= tablero.length]
    if tablero.mode == "race":
        if en_meta:
            primera = min(en_meta, key=lambda f: f.arrived_at or _ahora())
            tablero.finished_at, tablero.result, tablero.winner_team_id = _ahora(), "winner", primera.team_id
    elif len(en_meta) == len(fichas):
        tablero.finished_at, tablero.result = _ahora(), "won"
    elif all(f.position >= tablero.length or f.total_turns >= tablero.turn_limit for f in fichas):
        tablero.finished_at, tablero.result = _ahora(), "lost"


def tablero_del_equipo(equipo: Team) -> Board:
    tablero = tablero_de(equipo.proposal)
    if tablero is None:
        raise HTTPException(status_code=404, detail="Esta partida no tiene tablero.")
    return tablero


# ================= EQUIPO ================= #

@router.get("/game/board")
def board_for_team(team: Team = Depends(require_team), db: Session = Depends(get_db)):
    tablero = tablero_de(team.proposal)
    estado = _estado(tablero, db, team) if tablero else None
    db.commit()   # por si se acaba de crear la ficha de un equipo nuevo
    return {"board": estado}


@router.post("/game/board/turn")
def start_turn(team: Team = Depends(require_team), db: Session = Depends(get_db)):
    """Empieza un turno (o devuelve el que el equipo tenga a medias)."""
    tablero = tablero_del_equipo(team)
    if _turno_abierto(tablero, team.id) is None:
        if tablero.finished_at is not None:
            raise HTTPException(status_code=409, detail="El tablero ya ha terminado.")
        if especiales.hay_pendiente(tablero, team):
            raise HTTPException(status_code=409, detail="Antes de jugar otro turno, terminad lo que tenéis pendiente.")
        ficha = ficha_de(tablero, team, db)
        if _turnos_libres(tablero, ficha) <= 0:
            raise HTTPException(status_code=409, detail="No os quedan turnos en esta sesión.")
        pregunta = _elegir_pregunta(tablero, team, ficha, db)
        if ficha.turns_session != tablero.session:
            ficha.turns_session, ficha.session_turns = tablero.session, 0
        # El turno se gasta al empezar: recargar no da turnos de más
        ficha.session_turns += 1
        ficha.total_turns += 1
        tablero.turns.append(BoardTurn(team_id=team.id, question_id=pregunta.id, session=tablero.session,
                                       start_position=ficha.position, started_at=_ahora()))
        db.commit()
    db.refresh(tablero)
    return {"board": guardar_estado(tablero, db, team)}


@router.post("/game/board/turn/answer")
def answer_turn(datos: BoardAnswerIn, team: Team = Depends(require_team), db: Session = Depends(get_db)):
    tablero = tablero_del_equipo(team)
    turno = next((t for t in tablero.turns if t.id == datos.turn_id and t.team_id == team.id), None)
    if turno is None:
        raise HTTPException(status_code=404, detail="Turno no encontrado.")
    if turno.answered_at is not None:
        raise HTTPException(status_code=409, detail="Ese turno ya estaba respondido.")
    pregunta = turno.question
    if datos.selected_index >= len(textos_de_opciones(pregunta.options_json)):
        raise HTTPException(status_code=422, detail="Esa opción no existe en la pregunta.")

    ficha = ficha_de(tablero, team, db)
    turno.selected_index = datos.selected_index
    turno.correct = datos.selected_index == pregunta.correct_option_index
    turno.confidence = datos.confidence
    turno.answered_at = _ahora()
    # El avance no depende del semáforo: la seguridad no se usa para correr más
    if turno.correct and tablero.finished_at is None:
        turno.advanced = llegar(tablero, ficha, tablero.advance)
    ficha_nueva = anotar_calibracion(ficha, turno.confidence, turno.correct)
    comprobar_final(tablero, db)
    casilla = _casillas(tablero)[ficha.position]
    sigue = turno.advanced and tablero.finished_at is None
    if sigue and casilla["type"] == "help" and ficha.help_tokens > 0 and _por_detras(tablero, ficha, db):
        turno.help_pending = True
    elif sigue and casilla["type"] == "duel" and rivales(tablero, ficha, db):
        turno.duel_pending = True
    elif sigue and casilla["type"] == "explain":
        especiales.abrir_explicacion(tablero, team, db)
    # Rebote: lo que falla un equipo que juega desde una casilla de Rebote, otro lo puede coger
    if not turno.correct and _casillas(tablero)[min(turno.start_position, tablero.length)]["type"] == "rebound":
        especiales.abrir_rebote(tablero, turno)
    db.commit()
    db.refresh(tablero)
    return {
        "correct": turno.correct,
        "correct_option_index": pregunta.correct_option_index,
        "explanation": pregunta.explanation,
        "confidence": turno.confidence,
        "compass_points": brujula.puntos(turno.confidence, turno.correct),
        "advanced": turno.advanced,
        "landed": casilla["type"],
        "help_token_earned": ficha_nueva,
        "board": guardar_estado(tablero, db, team),
    }


@router.post("/game/board/help")
def give_help(datos: BoardHelpIn, team: Team = Depends(require_team), db: Session = Depends(get_db)):
    """Casilla de Ayuda: regalar una ficha a un equipo que va por detrás (los dos avanzan 1) o seguir."""
    tablero = tablero_del_equipo(team)
    turno = next((t for t in tablero.turns if t.id == datos.turn_id and t.team_id == team.id), None)
    if turno is None or not turno.help_pending:
        raise HTTPException(status_code=409, detail="No hay ninguna ayuda pendiente.")
    ficha = ficha_de(tablero, team, db)
    if datos.team_id is not None:
        destino = next((f for f in _por_detras(tablero, ficha, db) if f.team_id == datos.team_id), None)
        if destino is None:
            raise HTTPException(status_code=422, detail="Solo se puede ayudar a un equipo que vaya por detrás.")
        if ficha.help_tokens <= 0:
            raise HTTPException(status_code=409, detail="No os quedan fichas de ayuda.")
        ficha.help_tokens -= 1
        llegar(tablero, destino, 1)
        llegar(tablero, ficha, 1)
        turno.help_to_team_id = destino.team_id
        comprobar_final(tablero, db)
    turno.help_pending = False
    db.commit()
    db.refresh(tablero)
    return {"board": guardar_estado(tablero, db, team)}


# ================= DOCENTE ================= #

@router.get("/teacher/proposals/{proposal_id}/board")
def teacher_board(proposal_id: int, teacher: User = Depends(require_teacher), db: Session = Depends(get_db)):
    tablero = tablero_de(get_owned_proposal(proposal_id, teacher, db))
    estado = _estado(tablero, db) if tablero else None
    db.commit()
    return {"board": estado}


@router.post("/teacher/proposals/{proposal_id}/board", status_code=201)
def create_board(proposal_id: int, datos: BoardIn, teacher: User = Depends(require_teacher), db: Session = Depends(get_db)):
    partida = get_owned_proposal(proposal_id, teacher, db)
    if tablero_de(partida) is not None:
        raise HTTPException(status_code=409, detail="Esta partida ya tiene tablero. Bórralo antes de crear otro.")
    if not partida.areas:
        raise HTTPException(status_code=409, detail="Crea antes las áreas de la partida: el camino se pinta con ellas.")
    tablero = Board(
        proposal_id=partida.id, mode=datos.mode, length=datos.length, advance=datos.advance,
        turns_per_session=datos.turns_per_session, turn_limit=datos.turn_limit, session=1,
        cells_json=json.dumps(construir_camino(datos.length, [a.id for a in sorted(partida.areas, key=lambda a: a.id)])),
        created_at=_ahora(),
    )
    db.add(tablero)
    db.commit()
    db.refresh(tablero)
    return {"board": guardar_estado(tablero, db)}


@router.post("/teacher/proposals/{proposal_id}/board/session")
def new_session(proposal_id: int, teacher: User = Depends(require_teacher), db: Session = Depends(get_db)):
    """Nueva sesión: cada equipo recupera sus turnos de sesión."""
    tablero = tablero_de(get_owned_proposal(proposal_id, teacher, db))
    if tablero is None:
        raise HTTPException(status_code=404, detail="Esta partida no tiene tablero.")
    especiales.caducar_duelos(tablero, db)
    tablero.session += 1
    comprobar_final(tablero, db)
    db.commit()
    db.refresh(tablero)
    return {"board": guardar_estado(tablero, db)}


@router.delete("/teacher/proposals/{proposal_id}/board", status_code=204)
def delete_board(proposal_id: int, teacher: User = Depends(require_teacher), db: Session = Depends(get_db)):
    tablero = tablero_de(get_owned_proposal(proposal_id, teacher, db))
    if tablero is None:
        raise HTTPException(status_code=404, detail="Esta partida no tiene tablero.")
    db.delete(tablero)
    db.commit()
