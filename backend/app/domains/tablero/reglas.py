"""Reglas del tablero que no dependen de la base de datos (docs/DISENO_JUEGO.md, 5.3 y 5.4)."""
import random
from typing import List, Optional

# Casillas especiales, una por mundo: Duelo (físico), Rebote (mental), Ayuda (social),
# Explica (emocional) y Pausa (interior). Se intercalan en este orden.
ESPECIALES = ("duel", "rebound", "help", "explain", "pause")
# Una especial cada tantas casillas normales (se alterna 4 y 5)
HUECOS = (4, 5)
# Respuestas bien calibradas seguidas que dan una ficha de ayuda
SEGUIDAS_PARA_FICHA = 3


def construir_camino(longitud: int, areas: List[int], azar: Optional[random.Random] = None) -> List[dict]:
    """El camino entero: salida (0), casillas 1…longitud-1 y meta (longitud).

    Las casillas normales llevan un área, repartidas por turnos para que salgan todas;
    las especiales se intercalan cada 4 o 5 normales, alternando su tipo."""
    azar = azar or random.Random()
    orden = list(areas)
    azar.shuffle(orden)
    casillas = [{"type": "start"}]
    normales_seguidas, hueco, especial, area = 0, 0, 0, 0
    for i in range(1, longitud):
        quedan = longitud - i
        if normales_seguidas >= HUECOS[hueco % 2] and quedan > 1:
            casillas.append({"type": ESPECIALES[especial % len(ESPECIALES)]})
            especial += 1
            hueco += 1
            normales_seguidas = 0
        else:
            casillas.append({"type": "area", "area_id": orden[area % len(orden)] if orden else None})
            area += 1
            normales_seguidas += 1
    casillas.append({"type": "goal"})
    return casillas


def bien_calibrada(confianza: Optional[str], acierto: Optional[bool]) -> bool:
    """Verde con acierto o rojo con fallo: el equipo sabía lo que sabía."""
    return (confianza == "high" and acierto is True) or (confianza == "low" and acierto is False)
