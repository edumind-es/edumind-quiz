import asyncio
from contextlib import asynccontextmanager
from pathlib import Path
from dotenv import load_dotenv

# El .env se carga antes de importar la app: la configuración se lee al importar
_env_path = Path(__file__).resolve().parent / ".env"
load_dotenv(_env_path)

from fastapi import FastAPI, Request  # noqa: E402
from fastapi.exceptions import RequestValidationError  # noqa: E402
from fastapi.middleware.cors import CORSMiddleware  # noqa: E402
from fastapi.responses import FileResponse, JSONResponse  # noqa: E402
from fastapi.staticfiles import StaticFiles  # noqa: E402
from sqlalchemy import text  # noqa: E402

from app.version import VERSION  # noqa: E402
from app.core.config import CORS_ORIGINS, DIA_DE_PURGA, FRONTEND_DIR, datos_de_instancia, registro_abierto  # noqa: E402
from app.core import instalacion  # noqa: E402
from app.core.database import SessionLocal, engine  # noqa: E402
from app.core.migraciones import migrar  # noqa: E402
import app.domains.modelos  # noqa: E402,F401  (registra todas las tablas)

# Crea o actualiza las tablas (ver app/core/migraciones.py)
migrar()


@asynccontextmanager
async def ciclo_de_vida(_app: FastAPI):
    """Mientras el servidor está en marcha: copia de seguridad y purga, una vez al día."""
    from app.core.mantenimiento import bucle_diario
    with SessionLocal() as db:
        instalacion.preparar(db)   # sin cuentas todavía: anuncia el código de instalación
    tarea = asyncio.create_task(bucle_diario())
    yield
    tarea.cancel()


app = FastAPI(
    lifespan=ciclo_de_vida,
    # Sin páginas /docs ni /redoc: cargan scripts de un servicio externo, y la app
    # no hace peticiones a terceros. La descripción de la API sigue en /api/openapi.json.
    docs_url=None,
    redoc_url=None,
    openapi_url="/api/openapi.json",
    title="EDUmind Quiz API",
    description="API de Quiz EDUmind: aulas, equipos con PIN, propuestas de preguntas y partida",
    version=VERSION,
)

# CORS solo si el frontend vive en otro origen (CORS_ORIGINS en .env).
# Sin credenciales: la sesión va en la cabecera Authorization, no en cookies.
if CORS_ORIGINS:
    app.add_middleware(
        CORSMiddleware,
        allow_origins=CORS_ORIGINS,
        allow_credentials=False,
        allow_methods=["GET", "POST", "PUT", "DELETE"],
        allow_headers=["Authorization", "Content-Type"],
    )


# Cabeceras de seguridad en todas las respuestas. La app solo carga recursos
# propios: ni scripts, ni fuentes, ni imágenes de otros sitios.
POLITICA_DE_CONTENIDO = "; ".join([
    "default-src 'self'",
    "script-src 'self'",
    "style-src 'self' 'unsafe-inline'",     # React aplica estilos en línea
    "img-src 'self' data: blob:",
    "font-src 'self'",
    "connect-src 'self'",
    "object-src 'none'",
    "base-uri 'self'",
    "form-action 'self'",
    "frame-ancestors 'none'",
])


@app.middleware("http")
async def cabeceras_de_seguridad(request: Request, call_next):
    respuesta = await call_next(request)
    respuesta.headers.setdefault("Content-Security-Policy", POLITICA_DE_CONTENIDO)
    respuesta.headers.setdefault("X-Content-Type-Options", "nosniff")
    respuesta.headers.setdefault("X-Frame-Options", "DENY")
    respuesta.headers.setdefault("Referrer-Policy", "no-referrer")
    respuesta.headers.setdefault("Permissions-Policy", "camera=(), microphone=(), geolocation=()")
    ruta = request.url.path
    if ruta.startswith("/api/"):
        respuesta.headers.setdefault("Cache-Control", "no-store")          # datos: nunca en caché
    elif ruta.startswith("/assets/"):
        respuesta.headers["Cache-Control"] = "public, max-age=31536000, immutable"   # llevan su huella en el nombre
    return respuesta


