"""Preguntas propuestas por los equipos, revisión del docente y partida por rondas."""
import json
import random
from datetime import datetime, timedelta, timezone
from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.core.auth import require_teacher, require_team
from app.core.database import get_db
from app.domains.auth.models import User
from app.domains.classroom.models import Area, Classroom, Proposal
from app.domains.classroom.router import estado_de_areas, get_owned_proposal, partida_lista
from app.domains.team.models import Team
from .models import GameRound, ProposalStatus, Question, QuestionHistory, QuestionProposal, RoundQuestion
from .schemas import AnswerIn, QuestionIn, RatingIn, ReviewIn, WildcardIn
from . import brujula

# Sin prefix="/api": main.py ya monta todos los routers bajo /api.
router = APIRouter(tags=["quiz"])

MAX_PROPUESTAS_POR_EQUIPO = 200
# Margen para la red: una respuesta enviada al acabarse el tiempo llega un poco después
MARGEN_TIEMPO = timedelta(seconds=5)


def _ahora() -> datetime:
    return datetime.now(timezone.utc)


def textos_de_opciones(options_json: str) -> List[str]:
    """Devuelve solo los textos de las opciones guardadas.

    Se guardan como lista de textos. Las filas anteriores a la 0.2.1 guardaban
    objetos {texto, correcta}: aquí se descarta `correcta` para que la
    respuesta no salga nunca del servidor por esta vía."""
    try:
        opciones = json.loads(options_json or "[]")
    except ValueError:
        return []
    if not isinstance(opciones, list):
        return []
    return [str(o.get("texto", "")) if isinstance(o, dict) else str(o) for o in opciones]


def _propuesta_publica(p: QuestionProposal, con_equipo: bool = False) -> dict:
    """Una propuesta tal como la ven su equipo y su docente (incluye la respuesta correcta)."""
    datos = {
        "id": p.id,
        "area_id": p.area_id,
        "area_name": p.area.name if p.area else None,
        "question_text": p.question_text,
        "options": textos_de_opciones(p.options_json),
        "correct_option_index": p.correct_option_index,
        "explanation": p.explanation,
        "hint": p.hint,
        "status": getattr(p.status, "value", p.status),
        "teacher_feedback": p.teacher_feedback,
        "history": [
            {"status": h.status_changed_to, "comment": h.comment, "timestamp": h.timestamp.isoformat() if h.timestamp else None}
            for h in sorted(p.history, key=lambda h: h.id)
        ],
    }
    if con_equipo:
        datos["team_id"] = p.team_id
        datos["team_name"] = p.team.name if p.team else None
    return datos


def _anotar(db: Session, propuesta: QuestionProposal, estado: ProposalStatus, comentario: Optional[str] = None) -> None:
    db.add(QuestionHistory(question_proposal_id=propuesta.id, status_changed_to=estado.value, comment=comentario, timestamp=_ahora()))


# ================= EQUIPO: panel y propuestas ================= #

def _validar_pregunta(datos: QuestionIn, team: Team, db: Session) -> None:
    partida = team.proposal
    area = db.query(Area).filter(Area.id == datos.area_id, Area.proposal_id == partida.id).first()
    if not area:
        raise HTTPException(status_code=404, detail="Área no encontrada")
    if len(datos.options) != partida.num_options:
        raise HTTPException(status_code=422, detail=f"En esta partida cada pregunta lleva {partida.num_options} opciones.")
    if len({o.casefold() for o in datos.options}) != len(datos.options):
        raise HTTPException(status_code=422, detail="Hay dos opciones iguales. Cada opción debe ser distinta.")
    if datos.correct_option_index >= len(datos.options):
        raise HTTPException(status_code=422, detail="La opción correcta no existe entre las opciones")


