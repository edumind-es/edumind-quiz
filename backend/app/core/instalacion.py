"""Primera instalación: crear la primera cuenta de docente sin tocar ficheros.

Mientras no exista ningún docente, el servidor genera un código de instalación
y lo escribe en su registro (y en la carpeta de datos, si la hay). Quien
instala la app lo copia en la pantalla «Primera instalación» junto al usuario
y la contraseña que quiera. Así, quien llegue antes a la dirección de la app
no puede quedarse con ella: hace falta ver el registro del servidor.

En cuanto existe una cuenta, el código deja de valer y la pantalla desaparece.
"""
import secrets
from pathlib import Path
from typing import Optional

from sqlalchemy.orm import Session

from app.core.config import DATA_DIR
from app.domains.auth.models import User

# Sin 0/O ni 1/I/L: se copia a mano desde una terminal
_ALFABETO = "ABCDEFGHJKMNPQRSTUVWXYZ23456789"
_codigo: Optional[str] = None


def hay_docentes(db: Session) -> bool:
    return db.query(User.id).first() is not None


def _fichero_del_codigo() -> Optional[Path]:
    return Path(DATA_DIR) / "codigo_de_instalacion.txt" if DATA_DIR else None


def preparar(db: Session) -> Optional[str]:
    """Al arrancar: si no hay docentes, genera el código y lo anuncia. Devuelve el código o None."""
    global _codigo
    fichero = _fichero_del_codigo()
    if hay_docentes(db):
        _codigo = None
        if fichero and fichero.exists():
            fichero.unlink()
        return None
    _codigo = "-".join("".join(secrets.choice(_ALFABETO) for _ in range(4)) for _ in range(2))
    if fichero:
        fichero.parent.mkdir(parents=True, exist_ok=True)
        fichero.touch(mode=0o600)
        fichero.write_text(_codigo + "\n", encoding="utf-8")
    print(
        "\n"
        "==============================================================\n"
        "  EDUmind Quiz · primera instalación\n"
        "  Todavía no hay ninguna cuenta de docente.\n"
        f"  Código de instalación:  {_codigo}\n"
        "  Abre la app en el navegador y elige «Primera instalación».\n"
        "==============================================================\n",
        flush=True,
    )
    return _codigo


def codigo_valido(candidato: str) -> bool:
    """Compara sin distinguir mayúsculas ni el guion, en tiempo constante."""
    if not _codigo:
        return False
    limpiar = lambda texto: texto.upper().replace("-", "").replace(" ", "")  # noqa: E731
    return secrets.compare_digest(limpiar(candidato), limpiar(_codigo))


def terminar() -> None:
    """Ya hay una cuenta: el código deja de existir."""
    global _codigo
    _codigo = None
    fichero = _fichero_del_codigo()
    if fichero and fichero.exists():
        fichero.unlink()
