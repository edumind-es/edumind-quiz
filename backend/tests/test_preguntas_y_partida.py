"""Propuestas de los equipos, revisión del docente y partida por rondas."""
from conftest import proponer, aprobar


# ---------------- Propuestas ---------------- #

def test_proponer_y_ver_el_panel(client, docente, crear_partida):
    m = crear_partida(areas=("Deportes", "Salud"), min_questions=1)
    e1, deportes = m["equipos"][0], m["areas"][0]
    r = proponer(client, e1, deportes, explanation="  Es la capital desde 1982.  ")
    assert r.status_code == 201, r.text
    p = r.json()
    assert p["status"] == "pending" and p["options"] == ["Santiago", "Lugo"] and p["area_name"] == "Deportes"
    assert p["explanation"] == "Es la capital desde 1982." and [h["status"] for h in p["history"]] == ["pending"]
    assert [x["id"] for x in client.get("/api/student/proposals", headers=e1["headers"]).json()] == [p["id"]]
    assert client.get("/api/student/proposals", headers=m["equipos"][1]["headers"]).json() == []   # el otro equipo no la ve

    panel = client.get("/api/student/panel", headers=e1["headers"]).json()
    assert panel["team"]["name"] == "Rayos" and panel["game"]["num_options"] == 2 and panel["game"]["ready"] is False
    assert [(a["name"], a["approved"], a["own_approved"], a["required"]) for a in panel["areas"]] == [("Deportes", 0, 0, 1), ("Salud", 0, 0, 1)]

    aprobar(client, docente, p["id"])
    # Las dos cifras son coherentes: lo aprobado en el juego y, dentro de eso, lo propio
    for equipo, propias in ((e1, 1), (m["equipos"][1], 0)):
        a = client.get("/api/student/panel", headers=equipo["headers"]).json()["areas"][0]
        assert (a["approved"], a["own_approved"], a["ready"]) == (1, propias, True)


def test_propuestas_mal_formadas_se_rechazan(client, crear_partida):
    m = crear_partida(num_options=3)
    e, a = m["equipos"][0], m["areas"][0]
    assert proponer(client, e, a, opciones=("a", "b")).status_code == 422                 # la partida pide 3
    assert proponer(client, e, a, opciones=("a", "b", "c", "d")).status_code == 422
    assert proponer(client, e, a, opciones=("a", "b", "")).status_code == 422
    assert proponer(client, e, a, opciones=("a", "b", "x" * 201)).status_code == 422
    assert proponer(client, e, a, opciones=("a", "b", "B ")).status_code == 422           # repetida
    assert proponer(client, e, a, opciones=("a", "b", "c"), correcta=3).status_code == 422
    assert proponer(client, e, a, opciones=("a", "b", "c"), correcta=-1).status_code == 422
    assert proponer(client, e, a, opciones=("a", "b", "c"), texto="  ").status_code == 422
    assert proponer(client, e, a, opciones=("a", "b", "c"), texto="x" * 501).status_code == 422
    assert proponer(client, e, {"id": 999999}, opciones=("a", "b", "c")).status_code == 404
    otra = crear_partida(num_options=3)
    assert proponer(client, e, otra["areas"][0], opciones=("a", "b", "c")).status_code == 404   # área de otra partida
    assert proponer(client, e, a, opciones=("a", "b", "c")).status_code == 201


# ---------------- Revisión ---------------- #

