"""Límite de intentos fallidos de acceso, en memoria y por dirección IP.

Frena la fuerza bruta de PIN y contraseñas aunque la instancia no tenga un
proxy que limite peticiones. Se cuenta por IP porque en un aula todos los
equipos suelen salir por la misma: el margen es amplio para los errores de
tecleo de una clase entera y corto para probar combinaciones.

El contador vive en memoria: se pone a cero al reiniciar el servicio y vale
para un único proceso (que es como se despliega la app).
"""
import time
from collections import defaultdict, deque
from threading import Lock

from fastapi import HTTPException, Request

MAX_FALLOS = 20          # fallos permitidos dentro de la ventana
VENTANA_SEGUNDOS = 300   # 5 minutos

_fallos = defaultdict(deque)
_cerrojo = Lock()


def _clave(request: Request, ambito: str) -> str:
    ip = request.client.host if request.client else "desconocida"
    return f"{ambito}:{ip}"


def _purgar(cola: deque, ahora: float) -> None:
    while cola and ahora - cola[0] > VENTANA_SEGUNDOS:
        cola.popleft()


def comprobar_bloqueo(request: Request, ambito: str) -> None:
    """Lanza 429 si esta IP ha superado los fallos permitidos en la ventana."""
    ahora = time.monotonic()
    clave = _clave(request, ambito)
    with _cerrojo:
        cola = _fallos.get(clave)
        if cola is None:
            return
        _purgar(cola, ahora)
        if not cola:
            del _fallos[clave]
            return
        if len(cola) >= MAX_FALLOS:
            espera = int(VENTANA_SEGUNDOS - (ahora - cola[0])) + 1
            raise HTTPException(
                status_code=429,
                detail="Demasiados intentos fallidos. Esperad unos minutos antes de volver a probar.",
                headers={"Retry-After": str(espera)},
            )


def anotar_fallo(request: Request, ambito: str) -> None:
    """Registra un intento fallido de esta IP."""
    ahora = time.monotonic()
    with _cerrojo:
        cola = _fallos[_clave(request, ambito)]
        _purgar(cola, ahora)
        cola.append(ahora)


def reiniciar() -> None:
    """Vacía todos los contadores (lo usan las pruebas)."""
    with _cerrojo:
        _fallos.clear()
