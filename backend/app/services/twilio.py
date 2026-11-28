"""Desliga uma ligação pela API da Twilio (o número da ElevenLabs é da Twilio).

A ElevenLabs devolve o callSid da Twilio quando liga (POST /casos/{id}/ligar).
Com ele, POST .../Calls/{callSid}.json com Status=completed encerra a ligação,
esteja ela chamando ou em andamento.

Sem TWILIO_ACCOUNT_SID/TWILIO_AUTH_TOKEN no .env, não desliga nada (devolve False).
"""
from typing import Optional

import httpx

from app import config

URL_CHAMADA = "https://api.twilio.com/2010-04-01/Accounts/{}/Calls/{}.json"


def _cliente() -> httpx.AsyncClient:
    """Cliente HTTP (função separada para os testes trocarem por um falso)."""
    return httpx.AsyncClient(timeout=10)


async def desligar(call_sid: Optional[str]) -> bool:
    """Encerra a ligação. True se a Twilio confirmou; False se não deu (ou sem chaves)."""
    if not call_sid or not config.TWILIO_ACCOUNT_SID or not config.TWILIO_AUTH_TOKEN:
        return False
    try:
        async with _cliente() as cliente:
            r = await cliente.post(
                URL_CHAMADA.format(config.TWILIO_ACCOUNT_SID, call_sid),
                data={"Status": "completed"},
                auth=(config.TWILIO_ACCOUNT_SID, config.TWILIO_AUTH_TOKEN),
            )
    except httpx.HTTPError:
        return False
    return r.status_code == 200