def test_revision_devolver_corregir_y_aprobar(client, docente, crear_partida):
    m = crear_partida()
    pid, e, a = m["partida"]["id"], m["equipos"][0], m["areas"][0]
    p = proponer(client, e, a).json()
    url = f"/api/teacher/questions/{p['id']}/review"

    pendientes = client.get(f"/api/teacher/proposals/{pid}/questions", params={"status": "pending"}, headers=docente).json()
    assert [(x["id"], x["team_name"], x["correct_option_index"]) for x in pendientes] == [(p["id"], "Rayos", 0)]

    assert client.put(url, json={}, headers=docente).status_code == 422
    assert client.put(url, json={"status": "inventado"}, headers=docente).status_code == 422
    assert client.put(url, json={"status": "pending"}, headers=docente).status_code == 422
    assert client.put(url, json={"status": "returned"}, headers=docente).status_code == 422                 # devolver exige comentario
    assert client.put(url, json={"status": "returned", "teacher_feedback": "x" * 1001}, headers=docente).status_code == 422
    r = client.put(url, json={"status": "returned", "teacher_feedback": "Revisad la opción B"}, headers=docente)
    assert r.status_code == 200 and r.json()["status"] == "returned"

    # El equipo ve el comentario, la corrige y vuelve a pendiente
    mia = client.get("/api/student/proposals", headers=e["headers"]).json()[0]
    assert (mia["status"], mia["teacher_feedback"]) == ("returned", "Revisad la opción B")
    r = client.put(f"/api/student/proposals/{p['id']}", json={
        "area_id": a["id"], "question_text": "¿Capital de Galicia hoy?", "options": ["Santiago", "A Coruña"], "correct_option_index": 0, "explanation": "Explicación.",
    }, headers=e["headers"])
    assert r.status_code == 200, r.text
    assert r.json()["status"] == "pending" and r.json()["options"] == ["Santiago", "A Coruña"]
    assert [h["status"] for h in r.json()["history"]] == ["pending", "returned", "pending"]
    # Otro equipo no puede corregirla
    assert client.put(f"/api/student/proposals/{p['id']}", json={
        "area_id": a["id"], "question_text": "¿Hackeada?", "options": ["a", "b"], "correct_option_index": 0, "explanation": "Explicación.",
    }, headers=m["equipos"][1]["headers"]).status_code == 404

    aprobar(client, docente, p["id"])
    # Ya aprobada, el equipo no puede cambiarla
    assert client.put(f"/api/student/proposals/{p['id']}", json={
        "area_id": a["id"], "question_text": "¿Cambiada?", "options": ["a", "b"], "correct_option_index": 1, "explanation": "Explicación.",
    }, headers=e["headers"]).status_code == 409
    d = client.get(f"/api/teacher/proposals/{pid}", headers=docente).json()
    assert d["counts"]["validated"] == 1 and d["ready"] is True and d["teams"][0]["approved"] == 1


def test_aprobar_dos_veces_no_duplica_y_rechazar_retira(client, docente, crear_partida):
    m = crear_partida()
    pid, p = m["partida"]["id"], proponer(client, m["equipos"][0], m["areas"][0]).json()
    aprobar(client, docente, p["id"])
    aprobar(client, docente, p["id"])
    assert client.get(f"/api/teacher/proposals/{pid}", headers=docente).json()["areas"][0]["approved"] == 1
    r = client.put(f"/api/teacher/questions/{p['id']}/review", json={"status": "rejected"}, headers=docente)
    assert r.status_code == 200
    d = client.get(f"/api/teacher/proposals/{pid}", headers=docente).json()
    assert d["areas"][0]["approved"] == 0 and d["ready"] is False and d["counts"]["rejected"] == 1


# ---------------- Partida por rondas ---------------- #

def _banco(client, docente, m, cuantas, equipo=0, prefijo="Pregunta"):
    """Aprueba `cuantas` preguntas del equipo indicado; la correcta es siempre la opción 1 («sí»)."""
    ids = []
    for i in range(cuantas):
        p = proponer(client, m["equipos"][equipo], m["areas"][0], texto=f"{prefijo} {i}", opciones=("no", "sí"), correcta=1,
                     explanation=f"Porque sí ({i})").json()
        aprobar(client, docente, p["id"])
        ids.append(p["id"])
    return ids


