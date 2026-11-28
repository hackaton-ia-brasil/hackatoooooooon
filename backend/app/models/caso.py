"""Modelos do caso de socorro (contrato: contrato/caso.json)."""
import time
from typing import Dict, List, Literal, Optional

from pydantic import BaseModel, Field


class RespostaTriagem(BaseModel):
    """Resposta a uma pergunta da triagem (GET /triagem/{tipo}), dada antes de ligar."""
    id: str      # id da pergunta, ex.: "arma"
    opcao: str   # id da opção escolhida, ex.: "sem_arma"


class CasoEntrada(BaseModel):
    """O que o app da vítima manda ao pedir socorro."""
    tipo: Literal["policia", "bombeiro", "samu"]
    num_pessoas: int = 1
    lat: Optional[float] = None
    lon: Optional[float] = None
    endereco: str = ""
    complemento: str = ""
    referencia: str = ""
    triagem: List[RespostaTriagem] = []


class PerguntaMedida(BaseModel):
    """Uma pergunta do atendente e quanto tempo a ligação ficou parada nela."""
    pergunta: str
    segundos: float
    resultado: str  # respondida | triagem | sem_resposta | nao_entendeu


class Caso(CasoEntrada):
    """Caso salvo em memória."""
    id: str
    estado: str = "montado"
    criado_em: float = Field(default_factory=time.time)
    # Preenchidos quando a ElevenLabs aceita a ligação (para acompanhar o fim dela).
    conversation_id: Optional[str] = None
    call_sid: Optional[str] = None
    # Medição de tempo (GET /casos/{id}/tempos): estado -> time.time() em que entrou nele.
    linha_do_tempo: Dict[str, float] = {}
    perguntas: List[PerguntaMedida] = []
