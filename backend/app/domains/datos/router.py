"""Los datos son del docente: exportarlos, llevárselos, importarlos y borrarlos.

Formato de intercambio «edumind-quiz» versión 1 (JSON), documentado en
docs/FORMATO_DE_INTERCAMBIO.md. Hay dos clases de fichero:

- banco («bank»): solo las preguntas aprobadas, sin equipos. Es lo que se
  comparte con otros docentes y lo que se puede importar.
- completo («full»): además, todas las propuestas con su historial, los
  nombres de los equipos y los resultados de las rondas. Es la copia del
  docente y lo que cubre el derecho de portabilidad.

Ningún fichero incluye los PIN ni las contraseñas.
"""
import csv
import io
import json
import re
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, Request, Response
from sqlalchemy.orm import Session

from app.core import instalacion
from app.core.auth import require_teacher
from app.core.database import get_db
from app.core.limite import anotar_fallo, comprobar_bloqueo
from app.core.security import get_password_hash, verify_password
from app.domains.auth.models import User
from app.domains.classroom.models import Area, Classroom, Proposal
from app.domains.classroom.router import MAX_AREAS_POR_PARTIDA, get_owned_proposal
from app.domains.quiz.models import ProposalStatus, Question
from app.domains.quiz.router import textos_de_opciones
from .schemas import FORMATO, VERSION_FORMATO, BancoImportado, BorradoDeCuenta, CambioDeContrasena

router = APIRouter(prefix="/teacher", tags=["datos"])


def _ahora_iso() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


def _iso(fecha) -> "str | None":
    return fecha.replace(microsecond=0).isoformat() if fecha else None


def _nombre_de_fichero(texto: str) -> str:
    """Nombre seguro para un fichero: sin espacios ni signos."""
    limpio = re.sub(r"[^\w\-]+", "-", texto, flags=re.UNICODE).strip("-").lower()
    return (limpio or "partida")[:60]


def _descarga(contenido: str, nombre: str, tipo: str) -> Response:
    # filename* admite tildes y eñes (RFC 5987); filename es la versión solo ASCII
    ascii_ = nombre.encode("ascii", "ignore").decode() or "exportacion"
    from urllib.parse import quote
    return Response(
        content=contenido,
        media_type=tipo,
        headers={
            "Content-Disposition": f"attachment; filename=\"{ascii_}\"; filename*=UTF-8''{quote(nombre)}",
            "Cache-Control": "no-store",
        },
    )


# ---------------- Exportar ---------------- #

def _pregunta_de_banco(q: Question) -> dict:
    return {
        "area": q.area.name if q.area else "",
        "text": q.text,
        "options": textos_de_opciones(q.options_json),
        "correct_option_index": q.correct_option_index,
        "explanation": q.explanation,
        "hint": q.hint,
    }


def _cabecera(partida: Proposal, clase: str) -> dict:
    return {
        "format": FORMATO,
        "version": VERSION_FORMATO,
        "kind": clase,
        "exported_at": _ahora_iso(),
        "game": {
            "name": partida.name,
            "num_options": partida.num_options,
            "min_questions": partida.min_questions,
            "questions_per_round": partida.questions_per_round,
            "seconds_per_question": partida.seconds_per_question,
            "archived": partida.archived,
            "created_at": _iso(partida.created_at),
        },
        "areas": [a.name for a in sorted(partida.areas, key=lambda a: a.id)],
    }


def exportar_banco(partida: Proposal) -> dict:
    return {**_cabecera(partida, "bank"), "questions": [_pregunta_de_banco(q) for q in sorted(partida.questions, key=lambda q: q.id)]}


