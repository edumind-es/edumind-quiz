"""Exportar, importar, cuenta del docente, caducidad, copias de seguridad e instancia."""
import json
from datetime import date, datetime, timezone

import pytest

from conftest import CONTRASENA, alta_docente, aprobar, entrar, proponer


def _partida_con_contenido(client, docente, crear_partida, **ajustes):
    """Dos preguntas aprobadas, una devuelta y una ronda jugada."""
    m = crear_partida(areas=("Deportes", "Salud"), **ajustes)
    e1, e2 = m["equipos"]
    p1 = proponer(client, e1, m["areas"][0], texto="¿Capital de Galicia?", opciones=("Santiago", "Lugo"), correcta=0, explanation="Desde 1982.").json()
    p2 = proponer(client, e1, m["areas"][1], texto="=1+1 ¿cuánto es?", opciones=("2", "3"), correcta=0).json()
    p3 = proponer(client, e2, m["areas"][0], texto="¿Pendiente de corregir?", opciones=("sí", "no"), correcta=0).json()
    aprobar(client, docente, p1["id"])
    aprobar(client, docente, p2["id"])
    client.put(f"/api/teacher/questions/{p3['id']}/review", json={"status": "returned", "teacher_feedback": "Concretad más"}, headers=docente)
    ronda = client.post("/api/game/round", headers=e2["headers"]).json()["round"]
    client.post("/api/game/round/answer", json={"position": ronda["question"]["position"], "selected_index": 0, "confidence": "high"}, headers=e2["headers"])
    return m


# ---------------- Exportar ---------------- #

def test_exportar_partida_completa_y_banco(client, docente, otra_docente, crear_partida):
    m = _partida_con_contenido(client, docente, crear_partida)
    pid = m["partida"]["id"]

    r = client.get(f"/api/teacher/proposals/{pid}/export", headers=docente)
    assert r.status_code == 200 and "attachment" in r.headers["content-disposition"] and "trimestre-1-completa.json" in r.headers["content-disposition"]
    assert r.headers["cache-control"] == "no-store"
    completo = r.json()
    assert (completo["format"], completo["version"], completo["kind"]) == ("edumind-quiz", 1, "full")
    assert completo["game"]["name"] == "Trimestre 1" and completo["areas"] == ["Deportes", "Salud"]
    assert completo["teams"] == [{"name": "Rayos"}, {"name": "Truenos"}]
    assert sorted(q["status"] for q in completo["questions"]) == ["returned", "validated", "validated"]
    devuelta = next(q for q in completo["questions"] if q["status"] == "returned")
    assert devuelta["team"] == "Truenos" and devuelta["teacher_feedback"] == "Concretad más" and len(devuelta["history"]) == 2
    assert completo["rounds"][0]["team"] == "Truenos" and completo["rounds"][0]["total"] == 2
    # Ni PIN ni identificadores internos
    for e in m["equipos"]:
        assert e["pin"] not in r.text
    assert "access_pin" not in r.text and "hashed_password" not in r.text

    banco = client.get(f"/api/teacher/proposals/{pid}/export", params={"kind": "bank"}, headers=docente).json()
    assert banco["kind"] == "bank" and "teams" not in banco and "rounds" not in banco
    assert [q["text"] for q in banco["questions"]] == ["¿Capital de Galicia?", "=1+1 ¿cuánto es?"]
    assert set(banco["questions"][0]) == {"area", "text", "options", "correct_option_index", "explanation", "hint"}

    assert client.get(f"/api/teacher/proposals/{pid}/export", params={"kind": "otro"}, headers=docente).status_code == 422
    for ruta in ("export", "export.csv", "bank"):
        assert client.get(f"/api/teacher/proposals/{pid}/{ruta}", headers=otra_docente).status_code == 404
        assert client.get(f"/api/teacher/proposals/{pid}/{ruta}").status_code == 401


def test_exportar_csv(client, docente, crear_partida):
    m = _partida_con_contenido(client, docente, crear_partida)
    r = client.get(f"/api/teacher/proposals/{m['partida']['id']}/export.csv", headers=docente)
    assert r.status_code == 200 and r.headers["content-type"].startswith("text/csv")
    texto = r.content.decode("utf-8")
    assert texto.startswith("﻿")                               # para que Excel lea las tildes
    lineas = texto.lstrip("﻿").split("\r\n")
    assert lineas[0] == "area;pregunta;opcion_a;opcion_b;correcta;explicacion"
    assert lineas[1] == "Deportes;¿Capital de Galicia?;Santiago;Lugo;A;Desde 1982."
    # Una celda que empieza por «=» no puede ejecutarse como fórmula
    assert lineas[2].startswith("Salud;'=1+1 ¿cuánto es?;")


