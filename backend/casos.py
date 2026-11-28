"""Casos guardados em memória (somem ao reiniciar o servidor)."""
import uuid
from typing import Literal, Optional

from pydantic import BaseModel


class CasoEntrada(BaseModel):
    tipo: Literal["policia", "bombeiro", "samu"]
    num_pessoas: int = 1
    lat: Optional[float] = None
    lon: Optional[float] = None
    endereco: str = ""
    complemento: str = ""
    referencia: str = ""


CASOS: dict[str, dict] = {}


def criar_caso(dados: CasoEntrada) -> dict:
    caso_id = uuid.uuid4().hex[:8]
    caso = {"id": caso_id, **dados.model_dump(), "estado": "montado"}
    CASOS[caso_id] = caso
    return caso


def pegar_caso(caso_id: str) -> Optional[dict]:
    return CASOS.get(caso_id)