@router.get("/student/panel")
def student_panel(team: Team = Depends(require_team), db: Session = Depends(get_db)):
    """Lo que necesita la pantalla del equipo: partida, áreas con su avance y si ya se puede jugar."""
    partida = team.proposal
    areas = estado_de_areas(partida, db)
    propias = {}
    for p in team.proposals_submitted:
        if getattr(p.status, "value", p.status) == ProposalStatus.VALIDATED.value:
            propias[p.area_id] = propias.get(p.area_id, 0) + 1
    for area in areas:
        area["own_approved"] = propias.get(area["id"], 0)
    return {
        "team": {"id": team.id, "name": team.name},
        "game": {
            "id": partida.id,
            "name": partida.name,
            "num_options": partida.num_options,
            "min_questions": partida.min_questions,
            "questions_per_round": partida.questions_per_round,
            "seconds_per_question": partida.seconds_per_question,
            "ready": partida_lista(areas),
            "has_board": bool(partida.boards),
        },
        "areas": areas,
    }


@router.get("/student/proposals")
def my_proposals(team: Team = Depends(require_team)):
    return [_propuesta_publica(p) for p in sorted(team.proposals_submitted, key=lambda p: -p.id)]


@router.post("/student/proposals", status_code=201)
def submit_proposal(datos: QuestionIn, team: Team = Depends(require_team), db: Session = Depends(get_db)):
    if len(team.proposals_submitted) >= MAX_PROPUESTAS_POR_EQUIPO:
        raise HTTPException(status_code=409, detail="Habéis llegado al máximo de preguntas propuestas.")
    _validar_pregunta(datos, team, db)
    propuesta = QuestionProposal(
        question_text=datos.question_text,
        # Solo la lista de textos; la correcta va aparte, en correct_option_index
        options_json=json.dumps(datos.options, ensure_ascii=False),
        correct_option_index=datos.correct_option_index,
        explanation=datos.explanation,
        hint=datos.hint,
        team_id=team.id,
        area_id=datos.area_id,
        status=ProposalStatus.PENDING,
    )
    db.add(propuesta)
    db.flush()
    _anotar(db, propuesta, ProposalStatus.PENDING)
    db.commit()
    db.refresh(propuesta)
    return _propuesta_publica(propuesta)


@router.put("/student/proposals/{proposal_id}")
def resubmit_proposal(proposal_id: int, datos: QuestionIn, team: Team = Depends(require_team), db: Session = Depends(get_db)):
    """Corrige una propuesta devuelta (o aún pendiente) y la vuelve a enviar al docente."""
    propuesta = db.query(QuestionProposal).filter(QuestionProposal.id == proposal_id, QuestionProposal.team_id == team.id).first()
    if not propuesta:
        raise HTTPException(status_code=404, detail="Propuesta no encontrada")
    estado = getattr(propuesta.status, "value", propuesta.status)
    if estado not in (ProposalStatus.RETURNED.value, ProposalStatus.PENDING.value):
        raise HTTPException(status_code=409, detail="Solo se pueden corregir las propuestas devueltas o pendientes.")
    _validar_pregunta(datos, team, db)
    propuesta.question_text = datos.question_text
    propuesta.options_json = json.dumps(datos.options, ensure_ascii=False)
    propuesta.correct_option_index = datos.correct_option_index
    propuesta.explanation = datos.explanation
    propuesta.hint = datos.hint
    propuesta.area_id = datos.area_id
    propuesta.status = ProposalStatus.PENDING
    _anotar(db, propuesta, ProposalStatus.PENDING, "Corregida por el equipo")
    db.commit()
    db.refresh(propuesta)
    return _propuesta_publica(propuesta)


# ================= DOCENTE: revisión ================= #

@router.get("/teacher/proposals/{proposal_id}/questions")
def list_questions(
    proposal_id: int,
    status: Optional[ProposalStatus] = Query(default=None, description="Filtra por estado; sin indicar, todas"),
    teacher: User = Depends(require_teacher),
    db: Session = Depends(get_db),
):
    """Propuestas de los equipos de una partida, las más antiguas primero."""
    get_owned_proposal(proposal_id, teacher, db)
    consulta = db.query(QuestionProposal).join(Team).filter(Team.proposal_id == proposal_id)
    if status is not None:
        consulta = consulta.filter(QuestionProposal.status == status)
    return [_propuesta_publica(p, con_equipo=True) for p in consulta.order_by(QuestionProposal.id).all()]


