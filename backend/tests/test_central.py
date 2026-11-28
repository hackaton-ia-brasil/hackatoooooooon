"""Plano B: com MODO_LIGACAO=navegador, /ligar não chama o Twilio e a central atende em /central."""
from fastapi.testclient import TestClient

from app import config
from app.main import app


def test_modo_navegador(monkeypatch):
    monkeypatch.setattr(config, "MODO_LIGACAO", "navegador")
    with TestClient(app) as client:
        caso_id = client.post("/casos", json={"tipo": "samu", "endereco": "Rua A, 10"}).json()["id"]
        r = client.post(f"/casos/{caso_id}/ligar")
        assert r.status_code == 200 and r.json()["modo"] == "navegador"
        assert client.get(f"/casos/{caso_id}").json()["estado"] == "ligando"
        ultimo = client.get("/central/ultimo").json()
        assert ultimo["caso"]["id"] == caso_id
        assert ultimo["caso"]["variaveis"]["servico"]
        assert "elevenlabs-convai" in client.get("/central").text
        assert client.get(f"/central/caso/{caso_id}").status_code == 200
