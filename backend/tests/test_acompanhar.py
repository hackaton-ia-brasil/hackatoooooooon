"""Fim da ligação: acompanhamento da conversa na ElevenLabs (rede e relógio simulados)."""
import asyncio

import httpx
import pytest

from app import config, store
from app.models import Caso
from app.services import acompanhar, elevenlabs


@pytest.fixture
def caso():
    c = Caso(id="caso1", tipo="policia", estado="ligando")
    store.casos[c.id] = c
    yield c
    store.casos.pop(c.id, None)


def rodar(statuses, monkeypatch, segundos_por_volta=3):
    """Roda acompanhar_ligacao com uma sequência de status e um relógio falso."""
    fila = list(statuses)
    agora = [0.0]

    async def status_falso(_conversation_id):
        return fila.pop(0) if fila else statuses[-1]

    async def dormir(_s):
        agora[0] += segundos_por_volta

    monkeypatch.setattr(acompanhar, "status_conversa", status_falso)
    asyncio.run(acompanhar.acompanhar_ligacao("caso1", "conv_1", dormir=dormir, relogio=lambda: agora[0]))
    return len(fila)  # status que sobraram sem ser consultados


def test_atendente_desligou(caso, monkeypatch):
    caso.estado = "dados_repassados"
    rodar(["in-progress", "in-progress", "done"], monkeypatch)
    assert caso.estado == "sem_confirmacao"


def test_ligacao_falhou(caso, monkeypatch):
    rodar(["initiated", "failed"], monkeypatch)
    assert caso.estado == "sem_confirmacao"


def test_ninguem_atendeu(caso, monkeypatch):
    rodar(["initiated"], monkeypatch)  # fica tocando para sempre
    assert caso.estado == "sem_confirmacao"


def test_socorro_confirmado_nao_muda(caso, monkeypatch):
    caso.estado = "socorro_confirmado"
    rodar(["done"], monkeypatch)
    assert caso.estado == "socorro_confirmado"


def test_erro_de_rede_nao_encerra_cedo(caso, monkeypatch):
    # consulta falhando (None) por um tempo e depois a conversa segue normal
    caso.estado = "atendeu"
    sobraram = rodar([None] * 5 + ["in-progress", "done"], monkeypatch)
    assert sobraram == 0  # só parou ao chegar no "done"
    assert caso.estado == "sem_confirmacao"


def test_status_conversa_consulta_a_elevenlabs(monkeypatch):
    pedidos = []

    def responder(request):
        pedidos.append(request)
        return httpx.Response(200, json={"status": "in-progress"})

    monkeypatch.setattr(config, "ELEVENLABS_API_KEY", "chave-falsa")
    monkeypatch.setattr(elevenlabs, "_cliente",
                        lambda: httpx.AsyncClient(transport=httpx.MockTransport(responder)))
    assert asyncio.run(acompanhar.status_conversa("conv_1")) == "in-progress"
    (pedido,) = pedidos
    assert str(pedido.url) == "https://api.elevenlabs.io/v1/convai/conversations/conv_1"
    assert pedido.headers["xi-api-key"] == "chave-falsa"


def test_confirmado_durante_a_consulta_nao_vira_sem_confirmacao(caso, monkeypatch):
    """O agente confirma e desliga enquanto o backend consulta a ElevenLabs."""
    caso.estado = "dados_repassados"

    async def status_falso(_conversation_id):
        caso.estado = "socorro_confirmado"  # chegou a tool atualizar_estado no meio da consulta
        return "done"

    async def dormir(_s):
        pass

    monkeypatch.setattr(acompanhar, "status_conversa", status_falso)
    asyncio.run(acompanhar.acompanhar_ligacao("caso1", "conv_1", dormir=dormir, relogio=lambda: 0.0))
    assert caso.estado == "socorro_confirmado"
