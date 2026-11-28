"""Acompanha a ligação na ElevenLabs para saber quando ela terminou.

O agente só consegue avisar o fim pela tool atualizar_estado se ele mesmo encerrar.
Se o atendente desligar, a ligação cair ou ninguém atender, quem percebe é este
acompanhamento: ele consulta a conversa a cada poucos segundos e, se ela acabou
sem estado final, marca "sem_confirmacao" para o app.

Endpoint e valores de status conferidos no SDK oficial (elevenlabs 2.80.0):
GET /v1/convai/conversations/{conversation_id} -> status:
initiated | in-progress | processing | done | failed
"""
import asyncio
import time

import httpx

from app import config, store
from app.services import elevenlabs
from app.services.estados import ESTADOS_FINAIS, mudar_estado

URL_CONVERSA = "https://api.elevenlabs.io/v1/convai/conversations/{}"
STATUS_ENCERRADA = {"processing", "done", "failed"}

INTERVALO_S = 3          # de quanto em quanto tempo consulta
LIMITE_TOCANDO_S = 90    # ainda "initiated" depois disso = ninguém atendeu
LIMITE_TOTAL_S = 15 * 60  # para de acompanhar de qualquer jeito


async def status_conversa(conversation_id: str):
    """Status da conversa na ElevenLabs, ou None se não deu para consultar."""
    try:
        async with elevenlabs._cliente() as cliente:
            r = await cliente.get(
                URL_CONVERSA.format(conversation_id),
                headers={"xi-api-key": config.ELEVENLABS_API_KEY},
            )
        if r.status_code != 200:
            return None
        return r.json().get("status")
    except (httpx.HTTPError, ValueError):
        return None


async def acompanhar_ligacao(caso_id: str, conversation_id: str,
                             dormir=asyncio.sleep, relogio=time.monotonic) -> None:
    inicio = relogio()
    while True:
        await dormir(INTERVALO_S)
        caso = store.casos.get(caso_id)
        if caso is None or caso.estado in ESTADOS_FINAIS:
            return  # o agente já fechou o caso (ou ele sumiu)

        status = await status_conversa(conversation_id)
        if caso.estado in ESTADOS_FINAIS:
            return  # o agente fechou o caso enquanto consultávamos
        decorrido = relogio() - inicio
        terminou = status in STATUS_ENCERRADA
        ninguem_atendeu = status == "initiated" and caso.estado == "ligando" and decorrido > LIMITE_TOCANDO_S

        if terminou or ninguem_atendeu or decorrido > LIMITE_TOTAL_S:
            await mudar_estado(caso_id, "sem_confirmacao")
            return


def iniciar(caso_id: str, conversation_id: str) -> None:
    """Dispara o acompanhamento em segundo plano."""
    tarefa = asyncio.create_task(acompanhar_ligacao(caso_id, conversation_id))
    store.acompanhamentos[caso_id] = tarefa
    tarefa.add_done_callback(lambda _: store.acompanhamentos.pop(caso_id, None))
