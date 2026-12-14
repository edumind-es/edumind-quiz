"""Gestión del docente: aulas, partidas, áreas y equipos."""
from conftest import entrar, proponer, aprobar


def test_ciclo_de_un_aula(client, docente):
    r = client.post("/api/teacher/classrooms", json={"name": "  5.º B  "}, headers=docente)
    assert r.status_code == 201 and r.json()["name"] == "5.º B"          # se recorta
    aula = r.json()
    assert any(a["id"] == aula["id"] for a in client.get("/api/teacher/classrooms", headers=docente).json())
    assert client.put(f"/api/teacher/classrooms/{aula['id']}", json={"name": "5.º C"}, headers=docente).json()["name"] == "5.º C"
    assert client.delete(f"/api/teacher/classrooms/{aula['id']}", headers=docente).status_code == 204
    assert all(a["id"] != aula["id"] for a in client.get("/api/teacher/classrooms", headers=docente).json())
    assert client.delete(f"/api/teacher/classrooms/{aula['id']}", headers=docente).status_code == 404


def test_limites_de_texto_y_de_ajustes(client, docente, crear_partida):
    m = crear_partida()
    pid, aid = m["partida"]["id"], m["aula"]["id"]
    assert client.post("/api/teacher/classrooms", json={"name": ""}, headers=docente).status_code == 422
    assert client.post("/api/teacher/classrooms", json={"name": "x" * 61}, headers=docente).status_code == 422
    assert client.post("/api/teacher/teams", json={"name": "x" * 61, "proposal_id": pid}, headers=docente).status_code == 422
    assert client.post("/api/teacher/areas", json={"name": "   ", "proposal_id": pid}, headers=docente).status_code == 422
    for campos in ({"min_questions": 0}, {"min_questions": 51}, {"num_options": 1}, {"num_options": 7},
                   {"questions_per_round": 0}, {"questions_per_round": 51}, {"name": ""}):
        cuerpo = {"name": "P", "classroom_id": aid, **campos}
        assert client.post("/api/teacher/proposals", json=cuerpo, headers=docente).status_code == 422, campos


def test_detalle_y_edicion_de_una_partida(client, docente, crear_partida):
    m = crear_partida(areas=("Deportes", "Salud"), min_questions=2)
    pid = m["partida"]["id"]
    d = client.get(f"/api/teacher/proposals/{pid}", headers=docente).json()
    assert d["classroom_name"] == "6.º A" and d["ready"] is False and d["archived"] is False
    assert [a["name"] for a in d["areas"]] == ["Deportes", "Salud"] and all(a["required"] == 2 for a in d["areas"])
    assert [e["name"] for e in d["teams"]] == ["Rayos", "Truenos"] and all(len(e["pin"]) == 6 for e in d["teams"])
    assert d["counts"] == {"pending": 0, "validated": 0, "returned": 0, "rejected": 0}

    r = client.put(f"/api/teacher/proposals/{pid}", json={"name": "Trimestre 2", "min_questions": 1, "questions_per_round": 5}, headers=docente)
    assert r.status_code == 200
    assert (r.json()["name"], r.json()["min_questions"], r.json()["questions_per_round"]) == ("Trimestre 2", 1, 5)
    # El número de opciones no se puede cambiar: se ignora si llega
    client.put(f"/api/teacher/proposals/{pid}", json={"num_options": 6}, headers=docente)
    assert client.get(f"/api/teacher/proposals/{pid}", headers=docente).json()["num_options"] == 2

    # El resumen del aula cuenta las pendientes
    proponer(client, m["equipos"][0], m["areas"][0])
    aula = next(a for a in client.get("/api/teacher/classrooms", headers=docente).json() if a["id"] == m["aula"]["id"])
    assert aula["proposals"][0] == {"id": pid, "name": "Trimestre 2", "archived": False, "areas": 2, "teams": 2, "pending": 1}


def test_areas_renombrar_y_borrar(client, docente, crear_partida):
    m = crear_partida(areas=("Deportes", "Salud"))
    area = m["areas"][1]
    assert client.put(f"/api/teacher/areas/{area['id']}", json={"name": "Vida sana"}, headers=docente).json()["name"] == "Vida sana"
    p = proponer(client, m["equipos"][0], area).json()
    aprobar(client, docente, p["id"])
    assert client.delete(f"/api/teacher/areas/{area['id']}", headers=docente).status_code == 204
    d = client.get(f"/api/teacher/proposals/{m['partida']['id']}", headers=docente).json()
    assert [a["name"] for a in d["areas"]] == ["Deportes"]
    assert client.get("/api/student/proposals", headers=m["equipos"][0]["headers"]).json() == []   # se fue con el área


