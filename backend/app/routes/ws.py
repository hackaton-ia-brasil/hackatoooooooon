"""WebSocket do app da vítima.

App -> backend:  {"tipo":"opcao","id":"..."} | {"tipo":"texto","texto":"..."} | {"tipo":"nao_entendi"}
                 (todas com "pergunta_id": id da pergunta respondida)
Backend -> app:  {"tipo":"pergunta", ...}  | {"tipo":"estado","estado":"..."}
"""
import json

from fastapi import APIRouter, WebSocket, WebSocketDisconnect

from app import store
from app.services import espera

router = APIRouter()

TIPOS_RESPOSTA = {"opcao", "texto", "nao_entendi"}


@router.websocket("/ws/{caso_id}")
async def ws_vitima(websocket: WebSocket, caso_id: str):
    await websocket.accept()
    caso = store.casos.get(caso_id)
    if caso is None:
        await websocket.close(code=4404, reason="Caso não encontrado")
        return

    store.conexoes[caso_id] = websocket
    # Assim que conecta, o app já recebe o estado atual.
    await websocket.send_json({"tipo": "estado", "estado": caso.estado})

    try:
        while True:
            bruto = await websocket.receive_text()
            try:
                msg = json.loads(bruto)
            except json.JSONDecodeError:
                continue  # ignora lixo
            if isinstance(msg, dict) and msg.get("tipo") in TIPOS_RESPOSTA:
                espera.resolver(caso_id, msg)
    except WebSocketDisconnect:
        pass
    finally:
        # Só remove se ainda for esta conexão (o app pode ter reconectado).
        if store.conexoes.get(caso_id) is websocket:
            store.conexoes.pop(caso_id, None)
            # Se a tool estava esperando, acorda ela já: não adianta esperar o timeout.
            espera.resolver(caso_id, {"tipo": "desconectado"})
