"""Modelos do caso de socorro (contrato: contrato/caso.json)."""
import time
from typing import Literal, Optional

from pydantic import BaseModel, Field


class CasoEntrada(BaseModel):
    """O que o app da vítima manda ao pedir socorro."""
    tipo: Literal["policia", "bombeiro", "samu"]
    num_pessoas: int = 1
    lat: Optional[float] = None
    lon: Optional[float] = None
    endereco: str = ""
    complemento: str = ""
    referencia: str = ""


class Caso(CasoEntrada):
    """Caso salvo em memória."""
    id: str
    estado: str = "montado"
    criado_em: float = Field(default_factory=time.time)
    # Preenchidos quando a ElevenLabs aceita a ligação (para acompanhar o fim dela).
    conversation_id: Optional[str] = None
    call_sid: Optional[str] = None