# ---------------- Importar ---------------- #

def test_importar_un_banco_en_otra_partida(client, docente, otra_docente, crear_partida):
    origen = _partida_con_contenido(client, docente, crear_partida)
    banco = client.get(f"/api/teacher/proposals/{origen['partida']['id']}/export", params={"kind": "bank"}, headers=docente).json()

    destino = crear_partida(areas=("Deportes",))        # «Salud» no existe: se creará
    pid, url = destino["partida"]["id"], f"/api/teacher/proposals/{destino['partida']['id']}/import"
    assert client.post(url, json=banco, headers=otra_docente).status_code == 404
    r = client.post(url, json=banco, headers=docente)
    assert r.status_code == 200, r.text
    assert r.json() == {"imported": 2, "skipped_not_approved": 0, "skipped_options": 0, "skipped_duplicates": 0, "areas_created": 1}
    # Importar lo mismo otra vez no duplica
    assert client.post(url, json=banco, headers=docente).json()["skipped_duplicates"] == 2

    detalle = client.get(f"/api/teacher/proposals/{pid}", headers=docente).json()
    assert [(a["name"], a["approved"]) for a in detalle["areas"]] == [("Deportes", 1), ("Salud", 1)] and detalle["ready"] is True
    lista = client.get(f"/api/teacher/proposals/{pid}/bank", headers=docente).json()
    assert lista["total"] == 2 and [q["text"] for q in lista["imported"]] == ["¿Capital de Galicia?", "=1+1 ¿cuánto es?"]

    # Se puede jugar con ellas, y la pregunta sigue sin revelar la respuesta
    ronda = client.post("/api/game/round", headers=destino["equipos"][0]["headers"])
    assert ronda.status_code == 201 and "correct" not in ronda.text

    # Borrar una importada: solo su dueña
    qid = lista["imported"][0]["id"]
    assert client.delete(f"/api/teacher/bank/{qid}", headers=otra_docente).status_code == 404
    assert client.delete(f"/api/teacher/bank/{qid}", headers=docente).status_code == 204
    assert client.get(f"/api/teacher/proposals/{pid}/bank", headers=docente).json()["total"] == 1


def test_importar_una_exportacion_completa_solo_trae_las_aprobadas(client, docente, crear_partida):
    origen = _partida_con_contenido(client, docente, crear_partida)
    completo = client.get(f"/api/teacher/proposals/{origen['partida']['id']}/export", headers=docente).json()
    destino = crear_partida(areas=())
    r = client.post(f"/api/teacher/proposals/{destino['partida']['id']}/import", json=completo, headers=docente).json()
    assert (r["imported"], r["skipped_not_approved"], r["areas_created"]) == (2, 1, 2)


def test_importar_rechaza_o_salta_lo_que_no_encaja(client, docente, crear_partida):
    m = crear_partida(num_options=2)
    url = f"/api/teacher/proposals/{m['partida']['id']}/import"

    def banco(*preguntas, **cabecera):
        return {"format": "edumind-quiz", "version": 1, "questions": list(preguntas), **cabecera}

    buena = {"area": "Deportes", "text": "¿Vale?", "options": ["sí", "no"], "correct_option_index": 0}
    assert client.post(url, json=banco(buena, format="otra-cosa"), headers=docente).status_code == 422
    assert client.post(url, json=banco(buena, version=2), headers=docente).status_code == 422
    assert client.post(url, json=banco(), headers=docente).status_code == 422                               # vacío
    assert client.post(url, json=banco(*[buena] * 501), headers=docente).status_code == 422                 # demasiadas
    assert client.post(url, json=banco({**buena, "text": "x" * 501}), headers=docente).status_code == 422
    assert client.post(url, json={"cualquier": "cosa"}, headers=docente).status_code == 422

    r = client.post(url, json=banco(
        buena,
        {**buena, "text": "¿Tres opciones?", "options": ["a", "b", "c"]},          # la partida pide 2
        {**buena, "text": "¿Correcta fuera?", "correct_option_index": 2},
        {**buena, "text": "¿Repetidas?", "options": ["a", "A"]},
        {**buena, "text": "¿vale?"},                                                # misma pregunta, otra caja
    ), headers=docente).json()
    assert (r["imported"], r["skipped_options"], r["skipped_duplicates"]) == (1, 3, 1)

    muchas_areas = banco(*[{**buena, "area": f"Área {i}", "text": f"¿Pregunta {i}?"} for i in range(13)])
    assert client.post(url, json=muchas_areas, headers=docente).status_code == 409
    assert client.get(f"/api/teacher/proposals/{m['partida']['id']}/bank", headers=docente).json()["total"] == 1   # nada a medias