def test_no_se_puede_jugar_antes_de_tiempo(client, docente, crear_partida):
    m = crear_partida(min_questions=2)
    h = m["equipos"][0]["headers"]
    assert client.get("/api/game/round", headers=h).json() == {"round": None}
    assert client.post("/api/game/round", headers=h).status_code == 409
    _banco(client, docente, m, 1)
    assert client.post("/api/game/round", headers=h).status_code == 409        # falta una
    sin_areas = crear_partida(areas=())
    assert client.post("/api/game/round", headers=sin_areas["equipos"][0]["headers"]).status_code == 409


def test_ronda_completa_y_marcador(client, docente, crear_partida):
    m = crear_partida(questions_per_round=3)
    _banco(client, docente, m, 5, equipo=0)
    h = m["equipos"][1]["headers"]          # juega el otro equipo

    r = client.post("/api/game/round", headers=h)
    assert r.status_code == 201, r.text
    ronda = r.json()["round"]
    assert (ronda["total"], ronda["answered"], ronda["score"], ronda["finished"]) == (3, 0, 0, False)
    # La pregunta no revela la respuesta ni la explicación
    assert set(ronda["question"]) == {"position", "number", "text", "options", "area", "area_id", "author", "own", "removed", "hint", "has_hint", "time_left"}
    assert ronda["question"]["options"] == ["no", "sí"] and ronda["question"]["area"] == "Deportes"
    assert ronda["question"]["author"] == "Rayos"                               # la escribió el otro equipo
    assert "review" not in ronda and (ronda["compass"], ronda["compass_max"], ronda["results"]) == (0, 24, [])

    # Empezar otra vez o recargar devuelve la misma ronda, no una nueva
    assert client.post("/api/game/round", headers=h).json()["round"]["round_id"] == ronda["round_id"]
    assert client.get("/api/game/round", headers=h).json()["round"]["question"] == ronda["question"]

    vistas, respuestas = [], [1, 0, 1]      # acierto, fallo, acierto
    for elegida in respuestas:
        pregunta = client.get("/api/game/round", headers=h).json()["round"]["question"]
        vistas.append(pregunta["text"])
        r = client.post("/api/game/round/answer", json={"position": pregunta["position"], "selected_index": elegida, "confidence": "high"}, headers=h)
        assert r.status_code == 200, r.text
        cuerpo = r.json()
        assert cuerpo["correct"] is (elegida == 1) and cuerpo["correct_option_index"] == 1
        assert cuerpo["explanation"].startswith("Porque sí")
        # Una pregunta se responde una sola vez: repetir el envío no vale ni salta a la siguiente
        repetido = client.post("/api/game/round/answer", json={"position": pregunta["position"], "selected_index": 1, "confidence": "high"}, headers=h)
        assert repetido.status_code == 409
    assert len(set(vistas)) == 3                                                # sin repetir
    final = cuerpo["round"]
    assert (final["answered"], final["score"], final["finished"], final["question"]) == (3, 2, True, None)
    assert client.get("/api/game/round", headers=h).json() == {"round": None}   # ya no hay ronda abierta

    marcador = client.get(f"/api/teacher/proposals/{m['partida']['id']}/scoreboard", headers=docente).json()
    assert marcador["game"]["name"] == "Trimestre 1"
    assert marcador["teams"][0] == {"team_id": m["equipos"][1]["id"], "team_name": "Truenos", "rounds": 1,
                                    "best": {"score": 2, "total": 3}, "last": {"score": 2, "total": 3},
                                    "compass": {"total": 16, "best": 16}, "playing": False}
    assert marcador["teams"][1]["best"] is None and marcador["teams"][1]["rounds"] == 0
    visto = client.get("/api/game/scoreboard", headers=h).json()
    assert visto["teams"] == marcador["teams"] and visto["own_team_id"] == m["equipos"][1]["id"]
    assert client.get(f"/api/teacher/proposals/{m['partida']['id']}", headers=docente).json()["teams"][1]["rounds"] == 1


