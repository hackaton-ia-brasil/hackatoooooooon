"""Modelos da pergunta feita pelo agente (contrato: contrato/pergunta.json)."""
from typing import List, Literal

from pydantic import BaseModel


class PerguntaTool(BaseModel):
    """Corpo da webhook tool chamada pelo agente da ElevenLabs."""
    caso_id: str
    pergunta: str


class EstadoTool(BaseModel):
    """Corpo da webhook tool atualizar_estado (agente avisa o andamento da ligação)."""
    caso_id: str
    estado: str


class Opcao(BaseModel):
    id: str
    icone: str
    rotulo: str


class PerguntaIcones(BaseModel):
    """Pergunta já traduzida para ícones, do jeito que vai pro app."""
    tipo: Literal["pergunta"] = "pergunta"
    id: str = ""  # a resposta do app volta com pergunta_id = este id
    pergunta_original: str
    pergunta_simples: str
    opcoes: List[Opcao]
    permite_texto_livre: bool = True
