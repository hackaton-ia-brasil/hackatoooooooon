"""Webhook tools chamadas pelo agente de voz da ElevenLabs."""
from fastapi import APIRouter

from app import store
from app.models import EstadoTool, PerguntaTool
from app.services import espera, ia
from app.services.estados import avisar_app, mudar_estado

router = APIRouter()

# O prompt do agente (agente/prompt.md) trata "sem_resposta":
# ele diz "Ela não conseguiu responder agora." e nunca inventa.
SEM_RESPOSTA = "sem_resposta"
FRASE_NAO_ENTENDI = (
    "A pessoa não entendeu a pergunta. "
    "Peça ao atendente para reformular de um jeito mais simples."
)


async def _sem_resposta(caso_id: str) -> dict:
    """Nunca inventa resposta: marca o caso e devolve sem_resposta."""
    if caso_id in store.casos:
        await mudar_estado(caso_id, "sem_confirmacao")
    return {"resposta": SEM_RESPOSTA}


@router.post("/tools/perguntar_pessoa")
async def perguntar_pessoa(req: PerguntaTool):
    caso_id = req.caso_id

    # Caso inexistente ou app desconectado: não tem a quem perguntar.
    if caso_id not in store.casos or caso_id not in store.conexoes:
        return await _sem_resposta(caso_id)
    caso = store.casos[caso_id].model_dump()

    # 1) Pergunta falada -> ícones
    pergunta = await ia.pergunta_para_icones(req.pergunta, caso)

    # 2) Cria a espera e manda pro app
    futuro = espera.criar(caso_id)
    if not await avisar_app(caso_id, pergunta):
        futuro.cancel()
        store.pendentes.pop(caso_id, None)
        return await _sem_resposta(caso_id)

    # 3) Espera a resposta (ou timeout)
    resposta = await espera.aguardar(caso_id, futuro)
    if resposta is None or resposta.get("tipo") == "desconectado":
        return await _sem_resposta(caso_id)

    # 4) Resposta -> frase para o agente falar ("Ela respondeu: ...")
    tipo = resposta.get("tipo")
    if tipo == "nao_entendi":
        return {"resposta": FRASE_NAO_ENTENDI}

    if tipo == "texto":
        texto = (resposta.get("texto") or "").strip()
        if not texto:
            return await _sem_resposta(caso_id)
        return {"resposta": await ia.texto_para_frase(texto, caso)}

    # tipo == "opcao": devolve o rótulo da opção escolhida
    escolhida = next((o for o in pergunta["opcoes"] if o["id"] == resposta.get("id")), None)
    if escolhida is None:
        return await _sem_resposta(caso_id)
    return {"resposta": escolhida["rotulo"]}


# Estados que o agente pode mandar (os outros são do backend: montado, ligando).
ESTADOS_DO_AGENTE = {"atendeu", "dados_repassados", "socorro_confirmado", "sem_confirmacao"}


@router.post("/tools/atualizar_estado")
async def atualizar_estado(req: EstadoTool):
    """Webhook chamada pelo agente a cada etapa da ligação; repassa o estado ao app."""
    if req.estado not in ESTADOS_DO_AGENTE:
        return {"ok": False, "erro": f"estado inválido; use um de {sorted(ESTADOS_DO_AGENTE)}"}
    if req.caso_id not in store.casos:
        return {"ok": False, "erro": "caso não encontrado"}
    await mudar_estado(req.caso_id, req.estado)
    return {"ok": True}