@router.put("/teacher/questions/{question_id}/review")
def review_question(question_id: int, review: ReviewIn, teacher: User = Depends(require_teacher), db: Session = Depends(get_db)):
    propuesta = (
        db.query(QuestionProposal)
        .join(Team).join(Proposal).join(Classroom)
        .filter(QuestionProposal.id == question_id, Classroom.teacher_id == teacher.id)
        .first()
    )
    if not propuesta:
        raise HTTPException(status_code=404, detail="Propuesta no encontrada")
    if review.status == ProposalStatus.PENDING:
        raise HTTPException(status_code=422, detail="Una revisión aprueba, devuelve o rechaza; no deja la propuesta pendiente.")
    if review.status == ProposalStatus.RETURNED and not review.teacher_feedback:
        raise HTTPException(status_code=422, detail="Al devolver una pregunta, escribe un comentario para que el equipo sepa qué corregir.")

    propuesta.status = review.status
    propuesta.teacher_feedback = review.teacher_feedback
    _anotar(db, propuesta, review.status, review.teacher_feedback)

    ya_en_juego = db.query(Question).filter(Question.origin_proposal_id == propuesta.id).all()
    if review.status != ProposalStatus.VALIDATED:
        # Devuelta o rechazada después de aprobada: deja de salir en la partida
        for pregunta in ya_en_juego:
            db.delete(pregunta)
    elif not ya_en_juego:
        db.add(Question(
            text=propuesta.question_text,
            options_json=propuesta.options_json,
            correct_option_index=propuesta.correct_option_index,
            explanation=propuesta.explanation,
            hint=propuesta.hint,
            area_id=propuesta.area_id,
            proposal_id=propuesta.team.proposal_id,
            origin_proposal_id=propuesta.id,
        ))
    db.commit()
    db.refresh(propuesta)
    return _propuesta_publica(propuesta, con_equipo=True)


# ================= PARTIDA: rondas ================= #

def _entrada_actual(ronda: GameRound) -> Optional[RoundQuestion]:
    return next((e for e in ronda.entries if e.answered_at is None), None)


def _ronda_abierta(team: Team, db: Session) -> Optional[GameRound]:
    """La ronda que el equipo tiene a medias, si le queda alguna pregunta por responder.

    Si el docente retiró las preguntas que faltaban, la ronda se cierra aquí
    (o se borra, si se quedó sin ninguna) para que el equipo no quede atascado."""
    ronda = (
        db.query(GameRound)
        .filter(GameRound.team_id == team.id, GameRound.finished_at.is_(None))
        .order_by(GameRound.id.desc())
        .first()
    )
    if ronda is None or _entrada_actual(ronda) is not None:
        return ronda
    if ronda.entries:
        ronda.finished_at = _ahora()
    else:
        db.delete(ronda)
    db.commit()
    return None


def _puntos(ronda: GameRound) -> int:
    return sum(1 for e in ronda.entries if e.correct)


def _brujula(ronda: GameRound) -> int:
    return sum(brujula.puntos(e.confidence, e.correct) for e in ronda.entries)


def _autor(pregunta: Question) -> Optional[str]:
    """Nombre del equipo que escribió la pregunta; None si la importó el docente."""
    origen = pregunta.origin_proposal
    return origen.team.name if origen is not None and origen.team is not None else None


def _es_propia(pregunta: Question, team_id: int) -> bool:
    """La escribió el propio equipo: no la puede valorar."""
    origen = pregunta.origin_proposal
    return origen is not None and origen.team_id == team_id


def _descartadas(entrada: RoundQuestion) -> List[int]:
    """Opciones que quitó el comodín 50/50 en esta pregunta (ninguna si no se usó)."""
    try:
        return [int(i) for i in json.loads(entrada.fifty_removed or "[]")]
    except (ValueError, TypeError):
        return []


