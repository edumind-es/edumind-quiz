"""Brújula: cómo de bien se conoce un equipo (ver docs/DISENO_JUEGO.md, sección 3).

Antes de responder, el equipo marca su seguridad en un semáforo. La valoración premia
acertar sabiendo que se sabe y también la honestidad al dudar. Nunca resta.
"""
from typing import Literal, Optional

# Seguridad que marca el equipo: verde, amarillo o rojo
Confianza = Literal["high", "medium", "low"]

# Puntos de Brújula: (si aciertan, si fallan)
MATRIZ = {
    "high": (8, 0),     # Lo sabemos
    "medium": (6, 2),   # Creemos que sí
    "low": (4, 3),      # No estamos seguros
}

MAXIMO_POR_PREGUNTA = max(acierto for acierto, _ in MATRIZ.values())


def puntos(confianza: Optional[str], acierto: Optional[bool]) -> int:
    """Puntos de una respuesta. Las respuestas sin semáforo (anteriores a la Brújula) valen 0."""
    if confianza not in MATRIZ or acierto is None:
        return 0
    si_acierta, si_falla = MATRIZ[confianza]
    return si_acierta if acierto else si_falla
