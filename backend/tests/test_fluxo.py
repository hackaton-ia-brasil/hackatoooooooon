"""Teste do fluxo completo: caso -> ligar -> WebSocket -> tool -> resposta."""
from concurrent.futures import ThreadPoolExecutor

import pytest
from fastapi.testclient import TestClient

from app import config
from app.main import app
from app.routes.tools import FRASE_NAO_ENTENDI, SEM_RESPOSTA

CASO = {
    "tipo": "policia",
    "num_pessoas": 2,
    "endereco": "Praça da Sé, São Paulo - SP",
    "complemento": "perto da escadaria",
    "referencia": "em frente à catedral",
}
NUMERO_TESTE = "+5511999999999"


@pytest.fixture(autouse=True)
def numero_de_teste(monkeypatch):
    monkeypatch.setattr(config, "NUMERO_CENTRAL_TESTE", NUMERO_TESTE)


@pytest.fixture
def client():
    # "with" garante que HTTP e WebSocket rodam no MESMO event loop
    # (senão o Future criado na tool não seria visto pelo WebSocket).
    with TestClient(app) as c:
        yield c


@pytest.fixture
def em_paralelo():
    with ThreadPoolExecutor(max_workers=2) as executor:
        yield executor


def criar_e_ligar(client) -> str:
    r = client.post("/casos", json=CASO)
    assert r.status_code == 200
    caso = r.json()
    assert caso["estado"] == "montado"

    r = client.post(f"/casos/{caso['id']}/ligar")
    assert r.status_code == 200
    corpo = r.json()["seria_enviado"]
    assert corpo["to_number"] == NUMERO_TESTE
    assert corpo["conversation_initiation_client_data"]["dynamic_variables"] == {
        "caso_id": caso["id"],
        "tipo": "policia",
        "servico": "ajuda da polícia",
        "num_pessoas": 2,
        "endereco": "Praça da Sé, São Paulo - SP",
        "complemento": "perto da escadaria",
        "referencia": "em frente à catedral",
        "lat": None,
        "lon": None,
    }
    return caso["id"]


def perguntar(client, caso_id, pergunta):
    return client.post("/tools/perguntar_pessoa", json={"caso_id": caso_id, "pergunta": pergunta})


def test_fluxo_completo(client, em_paralelo):
    caso_id = criar_e_ligar(client)

    with client.websocket_connect(f"/ws/{caso_id}") as ws:
        assert ws.receive_json() == {"tipo": "estado", "estado": "ligando"}

        # Agente chama a tool em paralelo (ela fica esperando a vítima)
        chamada = em_paralelo.submit(perguntar, client, caso_id, "o cara tá armado?")

        msg = ws.receive_json()
        assert msg["tipo"] == "pergunta"
        assert msg["pergunta_original"] == "o cara tá armado?"
        assert msg["permite_texto_livre"] is True
        assert all({"id", "icone", "rotulo"} <= set(o) for o in msg["opcoes"])

        # Vítima toca na primeira opção
        opcao = msg["opcoes"][0]
        ws.send_json({"tipo": "opcao", "id": opcao["id"]})

        r = chamada.result(timeout=5)
        assert r.status_code == 200
        assert r.json() == {"resposta": opcao["rotulo"]}

        # Central mudando o estado -> app recebe pelo WebSocket
        r = client.post(f"/casos/{caso_id}/estado/socorro_confirmado")
        assert r.status_code == 200
        assert ws.receive_json() == {"tipo": "estado", "estado": "socorro_confirmado"}

    assert client.get(f"/casos/{caso_id}").json()["estado"] == "socorro_confirmado"


def test_timeout(client, em_paralelo, monkeypatch):
    monkeypatch.setattr(config, "TIMEOUT_RESPOSTA_S", 0.3)
    caso_id = criar_e_ligar(client)

    with client.websocket_connect(f"/ws/{caso_id}") as ws:
        ws.receive_json()  # estado inicial
        chamada = em_paralelo.submit(perguntar, client, caso_id, "Alguém está ferido?")
        assert ws.receive_json()["tipo"] == "pergunta"

        # Vítima não responde...
        assert chamada.result(timeout=5).json() == {"resposta": SEM_RESPOSTA}
        assert ws.receive_json() == {"tipo": "estado", "estado": "sem_confirmacao"}

    assert client.get(f"/casos/{caso_id}").json()["estado"] == "sem_confirmacao"


def test_nao_entendi(client, em_paralelo):
    caso_id = criar_e_ligar(client)
    with client.websocket_connect(f"/ws/{caso_id}") as ws:
        ws.receive_json()
        chamada = em_paralelo.submit(perguntar, client, caso_id, "Qual a cor da camisa dele?")
        ws.receive_json()
        ws.send_json({"tipo": "nao_entendi"})
        assert chamada.result(timeout=5).json()["resposta"] == FRASE_NAO_ENTENDI


def test_texto_livre(client, em_paralelo):
    caso_id = criar_e_ligar(client)
    with client.websocket_connect(f"/ws/{caso_id}") as ws:
        ws.receive_json()
        chamada = em_paralelo.submit(perguntar, client, caso_id, "Qual a cor da camisa dele?")
        ws.receive_json()
        ws.send_json({"tipo": "texto", "texto": "camisa vermelha"})
        assert "camisa vermelha" in chamada.result(timeout=5).json()["resposta"]


def test_sem_app_conectado(client):
    caso_id = criar_e_ligar(client)
    assert perguntar(client, caso_id, "Tem arma?").json() == {"resposta": SEM_RESPOSTA}
    assert client.get(f"/casos/{caso_id}").json()["estado"] == "sem_confirmacao"


def test_caso_inexistente(client):
    assert perguntar(client, "naoexiste", "Tem arma?").json() == {"resposta": SEM_RESPOSTA}
    assert client.get("/casos/naoexiste").status_code == 404


def test_estado_invalido(client):
    caso_id = criar_e_ligar(client)
    assert client.post(f"/casos/{caso_id}/estado/voando").status_code == 400


@pytest.mark.parametrize("numero", ["190", "+55 192", "911", ""])
def test_nunca_liga_para_emergencia(client, monkeypatch, numero):
    monkeypatch.setattr(config, "NUMERO_CENTRAL_TESTE", numero)
    caso_id = client.post("/casos", json=CASO).json()["id"]
    assert client.post(f"/casos/{caso_id}/ligar").status_code == 403
    assert client.get(f"/casos/{caso_id}").json()["estado"] == "montado"


def test_agente_atualiza_estado(client):
    caso_id = criar_e_ligar(client)
    with client.websocket_connect(f"/ws/{caso_id}") as ws:
        ws.receive_json()
        r = client.post("/tools/atualizar_estado", json={"caso_id": caso_id, "estado": "atendeu"})
        assert r.json() == {"ok": True}
        assert ws.receive_json() == {"tipo": "estado", "estado": "atendeu"}

    # "ligando" é do backend, não do agente
    r = client.post("/tools/atualizar_estado", json={"caso_id": caso_id, "estado": "ligando"})
    assert r.json()["ok"] is False
    r = client.post("/tools/atualizar_estado", json={"caso_id": "naoexiste", "estado": "atendeu"})
    assert r.json() == {"ok": False, "erro": "caso não encontrado"}