def exportar_completo(partida: Proposal) -> dict:
    preguntas = []
    for equipo in sorted(partida.teams, key=lambda e: e.id):
        for p in sorted(equipo.proposals_submitted, key=lambda p: p.id):
            preguntas.append({
                "area": p.area.name if p.area else "",
                "text": p.question_text,
                "options": textos_de_opciones(p.options_json),
                "correct_option_index": p.correct_option_index,
                "explanation": p.explanation,
                "hint": p.hint,
                "status": getattr(p.status, "value", p.status),
                "team": equipo.name,
                "teacher_feedback": p.teacher_feedback,
                "history": [{"status": h.status_changed_to, "comment": h.comment, "timestamp": _iso(h.timestamp)} for h in sorted(p.history, key=lambda h: h.id)],
            })
    # Preguntas importadas: están en el juego pero no las escribió ningún equipo
    for q in sorted(partida.questions, key=lambda q: q.id):
        if q.origin_proposal_id is None:
            preguntas.append({**_pregunta_de_banco(q), "status": ProposalStatus.VALIDATED.value, "team": None, "teacher_feedback": None, "history": []})
    rondas = [
        {
            "team": equipo.name,
            "started_at": _iso(r.started_at),
            "finished_at": _iso(r.finished_at),
            "score": sum(1 for e in r.entries if e.correct),
            "total": len(r.entries),
        }
        for equipo in sorted(partida.teams, key=lambda e: e.id)
        for r in sorted(equipo.rounds, key=lambda r: r.id)
    ]
    return {
        **_cabecera(partida, "full"),
        "teams": [{"name": e.name} for e in sorted(partida.teams, key=lambda e: e.id)],
        "questions": preguntas,
        "rounds": rondas,
    }


@router.get("/proposals/{proposal_id}/export")
def export_game(proposal_id: int, kind: str = "full", teacher: User = Depends(require_teacher), db: Session = Depends(get_db)):
    """Descarga la partida en JSON: `kind=full` (todo) o `kind=bank` (solo preguntas aprobadas)."""
    partida = get_owned_proposal(proposal_id, teacher, db)
    if kind not in ("full", "bank"):
        raise HTTPException(status_code=422, detail="El tipo de exportación debe ser «full» o «bank».")
    datos = exportar_banco(partida) if kind == "bank" else exportar_completo(partida)
    sufijo = "banco" if kind == "bank" else "completa"
    return _descarga(json.dumps(datos, ensure_ascii=False, indent=2), f"{_nombre_de_fichero(partida.name)}-{sufijo}.json", "application/json; charset=utf-8")


def _celda(valor) -> str:
    """Texto seguro para una hoja de cálculo: una celda que empiece por = + - @
    se interpretaría como fórmula al abrir el CSV."""
    texto = "" if valor is None else str(valor)
    return "'" + texto if texto[:1] in ("=", "+", "-", "@", "\t", "\r") else texto


@router.get("/proposals/{proposal_id}/export.csv")
def export_game_csv(proposal_id: int, teacher: User = Depends(require_teacher), db: Session = Depends(get_db)):
    """El banco de preguntas aprobadas como CSV (separado por punto y coma, para hojas de cálculo)."""
    partida = get_owned_proposal(proposal_id, teacher, db)
    salida = io.StringIO()
    hoja = csv.writer(salida, delimiter=";", lineterminator="\r\n")
    hoja.writerow(["area", "pregunta", *[f"opcion_{chr(97 + i)}" for i in range(partida.num_options)], "correcta", "explicacion"])
    for q in sorted(partida.questions, key=lambda q: q.id):
        opciones = (textos_de_opciones(q.options_json) + [""] * partida.num_options)[: partida.num_options]
        hoja.writerow([_celda(c) for c in (q.area.name if q.area else "", q.text, *opciones, chr(65 + q.correct_option_index), q.explanation)])
    # BOM inicial: Excel reconoce así las tildes
    return _descarga("﻿" + salida.getvalue(), f"{_nombre_de_fichero(partida.name)}-banco.csv", "text/csv; charset=utf-8")


# ---------------- Importar ---------------- #

@router.post("/proposals/{proposal_id}/import")
def import_bank(proposal_id: int, banco: BancoImportado, teacher: User = Depends(require_teacher), db: Session = Depends(get_db)):
    """Añade a la partida las preguntas de un banco «edumind-quiz». Entran ya aprobadas.

    Se saltan las que no encajan (otro número de opciones, repetidas) y se dice cuántas."""
    partida = get_owned_proposal(proposal_id, teacher, db)
    areas = {a.name.casefold(): a for a in partida.areas}
    ya_estan = {(q.area_id, q.text.casefold()) for q in partida.questions}
    resumen = {"imported": 0, "skipped_not_approved": 0, "skipped_options": 0, "skipped_duplicates": 0, "areas_created": 0}

    for p in banco.questions:
        if p.status is not None and p.status != ProposalStatus.VALIDATED.value:
            resumen["skipped_not_approved"] += 1
            continue
        distintas = len({o.casefold() for o in p.options}) == len(p.options)
        if len(p.options) != partida.num_options or p.correct_option_index >= len(p.options) or not distintas:
            resumen["skipped_options"] += 1
            continue
        area = areas.get(p.area.casefold())
        if area is None:
            if len(areas) >= MAX_AREAS_POR_PARTIDA:
                raise HTTPException(status_code=409, detail=f"El banco tiene más áreas de las que admite una partida ({MAX_AREAS_POR_PARTIDA}). No se ha importado nada.")
            area = Area(name=p.area, proposal_id=partida.id)
            db.add(area)
            db.flush()
            areas[p.area.casefold()] = area
            resumen["areas_created"] += 1
        clave = (area.id, p.text.casefold())
        if clave in ya_estan:
            resumen["skipped_duplicates"] += 1
            continue
        ya_estan.add(clave)
        db.add(Question(
            text=p.text, options_json=json.dumps(p.options, ensure_ascii=False), correct_option_index=p.correct_option_index,
            explanation=p.explanation, hint=p.hint, area_id=area.id, proposal_id=partida.id, origin_proposal_id=None,
        ))
        resumen["imported"] += 1
    db.commit()
    return resumen


