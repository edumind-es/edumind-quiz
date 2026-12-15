"""Casillas de Duelo, Rebote y Explica del tablero asíncrono (docs/DISENO_JUEGO.md, 5.4-5.5).

Las funciones de estado las usa router.py; las rutas de este fichero las registra main.py.
Las ayudas comunes (avanzar, fichas, estado) viven en router.py y se piden al usarlas
para no crear una importación circular."""
import random
from datetime import datetime, timezone
from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.core.auth import require_teacher, require_team
from app.core.database import get_db
from app.domains.auth.models import User
from app.domains.classroom.router import get_owned_proposal
from app.domains.quiz import brujula
from app.domains.quiz.models import Question
from app.domains.quiz.router import textos_de_opciones
from app.domains.team.models import Team
from .models import Board, BoardDuel, BoardExplain, BoardPiece, BoardRebound, BoardTurn
from .schemas import BoardDuelAnswerIn, BoardDuelIn, BoardExplainIn, BoardReboundAnswerIn, ExplainReviewIn, RespuestaIn

rutas = APIRouter(tags=["tablero"])

# Duelos ya resueltos que se enseñan al equipo (los más recientes)
DUELOS_RECIENTES = 3


def _r():
    from . import router
    return router


def _ahora() -> datetime:
    return datetime.now(timezone.utc)


def _autor_id(q: Question) -> Optional[int]:
    return q.origin_proposal.team_id if q.origin_proposal is not None else None


def _nombre(tablero: Board, team_id: Optional[int]) -> str:
    equipo = next((e for e in tablero.proposal.teams if e.id == team_id), None)
    return equipo.name if equipo else "—"


# ---------- Estado ---------- #

def _duelo_por_responder(tablero: Board, team_id: int) -> Optional[BoardDuel]:
    for d in tablero.duels:
        if d.status != "open":
            continue
        if d.challenger_team_id == team_id and d.challenger_index is None:
            return d
        if d.rival_team_id == team_id and d.rival_index is None:
            return d
    return None


def _rebote_cogido(tablero: Board, team_id: int) -> Optional[BoardRebound]:
    return next((r for r in tablero.rebounds if r.taken_by_team_id == team_id and r.answered_at is None), None)


def _explicacion_por_escribir(tablero: Board, team_id: int) -> Optional[BoardExplain]:
    return next((e for e in tablero.explains if e.team_id == team_id and e.status == "writing"), None)


def _rebotes_libres(tablero: Board, team_id: int) -> List[BoardRebound]:
    """Rebotes que puede coger el equipo: de otro equipo y de una pregunta que no escribió él."""
    return [r for r in tablero.rebounds
            if r.taken_by_team_id is None and r.from_team_id != team_id and _autor_id(r.question) != team_id]


def _puede_coger_rebote(tablero: Board, ficha: BoardPiece) -> bool:
    """Un rebote por sesión y equipo, mientras la ficha no esté en la meta ni el tablero acabado."""
    if tablero.finished_at is not None or ficha.position >= tablero.length:
        return False
    ya = any(r.taken_by_team_id == ficha.team_id and r.taken_session == tablero.session for r in tablero.rebounds)
    return not ya and bool(_rebotes_libres(tablero, ficha.team_id))


def hay_pendiente(tablero: Board, equipo: Team) -> bool:
    """Lo que hay que terminar antes de empezar otro turno."""
    return bool(_duelo_por_responder(tablero, equipo.id) or _rebote_cogido(tablero, equipo.id)
                or _explicacion_por_escribir(tablero, equipo.id))


def _duelo_publico(tablero: Board, d: BoardDuel, team_id: int) -> dict:
    reta = d.challenger_team_id == team_id
    return {
        "id": d.id,
        "role": "challenger" if reta else "rival",
        "opponent": _nombre(tablero, d.rival_team_id if reta else d.challenger_team_id),
        "question": _r().pregunta_publica(d.question),
    }


def _duelo_resultado(tablero: Board, d: BoardDuel, team_id: int) -> dict:
    reta = d.challenger_team_id == team_id
    return {
        "id": d.id,
        "status": d.status,
        "role": "challenger" if reta else "rival",
        "opponent": _nombre(tablero, d.rival_team_id if reta else d.challenger_team_id),
        "mine": d.challenger_correct if reta else d.rival_correct,
        "theirs": d.rival_correct if reta else d.challenger_correct,
    }