# ---------------- Cuenta ---------------- #

def test_cuenta_cambiar_contrasena_exportar_y_borrar(client, crear_partida):
    h = alta_docente(client, "temporal")
    m = crear_partida(cabeceras=h)
    p = proponer(client, m["equipos"][0], m["areas"][0]).json()
    aprobar(client, h, p["id"])

    assert client.get("/api/teacher/account", headers=h).json() == {"username": "temporal", "email": None, "classrooms": 1}
    assert client.get("/api/teacher/account").status_code == 401

    # Cambiar la contraseña exige la actual y valida la nueva
    url = "/api/teacher/account/password"
    assert client.put(url, json={"current_password": "mala", "new_password": "nuevaclave1"}, headers=h).status_code == 403
    assert client.put(url, json={"current_password": CONTRASENA, "new_password": "corta"}, headers=h).status_code == 422
    assert client.put(url, json={"current_password": CONTRASENA, "new_password": "nuevaclave1"}, headers=h).status_code == 204
    assert client.post("/api/auth/token", data={"username": "temporal", "password": CONTRASENA}).status_code == 401
    assert client.post("/api/auth/token", data={"username": "temporal", "password": "nuevaclave1"}).status_code == 200

    r = client.get("/api/teacher/account/export", headers=h)
    cuenta = r.json()
    assert cuenta["kind"] == "account" and cuenta["user"] == {"username": "temporal", "email": None}
    assert cuenta["classrooms"][0]["name"] == "6.º A" and cuenta["classrooms"][0]["games"][0]["questions"][0]["status"] == "validated"
    assert "hashed_password" not in r.text and "$2b$" not in r.text

    # Borrar la cuenta exige la contraseña y se lo lleva todo
    assert client.post("/api/teacher/account/delete", json={"password": "mala"}, headers=h).status_code == 403
    assert client.post("/api/teacher/account/delete", json={"password": "nuevaclave1"}, headers=h).status_code == 204
    assert client.post("/api/auth/token", data={"username": "temporal", "password": "nuevaclave1"}).status_code == 401
    assert client.get("/api/teacher/classrooms", headers=h).status_code == 401                 # su sesión deja de valer
    assert client.get("/api/student/panel", headers=m["equipos"][0]["headers"]).status_code == 401
    from sqlalchemy import text
    from app.core.database import SessionLocal
    with SessionLocal() as db:
        for tabla, columna, valor in (("classrooms", "id", m["aula"]["id"]), ("proposals", "id", m["partida"]["id"]), ("questions", "proposal_id", m["partida"]["id"])):
            assert db.execute(text(f"SELECT COUNT(*) FROM {tabla} WHERE {columna} = :v"), {"v": valor}).scalar() == 0, tabla


def test_la_contrasena_de_la_cuenta_tambien_tiene_limite_de_intentos(client):
    from app.core import limite
    h = alta_docente(client, "insistente")
    for _ in range(limite.MAX_FALLOS):
        assert client.post("/api/teacher/account/delete", json={"password": "mala"}, headers=h).status_code == 403
    assert client.post("/api/teacher/account/delete", json={"password": CONTRASENA}, headers=h).status_code == 429


# ---------------- Caducidad ---------------- #

def test_fecha_de_purga():
    from app.core.mantenimiento import fecha_de_purga
    assert fecha_de_purga(date(2026, 11, 26)) == date(2027, 8, 31)     # creada en otoño: caduca al acabar ese curso
    assert fecha_de_purga(date(2027, 3, 1)) == date(2027, 8, 31)
    assert fecha_de_purga(date(2027, 8, 30)) == date(2027, 8, 31)
    assert fecha_de_purga(date(2027, 8, 31)) == date(2028, 8, 31)      # creada el mismo día: es del curso siguiente
    assert fecha_de_purga(date(2027, 9, 1)) == date(2028, 8, 31)
    assert fecha_de_purga(None) is None