@app.exception_handler(RequestValidationError)
async def datos_no_validos(request: Request, exc: RequestValidationError):
    """Errores de validación con un mensaje legible en `detail` (y el detalle técnico aparte)."""
    campos = []
    for error in exc.errors():
        campo = next((str(p) for p in reversed(error.get("loc", ())) if isinstance(p, str)), "dato")
        if campo not in campos and campo not in ("body", "query", "path"):
            campos.append(campo)
    donde = ", ".join(f"«{c}»" for c in campos) or "los datos enviados"
    return JSONResponse(
        status_code=422,
        content={
            "detail": f"Revisa {donde}: falta, o no cumple el formato o la longitud permitidos.",
            "errores": [{"campo": list(e.get("loc", ())), "mensaje": e.get("msg", "")} for e in exc.errors()],
        },
    )



@app.get("/api/health")
def salud():
    """Para comprobar desde fuera que el servicio y la base de datos responden."""
    try:
        with engine.connect() as conexion:
            conexion.execute(text("SELECT 1"))
    except Exception:
        return JSONResponse(status_code=503, content={"status": "error", "database": "no responde", "version": VERSION})
    return {"status": "ok", "database": "ok", "version": VERSION}


def _falta_instalar() -> bool:
    with SessionLocal() as db:
        return not instalacion.hay_docentes(db)


@app.get("/api/instance")
def instancia():
    """Datos públicos de esta instalación: quién responde de los datos y cómo está configurada."""
    return {
        **datos_de_instancia(),
        "version": VERSION,
        "registration_open": registro_abierto(),
        "needs_setup": _falta_instalar(),
        "purge_day": None if DIA_DE_PURGA is None else f"{DIA_DE_PURGA[0]:02d}-{DIA_DE_PURGA[1]:02d}",
    }


from app.domains.auth.router import router as auth_router  # noqa: E402
from app.domains.classroom.router import router as classroom_router  # noqa: E402
from app.domains.team.router import router as team_router  # noqa: E402
from app.domains.quiz.router import router as quiz_router  # noqa: E402
from app.domains.datos.router import router as datos_router  # noqa: E402
from app.domains.tablero.router import router as tablero_router  # noqa: E402
from app.domains.tablero.especiales import rutas as tablero_especiales  # noqa: E402

app.include_router(auth_router, prefix="/api")
app.include_router(classroom_router, prefix="/api")
app.include_router(team_router, prefix="/api")
app.include_router(quiz_router, prefix="/api")
app.include_router(datos_router, prefix="/api")
app.include_router(tablero_router, prefix="/api")
app.include_router(tablero_especiales, prefix="/api")


# ---------------- Frontend ---------------- #
# Va al final: lo que no sea /api se resuelve aquí.

@app.api_route("/api/{resto:path}", methods=["GET", "POST", "PUT", "DELETE", "PATCH"], include_in_schema=False)
def api_desconocida(resto: str):
    return JSONResponse(status_code=404, content={"detail": "Ruta no encontrada"})


if FRONTEND_DIR:
    _raiz = Path(FRONTEND_DIR)
    if (_raiz / "assets").is_dir():
        app.mount("/assets", StaticFiles(directory=_raiz / "assets"), name="assets")

    @app.get("/{ruta:path}", include_in_schema=False)
    def frontend(ruta: str):
        """Sirve el fichero pedido si existe; si no, la app (que resuelve la dirección en el navegador)."""
        candidato = (_raiz / ruta).resolve()
        if ruta and candidato.is_file() and _raiz in candidato.parents:
            # sw.js y el manifiesto no llevan huella en el nombre: siempre se comprueba si han cambiado
            sin_cache = ruta in ("sw.js", "manifest.webmanifest")
            return FileResponse(candidato, headers={"Cache-Control": "no-cache"} if sin_cache else None)
        return FileResponse(_raiz / "index.html", headers={"Cache-Control": "no-cache"})
else:
    @app.get("/", include_in_schema=False)
    def solo_api():
        return {"message": "API de Quiz EDUmind", "status": "active", "frontend": "no incluido en este servidor"}