def estado_equipo(tablero: Board, equipo: Team, ficha: BoardPiece) -> dict:
    """Lo que el equipo tiene pendiente o puede hacer en las casillas especiales."""
    duelo = _duelo_por_responder(tablero, equipo.id)
    rebote = _rebote_cogido(tablero, equipo.id)
    explicacion = _explicacion_por_escribir(tablero, equipo.id)
    esperando = [d for d in tablero.duels if d.status == "open" and d.challenger_team_id == equipo.id and d.challenger_index is not None]
    resueltos = [d for d in tablero.duels if d.status != "open" and equipo.id in (d.challenger_team_id, d.rival_team_id)]
    q = explicacion.question if explicacion else None
    return {
        "duel": _duelo_publico(tablero, duelo, equipo.id) if duelo else None,
        "duels_waiting": [_nombre(tablero, d.rival_team_id) for d in esperando],
        "duels_recent": [_duelo_resultado(tablero, d, equipo.id) for d in resueltos[-DUELOS_RECIENTES:][::-1]],
        "rebound": {"id": rebote.id, "from": _nombre(tablero, rebote.from_team_id), "question": _r().pregunta_publica(rebote.question)} if rebote else None,
        "rebounds_available": len(_rebotes_libres(tablero, equipo.id)),
        "can_take_rebound": rebote is None and _puede_coger_rebote(tablero, ficha),
        # La pregunta es del propio equipo: la conoce y puede ver cuál es la correcta
        "explain": {
            "id": explicacion.id,
            "question": {"text": q.text, "options": textos_de_opciones(q.options_json), "correct_option_index": q.correct_option_index},
        } if explicacion else None,
        "explains": [{"id": e.id, "status": e.status, "question": e.question.text}
                     for e in tablero.explains if e.team_id == equipo.id and e.status in ("pending", "accepted", "rejected")][-3:][::-1],
    }


def estado_docente(tablero: Board) -> dict:
    return {
        "explains_pending": [
            {
                "id": e.id,
                "team_name": _nombre(tablero, e.team_id),
                "question": e.question.text,
                "correct": textos_de_opciones(e.question.options_json)[e.question.correct_option_index],
                "text": e.text,
            }
            for e in tablero.explains if e.status == "pending"
        ],
        "duels_open": sum(1 for d in tablero.duels if d.status == "open"),
        "rebounds_waiting": sum(1 for r in tablero.rebounds if r.taken_by_team_id is None),
    }


# ---------- Lo que abren las casillas al caer en ellas ---------- #

def abrir_explicacion(tablero: Board, equipo: Team, db: Session) -> None:
    """Explica: una pregunta aprobada del propio equipo (si no tiene, la casilla no hace nada)."""
    propias = [q for q in db.query(Question).filter(Question.proposal_id == tablero.proposal_id).all() if _autor_id(q) == equipo.id]
    if not propias:
        return
    explicadas = {e.question_id for e in tablero.explains if e.team_id == equipo.id}
    nuevas = [q for q in propias if q.id not in explicadas] or propias
    tablero.explains.append(BoardExplain(team_id=equipo.id, question_id=random.choice(nuevas).id, status="writing", created_at=_ahora()))


def abrir_rebote(tablero: Board, turno: BoardTurn) -> None:
    tablero.rebounds.append(BoardRebound(question_id=turno.question_id, from_team_id=turno.team_id, created_at=_ahora()))


def _pregunta_de_duelo(tablero: Board, reta: int, retado: int, db: Session) -> Question:
    """La misma pregunta para los dos: escrita por un tercero y, si se puede, nueva para ambos."""
    todas = db.query(Question).filter(Question.proposal_id == tablero.proposal_id).all()
    vistas = {t.question_id for t in tablero.turns if t.team_id in (reta, retado)}
    for filtro in (
        lambda q: _autor_id(q) not in (reta, retado) and q.id not in vistas,
        lambda q: _autor_id(q) not in (reta, retado),
        lambda q: _autor_id(q) != reta,
        lambda q: True,
    ):
        candidatas = [q for q in todas if filtro(q)]
        if candidatas:
            return random.choice(candidatas)
    raise HTTPException(status_code=409, detail="No hay preguntas para el duelo.")


