"""Resposta de pergunta antiga não pode virar resposta da pergunta nova."""
import asyncio

from app import store
from app.services import espera


def test_resposta_de_outra_pergunta_e_ignorada():
    async def cenario():
        futuro = espera.criar("c1", "nova")
        assert espera.resolver("c1", {"tipo": "opcao", "id": "sim", "pergunta_id": "velha"}) is False
        assert not futuro.done()
        assert espera.resolver("c1", {"tipo": "opcao", "id": "nao", "pergunta_id": "nova"}) is True
        assert (await espera.aguardar("c1", futuro, 1))["id"] == "nao"
        assert "c1" not in store.pergunta_aberta

    asyncio.run(cenario())


def test_resposta_sem_pergunta_id_continua_aceita():
    async def cenario():
        futuro = espera.criar("c2", "p1")
        assert espera.resolver("c2", {"tipo": "nao_entendi"}) is True
        assert (await espera.aguardar("c2", futuro, 1))["tipo"] == "nao_entendi"

    asyncio.run(cenario())
