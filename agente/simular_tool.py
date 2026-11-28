"""Simula o agente da ElevenLabs chamando a webhook tool perguntar_pessoa.

Uso: python agente/simular_tool.py <caso_id> "<pergunta>" [--url http://localhost:8000]
"""
import argparse
import time

import httpx

p = argparse.ArgumentParser()
p.add_argument("caso_id")
p.add_argument("pergunta")
p.add_argument("--url", default="http://localhost:8000")
args = p.parse_args()

inicio = time.monotonic()
r = httpx.post(
    f"{args.url.rstrip('/')}/tools/perguntar_pessoa",
    json={"caso_id": args.caso_id, "pergunta": args.pergunta},
    timeout=30,
)
print(f"{r.status_code} em {time.monotonic() - inicio:.1f}s -> {r.text}")