def test_respuesta_fuera_de_rango_o_sin_ronda(client, docente, crear_partida):
    m = crear_partida()
    _banco(client, docente, m, 1)
    h = m["equipos"][1]["headers"]
    assert client.post("/api/game/round/answer", json={"position": 0, "selected_index": 0, "confidence": "high"}, headers=h).status_code == 409   # sin ronda
    pregunta = client.post("/api/game/round", headers=h).json()["round"]["question"]
    assert client.post("/api/game/round/answer", json={"position": pregunta["position"], "selected_index": 5, "confidence": "high"}, headers=h).status_code == 422
    assert client.post("/api/game/round/answer", json={"position": pregunta["position"], "selected_index": -1, "confidence": "high"}, headers=h).status_code == 422
    assert client.post("/api/game/round/answer", json={"position": pregunta["position"] + 1, "selected_index": 0, "confidence": "high"}, headers=h).status_code == 409


def test_la_ronda_prefiere_preguntas_de_otros_equipos(client, docente, crear_partida):
    m = crear_partida(questions_per_round=3)
    _banco(client, docente, m, 3, equipo=0, prefijo="De Rayos")
    _banco(client, docente, m, 3, equipo=1, prefijo="De Truenos")
    h = m["equipos"][0]["headers"]          # juega Rayos: le tocan las de Truenos
    textos = []
    for _ in range(3):
        pregunta = client.post("/api/game/round", headers=h).json()["round"]["question"]
        textos.append(pregunta["text"])
        client.post("/api/game/round/answer", json={"position": pregunta["position"], "selected_index": 1, "confidence": "high"}, headers=h)
    assert all(t.startswith("De Truenos") for t in textos)


def test_ronda_con_menos_preguntas_que_las_pedidas(client, docente, crear_partida):
    m = crear_partida(questions_per_round=10)
    _banco(client, docente, m, 2)
    assert client.post("/api/game/round", headers=m["equipos"][1]["headers"]).json()["round"]["total"] == 2


def test_retirar_una_pregunta_a_mitad_de_ronda(client, docente, crear_partida):
    m = crear_partida(questions_per_round=2)
    ids = _banco(client, docente, m, 2)
    h = m["equipos"][1]["headers"]
    assert client.post("/api/game/round", headers=h).json()["round"]["total"] == 2
    for pid in ids:      # el docente retira las dos mientras el equipo juega
        client.put(f"/api/teacher/questions/{pid}/review", json={"status": "rejected"}, headers=docente)
    # La ronda se cierra sola en vez de quedarse colgada, y no cuenta en el marcador
    assert client.get("/api/game/round", headers=h).json() == {"round": None}
    marcador = client.get(f"/api/teacher/proposals/{m['partida']['id']}/scoreboard", headers=docente).json()
    assert all(f["rounds"] == 0 and f["playing"] is False for f in marcador["teams"])


def test_dos_inicios_a_la_vez_dejan_una_sola_ronda(client, docente, crear_partida):
    """Doble clic o dos pestañas: no puede quedar una ronda fantasma «jugando»."""
    from concurrent.futures import ThreadPoolExecutor
    from app.core.database import SessionLocal
    from app.domains.quiz.models import GameRound
    m = crear_partida()
    _banco(client, docente, m, 2)
    equipo = m["equipos"][1]
    with ThreadPoolExecutor(max_workers=4) as hilos:
        respuestas = list(hilos.map(lambda _: client.post("/api/game/round", headers=equipo["headers"]), range(4)))
    assert all(r.status_code == 201 for r in respuestas)
    assert len({r.json()["round"]["round_id"] for r in respuestas}) == 1
    with SessionLocal() as db:
        assert db.query(GameRound).filter(GameRound.team_id == equipo["id"]).count() == 1


def test_una_clase_entera_enviando_a_la_vez(client, docente, crear_partida):
    """Muchos equipos escribiendo en el mismo instante: ninguna petición falla ni se pierde."""
    from concurrent.futures import ThreadPoolExecutor
    m = crear_partida(equipos=tuple(f"Equipo {i}" for i in range(12)))
    area = m["areas"][0]

    def enviar(n):
        equipo = m["equipos"][n % 12]
        return proponer(client, equipo, area, texto=f"¿Pregunta simultánea {n}?").status_code

    with ThreadPoolExecutor(max_workers=12) as hilos:
        estados = list(hilos.map(enviar, range(48)))
    assert estados == [201] * 48
    detalle = client.get(f"/api/teacher/proposals/{m['partida']['id']}", headers=docente).json()
    assert detalle["counts"]["pending"] == 48 and all(e["proposed"] == 4 for e in detalle["teams"])


