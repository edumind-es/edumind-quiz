from pydantic import BaseModel

from app.core.texto import NombreCorto, Texto


class TeamCreate(BaseModel):
    name: NombreCorto
    proposal_id: int

class TeamUpdate(BaseModel):
    name: NombreCorto

class TeamLogin(BaseModel):
    """El PIN viaja en el cuerpo de la petición, nunca en la URL."""
    pin: Texto(1, 12)
