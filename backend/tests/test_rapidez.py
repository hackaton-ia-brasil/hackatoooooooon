"""Triagem antes de ligar e medição de tempo da ligação."""
import pytest
from fastapi.testclient import TestClient

from app import config
from app.main import app

CASO = {"tipo": "policia", "endereco": "Praça da Sé, São Paulo - SP"}


@pytest.fixture(autouse=True)
def modo_stub(monkeypatch):
    monkeypatch.setattr(config, "NUMERO_CENTRAL_TESTE", "+5511999999999")
    monkeypatch.setattr(config, "ELEVENLABS_API_KEY", "")
    monkeypatch.setattr(config, "ELEVENLABS_AGENT_ID", "")
    monkeypatch.setattr(config, "ELEVENLABS_PHONE_NUMBER_ID", "")


@pytest.fixture
def client():
    with TestClient(app) as c:
        yield c


def test_perguntas_da_triagem(client):
    perguntas = client.get("/triagem/samu").json()
    assert [p["id"] for p in perguntas] == ["acordada", "respira", "sangramento"]
    assert all(p["tipo"] == "pergunta" and p["opcoes"] for p in perguntas)
    assert client.get("/triagem/outro").status_code == 404


def test_triagem_vai_para_o_agente(client):
    caso = client.post("/casos", json={**CASO, "triagem": [
        {"id": "arma", "opcao": "sem_arma"},
        {"id": "agressor_no_local", "opcao": "nao"},
        {"id": "inventada", "opcao": "x"},  # ignorada
    ]}).json()
    r = client.post(f"/casos/{caso['id']}/ligar").json()
    variaveis = r["seria_enviado"]["conversation_initiation_client_data"]["dynamic_variables"]
    assert variaveis["triagem"] == "Arma: Sem arma. Agressor no local: Foi embora."


def test_pergunta_que_chega_na_tool_vai_para_a_pessoa_mesmo_com_triagem(client):
    """A tool não responde pela triagem: o agente só chama quando a pergunta é diferente
    ("que tipo de arma?", "respira com dificuldade?"). Sem app conectado -> sem_resposta."""
    caso = client.post("/casos", json={**CASO, "triagem": [{"id": "arma", "opcao": "arma"}]}).json()
    client.post(f"/casos/{caso['id']}/ligar")

    for pergunta in ["Que tipo de arma ele tem?", "Qual a cor do carro?"]:
        r = client.post("/tools/perguntar_pessoa", json={"caso_id": caso["id"], "pergunta": pergunta})
        assert r.json() == {"resposta": "sem_resposta"}

    t = client.get(f"/casos/{caso['id']}/tempos").json()
    assert t["perguntas_feitas_ao_app"] == 2
    assert t["respostas_na_triagem"] == 1
    assert [p["resultado"] for p in t["perguntas"]] == ["sem_resposta", "sem_resposta"]
