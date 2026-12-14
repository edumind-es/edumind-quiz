"""Tipos de texto con límites, compartidos por los esquemas de entrada.

Todo texto que llega de fuera se recorta (sin espacios al principio ni al
final) y tiene una longitud máxima: así ni un error ni un abuso pueden llenar
la base de datos con textos enormes.
"""
from typing import Annotated

from pydantic import StringConstraints


def Texto(minimo: int, maximo: int):
    """Texto recortado con longitud entre `minimo` y `maximo` caracteres."""
    return Annotated[str, StringConstraints(strip_whitespace=True, min_length=minimo, max_length=maximo)]


NombreCorto = Texto(1, 60)      # aula, partida, área, equipo
Enunciado = Texto(3, 500)       # enunciado de una pregunta
TextoLargo = Texto(1, 1000)     # explicación, comentario del docente