def test_purga_de_fin_de_curso(client, docente, crear_partida):
    from app.core.database import SessionLocal
    from app.core.mantenimiento import purgar
    from app.domains.classroom.models import Proposal

    vieja, archivada, reciente = crear_partida(), crear_partida(), crear_partida()
    with SessionLocal() as db:
        for m in (vieja, archivada):
            db.get(Proposal, m["partida"]["id"]).created_at = datetime(2025, 10, 1, tzinfo=timezone.utc)
        db.commit()
    client.put(f"/api/teacher/proposals/{archivada['partida']['id']}", json={"archived": True}, headers=docente)

    def existe(m):
        return client.get(f"/api/teacher/proposals/{m['partida']['id']}", headers=docente).status_code == 200

    # El panel avisa de la fecha; la archivada no caduca
    assert client.get(f"/api/teacher/proposals/{vieja['partida']['id']}", headers=docente).json()["purge_on"] == "2026-08-31"
    assert client.get(f"/api/teacher/proposals/{archivada['partida']['id']}", headers=docente).json()["purge_on"] is None

    assert purgar(hoy=date(2026, 8, 30)) == 0 and existe(vieja)          # el día antes, nada
    assert purgar(hoy=date(2026, 8, 31)) == 1
    assert not existe(vieja) and existe(archivada) and existe(reciente)
    assert purgar(hoy=date(2026, 8, 31)) == 0                             # repetir no borra nada más
    # El equipo de la partida purgada ya no entra
    assert client.post("/api/auth/team/login", json={"pin": vieja["equipos"][0]["pin"]}).status_code == 401


def test_purga_desactivada(client, docente, crear_partida, monkeypatch):
    from app.core import mantenimiento
    m = crear_partida()
    monkeypatch.setattr(mantenimiento, "DIA_DE_PURGA", None)
    assert mantenimiento.purgar(hoy=date(2099, 1, 1)) == 0
    assert client.get(f"/api/teacher/proposals/{m['partida']['id']}", headers=docente).json()["purge_on"] is None


def test_dia_de_purga_mal_escrito_impide_arrancar(monkeypatch):
    import importlib
    from app.core import config
    for malo in ("31-08", "agosto", "02-29", "13-01"):
        monkeypatch.setenv("PURGE_DAY", malo)
        with pytest.raises(RuntimeError):
            importlib.reload(config)
    monkeypatch.setenv("PURGE_DAY", "no")
    assert importlib.reload(config).DIA_DE_PURGA is None
    monkeypatch.delenv("PURGE_DAY")
    assert importlib.reload(config).DIA_DE_PURGA == (8, 31)


# ---------------- Copias de seguridad ---------------- #

def test_copia_de_seguridad_y_rotacion(client, docente, crear_partida):
    import sqlite3
    from app.core.mantenimiento import carpeta_de_copias, copia_de_seguridad
    m = crear_partida()
    for dia in range(1, 6):
        copia = copia_de_seguridad(hoy=date(2027, 1, dia))
    nombres = sorted(p.name for p in carpeta_de_copias().glob("edumind_quiz-2027*.db"))
    assert nombres == ["edumind_quiz-20270103.db", "edumind_quiz-20270104.db", "edumind_quiz-20270105.db"]   # BACKUP_KEEP=3
    assert oct(copia.stat().st_mode)[-3:] == "600" and not list(carpeta_de_copias().glob("*.tmp"))
    # La copia es una base válida y contiene los datos
    con = sqlite3.connect(copia)
    assert con.execute("PRAGMA integrity_check").fetchone()[0] == "ok"
    assert con.execute("SELECT name FROM proposals WHERE id = ?", (m["partida"]["id"],)).fetchone()[0] == "Trimestre 1"
    con.close()


# ---------------- Instancia ---------------- #

def test_datos_de_la_instancia(client, monkeypatch):
    from app.version import VERSION
    r = client.get("/api/instance").json()
    assert r == {"name": "", "controller": "", "contact": "", "privacy_url": "", "legal_url": "",
                 "version": VERSION, "registration_open": True, "purge_day": "08-31", "needs_setup": r["needs_setup"]}
    monkeypatch.setenv("INSTANCE_NAME", "CEIP de Ejemplo")
    monkeypatch.setenv("DATA_CONTROLLER", "CEIP de Ejemplo")
    monkeypatch.setenv("CONTACT_EMAIL", "tic@ejemplo.example")
    monkeypatch.setenv("PRIVACY_URL", "https://ejemplo.example/privacidad")
    monkeypatch.setenv("LEGAL_URL", "javascript:alert(1)")        # no es un enlace web: se ignora
    r = client.get("/api/instance").json()
    assert (r["name"], r["contact"], r["privacy_url"], r["legal_url"]) == ("CEIP de Ejemplo", "tic@ejemplo.example", "https://ejemplo.example/privacidad", "")
