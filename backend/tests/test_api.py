"""Acceso, seguridad y cimientos: tokens, registro, PIN, límites, migraciones y salud."""
import json
import time

import jwt
import pytest

from conftest import CONTRASENA, alta_docente, entrar, proponer


def test_rutas_sin_doble_prefijo(client):
    assert client.get("/api/api/game/round").status_code == 404
    # Con prefijo correcto la ruta existe (responde 401 por falta de token, no 404)
    assert client.get("/api/game/round").status_code == 401


def test_rutas_de_datos_exigen_token(client):
    for metodo, ruta in (
        ("get", "/api/teacher/classrooms"), ("post", "/api/teacher/classrooms"), ("delete", "/api/teacher/classrooms/1"),
        ("get", "/api/teacher/proposals/1"), ("delete", "/api/teacher/proposals/1"), ("post", "/api/teacher/areas"),
        ("post", "/api/teacher/teams"), ("post", "/api/teacher/teams/1/pin"), ("delete", "/api/teacher/teams/1"),
        ("get", "/api/teacher/proposals/1/questions"), ("put", "/api/teacher/questions/1/review"),
        ("get", "/api/teacher/proposals/1/scoreboard"),
        ("get", "/api/student/panel"), ("get", "/api/student/proposals"), ("post", "/api/student/proposals"),
        ("put", "/api/student/proposals/1"), ("get", "/api/game/round"), ("post", "/api/game/round"),
        ("post", "/api/game/round/answer"), ("get", "/api/game/scoreboard"),
    ):
        assert getattr(client, metodo)(ruta).status_code == 401, (metodo, ruta)


def test_docente_y_equipo_no_se_confunden(client, docente, crear_partida):
    m = crear_partida()
    equipo = m["equipos"][0]["headers"]
    assert client.get("/api/teacher/classrooms", headers=equipo).status_code == 403
    assert client.get(f"/api/teacher/proposals/{m['partida']['id']}", headers=equipo).status_code == 403
    assert client.get("/api/student/panel", headers=docente).status_code == 403
    assert client.post("/api/game/round", headers=docente).status_code == 403


def test_salud(client):
    from app.version import VERSION
    assert client.get("/api/health").json() == {"status": "ok", "database": "ok", "version": VERSION}


# ---------------- Registro y acceso del docente ---------------- #

def test_registro_cerrado_por_defecto(client, monkeypatch):
    monkeypatch.delenv("ALLOW_TEACHER_REGISTRATION", raising=False)
    assert client.get("/api/auth/register/status").json() == {"open": False}
    r = client.post("/api/auth/register", json={"username": "intruso", "password": CONTRASENA})
    assert r.status_code == 403


def test_registro_no_admite_elegir_rol(client):
    r = client.post("/api/auth/register", json={"username": "listilla", "password": CONTRASENA, "role": "admin"})
    assert r.status_code == 200, r.text
    r = client.post("/api/auth/token", data={"username": "listilla", "password": CONTRASENA})
    assert r.json()["role"] == "teacher"


def test_registro_valida_usuario_contrasena_y_correo(client):
    def alta(**datos):
        return client.post("/api/auth/register", json={"username": "valida", "password": CONTRASENA, **datos})
    assert alta(password="corta").status_code == 422
    assert alta(password="ñ" * 40).status_code == 422          # más de 72 bytes
    assert alta(username="a").status_code == 422
    assert alta(username="con espacio").status_code == 422
    assert alta(username="x" * 51).status_code == 422
    assert alta(email="no-es-un-correo").status_code == 422
    r = alta(password="corta")
    assert isinstance(r.json()["detail"], str) and "password" in r.json()["detail"]
    # Correo vacío equivale a no indicarlo; con mayúsculas se guarda en minúsculas
    assert alta(username="sincorreo", email="  ").status_code == 200
    assert alta(username="concorreo", email="Profe@Centro.ES").status_code == 200
    assert client.post("/api/auth/token", data={"username": "profe@centro.es", "password": CONTRASENA}).status_code == 200