def test_equipos_renombrar_regenerar_pin_y_borrar(client, docente, crear_partida):
    m = crear_partida()
    equipo = m["equipos"][0]
    assert client.put(f"/api/teacher/teams/{equipo['id']}", json={"name": "Centellas"}, headers=docente).json()["name"] == "Centellas"

    nuevo = client.post(f"/api/teacher/teams/{equipo['id']}/pin", headers=docente).json()["pin"]
    assert nuevo != equipo["pin"] and len(nuevo) == 6
    assert client.post("/api/auth/team/login", json={"pin": equipo["pin"]}).status_code == 401   # el anterior ya no entra
    assert client.post("/api/auth/team/login", json={"pin": nuevo}).status_code == 200

    assert client.delete(f"/api/teacher/teams/{equipo['id']}", headers=docente).status_code == 204
    assert client.post("/api/auth/team/login", json={"pin": nuevo}).status_code == 401
    assert client.get("/api/student/panel", headers=equipo["headers"]).status_code == 401          # su sesión deja de valer


def test_un_docente_no_toca_lo_de_otro(client, docente, otra_docente, crear_partida):
    m = crear_partida()
    aid, pid, area, equipo = m["aula"]["id"], m["partida"]["id"], m["areas"][0], m["equipos"][0]
    q = proponer(client, equipo, area).json()
    h = otra_docente
    assert all(a["id"] != aid for a in client.get("/api/teacher/classrooms", headers=h).json())
    for metodo, ruta, cuerpo in (
        ("put", f"/api/teacher/classrooms/{aid}", {"name": "mía"}),
        ("delete", f"/api/teacher/classrooms/{aid}", None),
        ("post", "/api/teacher/proposals", {"name": "P", "classroom_id": aid}),
        ("get", f"/api/teacher/proposals/{pid}", None),
        ("put", f"/api/teacher/proposals/{pid}", {"name": "mía"}),
        ("delete", f"/api/teacher/proposals/{pid}", None),
        ("post", "/api/teacher/areas", {"name": "A", "proposal_id": pid}),
        ("put", f"/api/teacher/areas/{area['id']}", {"name": "mía"}),
        ("delete", f"/api/teacher/areas/{area['id']}", None),
        ("post", "/api/teacher/teams", {"name": "E", "proposal_id": pid}),
        ("put", f"/api/teacher/teams/{equipo['id']}", {"name": "mío"}),
        ("post", f"/api/teacher/teams/{equipo['id']}/pin", None),
        ("delete", f"/api/teacher/teams/{equipo['id']}", None),
        ("get", f"/api/teacher/proposals/{pid}/questions", None),
        ("put", f"/api/teacher/questions/{q['id']}/review", {"status": "validated"}),
        ("get", f"/api/teacher/proposals/{pid}/scoreboard", None),
    ):
        r = getattr(client, metodo)(ruta, headers=h, **({"json": cuerpo} if cuerpo else {}))
        assert r.status_code == 404, (metodo, ruta, r.status_code)
    # Y nada ha cambiado para su dueña
    assert client.get(f"/api/teacher/proposals/{pid}", headers=docente).json()["name"] == "Trimestre 1"


def test_borrar_un_aula_no_deja_nada(client, docente, crear_partida):
    """Aula → partidas, áreas, equipos, propuestas, historial, preguntas y rondas."""
    from sqlalchemy import text
    from app.core.database import SessionLocal
    m = crear_partida()
    pid, area, e1, e2 = m["partida"]["id"], m["areas"][0], m["equipos"][0], m["equipos"][1]
    q = proponer(client, e1, area).json()
    aprobar(client, docente, q["id"])
    ronda = client.post("/api/game/round", headers=e2["headers"]).json()["round"]

    assert client.delete(f"/api/teacher/classrooms/{m['aula']['id']}", headers=docente).status_code == 204
    with SessionLocal() as db:
        for tabla, columna, valor in (
            ("proposals", "id", pid), ("areas", "id", area["id"]), ("teams", "proposal_id", pid),
            ("question_proposals", "id", q["id"]), ("question_history", "question_proposal_id", q["id"]),
            ("questions", "proposal_id", pid), ("game_rounds", "proposal_id", pid), ("round_questions", "round_id", ronda["round_id"]),
        ):
            assert db.execute(text(f"SELECT COUNT(*) FROM {tabla} WHERE {columna} = :v"), {"v": valor}).scalar() == 0, tabla


def test_partida_archivada_cierra_la_entrada_de_equipos(client, docente, crear_partida):
    m = crear_partida()
    pid, equipo = m["partida"]["id"], m["equipos"][0]
    assert client.put(f"/api/teacher/proposals/{pid}", json={"archived": True}, headers=docente).json()["archived"] is True
    assert client.post("/api/auth/team/login", json={"pin": equipo["pin"]}).status_code == 403
    assert client.get("/api/student/panel", headers=equipo["headers"]).status_code == 403   # ni con la sesión abierta
    # El docente la sigue viendo y puede reabrirla
    assert client.get(f"/api/teacher/proposals/{pid}", headers=docente).status_code == 200
    client.put(f"/api/teacher/proposals/{pid}", json={"archived": False}, headers=docente)
    assert entrar(client, equipo["pin"])