def _comodines_libres(ronda: GameRound) -> dict:
    """Cada ronda trae un 50/50 y una pista; cada uno se usa una sola vez."""
    return {
        "fifty": not any(e.fifty_removed for e in ronda.entries),
        "hint": not any(e.hint_used for e in ronda.entries),
    }


def _segundos(ronda: GameRound) -> int:
    return ronda.proposal.seconds_per_question or 0


def _fuera_de_tiempo(entrada: RoundQuestion, segundos: int) -> bool:
    if not segundos or entrada.shown_at is None:
        return False
    mostrada = entrada.shown_at if entrada.shown_at.tzinfo else entrada.shown_at.replace(tzinfo=timezone.utc)
    return _ahora() > mostrada + timedelta(seconds=segundos) + MARGEN_TIEMPO


def _tiempo_restante(entrada: RoundQuestion, segundos: int) -> Optional[float]:
    """Segundos que le quedan a la pregunta actual; None si la partida no usa tiempo."""
    if not segundos:
        return None
    if entrada.shown_at is None:
        return float(segundos)
    mostrada = entrada.shown_at if entrada.shown_at.tzinfo else entrada.shown_at.replace(tzinfo=timezone.utc)
    return max(0.0, round(segundos - (_ahora() - mostrada).total_seconds(), 1))


def _repaso(ronda: GameRound) -> List[dict]:
    """La ronda entera, con respuestas y explicaciones: solo cuando ya está terminada."""
    return [
        {
            "number": i + 1,
            "text": e.question.text,
            "area": e.question.area.name if e.question.area else "",
            "area_id": e.question.area_id,
            "author": _autor(e.question),
            "options": textos_de_opciones(e.question.options_json),
            "selected_index": e.selected_index,
            "correct_option_index": e.question.correct_option_index,
            "explanation": e.question.explanation,
            "correct": e.correct,
            "confidence": e.confidence,
            "compass_points": brujula.puntos(e.confidence, e.correct),
            "position": e.position,
            "rating": e.rating,
            "own": _es_propia(e.question, ronda.team_id),
            # Sin respuesta: se acabó el tiempo sin elegir
            "timed_out": e.answered_at is not None and e.selected_index is None,
            "fifty_used": bool(e.fifty_removed),
            "hint_used": bool(e.hint_used),
        }
        for i, e in enumerate(sorted(ronda.entries, key=lambda e: e.position))
    ]


def _estado_ronda(ronda: GameRound, db: Session, mostrar: bool = True) -> dict:
    """Estado de la ronda para el equipo. La pregunta actual va sin la respuesta correcta.

    `mostrar`: la pregunta actual pasa a estar en pantalla y, si hay tiempo, empieza a
    contar. Tras responder no se marca: el equipo aún está leyendo la corrección."""
    actual = _entrada_actual(ronda)
    segundos = _segundos(ronda)
    if mostrar and actual is not None and actual.shown_at is None:
        actual.shown_at = _ahora()
        db.commit()
    respondidas = sorted((e for e in ronda.entries if e.answered_at is not None), key=lambda e: (e.answered_at, e.position))
    estado = {
        "round_id": ronda.id,
        "total": len(ronda.entries),
        "answered": len(respondidas),
        "score": _puntos(ronda),
        "compass": _brujula(ronda),
        "compass_max": len(ronda.entries) * brujula.MAXIMO_POR_PREGUNTA,
        # Para pintar el avance: una casilla por pregunta respondida
        "results": [{"correct": e.correct, "confidence": e.confidence} for e in respondidas],
        "finished": actual is None,
        "wildcards": _comodines_libres(ronda),
        "seconds": segundos,
        "question": None if actual is None else {
            "position": actual.position,
            "number": len(respondidas) + 1,
            "text": actual.question.text,
            "options": textos_de_opciones(actual.question.options_json),
            "area": actual.question.area.name if actual.question.area else "",
            "area_id": actual.question.area_id,
            "author": _autor(actual.question),
            "own": _es_propia(actual.question, ronda.team_id),
            "removed": _descartadas(actual),
            "hint": actual.question.hint if actual.hint_used else None,
            "has_hint": bool(actual.question.hint),
            "time_left": _tiempo_restante(actual, segundos),
        },
    }
    if actual is None:
        estado["review"] = _repaso(ronda)
    return estado


