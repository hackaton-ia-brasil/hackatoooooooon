"""Ponto de entrada (dentro de backend/): uvicorn app.main:app --reload --port 8000

O .env (na raiz do repo) é carregado por app/config.py.
"""
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.routes import caso, geocode, tools, ws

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


@app.get("/")
async def saude():
    return {"ok": True}