def caducar_duelos(tablero: Board, db: Session) -> None:
    """Al marcar una sesión nueva, los duelos sin responder caducan y el retador avanza 1."""
    r = _r()
    for d in tablero.duels:
        if d.status != "open":
            continue
        d.status, d.resolved_at = "expired", _ahora()
        if tablero.finished_at is None:
            r.llegar(tablero, r.ficha_de(tablero, d.challenger, db), 1)


def _resolver_duelo(tablero: Board, d: BoardDuel, db: Session) -> None:
    """Respondido por los dos: cada uno que acierte avanza 1."""
    r = _r()
    d.status, d.resolved_at = "done", _ahora()
    if tablero.finished_at is not None:
        return
    for equipo, acierto in ((d.challenger, d.challenger_correct), (d.rival, d.rival_correct)):
        if acierto:
            r.llegar(tablero, r.ficha_de(tablero, equipo, db), 1)
    r.comprobar_final(tablero, db)


def _corregir(q: Question, datos: RespuestaIn) -> bool:
    if datos.selected_index >= len(textos_de_opciones(q.options_json)):
        raise HTTPException(status_code=422, detail="Esa opción no existe en la pregunta.")
    return datos.selected_index == q.correct_option_index


# ---------- Rutas del equipo ---------- #

@rutas.post("/game/board/duel")
def choose_rival(datos: BoardDuelIn, team: Team = Depends(require_team), db: Session = Depends(get_db)):
    """Casilla de Duelo: retar a otro equipo o seguir sin retar."""
    r = _r()
    tablero = r.tablero_del_equipo(team)
    turno = next((t for t in tablero.turns if t.id == datos.turn_id and t.team_id == team.id), None)
    if turno is None or not turno.duel_pending:
        raise HTTPException(status_code=409, detail="No hay ningún duelo por decidir.")
    if datos.team_id is not None:
        ficha = r.ficha_de(tablero, team, db)
        rival = next((f for f in r.rivales(tablero, ficha, db) if f.team_id == datos.team_id), None)
        if rival is None:
            raise HTTPException(status_code=422, detail="Solo se puede retar a otro equipo que no haya llegado a la meta.")
        pregunta = _pregunta_de_duelo(tablero, team.id, rival.team_id, db)
        tablero.duels.append(BoardDuel(session=tablero.session, challenger_team_id=team.id, rival_team_id=rival.team_id,
                                       question_id=pregunta.id, status="open", created_at=_ahora()))
    turno.duel_pending = False
    db.commit()
    db.refresh(tablero)
    return {"board": r.guardar_estado(tablero, db, team)}


@rutas.post("/game/board/duel/answer")
def answer_duel(datos: BoardDuelAnswerIn, team: Team = Depends(require_team), db: Session = Depends(get_db)):
    """Respuesta al duelo. El retador no ve la correcta hasta que responde el retado."""
    r = _r()
    tablero = r.tablero_del_equipo(team)
    d = _duelo_por_responder(tablero, team.id)
    if d is None or d.id != datos.duel_id:
        raise HTTPException(status_code=409, detail="No tenéis ese duelo por responder.")
    acierto = _corregir(d.question, datos)
    if d.challenger_team_id == team.id:
        d.challenger_index, d.challenger_confidence, d.challenger_correct = datos.selected_index, datos.confidence, acierto
    else:
        d.rival_index, d.rival_confidence, d.rival_correct = datos.selected_index, datos.confidence, acierto
    ficha_nueva = r.anotar_calibracion(r.ficha_de(tablero, team, db), datos.confidence, acierto)
    resuelto = d.challenger_index is not None and d.rival_index is not None
    if resuelto:
        _resolver_duelo(tablero, d, db)
    db.commit()
    db.refresh(tablero)
    respuesta = {"resolved": resuelto, "help_token_earned": ficha_nueva, "confidence": datos.confidence}
    if resuelto:
        respuesta.update({
            "correct": acierto,
            "correct_option_index": d.question.correct_option_index,
            "explanation": d.question.explanation,
            "compass_points": brujula.puntos(datos.confidence, acierto),
            "result": _duelo_resultado(tablero, d, team.id),
        })
    respuesta["board"] = r.guardar_estado(tablero, db, team)
    return respuesta


