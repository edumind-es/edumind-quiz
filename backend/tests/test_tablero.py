"""Tablero de los Cinco Mundos en modo asíncrono (docs/DISENO_JUEGO.md, 5.1-5.5)."""
import random

import pytest

from conftest import alta_docente, aprobar, proponer
from app.domains.tablero.reglas import bien_calibrada, construir_camino


@pytest.fixture(scope="module")
def docente(client):
    """Docente propia de este fichero: así no se gasta el máximo de aulas de la docente común."""
    return alta_docente(client, "tablero")


def _banco(client, docente, m, cuantas, equipo=0):
    """Preguntas aprobadas del equipo indicado; la correcta es siempre la opción 1 («sí»)."""
    for i in range(cuantas):
        p = proponer(client, m["equipos"][equipo], m["areas"][i % len(m["areas"])], texto=f"Pregunta {equipo}-{i}",
                     opciones=("no", "sí"), correcta=1, explanation="Porque sí.").json()
        aprobar(client, docente, p["id"])


def _turno(client, h, acierto=True, confianza="high"):
    t = client.post("/api/game/board/turn", headers=h)
    assert t.status_code == 200, t.text
    turno = t.json()["board"]["me"]["turn"]
    assert "correct_option_index" not in turno["question"]          # la respuesta no sale antes de tiempo
    r = client.post("/api/game/board/turn/answer", json={"turn_id": turno["id"], "selected_index": 1 if acierto else 0,
                                                     "confidence": confianza}, headers=h)
    assert r.status_code == 200, r.text
    return r.json()


def test_camino():
    camino = construir_camino(30, [10, 11, 12], random.Random(1))
    assert len(camino) == 31 and camino[0]["type"] == "start" and camino[-1]["type"] == "goal"
    especiales = [c["type"] for c in camino if c["type"] in ("help", "pause")]
    assert 5 <= len(especiales) <= 6 and set(especiales) == {"help", "pause"}   # una cada 4 o 5 normales
    assert {c["area_id"] for c in camino if c["type"] == "area"} == {10, 11, 12}   # salen todas las áreas
    assert camino[-2]["type"] == "area"                                             # no hay especial justo antes de la meta
    assert bien_calibrada("high", True) and bien_calibrada("low", False)
    assert not bien_calibrada("medium", True) and not bien_calibrada("high", False)


def test_crear_tablero_y_permisos(client, docente, otra_docente, crear_partida):
    m = crear_partida(areas=("Deportes", "Salud"))
    url = f"/api/teacher/proposals/{m['partida']['id']}/board"
    h = m["equipos"][0]["headers"]
    assert client.get(url, headers=docente).json() == {"board": None}
    assert client.get("/api/game/board", headers=h).json() == {"board": None}
    assert client.post("/api/game/board/turn", headers=h).status_code == 404
    assert client.post(url, json={"advance": 4}, headers=docente).status_code == 422
    assert client.post(url, json={"mode": "otro"}, headers=docente).status_code == 422
    assert client.post(url, json={}, headers=otra_docente).status_code == 404
    sin_areas = crear_partida(areas=())
    assert client.post(f"/api/teacher/proposals/{sin_areas['partida']['id']}/board", json={}, headers=docente).status_code == 409

    b = client.post(url, json={"mode": "coop", "advance": 3, "turns_per_session": 2}, headers=docente).json()["board"]
    assert (b["mode"], b["length"], b["advance"], b["turns_per_session"], b["turn_limit"], b["session"]) == ("coop", 30, 3, 2, 15, 1)
    assert [p["team_name"] for p in b["pieces"]] == ["Rayos", "Truenos"] and all(p["position"] == 0 for p in b["pieces"])
    assert {c["area"] for c in b["cells"] if c["type"] == "area"} == {"Deportes", "Salud"}
    assert client.post(url, json={}, headers=docente).status_code == 409             # uno por partida
    visto = client.get("/api/game/board", headers=h).json()["board"]
    assert visto["me"]["turns_left"] == 2 and visto["me"]["turn"] is None
    assert client.delete(url, headers=docente).status_code == 204
    assert client.get(url, headers=docente).json() == {"board": None}


