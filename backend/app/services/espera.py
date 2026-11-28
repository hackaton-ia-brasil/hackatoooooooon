"""Espera a resposta da vítima usando asyncio.Future com timeout.

Fluxo: a tool cria a espera -> manda a pergunta pelo WebSocket -> aguarda.
Quando o app responde, a rota do WebSocket chama resolver() e a tool acorda.
"""
import asyncio
from typing import Optional

from app import config, store


def tempo_limite() -> float:
    """TIMEOUT_RESPOSTA_S do .env (lido a cada chamada pra dar pra mudar nos testes)."""
    return config.TIMEOUT_RESPOSTA_S


def criar(caso_id: str) -> asyncio.Future:
    """Cria a espera ANTES de mandar a pergunta (assim não perdemos resposta rápida)."""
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
