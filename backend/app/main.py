"""Ponto de entrada (dentro de backend/): uvicorn app.main:app --reload --port 8000

O .env (na raiz do repo) é carregado por app/config.py.

Se o app já foi compilado (cd frontend && npm run build), o backend também serve o app
em "/". Assim o túnel do ngrok entrega app e API no mesmo endereço, com HTTPS
(o GPS do celular só funciona em HTTPS). Saúde do backend: GET /saude.
"""
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from app.routes import caso, central, geocode, tools, ws

app = FastAPI(title="Socorro Surdos")

# Hackathon: CORS liberado geral.
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(caso.router)
app.include_router(ws.router)
app.include_router(tools.router)
app.include_router(geocode.router)
app.include_router(central.router)


PASTA_APP = Path(__file__).resolve().parents[2] / "frontend" / "dist"


@app.get("/saude")
async def saude():
    return {"ok": True, "app": (PASTA_APP / "index.html").exists()}


def servir_app(app: FastAPI, pasta: Path) -> bool:
    """Serve o app compilado em "/". Montado por último: as rotas da API têm prioridade."""
    if not (pasta / "index.html").exists():
        return False
    app.mount("/", StaticFiles(directory=pasta, html=True), name="app")
    return True


if not servir_app(app, PASTA_APP):
    # App ainda não compilado: "/" continua respondendo como antes.
    app.add_api_route("/", saude, methods=["GET"])