@router.get("/proposals/{proposal_id}/bank")
def list_imported(proposal_id: int, teacher: User = Depends(require_teacher), db: Session = Depends(get_db)):
    """Preguntas del juego que vinieron de un banco importado (las de los equipos se gestionan en la revisión)."""
    partida = get_owned_proposal(proposal_id, teacher, db)
    importadas = [q for q in sorted(partida.questions, key=lambda q: q.id) if q.origin_proposal_id is None]
    return {"total": len(partida.questions), "imported": [{"id": q.id, **_pregunta_de_banco(q)} for q in importadas]}


@router.delete("/bank/{question_id}", status_code=204)
def delete_imported(question_id: int, teacher: User = Depends(require_teacher), db: Session = Depends(get_db)):
    pregunta = (
        db.query(Question)
        .join(Proposal, Question.proposal_id == Proposal.id).join(Classroom)
        .filter(Question.id == question_id, Question.origin_proposal_id.is_(None), Classroom.teacher_id == teacher.id)
        .first()
    )
    if not pregunta:
        raise HTTPException(status_code=404, detail="Pregunta importada no encontrada")
    db.delete(pregunta)
    db.commit()


# ---------------- La cuenta del docente ---------------- #

@router.get("/account")
def get_account(teacher: User = Depends(require_teacher)):
    return {"username": teacher.username, "email": teacher.email, "classrooms": len(teacher.classrooms)}


@router.get("/account/export")
def export_account(teacher: User = Depends(require_teacher)):
    """Todo lo que el servidor guarda de este docente, en un solo fichero."""
    datos = {
        "format": FORMATO,
        "version": VERSION_FORMATO,
        "kind": "account",
        "exported_at": _ahora_iso(),
        "user": {"username": teacher.username, "email": teacher.email},
        "classrooms": [
            {"name": aula.name, "games": [exportar_completo(p) for p in sorted(aula.proposals, key=lambda p: p.id)]}
            for aula in sorted(teacher.classrooms, key=lambda a: a.id)
        ],
    }
    return _descarga(json.dumps(datos, ensure_ascii=False, indent=2), f"edumind-quiz-{_nombre_de_fichero(teacher.username)}.json", "application/json; charset=utf-8")


def _exigir_contrasena(request: Request, teacher: User, contrasena: str) -> None:
    """Las acciones delicadas piden la contraseña otra vez, con el mismo límite de intentos que el acceso."""
    comprobar_bloqueo(request, "docente")
    if not verify_password(contrasena, teacher.hashed_password):
        anotar_fallo(request, "docente")
        raise HTTPException(status_code=403, detail="La contraseña actual no es correcta.")


@router.put("/account/password", status_code=204)
def change_password(datos: CambioDeContrasena, request: Request, teacher: User = Depends(require_teacher), db: Session = Depends(get_db)):
    _exigir_contrasena(request, teacher, datos.current_password)
    teacher.hashed_password = get_password_hash(datos.new_password)
    db.commit()


@router.post("/account/delete", status_code=204)
def delete_account(datos: BorradoDeCuenta, request: Request, teacher: User = Depends(require_teacher), db: Session = Depends(get_db)):
    """Borra la cuenta con todas sus aulas, partidas, equipos, preguntas y rondas. No se puede deshacer."""
    _exigir_contrasena(request, teacher, datos.password)
    db.delete(teacher)
    db.commit()
    # Si era la última cuenta, la instalación vuelve al principio: se genera un código nuevo
    instalacion.preparar(db)
