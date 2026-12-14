from sqlalchemy import create_engine, event
from sqlalchemy.orm import declarative_base, sessionmaker

from app.core.config import DATABASE_URL

# Ruta de la base de datos: por defecto un SQLite junto al backend.
# Se puede cambiar con DATABASE_URL (ver .env.example); las pruebas usan un fichero temporal.
SQLALCHEMY_DATABASE_URL = DATABASE_URL
ES_SQLITE = SQLALCHEMY_DATABASE_URL.startswith("sqlite")

engine = create_engine(
    SQLALCHEMY_DATABASE_URL,
    # timeout: cuánto espera una petición a que otra termine de escribir antes de rendirse
    connect_args={"check_same_thread": False, "timeout": 20} if ES_SQLITE else {},
)

if ES_SQLITE:
    @event.listens_for(engine, "connect")
    def _ajustes_sqlite(conexion, _registro):
        """SQLite no aplica las claves ajenas si no se le pide en cada conexión.
        WAL permite leer mientras se escribe (varios equipos a la vez)."""
        cursor = conexion.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.execute("PRAGMA journal_mode=WAL")
        cursor.close()
        # Las transacciones las abre el evento «begin» de abajo, no el controlador
        conexion.isolation_level = None

    @event.listens_for(engine, "begin")
    def _transaccion_en_fila(conexion):
        """Cada petición espera su turno para trabajar con la base (BEGIN IMMEDIATE).

        SQLite admite un solo escritor. Si dos peticiones leen a la vez y luego
        las dos quieren escribir (una clase entera enviando preguntas), la segunda
        fallaría con «database is locked». Poniéndolas en fila desde el principio,
        la segunda simplemente espera unos milisegundos. A la escala de un centro
        no se nota, y además evita que dos peticiones simultáneas creen dos rondas."""
        conexion.exec_driver_sql("BEGIN IMMEDIATE")

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

Base = declarative_base()

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