def test_contrasena_enorme_no_rompe_el_acceso(client, docente):
    r = client.post("/api/auth/token", data={"username": "maestra", "password": "x" * 5000})
    assert r.status_code == 401


def test_bloqueo_tras_muchas_contrasenas_fallidas(client, docente):
    from app.core import limite
    for _ in range(limite.MAX_FALLOS):
        assert client.post("/api/auth/token", data={"username": "maestra", "password": "mala"}).status_code == 401
    assert client.post("/api/auth/token", data={"username": "maestra", "password": CONTRASENA}).status_code == 429


# ---------------- PIN de equipo ---------------- #

def test_pin_en_el_cuerpo_y_no_en_la_url(client, crear_partida):
    pin = crear_partida()["equipos"][0]["pin"]
    assert len(pin) == 6 and pin.isdigit()
    assert client.post(f"/api/auth/team/login?pin={pin}").status_code == 422   # en la URL no vale
    incorrecto = "000000" if pin != "000000" else "111111"
    assert client.post("/api/auth/team/login", json={"pin": incorrecto}).status_code == 401
    assert client.post("/api/auth/team/login", json={"pin": pin}).status_code == 200
    assert client.post("/api/auth/team/login", json={"pin": "1" * 13}).status_code == 422


def test_bloqueo_tras_muchos_pin_fallidos(client, crear_partida):
    from app.core import limite
    pin = crear_partida()["equipos"][0]["pin"]
    incorrecto = "000000" if pin != "000000" else "111111"
    for _ in range(limite.MAX_FALLOS):
        assert client.post("/api/auth/team/login", json={"pin": incorrecto}).status_code == 401
    r = client.post("/api/auth/team/login", json={"pin": incorrecto})
    assert r.status_code == 429 and "Retry-After" in r.headers
    # Bloqueada la IP, ni el PIN bueno entra hasta que pase la ventana
    assert client.post("/api/auth/team/login", json={"pin": pin}).status_code == 429
    limite.reiniciar()
    assert client.post("/api/auth/team/login", json={"pin": pin}).status_code == 200


def test_pin_sin_huecos_libres_no_se_queda_colgado(client, docente, crear_partida, monkeypatch):
    """Si no sale ningún PIN libre, responde 503 en vez de entrar en bucle."""
    from app.domains.team import router as team_router
    m = crear_partida()
    ocupado = int(m["equipos"][0]["pin"])
    monkeypatch.setattr(team_router.secrets, "randbelow", lambda n: ocupado)
    r = client.post("/api/teacher/teams", json={"name": "Sin PIN", "proposal_id": m["partida"]["id"]}, headers=docente)
    assert r.status_code == 503


# ---------------- Tokens y configuración ---------------- #

def test_token_caducado_o_manipulado_se_rechaza(client, crear_partida):
    from app.core.security import create_access_token, huella_pin
    equipo = crear_partida()["equipos"][0]
    tid = equipo["id"]
    sin_huella = {"sub": f"team:{tid}", "role": "team", "team_id": tid}
    datos = {**sin_huella, "pin": huella_pin(equipo["pin"])}

    def estado(token):
        return client.get("/api/student/panel", headers={"Authorization": f"Bearer {token}"}).status_code

    assert estado(create_access_token(datos, 5)) == 200
    assert estado(create_access_token(datos, -1)) == 401                      # caducado
    assert estado(jwt.encode(datos, "otra-clave-distinta-de-mas-de-32-caracteres", algorithm="HS256")) == 401
    assert estado(jwt.encode(datos, "", algorithm="none")) == 401             # sin firma
    assert estado("no-es-un-token") == 401
    # Sin la huella del PIN, o con la de otro PIN, el número del equipo no basta
    assert estado(create_access_token(sin_huella, 5)) == 401
    assert estado(create_access_token({**sin_huella, "pin": huella_pin("no-es-su-pin")}, 5)) == 401


