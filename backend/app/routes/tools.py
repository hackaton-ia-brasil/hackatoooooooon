"""Webhook tools chamadas pelo agente de voz da ElevenLabs."""
import time

from fastapi import APIRouter

from app import store
from app.models import EstadoTool, PerguntaMedida, PerguntaTool
from app.services import espera, ia, triagem
from app.services.estados import ESTADOS_FINAIS, avisar_app, mudar_estado

router = APIRouter()

# Palavras-chave que o prompt do agente (agente/prompt.md) trata:
# "sem_resposta" -> diz "Ela não conseguiu responder agora." (nunca inventa)
# "nao_entendeu" -> reformula com palavras simples e pergunta de novo, uma vez
SEM_RESPOSTA = "sem_resposta"
NAO_ENTENDEU = "nao_entendeu"


async def _sem_resposta(caso_id: str) -> dict:
    """Nunca inventa resposta: devolve sem_resposta.

    Não muda o estado do caso: "sem_confirmacao" significa que a LIGAÇÃO terminou
    sem socorro confirmado, e quem marca isso é o agente (atualizar_estado).
    Uma pergunta sem resposta não encerra nada; a ligação continua.
    """
    return {"resposta": SEM_RESPOSTA}


@router.post("/tools/perguntar_pessoa")
async def perguntar_pessoa(req: PerguntaTool):
    """Mede quanto tempo a ligação ficou parada nesta pergunta (GET /casos/{id}/tempos)."""
    inicio = time.monotonic()
    resposta, resultado = await _perguntar(req)
    caso = store.casos.get(req.caso_id)
    if caso is not None:
        caso.perguntas.append(PerguntaMedida(
            pergunta=req.pergunta, segundos=round(time.monotonic() - inicio, 1), resultado=resultado))
    return resposta


async def _perguntar(req: PerguntaTool) -> tuple[dict, str]:
    """Devolve (resposta para o agente, resultado para a medição)."""
    resposta = await _perguntar_ao_app(req)
    if resposta["resposta"] in (SEM_RESPOSTA, NAO_ENTENDEU):
        return resposta, resposta["resposta"]
    return resposta, "respondida"


async def _perguntar_ao_app(req: PerguntaTool) -> dict:
    caso_id = req.caso_id
    # A triagem não responde aqui: o agente já fala o que está nela. Se chamou a tool,
    # julgou que a pergunta é diferente ("que tipo de arma?", "respira com dificuldade?").

    # Caso inexistente ou app desconectado: não tem a quem perguntar.
    if caso_id not in store.casos or caso_id not in store.conexoes:
        return await _sem_resposta(caso_id)
    caso = store.casos[caso_id].model_dump()

    # 1) Pergunta falada -> ícones
    pergunta = await ia.pergunta_para_icones(req.pergunta, caso)

    # 2) Cria a espera e manda pro app
    pergunta["id"] = espera.novo_id()
    futuro = espera.criar(caso_id, pergunta["id"])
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
        return {"resposta": NAO_ENTENDEU}

    if tipo == "texto":
        texto = (resposta.get("texto") or "").strip()
        if not texto:
            return await _sem_resposta(caso_id)
        frase = await ia.texto_para_frase(texto, caso, pergunta.get("pergunta_original", req.pergunta))
        return {"resposta": frase}

    # tipo == "opcao": devolve o rótulo da opção escolhida
    escolhida = next((o for o in pergunta["opcoes"] if o["id"] == resposta.get("id")), None)
    if escolhida is None:
        return await _sem_resposta(caso_id)
    return {"resposta": escolhida["rotulo"]}


# Estados que o agente pode mandar (os outros são do backend: montado, ligando).
ESTADOS_DO_AGENTE = {"atendeu", "dados_repassados", "socorro_confirmado", "sem_confirmacao"}
# Ordem da ligação; os dois finais ficam no mesmo degrau (qualquer um encerra).
ORDEM_ESTADOS = {"montado": 0, "ligando": 1, "atendeu": 2, "dados_repassados": 3,
                 "socorro_confirmado": 4, "sem_confirmacao": 4}


@router.post("/tools/atualizar_estado")
async def atualizar_estado(req: EstadoTool):
    """Webhook chamada pelo agente a cada etapa da ligação; repassa o estado ao app.

    Em "atendeu", a resposta traz "triagem_durante_chamada": o que a pessoa respondeu
    no app enquanto a ligação chamava (as variáveis dinâmicas já tinham sido enviadas).
    """
    resposta = await _atualizar_estado(req)
    if req.estado == "atendeu" and req.caso_id in store.casos:
        resposta["triagem_durante_chamada"] = triagem.texto_pre_triagem(store.casos[req.caso_id].pre_triagem)
    return resposta


async def _atualizar_estado(req: EstadoTool) -> dict:
    if req.estado not in ESTADOS_DO_AGENTE:
        return {"ok": False, "erro": f"estado inválido; use um de {sorted(ESTADOS_DO_AGENTE)}"}
    if req.caso_id not in store.casos:
        return {"ok": False, "erro": "caso não encontrado"}
    # Estados só andam para frente; depois de um estado final, nada muda.
    # (Evita o app voltar para "atendeu" depois de "socorro_confirmado".)
    atual = store.casos[req.caso_id].estado
    if atual in ESTADOS_FINAIS or ORDEM_ESTADOS[req.estado] <= ORDEM_ESTADOS[atual]:
        return {"ok": True, "ignorado": f"o caso já está em {atual}"}
    await mudar_estado(req.caso_id, req.estado)
    return {"ok": True}