# ---------------- Brújula ---------------- #

def test_matriz_de_la_brujula():
    from app.domains.quiz.brujula import MATRIZ, puntos
    assert [puntos(c, a) for c in ("high", "medium", "low") for a in (True, False)] == [8, 0, 6, 2, 4, 3]
    assert puntos(None, True) == 0 and puntos("high", None) == 0           # rondas anteriores a la Brújula
    # Ser sincero es la mejor estrategia: cada color es el mejor en su tramo de seguridad
    def mejor(p):
        return max(MATRIZ, key=lambda c: MATRIZ[c][0] * p + MATRIZ[c][1] * (1 - p))
    assert {mejor(p / 100) for p in range(0, 33)} == {"low"}
    assert {mejor(p / 100) for p in range(34, 50)} == {"medium"}
    assert {mejor(p / 100) for p in range(51, 101)} == {"high"}
    # Nunca resta, y acertar vale más que fallar con el mismo color
    assert all(f >= 0 and a > f for a, f in MATRIZ.values())


def test_ronda_con_brujula_y_repaso(client, docente, crear_partida):
    m = crear_partida(questions_per_round=3)
    _banco(client, docente, m, 3, equipo=0)
    h = m["equipos"][1]["headers"]
    client.post("/api/game/round", headers=h)
    jugadas = [("high", 1, 8), ("low", 0, 3), ("medium", 1, 6)]                # (semáforo, elegida, puntos)
    for confianza, elegida, esperados in jugadas:
        pregunta = client.get("/api/game/round", headers=h).json()["round"]["question"]
        sin_semaforo = client.post("/api/game/round/answer", json={"position": pregunta["position"], "selected_index": elegida}, headers=h)
        assert sin_semaforo.status_code == 422
        inventado = client.post("/api/game/round/answer", json={"position": pregunta["position"], "selected_index": elegida,
                                                                  "confidence": "total"}, headers=h)
        assert inventado.status_code == 422
        r = client.post("/api/game/round/answer", json={"position": pregunta["position"], "selected_index": elegida,
                                                          "confidence": confianza}, headers=h).json()
        assert (r["confidence"], r["compass_points"]) == (confianza, esperados)
    final = r["round"]
    assert (final["score"], final["compass"], final["compass_max"], final["finished"]) == (2, 17, 24, True)
    assert final["results"] == [{"correct": True, "confidence": "high"}, {"correct": False, "confidence": "low"},
                                {"correct": True, "confidence": "medium"}]
    # Al terminar llega el repaso completo, con respuestas, explicaciones y autoría
    repaso = final["review"]
    assert len(repaso) == 3 and {x["author"] for x in repaso} == {"Rayos"}
    assert sorted(x["compass_points"] for x in repaso) == [3, 6, 8]
    assert all(x["correct_option_index"] == 1 and x["explanation"].startswith("Porque sí") for x in repaso)
    fila = client.get(f"/api/teacher/proposals/{m['partida']['id']}/scoreboard", headers=docente).json()["teams"][0]
    assert fila["compass"] == {"total": 17, "best": 17}


def test_la_explicacion_es_obligatoria(client, crear_partida):
    m = crear_partida()
    e, a = m["equipos"][0], m["areas"][0]
    cuerpo = {"area_id": a["id"], "question_text": "¿Sin explicación?", "options": ["a", "b"], "correct_option_index": 0}
    assert client.post("/api/student/proposals", json=cuerpo, headers=e["headers"]).status_code == 422
    assert client.post("/api/student/proposals", json={**cuerpo, "explanation": "   "}, headers=e["headers"]).status_code == 422
    assert client.post("/api/student/proposals", json={**cuerpo, "explanation": "Porque sí."}, headers=e["headers"]).status_code == 201


