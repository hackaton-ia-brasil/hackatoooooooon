"""WebSocket do app da vítima.

App -> backend:  {"tipo":"opcao","id":"..."} | {"tipo":"texto","texto":"..."} | {"tipo":"nao_entendi"}
                 (as três com "pergunta_id": id da pergunta respondida)
                 | {"tipo":"pre_resposta","pergunta_id":"...","pergunta":"...","id":"...","rotulo":"..."}
                   (triagem respondida enquanto a ligação chama; fica guardada no caso)
Backend -> app:  {"tipo":"pergunta", ...}  | {"tipo":"estado","estado":"..."}
"""
import json

from fastapi import APIRouter, WebSocket, WebSocketDisconnect

from app import store
from app.models import PreResposta
from app.services import espera

router = APIRouter()

TIPOS_RESPOSTA = {"opcao", "texto", "nao_entendi"}
LIMITE_TEXTO = 200
LIMITE_PERGUNTAS = 20  # o app tem no máximo 4; o resto seria lixo que o agente leria em voz alta


def guardar_pre_resposta(caso, msg: dict) -> None:
    """Guarda uma resposta da triagem feita durante a chamada. Ignora mensagem incompleta
    e pergunta nova depois de LIMITE_PERGUNTAS (trocar resposta já guardada continua valendo)."""
    pergunta_id, pergunta, rotulo = msg.get("pergunta_id"), msg.get("pergunta"), msg.get("rotulo")
    if not all(isinstance(v, str) and v.strip() for v in (pergunta_id, pergunta, rotulo)):
        return
    pergunta_id = pergunta_id[:LIMITE_TEXTO]
    if pergunta_id not in caso.pre_triagem and len(caso.pre_triagem) >= LIMITE_PERGUNTAS:
        return
    caso.pre_triagem[pergunta_id] = PreResposta(
        pergunta=pergunta[:LIMITE_TEXTO], resposta=rotulo[:LIMITE_TEXTO])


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
            if not isinstance(msg, dict):
                continue
            if msg.get("tipo") == "pre_resposta":
                guardar_pre_resposta(caso, msg)
            elif msg.get("tipo") in TIPOS_RESPOSTA:
                espera.resolver(caso_id, msg)
    except WebSocketDisconnect:
        pass
    finally:
        # Só remove se ainda for esta conexão (o app pode ter reconectado).
        if store.conexoes.get(caso_id) is websocket:
            store.conexoes.pop(caso_id, None)
            # Se a tool estava esperando, acorda ela já: não adianta esperar o timeout.
            espera.resolver(caso_id, {"tipo": "desconectado"})