def test_duracion_de_sesiones_distinta_para_docente_y_equipo(client, docente, crear_partida):
    from app.core import config

    def minutos(token):
        contenido = jwt.decode(token, options={"verify_signature": False})
        return round((contenido["exp"] - time.time()) / 60)

    t_doc = client.post("/api/auth/token", data={"username": "maestra", "password": CONTRASENA}).json()["access_token"]
    t_eq = client.post("/api/auth/team/login", json={"pin": crear_partida()["equipos"][0]["pin"]}).json()["access_token"]
    assert minutos(t_doc) == config.MINUTOS_SESION_DOCENTE
    assert minutos(t_eq) == config.MINUTOS_SESION_EQUIPO


def test_no_arranca_sin_clave_secreta_propia(monkeypatch):
    import importlib
    from app.core import config
    for mala in ("", "SUPER_SECRET_KEY_CHANGE_ME", "cambia-esto-por-una-clave-aleatoria-larga", "corta", "x" * 31):
        monkeypatch.setenv("SECRET_KEY", mala)
        with pytest.raises(RuntimeError):
            importlib.reload(config)
    monkeypatch.setenv("SECRET_KEY", "clave-solo-para-pruebas-con-mas-de-32-caracteres")
    importlib.reload(config)


# ---------------- Base de datos ---------------- #

def test_claves_ajenas_activas(client):
    from sqlalchemy import text
    from sqlalchemy.exc import IntegrityError
    from app.core.database import SessionLocal, engine
    with engine.connect() as c:
        assert c.execute(text("PRAGMA foreign_keys")).scalar() == 1
    with SessionLocal() as db:
        with pytest.raises(IntegrityError):
            db.execute(text("INSERT INTO areas (name, proposal_id) VALUES ('huérfana', 999999)"))
            db.commit()


def test_fila_antigua_no_revela_la_respuesta(client, docente, crear_partida):
    """Una pregunta guardada con el formato anterior ({texto, correcta}) sale sin la marca."""
    from app.core.database import SessionLocal
    from app.domains.quiz.models import Question
    m = crear_partida()
    antiguo = json.dumps([{"texto": "No", "correcta": False}, {"texto": "Sí", "correcta": True}])
    with SessionLocal() as db:
        db.add(Question(text="¿Formato antiguo?", options_json=antiguo, correct_option_index=1,
                        area_id=m["areas"][0]["id"], proposal_id=m["partida"]["id"]))
        db.commit()
    r = client.post("/api/game/round", headers=m["equipos"][0]["headers"])
    assert r.status_code == 201, r.text
    assert r.json()["round"]["question"]["options"] == ["No", "Sí"]
    assert "correcta" not in r.text and "correct_option_index" not in r.text