def test_pregunta_importada_sin_autor(client, docente, crear_partida):
    m = crear_partida(min_questions=1, questions_per_round=1)
    banco = {"format": "edumind-quiz", "version": 1,
             "questions": [{"area": "Deportes", "text": "¿Importada?", "options": ["a", "b"], "correct_option_index": 0}]}
    r = client.post(f"/api/teacher/proposals/{m['partida']['id']}/import", json=banco, headers=docente)
    assert r.status_code == 200, r.text
    ronda = client.post("/api/game/round", headers=m["equipos"][0]["headers"]).json()["round"]
    assert ronda["question"]["author"] is None


# ---------------- Valorar preguntas ---------------- #

def test_valorar_preguntas_y_resumenes(client, docente, crear_partida, otra_docente):
    m = crear_partida(questions_per_round=2)
    pid = m["partida"]["id"]
    _banco(client, docente, m, 2, equipo=0, prefijo="De Rayos")
    rayos, truenos = m["equipos"][0]["headers"], m["equipos"][1]["headers"]

    ronda = client.post("/api/game/round", headers=truenos).json()["round"]
    rid = ronda["round_id"]
    url = f"/api/game/rounds/{rid}/rating"
    assert ronda["question"]["own"] is False
    # No se valora antes de responder
    assert client.post(url, json={"position": ronda["question"]["position"], "rating": "clear"}, headers=truenos).status_code == 409
    for elegida in (1, 0):
        q = client.get("/api/game/round", headers=truenos).json()["round"]["question"]
        r = client.post("/api/game/round/answer", json={"position": q["position"], "selected_index": elegida, "confidence": "high"}, headers=truenos).json()
        assert r["position"] == q["position"]
    final = r["round"]
    primera, segunda = sorted(final["review"], key=lambda x: x["number"])
    assert primera["rating"] is None and primera["own"] is False

    # Valorar, cambiar de opinión y valores no válidos
    assert client.post(url, json={"position": primera["position"], "rating": "inventada"}, headers=truenos).status_code == 422
    assert client.post(url, json={"position": 99, "rating": "clear"}, headers=truenos).status_code == 404
    assert client.post(url, json={"position": primera["position"], "rating": "clear"}, headers=truenos).json() == {"position": primera["position"], "rating": "clear"}
    assert client.post(url, json={"position": primera["position"], "rating": "confusing"}, headers=truenos).status_code == 200
    assert client.post(url, json={"position": segunda["position"], "rating": "easy"}, headers=truenos).status_code == 200
    # La ronda es de Truenos: Rayos no puede valorar en ella
    assert client.post(url, json={"position": primera["position"], "rating": "easy"}, headers=rayos).status_code == 404

    # El equipo autor ve el resumen de sus preguntas, sin saber quién valoró
    resumen = client.get("/api/student/ratings", headers=rayos).json()
    assert len(resumen) == 2 and {f["author"] for f in resumen} == {"Rayos"}
    assert resumen[0]["ratings"] == {"clear": 0, "confusing": 1, "easy": 0}           # la confusa, primero
    assert sum(f["played"] for f in resumen) == 2 and sum(f["correct"] for f in resumen) == 1
    assert client.get("/api/student/ratings", headers=truenos).json() == []            # Truenos no ha escrito ninguna

    # El docente ve lo mismo para toda la partida; otra docente no
    docente_ve = client.get(f"/api/teacher/proposals/{pid}/ratings", headers=docente).json()
    assert docente_ve == resumen
    assert client.get(f"/api/teacher/proposals/{pid}/ratings", headers=otra_docente).status_code == 404


