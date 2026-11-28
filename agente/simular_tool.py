"""Simula o agente da ElevenLabs chamando as webhook tools do backend.

Uso:
  python agente/simular_tool.py perguntar <caso_id> "<pergunta>" [--url http://localhost:8000]
  python agente/simular_tool.py estado    <caso_id> <estado>     [--url http://localhost:8000]
"""
import argparse
import time

import httpx

p = argparse.ArgumentParser()
p.add_argument("tool", choices=["perguntar", "estado"])
p.add_argument("caso_id")
p.add_argument("valor", help="a pergunta, ou o estado (atendeu, dados_repassados, socorro_confirmado, sem_confirmacao)")
p.add_argument("--url", default="http://localhost:8000")
args = p.parse_args()

if args.tool == "perguntar":
    rota, corpo = "perguntar_pessoa", {"caso_id": args.caso_id, "pergunta": args.valor}
else:
    rota, corpo = "atualizar_estado", {"caso_id": args.caso_id, "estado": args.valor}

inicio = time.monotonic()
r = httpx.post(f"{args.url.rstrip('/')}/tools/{rota}", json=corpo, timeout=30)
print(f"{r.status_code} em {time.monotonic() - inicio:.1f}s -> {r.text}")
