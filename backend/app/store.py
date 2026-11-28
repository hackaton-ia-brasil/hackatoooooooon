"""Tudo que o backend guarda fica aqui, em memória (reiniciou, perdeu)."""
import asyncio
from typing import Dict

from fastapi import WebSocket

from app.models import Caso

# caso_id -> Caso
casos: Dict[str, Caso] = {}

# caso_id -> WebSocket do app da vítima
conexoes: Dict[str, WebSocket] = {}

# caso_id -> Future esperando a resposta da vítima (uma pergunta por vez)
pendentes: Dict[str, asyncio.Future] = {}

# caso_id -> id da pergunta aberta (resposta com outro pergunta_id é ignorada)
pergunta_aberta: Dict[str, str] = {}

# caso_id -> tarefa que acompanha a ligação até ela terminar
acompanhamentos: Dict[str, asyncio.Task] = {}

# casos com /ligar em andamento (evita duas ligações num toque duplo)
discando: set = set()
