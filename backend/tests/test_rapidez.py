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
    assert "chaves" not in perguntas[0]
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


def test_pergunta_ja_respondida_na_triagem_volta_na_hora(client):
    """Sem app conectado: só pode ter vindo da triagem, sem esperar ninguém."""
    caso = client.post("/casos", json={**CASO, "triagem": [{"id": "arma", "opcao": "arma"}]}).json()
    client.post(f"/casos/{caso['id']}/ligar")

    r = client.post("/tools/perguntar_pessoa", json={"caso_id": caso["id"], "pergunta": "Ele está armado?"})
    assert r.json() == {"resposta": "Tem arma", "fonte": "triagem"}

    # Pergunta que a triagem não cobre segue o caminho normal (aqui: sem app -> sem_resposta).
    r = client.post("/tools/perguntar_pessoa", json={"caso_id": caso["id"], "pergunta": "Qual a cor do carro?"})
    assert r.json() == {"resposta": "sem_resposta"}

    t = client.get(f"/casos/{caso['id']}/tempos").json()
    assert t["respondidas_pela_triagem"] == 1
    assert t["perguntas_feitas_ao_app"] == 1
    assert [p["resultado"] for p in t["perguntas"]] == ["triagem", "sem_resposta"]


def test_tempos_da_ligacao(client):
    caso_id = client.post("/casos", json=CASO).json()["id"]
    assert client.get(f"/casos/{caso_id}/tempos").json()["ligou"] is False

    client.post(f"/casos/{caso_id}/ligar")
    for estado in ["atendeu", "dados_repassados", "socorro_confirmado"]:
        client.post("/tools/atualizar_estado", json={"caso_id": caso_id, "estado": estado})

    t = client.get(f"/casos/{caso_id}/tempos").json()
    assert t["ligou"] is True
    for campo in ["ate_atender_s", "ate_dados_repassados_s", "ate_socorro_confirmado_s", "total_s"]:
        assert t[campo] is not None and t[campo] >= 0

    geral = client.get("/tempos").json()
    assert geral["ligacoes"] >= 1 and geral["confirmadas"] >= 1
    assert geral["media_total_s"] is not None