def test_turnos_avance_y_sesiones(client, docente, crear_partida):
    m = crear_partida()
    pid = m["partida"]["id"]
    _banco(client, docente, m, 4, equipo=0)
    client.post(f"/api/teacher/proposals/{pid}/board", json={"turns_per_session": 2, "advance": 2}, headers=docente)
    h = m["equipos"][1]["headers"]                    # juega Truenos con preguntas de Rayos

    # Empezar dos veces da el mismo turno (recargar no gasta turnos de más)
    t1 = client.post("/api/game/board/turn", headers=h).json()["board"]["me"]
    t2 = client.post("/api/game/board/turn", headers=h).json()["board"]["me"]
    assert t1["turn"]["id"] == t2["turn"]["id"] and t2["turns_left"] == 1
    assert t1["turn"]["question"]["author"] == "Rayos"
    assert client.post("/api/game/board/turn/answer", json={"turn_id": t1["turn"]["id"], "selected_index": 5, "confidence": "high"}, headers=h).status_code == 422
    assert client.post("/api/game/board/turn/answer", json={"turn_id": t1["turn"]["id"], "selected_index": 1}, headers=h).status_code == 422   # sin semáforo
    otro = m["equipos"][0]["headers"]
    assert client.post("/api/game/board/turn/answer", json={"turn_id": t1["turn"]["id"], "selected_index": 1, "confidence": "high"}, headers=otro).status_code == 404

    r = client.post("/api/game/board/turn/answer", json={"turn_id": t1["turn"]["id"], "selected_index": 1, "confidence": "medium"}, headers=h).json()
    assert (r["correct"], r["advanced"], r["compass_points"], r["board"]["me"]["position"]) == (True, 2, 6, 2)
    assert client.post("/api/game/board/turn/answer", json={"turn_id": t1["turn"]["id"], "selected_index": 1, "confidence": "high"}, headers=h).status_code == 409

    # Al fallar se queda donde está; nunca retrocede
    r = _turno(client, h, acierto=False, confianza="medium")
    assert (r["correct"], r["advanced"], r["board"]["me"]["position"], r["board"]["me"]["turns_left"]) == (False, 0, 2, 0)
    assert client.post("/api/game/board/turn", headers=h).status_code == 409             # sin turnos en esta sesión

    # Nueva sesión: vuelven los turnos
    b = client.post(f"/api/teacher/proposals/{pid}/board/session", headers=docente).json()["board"]
    assert b["session"] == 2 and {p["team_name"]: p["turns_left"] for p in b["pieces"]} == {"Rayos": 2, "Truenos": 2}
    assert _turno(client, h)["board"]["me"]["position"] == 4


def test_carrera_termina_al_llegar_el_primero(client, docente, crear_partida):
    m = crear_partida()
    pid = m["partida"]["id"]
    _banco(client, docente, m, 3, equipo=0)
    client.post(f"/api/teacher/proposals/{pid}/board", json={"length": 10, "advance": 3, "turns_per_session": 10}, headers=docente)
    h = m["equipos"][1]["headers"]
    posiciones = [_turno(client, h, confianza="medium")["board"]["me"]["position"] for _ in range(4)]
    assert posiciones == [3, 6, 9, 10]                                               # no se pasa de la meta
    b = client.get(f"/api/teacher/proposals/{pid}/board", headers=docente).json()["board"]
    assert (b["finished"], b["result"], b["winner"]) == (True, "winner", "Truenos")
    assert client.post("/api/game/board/turn", headers=m["equipos"][0]["headers"]).status_code == 409


def test_cooperativo_gana_o_pierde_la_clase(client, docente, crear_partida):
    m = crear_partida()
    pid = m["partida"]["id"]
    _banco(client, docente, m, 2, equipo=0)
    _banco(client, docente, m, 2, equipo=1)
    url = f"/api/teacher/proposals/{pid}/board"
    client.post(url, json={"mode": "coop", "length": 10, "advance": 3, "turns_per_session": 10, "turn_limit": 3}, headers=docente)
    rayos, truenos = m["equipos"][0]["headers"], m["equipos"][1]["headers"]
    for _ in range(3):
        _turno(client, rayos, confianza="medium")
    assert client.get(url, headers=docente).json()["board"]["finished"] is False     # Rayos se queda en la 9 sin turnos
    assert client.post("/api/game/board/turn", headers=rayos).status_code == 409
    for _ in range(3):
        _turno(client, truenos, acierto=False, confianza="medium")
    b = client.get(url, headers=docente).json()["board"]
    assert (b["finished"], b["result"]) == (True, "lost")

    # Otra vez, y esta vez llegan todos
    client.delete(url, headers=docente)
    client.post(url, json={"mode": "coop", "length": 10, "advance": 3, "turns_per_session": 10, "turn_limit": 4}, headers=docente)
    for h in (rayos, truenos):
        for _ in range(4):
            _turno(client, h, confianza="medium")
    b = client.get(url, headers=docente).json()["board"]
    assert (b["finished"], b["result"]) == (True, "won") and all(p["arrived"] for p in b["pieces"])