def test_migraciones_base_nueva_y_base_anterior_adoptada(tmp_path):
    """Una base creada sin Alembic (anterior a la 0.3.0) se adopta sin perder datos."""
    import sqlite3
    from alembic.script import ScriptDirectory
    from sqlalchemy import create_engine, inspect, text
    from app.core import migraciones
    import app.core.database as bd

    cabeza = ScriptDirectory.from_config(migraciones._configuracion()).get_current_head()

    def migrar_en(ruta):
        motor = create_engine(f"sqlite:///{ruta}")
        original, bd_original = migraciones.engine, bd.engine
        migraciones.engine = bd.engine = motor
        try:
            migraciones.migrar()
        finally:
            migraciones.engine, bd.engine = original, bd_original
        return motor

    # Base nueva: se crean todas las tablas
    nueva = migrar_en(tmp_path / "nueva.db")
    esperadas = {"users", "classrooms", "proposals", "areas", "teams", "question_proposals",
                 "question_history", "questions", "game_rounds", "round_questions"}
    assert esperadas <= set(inspect(nueva).get_table_names())
    with nueva.connect() as c:
        assert c.execute(text("SELECT version_num FROM alembic_version")).scalar() == cabeza

    # Base anterior: tablas ya creadas y con datos, sin tabla alembic_version
    vieja = tmp_path / "vieja.db"
    con = sqlite3.connect(vieja)
    con.executescript("""
        CREATE TABLE users (id INTEGER NOT NULL, email VARCHAR, hashed_password VARCHAR, role VARCHAR, username VARCHAR, PRIMARY KEY (id));
        CREATE TABLE classrooms (id INTEGER NOT NULL, name VARCHAR, teacher_id INTEGER, PRIMARY KEY (id), FOREIGN KEY(teacher_id) REFERENCES users (id));
        CREATE TABLE proposals (id INTEGER NOT NULL, name VARCHAR, classroom_id INTEGER, min_questions INTEGER, num_options INTEGER, PRIMARY KEY (id), FOREIGN KEY(classroom_id) REFERENCES classrooms (id));
        CREATE TABLE areas (id INTEGER NOT NULL, name VARCHAR, proposal_id INTEGER, PRIMARY KEY (id), FOREIGN KEY(proposal_id) REFERENCES proposals (id));
        CREATE TABLE teams (id INTEGER NOT NULL, name VARCHAR, access_pin VARCHAR, players VARCHAR, proposal_id INTEGER, PRIMARY KEY (id), FOREIGN KEY(proposal_id) REFERENCES proposals (id));
        CREATE TABLE question_proposals (id INTEGER NOT NULL, question_text TEXT, options_json TEXT, correct_option_index INTEGER, explanation TEXT, status VARCHAR, teacher_feedback TEXT, team_id INTEGER, area_id INTEGER, PRIMARY KEY (id));
        CREATE TABLE question_history (id INTEGER NOT NULL, question_proposal_id INTEGER, status_changed_to VARCHAR, comment TEXT, timestamp DATETIME, PRIMARY KEY (id));
        CREATE TABLE questions (id INTEGER NOT NULL, text TEXT, options_json TEXT, correct_option_index INTEGER, explanation TEXT, area_id INTEGER, proposal_id INTEGER, origin_proposal_id INTEGER, PRIMARY KEY (id));
        INSERT INTO users (username, hashed_password, role) VALUES ('antigua', 'x', 'teacher');
        INSERT INTO classrooms (name, teacher_id) VALUES ('Aula vieja', 1);
        INSERT INTO proposals (name, classroom_id, min_questions, num_options) VALUES ('Partida vieja', 1, 5, 4);
    """)
    con.commit()
    con.close()
    adoptada = migrar_en(vieja)
    with adoptada.connect() as c:
        assert c.execute(text("SELECT username FROM users")).scalar() == "antigua"
        assert c.execute(text("SELECT version_num FROM alembic_version")).scalar() == cabeza
        # Las partidas que ya existían reciben los ajustes nuevos con su valor por defecto
        assert tuple(c.execute(text("SELECT questions_per_round, archived FROM proposals")).one()) == (10, 0)
        # …y cuentan como creadas hoy, para que no caduquen por sorpresa
        assert c.execute(text("SELECT date(created_at) = date('now') FROM proposals")).scalar() == 1


# ---------------- Sesiones antiguas e identificadores reutilizados ---------------- #
# SQLite vuelve a dar el número más alto que quedó libre. Una sesión antigua no debe
# valer para el equipo (o la cuenta) nuevo que recibe ese mismo número.

# Estas pruebas usan cuentas propias para no gastar el cupo de aulas de «maestra».

def _contenido(cabeceras):
    return jwt.decode(cabeceras["Authorization"].split()[1], options={"verify_signature": False})


def test_sesion_de_equipo_borrado_no_entra_en_el_equipo_nuevo_con_el_mismo_id(client, crear_partida):
    docente = alta_docente(client, "reutiliza1")
    vieja = crear_partida(equipos=("Viejos",), cabeceras=docente)
    sesion_vieja = vieja["equipos"][0]["headers"]
    assert client.get("/api/student/panel", headers=sesion_vieja).status_code == 200
    assert client.delete(f"/api/teacher/classrooms/{vieja['aula']['id']}", headers=docente).status_code == 204

    nueva = crear_partida(equipos=("Nuevos",), cabeceras=docente)
    assert nueva["equipos"][0]["id"] == vieja["equipos"][0]["id"]             # el número se ha reutilizado
    assert client.get("/api/student/panel", headers=sesion_vieja).status_code == 401
    assert client.get("/api/student/panel", headers=nueva["equipos"][0]["headers"]).status_code == 200