@rutas.post("/game/board/rebound/take")
def take_rebound(team: Team = Depends(require_team), db: Session = Depends(get_db)):
    """Coger de la bandeja el rebote más antiguo. No gasta turno; uno por sesión."""
    r = _r()
    tablero = r.tablero_del_equipo(team)
    if _rebote_cogido(tablero, team.id) is None:
        ficha = r.ficha_de(tablero, team, db)
        if not _puede_coger_rebote(tablero, ficha):
            raise HTTPException(status_code=409, detail="Ahora no podéis coger ningún rebote.")
        rebote = _rebotes_libres(tablero, team.id)[0]
        rebote.taken_by_team_id, rebote.taken_session, rebote.taken_at = team.id, tablero.session, _ahora()
        db.commit()
        db.refresh(tablero)
    return {"board": r.guardar_estado(tablero, db, team)}


@rutas.post("/game/board/rebound/answer")
def answer_rebound(datos: BoardReboundAnswerIn, team: Team = Depends(require_team), db: Session = Depends(get_db)):
    r = _r()
    tablero = r.tablero_del_equipo(team)
    rebote = _rebote_cogido(tablero, team.id)
    if rebote is None or rebote.id != datos.rebound_id:
        raise HTTPException(status_code=409, detail="No tenéis ese rebote por responder.")
    acierto = _corregir(rebote.question, datos)
    rebote.selected_index, rebote.confidence, rebote.correct, rebote.answered_at = datos.selected_index, datos.confidence, acierto, _ahora()
    ficha = r.ficha_de(tablero, team, db)
    ficha_nueva = r.anotar_calibracion(ficha, datos.confidence, acierto)
    avance = r.llegar(tablero, ficha, 1) if acierto and tablero.finished_at is None else 0
    r.comprobar_final(tablero, db)
    db.commit()
    db.refresh(tablero)
    return {
        "correct": acierto,
        "correct_option_index": rebote.question.correct_option_index,
        "explanation": rebote.question.explanation,
        "confidence": datos.confidence,
        "compass_points": brujula.puntos(datos.confidence, acierto),
        "advanced": avance,
        "help_token_earned": ficha_nueva,
        "board": r.guardar_estado(tablero, db, team),
    }


@rutas.post("/game/board/explain")
def write_explanation(datos: BoardExplainIn, team: Team = Depends(require_team), db: Session = Depends(get_db)):
    """Casilla de Explica: enviar la explicación al docente o dejarlo esta vez."""
    r = _r()
    tablero = r.tablero_del_equipo(team)
    e = _explicacion_por_escribir(tablero, team.id)
    if e is None or e.id != datos.explain_id:
        raise HTTPException(status_code=409, detail="No tenéis ninguna explicación por escribir.")
    if datos.text is None:
        e.status = "skipped"
    else:
        e.text, e.status, e.written_at = datos.text, "pending", _ahora()
    db.commit()
    db.refresh(tablero)
    return {"board": r.guardar_estado(tablero, db, team)}


# ---------- Ruta del docente ---------- #

@rutas.post("/teacher/proposals/{proposal_id}/board/explains/{explain_id}")
def review_explanation(proposal_id: int, explain_id: int, datos: ExplainReviewIn,
                       teacher: User = Depends(require_teacher), db: Session = Depends(get_db)):
    """Dar por buena una explicación (el equipo avanza 1) o no (no pasa nada: nunca se resta)."""
    r = _r()
    tablero = r.tablero_de(get_owned_proposal(proposal_id, teacher, db))
    e = next((x for x in tablero.explains if x.id == explain_id), None) if tablero else None
    if e is None:
        raise HTTPException(status_code=404, detail="Explicación no encontrada.")
    if e.status != "pending":
        raise HTTPException(status_code=409, detail="Esa explicación ya estaba revisada.")
    e.status, e.reviewed_at = ("accepted" if datos.accept else "rejected"), _ahora()
    if datos.accept and tablero.finished_at is None:
        r.llegar(tablero, r.ficha_de(tablero, e.team, db), 1)
        r.comprobar_final(tablero, db)
    db.commit()
    db.refresh(tablero)
    return {"board": r.guardar_estado(tablero, db)}
