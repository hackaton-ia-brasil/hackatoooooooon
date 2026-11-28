"""Espera a resposta da vítima usando asyncio.Future com timeout.

Fluxo: a tool cria a espera -> manda a pergunta pelo WebSocket -> aguarda.
Quando o app responde, a rota do WebSocket chama resolver() e a tool acorda.
"""
import asyncio
import uuid
from typing import Optional

from app import config, store


def tempo_limite() -> float:
    """TIMEOUT_RESPOSTA_S do .env (lido a cada chamada pra dar pra mudar nos testes)."""
    return config.TIMEOUT_RESPOSTA_S


def novo_id() -> str:
    return uuid.uuid4().hex[:8]


def criar(caso_id: str, pergunta_id: Optional[str] = None) -> asyncio.Future:
    """Cria a espera ANTES de mandar a pergunta (assim não perdemos resposta rápida)."""
    if pergunta_id:
        store.pergunta_aberta[caso_id] = pergunta_id
    else:
        store.pergunta_aberta.pop(caso_id, None)
    antiga = store.pendentes.get(caso_id)
    if antiga is not None and not antiga.done():
        antiga.set_result(None)  # pergunta nova substitui a anterior
    futuro = asyncio.get_running_loop().create_future()
    store.pendentes[caso_id] = futuro
    return futuro


def resolver(caso_id: str, resposta: dict) -> bool:
    """Entrega a resposta do app para quem está esperando. False se ninguém espera."""
    futuro = store.pendentes.get(caso_id)
    if futuro is None or futuro.done():
        return False
    # Resposta atrasada de uma pergunta antiga não pode virar resposta da nova.
    aberta = store.pergunta_aberta.get(caso_id)
    recebida = resposta.get("pergunta_id")
    if aberta and recebida and recebida != aberta:
        return False
    futuro.set_result(resposta)
    return True


async def aguardar(caso_id: str, futuro: asyncio.Future, timeout: Optional[float] = None) -> Optional[dict]:
    """Espera a resposta. Devolve None se der timeout."""
    try:
        return await asyncio.wait_for(futuro, timeout or tempo_limite())
    except asyncio.TimeoutError:
        return None
    finally:
        # Só limpa se ainda for a nossa espera (pode ter sido trocada por outra).
        if store.pendentes.get(caso_id) is futuro:
            store.pendentes.pop(caso_id, None)
            store.pergunta_aberta.pop(caso_id, None)