def _elegir_preguntas(team: Team, partida: Proposal, db: Session) -> List[Question]:
    """Preguntas de la ronda, sin repetir. Primero las escritas por otros equipos
    (las propias ya se saben la respuesta); las propias solo completan si faltan."""
    todas = db.query(Question).filter(Question.proposal_id == partida.id).all()
    ajenas = [q for q in todas if not (q.origin_proposal and q.origin_proposal.team_id == team.id)]
    propias = [q for q in todas if q not in ajenas]
    random.shuffle(ajenas)
    random.shuffle(propias)
    elegidas = (ajenas + propias)[: partida.questions_per_round]
    random.shuffle(elegidas)
    return elegidas


@router.get("/game/round")
def current_round(team: Team = Depends(require_team), db: Session = Depends(get_db)):
    """La ronda sin terminar del equipo, si la hay (para retomarla tras recargar)."""
    ronda = _ronda_abierta(team, db)
    return {"round": _estado_ronda(ronda, db) if ronda else None}


@router.post("/game/round", status_code=201)
def start_round(team: Team = Depends(require_team), db: Session = Depends(get_db)):
    """Empieza una ronda nueva, o devuelve la que el equipo tenga a medias."""
    ronda = _ronda_abierta(team, db)
    if ronda:
        return {"round": _estado_ronda(ronda, db)}
    partida = team.proposal
    if not partida_lista(estado_de_areas(partida, db)):
        raise HTTPException(status_code=409, detail="Todavía no se puede jugar: alguna área no llega al mínimo de preguntas aprobadas.")
    preguntas = _elegir_preguntas(team, partida, db)
    ronda = GameRound(team_id=team.id, proposal_id=partida.id, started_at=_ahora())
    ronda.entries = [RoundQuestion(question_id=q.id, position=i) for i, q in enumerate(preguntas)]
    db.add(ronda)
    db.commit()
    # Dos peticiones a la vez (doble clic, dos pestañas) podrían crear dos rondas:
    # se conserva la más antigua y se descarta la otra.
    primera = (
        db.query(GameRound)
        .filter(GameRound.team_id == team.id, GameRound.finished_at.is_(None))
        .order_by(GameRound.id)
        .first()
    )
    if primera is not None and primera.id != ronda.id:
        db.delete(ronda)
        db.commit()
        ronda = primera
    db.refresh(ronda)
    return {"round": _estado_ronda(ronda, db)}