def test_sesion_de_equipo_borrado_no_entra_en_el_aula_de_otra_docente(client, crear_partida):
    docente, otra_docente = alta_docente(client, "reutiliza2"), alta_docente(client, "reutiliza3")
    vieja = crear_partida(equipos=("Viejos",), cabeceras=docente)
    sesion_vieja = vieja["equipos"][0]["headers"]
    assert client.delete(f"/api/teacher/classrooms/{vieja['aula']['id']}", headers=docente).status_code == 204

    ajena = crear_partida(equipos=("Ajenos",), cabeceras=otra_docente)
    assert ajena["equipos"][0]["id"] == vieja["equipos"][0]["id"]
    assert client.get("/api/student/panel", headers=sesion_vieja).status_code == 401
    assert client.get("/api/game/scoreboard", headers=sesion_vieja).status_code == 401
    assert proponer(client, {"headers": sesion_vieja}, ajena["areas"][0]).status_code == 401


def test_sesion_de_equipo_borrado_no_entra_en_otro_equipo_de_la_misma_partida(client, crear_partida):
    docente = alta_docente(client, "reutiliza4")
    m = crear_partida(equipos=("Viejos",), cabeceras=docente)
    viejo = m["equipos"][0]
    assert client.delete(f"/api/teacher/teams/{viejo['id']}", headers=docente).status_code == 204
    nuevo = client.post("/api/teacher/teams", json={"name": "Nuevos", "proposal_id": m["partida"]["id"]}, headers=docente).json()
    assert nuevo["id"] == viejo["id"]
    assert client.get("/api/student/panel", headers=viejo["headers"]).status_code == 401
    assert client.get("/api/student/panel", headers=entrar(client, nuevo["pin"])).status_code == 200


def test_sesion_de_cuenta_borrada_no_entra_en_la_cuenta_nueva_con_el_mismo_id(client):
    vieja = alta_docente(client, "efimera")
    assert client.post("/api/teacher/account/delete", json={"password": CONTRASENA}, headers=vieja).status_code == 204
    nueva = alta_docente(client, "sucesora")
    assert _contenido(nueva)["user_id"] == _contenido(vieja)["user_id"]       # el número se ha reutilizado
    client.post("/api/teacher/classrooms", json={"name": "Aula de la sucesora"}, headers=nueva)
    assert client.get("/api/teacher/classrooms", headers=vieja).status_code == 401
    assert client.get("/api/teacher/classrooms", headers=nueva).status_code == 200


def test_pin_nuevo_cierra_las_sesiones_abiertas_con_el_anterior(client, crear_partida):
    docente = alta_docente(client, "reutiliza5")
    equipo = crear_partida(equipos=("Rayos",), cabeceras=docente)["equipos"][0]
    nuevo = client.post(f"/api/teacher/teams/{equipo['id']}/pin", headers=docente).json()["pin"]
    assert client.get("/api/student/panel", headers=equipo["headers"]).status_code == 401
    assert client.get("/api/student/panel", headers=entrar(client, nuevo)).status_code == 200


def test_sesion_de_cuenta_borrada_no_vale_aunque_alguien_fabrique_otro_nombre(client):
    """El token del docente lleva su nombre firmado: con otro nombre y el mismo número no entra."""
    from app.core.security import create_access_token
    h = alta_docente(client, "titular")
    ajeno = create_access_token({"sub": "otro-nombre", "role": "teacher", "user_id": _contenido(h)["user_id"]}, 5)
    assert client.get("/api/teacher/classrooms", headers={"Authorization": f"Bearer {ajeno}"}).status_code == 401
    assert client.get("/api/teacher/classrooms", headers=h).status_code == 200
