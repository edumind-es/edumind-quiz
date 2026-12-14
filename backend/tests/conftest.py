"""Pruebas del backend con una BD SQLite temporal y una clave de pruebas."""
import os
import sys
import tempfile
from pathlib import Path

import pytest

# Las variables deben estar antes de importar la app (se leen al cargar el módulo)
_tmpdir = tempfile.mkdtemp(prefix="quiz-test-")
os.environ["DATABASE_URL"] = f"sqlite:///{_tmpdir}/pruebas.db"
os.environ["SECRET_KEY"] = "clave-solo-para-pruebas-con-mas-de-32-caracteres"
os.environ["ALLOW_TEACHER_REGISTRATION"] = "true"
os.environ["BACKUP_DIR"] = f"{_tmpdir}/copias"
os.environ["BACKUP_KEEP"] = "3"
os.environ.pop("PURGE_DAY", None)   # por defecto: 31 de agosto
# Un frontend de mentira para probar que el backend lo sirve
_frontend = Path(_tmpdir) / "frontend"
(_frontend / "assets").mkdir(parents=True)
(_frontend / "index.html").write_text("<!doctype html><title>Quiz de prueba</title>", encoding="utf-8")
(_frontend / "assets" / "app-abc123.js").write_text("console.log('hola')", encoding="utf-8")
(_frontend / "logo.png").write_bytes(b"png")
(_frontend / "sw.js").write_text("// copia sin conexión", encoding="utf-8")
(_frontend / "manifest.webmanifest").write_text("{}", encoding="utf-8")
(Path(_tmpdir) / "secreto.txt").write_text("no debe servirse", encoding="utf-8")
os.environ["FRONTEND_DIR"] = str(_frontend)

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from fastapi.testclient import TestClient  # noqa: E402
from main import app  # noqa: E402

CONTRASENA = "secreta123"


@pytest.fixture(scope="session")
def client():
    with TestClient(app) as c:
        yield c


def alta_docente(client, usuario):
    """Registra un docente y devuelve las cabeceras con su token."""
    r = client.post("/api/auth/register", json={"username": usuario, "password": CONTRASENA})
    assert r.status_code == 200, r.text
    r = client.post("/api/auth/token", data={"username": usuario, "password": CONTRASENA})
    assert r.status_code == 200, r.text
    return {"Authorization": f"Bearer {r.json()['access_token']}"}


@pytest.fixture(scope="session")
def docente(client):
    return alta_docente(client, "maestra")


@pytest.fixture(scope="session")
def otra_docente(client):
    return alta_docente(client, "vecina")


def entrar(client, pin):
    """Entra con el PIN (en el cuerpo) y devuelve las cabeceras del equipo."""
    r = client.post("/api/auth/team/login", json={"pin": pin})
    assert r.status_code == 200, r.text
    return {"Authorization": f"Bearer {r.json()['access_token']}"}


@pytest.fixture
def crear_partida(client, docente):
    """Devuelve una función que monta aula + partida + áreas + equipos ya con sesión.
    Cada prueba crea la suya para no depender de lo que hagan las demás."""
    def _crear(areas=("Deportes",), equipos=("Rayos", "Truenos"), cabeceras=None, **ajustes):
        h = cabeceras or docente
        ajustes = {"min_questions": 1, "num_options": 2, "questions_per_round": 3, **ajustes}
        aula = client.post("/api/teacher/classrooms", json={"name": "6.º A"}, headers=h).json()
        partida = client.post("/api/teacher/proposals", json={"name": "Trimestre 1", "classroom_id": aula["id"], **ajustes}, headers=h).json()
        lista_areas = [client.post("/api/teacher/areas", json={"name": n, "proposal_id": partida["id"]}, headers=h).json() for n in areas]
        lista_equipos = []
        for nombre in equipos:
            e = client.post("/api/teacher/teams", json={"name": nombre, "proposal_id": partida["id"]}, headers=h).json()
            lista_equipos.append({**e, "headers": entrar(client, e["pin"])})
        return {"aula": aula, "partida": partida, "areas": lista_areas, "equipos": lista_equipos}
    return _crear


def proponer(client, equipo, area, texto="¿Capital de Galicia?", opciones=("Santiago", "Lugo"), correcta=0, **extra):
    cuerpo = {"area_id": area["id"], "question_text": texto, "options": list(opciones),
              "correct_option_index": correcta, "explanation": "Explicación de ejemplo.", **extra}
    return client.post("/api/student/proposals", json=cuerpo, headers=equipo["headers"])


def aprobar(client, docente, propuesta_id):
    r = client.put(f"/api/teacher/questions/{propuesta_id}/review", json={"status": "validated"}, headers=docente)
    assert r.status_code == 200, r.text
    return r.json()


@pytest.fixture(autouse=True)
def sin_bloqueos():
    """Cada prueba empieza con el contador de intentos fallidos a cero."""
    from app.core import limite
    limite.reiniciar()
    yield
    limite.reiniciar()