@router.post("/game/round/answer")
def answer_current_question(respuesta: AnswerIn, team: Team = Depends(require_team), db: Session = Depends(get_db)):
    """Corrige en el servidor la pregunta actual. Cada pregunta se responde una sola vez."""
    ronda = _ronda_abierta(team, db)
    actual = _entrada_actual(ronda) if ronda else None
    if actual is None:
        raise HTTPException(status_code=409, detail="No hay ninguna pregunta esperando respuesta.")
    if respuesta.position != actual.position:
        raise HTTPException(status_code=409, detail="Esa pregunta ya estaba respondida.")
    pregunta = actual.question
    segundos = _segundos(ronda)
    elegida = respuesta.selected_index
    if elegida is None:
        # Sin elegir: solo vale cuando se acaba el tiempo
        if not segundos:
            raise HTTPException(status_code=422, detail="Elige una respuesta.")
    else:
        if elegida >= len(textos_de_opciones(pregunta.options_json)):
            raise HTTPException(status_code=422, detail="Esa opción no existe en la pregunta.")
        if elegida in _descartadas(actual):
            raise HTTPException(status_code=422, detail="Esa opción la quitó el 50/50.")
        if respuesta.confidence is None:
            raise HTTPException(status_code=422, detail="Marca en el semáforo cómo de seguros estáis.")
    if elegida is not None and _fuera_de_tiempo(actual, segundos):
        # Llegó mucho después de acabarse el tiempo: cuenta como no respondida
        elegida = None

    actual.selected_index = elegida
    actual.correct = elegida is not None and elegida == pregunta.correct_option_index
    actual.confidence = respuesta.confidence if elegida is not None else None
    actual.answered_at = _ahora()
    if _entrada_actual(ronda) is None:
        ronda.finished_at = _ahora()
    db.commit()
    db.refresh(ronda)
    return {
        "correct": actual.correct,
        "correct_option_index": pregunta.correct_option_index,
        "explanation": pregunta.explanation,
        "confidence": actual.confidence,
        "compass_points": brujula.puntos(actual.confidence, actual.correct),
        "position": actual.position,
        "timed_out": elegida is None,
        "round": _estado_ronda(ronda, db, mostrar=False),
    }