def test_fichas_de_ayuda(client, docente, crear_partida):
    from app.core.database import SessionLocal
    from app.domains.tablero.models import Board
    import json

    m = crear_partida()
    pid = m["partida"]["id"]
    _banco(client, docente, m, 4, equipo=0)
    _banco(client, docente, m, 4, equipo=1)
    url = f"/api/teacher/proposals/{pid}/board"
    client.post(url, json={"length": 20, "advance": 1, "turns_per_session": 10}, headers=docente)
    # Camino de prueba: casilla 4 de Ayuda; el resto, normales
    with SessionLocal() as db:
        tablero = db.query(Board).filter(Board.proposal_id == pid).one()
        celdas = json.loads(tablero.cells_json)
        area = next(c["area_id"] for c in celdas if c["type"] == "area")
        celdas = [celdas[0]] + [{"type": "area", "area_id": area}] * 19 + [celdas[-1]]
        celdas[4] = {"type": "help"}
        tablero.cells_json = json.dumps(celdas)
        db.commit()
    rayos, truenos = m["equipos"][0]["headers"], m["equipos"][1]["headers"]

    # Tres respuestas bien calibradas seguidas (verde con acierto o rojo con fallo) dan una ficha
    assert _turno(client, rayos, acierto=False, confianza="low")["help_token_earned"] is False
    assert _turno(client, rayos, confianza="high")["help_token_earned"] is False
    r = _turno(client, rayos, confianza="high")
    assert r["help_token_earned"] is True and r["board"]["me"]["help_tokens"] == 1 and r["board"]["me"]["position"] == 2
    _turno(client, rayos, confianza="medium")                                        # rompe la racha; casilla 3
    r = _turno(client, rayos, confianza="medium")                                    # cae en la casilla 4: Ayuda
    assert r["landed"] == "help" and r["board"]["me"]["turn"]["help_pending"] is True
    detras = r["board"]["me"]["turn"]["behind"]
    assert [d["team_name"] for d in detras] == ["Truenos"]
    turno = r["board"]["me"]["turn"]["id"]
    # Con la ayuda pendiente no se empieza otro turno: se devuelve el mismo
    assert client.post("/api/game/board/turn", headers=rayos).json()["board"]["me"]["turn"]["id"] == turno
    assert client.post("/api/game/board/help", json={"turn_id": turno, "team_id": 99999}, headers=rayos).status_code == 422
    b = client.post("/api/game/board/help", json={"turn_id": turno, "team_id": m["equipos"][1]["id"]}, headers=rayos).json()["board"]
    pos = {p["team_name"]: p["position"] for p in b["pieces"]}
    assert pos == {"Rayos": 5, "Truenos": 1} and b["me"]["help_tokens"] == 0 and b["me"]["turn"] is None
    assert client.post("/api/game/board/help", json={"turn_id": turno, "team_id": None}, headers=rayos).status_code == 409


def test_equipo_nuevo_y_pregunta_retirada(client, docente, crear_partida):
    m = crear_partida()
    pid = m["partida"]["id"]
    _banco(client, docente, m, 2, equipo=0)
    client.post(f"/api/teacher/proposals/{pid}/board", json={}, headers=docente)
    # Un equipo creado después sale de la salida
    e = client.post("/api/teacher/teams", json={"name": "Nubes", "proposal_id": pid}, headers=docente).json()
    b = client.get(f"/api/teacher/proposals/{pid}/board", headers=docente).json()["board"]
    assert [(p["team_name"], p["position"]) for p in b["pieces"]][-1] == ("Nubes", 0)
    # Borrar la partida borra el tablero con ella
    assert client.delete(f"/api/teacher/proposals/{pid}", headers=docente).status_code == 204
    assert e["pin"]