def test_las_preguntas_propias_no_se_valoran(client, docente, crear_partida):
    m = crear_partida(questions_per_round=1)
    _banco(client, docente, m, 1, equipo=0)
    h = m["equipos"][0]["headers"]            # solo hay preguntas de Rayos y juega Rayos
    q = client.post("/api/game/round", headers=h).json()["round"]
    assert q["question"]["own"] is True
    r = client.post("/api/game/round/answer", json={"position": q["question"]["position"], "selected_index": 1, "confidence": "low"}, headers=h).json()
    assert r["round"]["review"][0]["own"] is True
    assert client.post(f"/api/game/rounds/{q['round_id']}/rating", json={"position": 0, "rating": "easy"}, headers=h).status_code == 409


# ---------------- Comodines y tiempo ---------------- #

def _banco_con_pista(client, docente, m, cuantas, pista="Pensad en el corazón"):
    """Preguntas de 4 opciones de Rayos; la correcta es la A. La primera lleva pista."""
    for i in range(cuantas):
        extra = {"hint": pista} if i == 0 else {"hint": "   "}          # vacía = sin pista
        p = proponer(client, m["equipos"][0], m["areas"][0], texto=f"Pregunta {i}", opciones=("a", "b", "c", "d"), correcta=0,
                     explanation="Porque sí.", **extra).json()
        assert p["hint"] == (pista if i == 0 else None)
        aprobar(client, docente, p["id"])


def test_comodines_50_50_y_pista(client, docente, crear_partida):
    m = crear_partida(num_options=4, questions_per_round=2)
    _banco_con_pista(client, docente, m, 2)
    h = m["equipos"][1]["headers"]
    ronda = client.post("/api/game/round", headers=h).json()["round"]
    assert ronda["wildcards"] == {"fifty": True, "hint": True} and ronda["seconds"] == 0
    q = ronda["question"]
    assert q["removed"] == [] and q["hint"] is None and q["time_left"] is None
    url = "/api/game/round/wildcard"
    assert client.post(url, json={"position": q["position"] + 1, "kind": "fifty"}, headers=h).status_code == 409   # no es la actual
    assert client.post(url, json={"position": q["position"], "kind": "otro"}, headers=h).status_code == 422

    # 50/50: quita dos incorrectas, nunca la correcta; una sola vez por ronda
    r = client.post(url, json={"position": q["position"], "kind": "fifty"}, headers=h).json()["round"]
    quitadas = r["question"]["removed"]
    assert len(quitadas) == 2 and 0 not in quitadas and r["wildcards"]["fifty"] is False
    assert client.post(url, json={"position": q["position"], "kind": "fifty"}, headers=h).status_code == 409
    assert client.get("/api/game/round", headers=h).json()["round"]["question"]["removed"] == quitadas   # se mantiene al recargar
    # No se puede responder una opción quitada
    assert client.post("/api/game/round/answer", json={"position": q["position"], "selected_index": quitadas[0], "confidence": "high"}, headers=h).status_code == 422

    # Pista: solo en preguntas que la tienen
    if q["has_hint"]:
        r = client.post(url, json={"position": q["position"], "kind": "hint"}, headers=h).json()["round"]
        assert r["question"]["hint"] == "Pensad en el corazón" and r["wildcards"]["hint"] is False
    else:
        assert client.post(url, json={"position": q["position"], "kind": "hint"}, headers=h).status_code == 409
    r = client.post("/api/game/round/answer", json={"position": q["position"], "selected_index": 0, "confidence": "medium"}, headers=h).json()
    assert r["correct"] is True and r["timed_out"] is False
    final = client.post("/api/game/round/answer", json={"position": r["round"]["question"]["position"], "selected_index": 0, "confidence": "high"}, headers=h).json()["round"]
    assert sum(x["fifty_used"] for x in final["review"]) == 1


def test_el_50_50_necesita_tres_opciones(client, docente, crear_partida):
    m = crear_partida(num_options=2, questions_per_round=1)
    _banco(client, docente, m, 1)
    h = m["equipos"][1]["headers"]
    q = client.post("/api/game/round", headers=h).json()["round"]["question"]
    assert client.post("/api/game/round/wildcard", json={"position": q["position"], "kind": "fifty"}, headers=h).status_code == 409


