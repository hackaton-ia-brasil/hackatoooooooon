"""API do app de socorro (Pierre).

Rodar: uvicorn main:app --reload --port 8000   (dentro de backend/)
"""
import asyncio

from fastapi import FastAPI, HTTPException, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

import config
import geocode
import traducao
from casos import CasoEntrada, criar_caso, pegar_caso
from seguranca import NumeroProibido, validar_numero_para_ligar

app = FastAPI(title="Socorro Surdos")
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])

# Como o agente fala cada tipo de serviço (vai como dynamic variable "servico").
SERVICO_FALADO = {
    "policia": "ajuda da polícia",
    "bombeiro": "ajuda dos bombeiros",
    "samu": "uma ambulância do SAMU",
}

# caso_id -> WebSocket do app aberto para aquele caso
conexoes: dict[str, WebSocket] = {}
# caso_id -> Future esperando a resposta da pessoa à pergunta atual
esperando: dict[str, asyncio.Future] = {}


async def enviar_ao_app(caso_id: str, msg: dict) -> bool:
    ws = conexoes.get(caso_id)
    if not ws:
        return False
    await ws.send_json(msg)
    return True


async def mudar_estado(caso_id: str, estado: str) -> None:
    caso = pegar_caso(caso_id)
    if caso:
        caso["estado"] = estado
    await enviar_ao_app(caso_id, {"tipo": "estado", "estado": estado})


# ---------- Casos ----------

@app.post("/casos")
def post_caso(dados: CasoEntrada):
    return criar_caso(dados)


@app.get("/casos/{caso_id}")
def get_caso(caso_id: str):
    caso = pegar_caso(caso_id)
    if not caso:
        raise HTTPException(404, "caso não encontrado")
    return caso


@app.post("/casos/{caso_id}/ligar")
async def ligar(caso_id: str):
    caso = pegar_caso(caso_id)
    if not caso:
        raise HTTPException(404, "caso não encontrado")

    # Trava de segurança: só o número de teste, nunca emergência real.
    try:
        numero = validar_numero_para_ligar(config.NUMERO_CENTRAL_TESTE)
    except NumeroProibido as e:
        raise HTTPException(403, str(e))

    # Formato conferido em https://elevenlabs.io/docs/api-reference/twilio/outbound-call
    corpo = {
        "agent_id": config.ELEVENLABS_AGENT_ID,
        "agent_phone_number_id": config.ELEVENLABS_PHONE_NUMBER_ID,
        "to_number": numero,
        "conversation_initiation_client_data": {
            "dynamic_variables": {
                "caso_id": caso["id"],
                "tipo": caso["tipo"],
                "servico": SERVICO_FALADO[caso["tipo"]],
                "num_pessoas": caso["num_pessoas"],
                "endereco": caso["endereco"],
                "complemento": caso["complemento"],
                "referencia": caso["referencia"],
                "lat": caso["lat"],
                "lon": caso["lon"],
            }
        },
    }

    # TODO (Pierre/Sofia): fazer a chamada de verdade.
    #   POST https://api.elevenlabs.io/v1/convai/twilio/outbound-call  json=corpo
    #   Auth: confirmar o nome do header na doc de autenticação da ElevenLabs
    #   (https://elevenlabs.io/docs/api-reference/authentication) antes de implementar.
    #   Resposta: {"success", "message", "conversation_id", "callSid"}
    await mudar_estado(caso_id, "ligando")
    return {"stub": True, "seria_enviado": corpo}


# ---------- Webhook tool chamada pelo agente ----------

class PerguntaEntrada(BaseModel):
    caso_id: str
    pergunta: str


@app.post("/tools/perguntar_pessoa")
async def perguntar_pessoa(dados: PerguntaEntrada):
    caso = pegar_caso(dados.caso_id) or {}
    msg = traducao.pergunta_para_icones(dados.pergunta, caso)

    futuro = asyncio.get_running_loop().create_future()
    esperando[dados.caso_id] = futuro
    try:
        if not await enviar_ao_app(dados.caso_id, msg):
            return {"resposta": "sem_resposta"}
        resposta = await asyncio.wait_for(futuro, timeout=config.TIMEOUT_RESPOSTA_S)
    except asyncio.TimeoutError:
        return {"resposta": "sem_resposta"}
    finally:
        esperando.pop(dados.caso_id, None)

    return {"resposta": resposta_em_texto(resposta, msg, caso)}


ESTADOS_DO_AGENTE = {"atendeu", "dados_repassados", "socorro_confirmado", "sem_confirmacao"}


class EstadoEntrada(BaseModel):
    caso_id: str
    estado: str


@app.post("/tools/atualizar_estado")
async def atualizar_estado(dados: EstadoEntrada):
    """Webhook chamada pelo agente a cada etapa da ligação; repassa o estado ao app."""
    if dados.estado not in ESTADOS_DO_AGENTE:
        return {"ok": False, "erro": f"estado inválido; use um de {sorted(ESTADOS_DO_AGENTE)}"}
    if not pegar_caso(dados.caso_id):
        return {"ok": False, "erro": "caso não encontrado"}
    await mudar_estado(dados.caso_id, dados.estado)
    return {"ok": True}


def resposta_em_texto(resposta: dict, pergunta: dict, caso: dict) -> str:
    """Converte a resposta do app numa frase para o agente falar."""
    tipo = resposta.get("tipo")
    if tipo == "opcao":
        rotulos = {o["id"]: o["rotulo"] for o in pergunta.get("opcoes", [])}
        return rotulos.get(resposta.get("id"), resposta.get("id", ""))
    if tipo == "texto":
        return traducao.texto_para_frase(resposta.get("texto", ""), caso, pergunta.get("pergunta_original", ""))
    if tipo == "nao_entendi":
        return "nao_entendeu"
    return "sem_resposta"


# ---------- WebSocket com o app ----------

@app.websocket("/ws/{caso_id}")
async def ws_app(websocket: WebSocket, caso_id: str):
    await websocket.accept()
    conexoes[caso_id] = websocket
    caso = pegar_caso(caso_id)
    if caso:
        await websocket.send_json({"tipo": "estado", "estado": caso["estado"]})
    try:
        while True:
            msg = await websocket.receive_json()
            futuro = esperando.get(caso_id)
            if msg.get("tipo") in ("opcao", "texto", "nao_entendi") and futuro and not futuro.done():
                futuro.set_result(msg)
    except WebSocketDisconnect:
        if conexoes.get(caso_id) is websocket:
            conexoes.pop(caso_id, None)


# ---------- Geocode ----------

@app.get("/geocode")
async def get_geocode(lat: float, lon: float):
    try:
        return await geocode.reverso(lat, lon)
    except Exception as e:
        raise HTTPException(502, f"falha no geocode: {e}")
