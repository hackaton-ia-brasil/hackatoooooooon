"""O backend serve o app compilado sem atrapalhar a API."""
from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.main import app as app_real
from app.main import servir_app


def test_saude():
    r = TestClient(app_real).get("/saude")
    assert r.status_code == 200 and r.json()["ok"] is True


def test_serve_app_e_api_continua_funcionando(tmp_path):
    (tmp_path / "index.html").write_text("<h1>app</h1>")
    (tmp_path / "manifest.webmanifest").write_text("{}")
    app = FastAPI()

    @app.get("/triagem/{tipo}")
    async def triagem(tipo: str):
        return {"tipo": tipo}

    assert servir_app(app, tmp_path) is True
    c = TestClient(app)
    assert "app" in c.get("/").text
    assert c.get("/?servico=samu").status_code == 200  # atalho do PWA
    assert c.get("/manifest.webmanifest").status_code == 200
    assert c.get("/triagem/samu").json() == {"tipo": "samu"}  # rota da API vence


def test_sem_app_compilado_nao_monta(tmp_path):
    assert servir_app(FastAPI(), tmp_path) is False
