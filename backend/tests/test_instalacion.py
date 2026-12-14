"""Un solo servidor para todo: frontend, cabeceras de seguridad y primera instalación."""
import importlib

import pytest

from conftest import CONTRASENA


# ---------------- El backend sirve el frontend ---------------- #

def test_sirve_la_app_y_sus_ficheros(client):
    r = client.get("/")
    assert r.status_code == 200 and "Quiz de prueba" in r.text and r.headers["cache-control"] == "no-cache"
    # Las direcciones de la app (las resuelve el navegador) devuelven la misma página
    for ruta in ("/team", "/teacher/game/7/scoreboard", "/lo-que-sea"):
        assert "Quiz de prueba" in client.get(ruta).text
    js = client.get("/assets/app-abc123.js")
    assert js.status_code == 200 and "immutable" in js.headers["cache-control"]
    assert client.get("/logo.png").content == b"png"
    # El service worker y el manifiesto no llevan huella en el nombre: nunca se sirven de caché
    for ruta in ("/sw.js", "/manifest.webmanifest"):
        assert client.get(ruta).headers["cache-control"] == "no-cache", ruta
    assert "javascript" in client.get("/sw.js").headers["content-type"]


def test_no_sirve_ficheros_de_fuera_de_la_carpeta(client):
    for ruta in ("/../secreto.txt", "/%2e%2e/secreto.txt", "/assets/../../secreto.txt", "/..%2fsecreto.txt"):
        assert "no debe servirse" not in client.get(ruta).text, ruta


def test_la_api_no_se_confunde_con_la_app(client):
    r = client.get("/api/no-existe")
    assert r.status_code == 404 and r.json() == {"detail": "Ruta no encontrada"}
    assert client.post("/api/tampoco").status_code == 404
    assert client.get("/api/health").json()["status"] == "ok"
    # Sin páginas de documentación que carguen scripts de terceros
    assert "Quiz de prueba" in client.get("/docs").text
    assert client.get("/api/openapi.json").json()["info"]["title"] == "EDUmind Quiz API"


def test_cabeceras_de_seguridad(client):
    for ruta in ("/", "/api/health", "/assets/app-abc123.js", "/api/no-existe"):
        h = client.get(ruta).headers
        assert "default-src 'self'" in h["content-security-policy"] and "frame-ancestors 'none'" in h["content-security-policy"], ruta
        assert h["x-content-type-options"] == "nosniff" and h["x-frame-options"] == "DENY" and h["referrer-policy"] == "no-referrer", ruta
    assert "http" not in client.get("/").headers["content-security-policy"]       # ningún origen externo permitido
    assert client.get("/api/instance").headers["cache-control"] == "no-store"


# ---------------- Clave secreta y carpeta de datos ---------------- #

def test_con_carpeta_de_datos_la_clave_se_genera_sola(tmp_path, monkeypatch):
    from app.core import config
    monkeypatch.delenv("SECRET_KEY")
    monkeypatch.delenv("DATABASE_URL")
    monkeypatch.setenv("DATA_DIR", str(tmp_path / "datos"))
    try:
        primera = importlib.reload(config)
        clave, fichero = primera.SECRET_KEY, tmp_path / "datos" / "secret_key"
        assert len(clave) >= 32 and fichero.read_text() == clave and oct(fichero.stat().st_mode)[-3:] == "600"
        assert primera.DATABASE_URL == f"sqlite:///{tmp_path}/datos/edumind_quiz.db"
        assert importlib.reload(config).SECRET_KEY == clave          # al reiniciar es la misma: las sesiones siguen valiendo
        # Una SECRET_KEY explícita manda sobre el fichero
        monkeypatch.setenv("SECRET_KEY", "otra-clave-puesta-a-mano-de-mas-de-32-caracteres")
        assert importlib.reload(config).SECRET_KEY.startswith("otra-clave")
        # Sin carpeta de datos ni clave, no arranca
        monkeypatch.delenv("SECRET_KEY")
        monkeypatch.delenv("DATA_DIR")
        with pytest.raises(RuntimeError):
            importlib.reload(config)
    finally:
        monkeypatch.undo()
        importlib.reload(config)


# ---------------- Primera instalación ---------------- #

def test_primera_instalacion(client, monkeypatch, tmp_path, capsys):
    from app.core import instalacion
    from app.core.database import SessionLocal

    # Con cuentas ya creadas: ni hace falta ni se puede
    client.post("/api/auth/register", json={"username": "ya-existe", "password": CONTRASENA})
    assert client.get("/api/instance").json()["needs_setup"] is False
    datos = {"code": "AAAA-BBBB", "username": "primera", "password": CONTRASENA}
    assert client.post("/api/auth/setup", json=datos).status_code == 409
    with SessionLocal() as db:
        assert instalacion.preparar(db) is None          # no se genera código

    # Simulamos una instalación recién hecha (sin docentes) con carpeta de datos
    monkeypatch.setattr(instalacion, "hay_docentes", lambda db: False)
    monkeypatch.setattr(instalacion, "DATA_DIR", str(tmp_path))
    with SessionLocal() as db:
        codigo = instalacion.preparar(db)
    fichero = tmp_path / "codigo_de_instalacion.txt"
    assert len(codigo) == 9 and codigo in capsys.readouterr().out and fichero.read_text().strip() == codigo
    assert client.get("/api/instance").json()["needs_setup"] is True

    assert client.post("/api/auth/setup", json={**datos, "code": "ZZZZ-ZZZZ"}).status_code == 403
    assert client.post("/api/auth/setup", json={**datos, "password": "corta"}).status_code == 422
    assert client.post("/api/auth/setup", json={"username": "primera", "password": CONTRASENA}).status_code == 422   # sin código
    # Vale en minúsculas y sin guion: se copia a mano desde una terminal
    r = client.post("/api/auth/setup", json={**datos, "code": codigo.lower().replace("-", "")})
    assert r.status_code == 201, r.text
    assert not fichero.exists()                                                       # el código deja de existir
    assert client.post("/api/auth/token", data={"username": "primera", "password": CONTRASENA}).json()["role"] == "teacher"
    # …y ya no vale para crear otra cuenta, aunque alguien lo hubiera visto
    assert client.post("/api/auth/setup", json={**datos, "username": "segunda", "code": codigo}).status_code == 403


def test_el_codigo_de_instalacion_tiene_limite_de_intentos(client, monkeypatch):
    from app.core import instalacion, limite
    from app.core.database import SessionLocal
    monkeypatch.setattr(instalacion, "hay_docentes", lambda db: False)
    with SessionLocal() as db:
        codigo = instalacion.preparar(db)
    datos = {"username": "paciente", "password": CONTRASENA}
    for _ in range(limite.MAX_FALLOS):
        assert client.post("/api/auth/setup", json={**datos, "code": "ZZZZ-ZZZZ"}).status_code == 403
    assert client.post("/api/auth/setup", json={**datos, "code": codigo}).status_code == 429
    instalacion.terminar()