def test_pista_en_la_exportacion_e_importacion(client, docente, crear_partida):
    m = crear_partida(num_options=4)
    _banco_con_pista(client, docente, m, 1)
    pid = m["partida"]["id"]
    banco = client.get(f"/api/teacher/proposals/{pid}/export", params={"kind": "bank"}, headers=docente).json()
    assert banco["questions"][0]["hint"] == "Pensad en el corazón"
    otra = crear_partida(num_options=4)
    assert client.post(f"/api/teacher/proposals/{otra['partida']['id']}/import", json=banco, headers=docente).json()["imported"] == 1
    sin_pista = {**banco, "questions": [{k: v for k, v in banco["questions"][0].items() if k != "hint"} | {"text": "Otra"}]}
    assert client.post(f"/api/teacher/proposals/{otra['partida']['id']}/import", json=sin_pista, headers=docente).json()["imported"] == 1


def test_tiempo_por_pregunta(client, docente, crear_partida):
    from datetime import datetime, timedelta, timezone
    from app.core.database import SessionLocal
    from app.domains.quiz.models import RoundQuestion

    m = crear_partida(questions_per_round=3)
    pid = m["partida"]["id"]
    _banco(client, docente, m, 3)
    url = f"/api/teacher/proposals/{pid}"
    assert client.put(url, json={"seconds_per_question": 45}, headers=docente).status_code == 422
    assert client.put(url, json={"seconds_per_question": 30}, headers=docente).json()["seconds_per_question"] == 30
    h = m["equipos"][1]["headers"]
    assert client.get("/api/student/panel", headers=h).json()["game"]["seconds_per_question"] == 30

    ronda = client.post("/api/game/round", headers=h).json()["round"]
    q = ronda["question"]
    assert ronda["seconds"] == 30 and 0 < q["time_left"] <= 30

    # Se acaba el tiempo sin elegir: no respondida, sin acierto y 0 de Brújula
    r = client.post("/api/game/round/answer", json={"position": q["position"], "selected_index": None}, headers=h).json()
    assert (r["timed_out"], r["correct"], r["compass_points"]) == (True, False, 0)
    # El reloj de la siguiente no empieza mientras se lee la corrección; sí al pedirla
    assert r["round"]["question"]["time_left"] == 30
    q = client.get("/api/game/round", headers=h).json()["round"]["question"]

    # Una respuesta que llega mucho después del tiempo cuenta como no respondida
    with SessionLocal() as db:
        fila = db.query(RoundQuestion).filter(RoundQuestion.round_id == ronda["round_id"], RoundQuestion.position == q["position"]).one()
        fila.shown_at = datetime.now(timezone.utc) - timedelta(seconds=60)
        db.commit()
    assert client.get("/api/game/round", headers=h).json()["round"]["question"]["time_left"] == 0
    r = client.post("/api/game/round/answer", json={"position": q["position"], "selected_index": 1, "confidence": "high"}, headers=h).json()
    assert r["timed_out"] is True and r["compass_points"] == 0

    # A tiempo, con lo elegido: cuenta normal
    q = client.get("/api/game/round", headers=h).json()["round"]["question"]
    r = client.post("/api/game/round/answer", json={"position": q["position"], "selected_index": 1, "confidence": "high"}, headers=h).json()
    assert (r["timed_out"], r["correct"], r["compass_points"]) == (False, True, 8)
    assert [x["timed_out"] for x in sorted(r["round"]["review"], key=lambda x: x["number"])] == [True, True, False]


def test_sin_tiempo_hay_que_elegir(client, docente, crear_partida):
    m = crear_partida()
    _banco(client, docente, m, 1)
    h = m["equipos"][1]["headers"]
    q = client.post("/api/game/round", headers=h).json()["round"]["question"]
    assert client.post("/api/game/round/answer", json={"position": q["position"], "selected_index": None}, headers=h).status_code == 422