@router.post("/game/round/wildcard")
def use_wildcard(datos: WildcardIn, team: Team = Depends(require_team), db: Session = Depends(get_db)):
    """Usa un comodín en la pregunta actual: 50/50 (quita la mitad de las incorrectas) o la pista del autor."""
    ronda = _ronda_abierta(team, db)
    actual = _entrada_actual(ronda) if ronda else None
    if actual is None or datos.position != actual.position:
        raise HTTPException(status_code=409, detail="Los comodines se usan en la pregunta que está en pantalla.")
    if not _comodines_libres(ronda)[datos.kind]:
        raise HTTPException(status_code=409, detail="Ese comodín ya se ha usado en esta ronda.")
    pregunta = actual.question
    if datos.kind == "fifty":
        incorrectas = [i for i in range(len(textos_de_opciones(pregunta.options_json))) if i != pregunta.correct_option_index]
        # Siempre queda la correcta y al menos una incorrecta: con dos opciones no tendría sentido
        cuantas = min((len(incorrectas) + 1) // 2, len(incorrectas) - 1)
        if cuantas < 1:
            raise HTTPException(status_code=409, detail="El 50/50 necesita preguntas de 3 opciones o más.")
        actual.fifty_removed = json.dumps(sorted(random.sample(incorrectas, cuantas)))
    else:
        if not pregunta.hint:
            raise HTTPException(status_code=409, detail="Esta pregunta no tiene pista.")
        actual.hint_used = True
    db.commit()
    db.refresh(ronda)
    return {"round": _estado_ronda(ronda, db)}


@router.post("/game/rounds/{round_id}/rating")
def rate_question(round_id: int, datos: RatingIn, team: Team = Depends(require_team), db: Session = Depends(get_db)):
    """Valoración opcional de una pregunta ya respondida: clara, confusa o muy fácil.

    Se puede cambiar mientras tanto. Un equipo no valora sus propias preguntas."""
    ronda = db.query(GameRound).filter(GameRound.id == round_id, GameRound.team_id == team.id).first()
    if ronda is None:
        raise HTTPException(status_code=404, detail="Ronda no encontrada")
    entrada = next((e for e in ronda.entries if e.position == datos.position), None)
    if entrada is None:
        raise HTTPException(status_code=404, detail="Esa pregunta no está en la ronda.")
    if entrada.answered_at is None:
        raise HTTPException(status_code=409, detail="Primero hay que responder la pregunta.")
    if _es_propia(entrada.question, team.id):
        raise HTTPException(status_code=409, detail="Las preguntas propias no se valoran.")
    entrada.rating = datos.rating
    db.commit()
    return {"position": entrada.position, "rating": entrada.rating}


VALORACIONES = ("clear", "confusing", "easy")


def _resumen_de(pregunta: Question) -> dict:
    """Cómo le va a una pregunta en el juego: veces jugada, aciertos y valoraciones."""
    respondidas = [e for e in pregunta.round_entries if e.answered_at is not None]
    recuento = {v: 0 for v in VALORACIONES}
    for e in respondidas:
        if e.rating in recuento:
            recuento[e.rating] += 1
    return {
        "question_id": pregunta.id,
        "text": pregunta.text,
        "area": pregunta.area.name if pregunta.area else "",
        "area_id": pregunta.area_id,
        "author": _autor(pregunta),
        "played": len(respondidas),
        "correct": sum(1 for e in respondidas if e.correct),
        "ratings": recuento,
    }


def _ordenar_resumen(filas: List[dict]) -> List[dict]:
    # Primero las que más equipos ven confusas: son las que conviene revisar
    return sorted(filas, key=lambda f: (-f["ratings"]["confusing"], -f["played"], f["question_id"]))


@router.get("/student/ratings")
def my_question_ratings(team: Team = Depends(require_team), db: Session = Depends(get_db)):
    """Qué opinan los demás equipos de las preguntas aprobadas de este equipo."""
    preguntas = (
        db.query(Question).join(QuestionProposal, Question.origin_proposal_id == QuestionProposal.id)
        .filter(QuestionProposal.team_id == team.id, Question.proposal_id == team.proposal_id)
        .all()
    )
    return _ordenar_resumen([_resumen_de(q) for q in preguntas])


@router.get("/teacher/proposals/{proposal_id}/ratings")
def teacher_question_ratings(proposal_id: int, teacher: User = Depends(require_teacher), db: Session = Depends(get_db)):
    """Valoraciones de todas las preguntas de la partida, las más confusas primero."""
    partida = get_owned_proposal(proposal_id, teacher, db)
    preguntas = db.query(Question).filter(Question.proposal_id == partida.id).all()
    return _ordenar_resumen([_resumen_de(q) for q in preguntas])


def _marcador(partida: Proposal, db: Session) -> List[dict]:
    """Por equipo: rondas terminadas, mejor resultado y último. Ordenado por mejor porcentaje."""
    filas = []
    for equipo in partida.teams:
        terminadas = [r for r in equipo.rounds if r.finished_at is not None and r.entries]
        ordenadas = sorted(terminadas, key=lambda r: r.id)
        resultados = [(_puntos(r), len(r.entries)) for r in ordenadas]
        mejor = max(resultados, key=lambda r: (r[0] / r[1], r[1]), default=None)
        brujulas = [_brujula(r) for r in ordenadas]
        filas.append({
            "team_id": equipo.id,
            "team_name": equipo.name,
            "rounds": len(resultados),
            "best": None if mejor is None else {"score": mejor[0], "total": mejor[1]},
            "last": None if not resultados else {"score": resultados[-1][0], "total": resultados[-1][1]},
            # Brújula: suma de todas las rondas y la mejor ronda
            "compass": {"total": sum(brujulas), "best": max(brujulas, default=0)},
            "playing": any(r.finished_at is None for r in equipo.rounds),
        })
    filas.sort(key=lambda f: (-(f["best"]["score"] / f["best"]["total"]) if f["best"] else 1, f["team_name"].casefold()))
    return filas


@router.get("/teacher/proposals/{proposal_id}/scoreboard")
def teacher_scoreboard(proposal_id: int, teacher: User = Depends(require_teacher), db: Session = Depends(get_db)):
    """Marcador de la partida, pensado para proyectarlo en el aula."""
    partida = get_owned_proposal(proposal_id, teacher, db)
    return {"game": {"id": partida.id, "name": partida.name}, "teams": _marcador(partida, db)}


@router.get("/game/scoreboard")
def team_scoreboard(team: Team = Depends(require_team), db: Session = Depends(get_db)):
    """El mismo marcador, visto por un equipo de la partida."""
    partida = team.proposal
    return {"game": {"id": partida.id, "name": partida.name}, "teams": _marcador(partida, db), "own_team_id": team.id}
