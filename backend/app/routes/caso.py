"""Rotas do caso: criar, consultar, ligar, cancelar e mudar estado."""
import secrets

from fastapi import APIRouter, HTTPException

from app import store
from app.models import Caso, CasoEntrada
from app.services import acompanhar, elevenlabs, espera, tempos, triagem, twilio
from app.services.estados import ESTADOS, ESTADOS_FINAIS, mudar_estado
from app.services.seguranca import NumeroProibido

router = APIRouter()


def _novo_id() -> str:
    """Id curto (8 caracteres hex), sem repetir."""
    while True:
        caso_id = secrets.token_hex(4)
        if caso_id not in store.casos:
            return caso_id


def _pegar_caso(caso_id: str) -> Caso:
    caso = store.casos.get(caso_id)
    if caso is None:
        raise HTTPException(404, "caso não encontrado")
    return caso


@router.post("/casos", response_model=Caso)
async def criar_caso(dados: CasoEntrada):
    caso = Caso(id=_novo_id(), **dados.model_dump())
    caso.linha_do_tempo["montado"] = caso.criado_em
    store.casos[caso.id] = caso
    return caso


@router.get("/triagem/{tipo}")
async def perguntas_triagem(tipo: str):
    """Perguntas para a pessoa responder ANTES de ligar (vão em "triagem" no POST /casos)."""
    if tipo not in triagem.PERGUNTAS:
        raise HTTPException(404, f"tipo inválido. Use um destes: {', '.join(triagem.PERGUNTAS)}")
    return triagem.perguntas(tipo)


@router.get("/tempos")
async def tempos_geral():
    """Médias de tempo de todas as ligações desde que o backend subiu."""
    return tempos.geral(list(store.casos.values()))


@router.get("/casos/{caso_id}/tempos")
async def tempos_do_caso(caso_id: str):
    """Quanto tempo cada etapa da ligação levou (a partir de "ligando")."""
    return tempos.do_caso(_pegar_caso(caso_id))


@router.get("/casos/{caso_id}", response_model=Caso)
async def ver_caso(caso_id: str):
    return _pegar_caso(caso_id)


@router.post("/casos/{caso_id}/ligar")
async def ligar(caso_id: str):
    caso = _pegar_caso(caso_id)
    if caso.estado != "montado" or caso_id in store.discando:
        raise HTTPException(409, f"ligação já iniciada (estado: {caso.estado})")
    store.discando.add(caso_id)
    try:
        # Só existe um número de teste: nunca deixa duas ligações abertas ao mesmo tempo.
        for outro in list(store.casos.values()):
            if outro.id != caso_id and _em_andamento(outro):
                await encerrar(outro)
        ligacao = await elevenlabs.iniciar_ligacao(caso)
    except NumeroProibido as e:
        raise HTTPException(403, str(e))
    except elevenlabs.ErroLigacao as e:
        raise HTTPException(502, str(e))  # estado continua "montado"
    finally:
        store.discando.discard(caso_id)
    if not ligacao.get("stub"):
        caso.conversation_id = ligacao.get("conversation_id")
        caso.call_sid = ligacao.get("call_sid")
    if caso.cancelado:
        # A pessoa cancelou enquanto a ElevenLabs discava: desliga na hora.
        ligacao["desligou"] = await twilio.desligar(caso.call_sid)
        return ligacao
    await mudar_estado(caso_id, "ligando")
    if caso.conversation_id:
        acompanhar.iniciar(caso_id, caso.conversation_id)  # detecta o fim da ligação
    return ligacao


def _em_andamento(caso: Caso) -> bool:
    """Ligação pedida e ainda não encerrada pelo backend."""
    return not caso.cancelado and caso.estado != "montado" and caso.estado not in ESTADOS_FINAIS


async def encerrar(caso: Caso) -> bool:
    """Cancela o caso: desliga a ligação (se já existe) e avisa o app. True se a Twilio desligou."""
    caso.cancelado = True
    tarefa = store.acompanhamentos.pop(caso.id, None)
    if tarefa:
        tarefa.cancel()
    espera.resolver(caso.id, {"tipo": "desconectado"})  # tool esperando resposta não fica presa
    desligou = await twilio.desligar(caso.call_sid)
    if caso.estado not in ESTADOS_FINAIS:
        await mudar_estado(caso.id, "sem_confirmacao")
    return desligou


@router.post("/casos/{caso_id}/cancelar")
async def cancelar(caso_id: str):
    """A pessoa desistiu da ligação: desliga na Twilio e encerra o caso.

    Funciona em qualquer momento: antes de ligar (o /ligar passa a recusar), enquanto
    a ElevenLabs disca (o /ligar desliga assim que receber o callSid) ou com a
    ligação em andamento. "desligou" diz se a Twilio confirmou.
    """
    caso = _pegar_caso(caso_id)
    desligou = await encerrar(caso)
    return {"id": caso_id, "estado": caso.estado, "cancelado": True, "desligou": desligou}


@router.post("/casos/{caso_id}/estado/{estado}")
async def trocar_estado(caso_id: str, estado: str):
    caso = _pegar_caso(caso_id)
    if estado not in ESTADOS:
        raise HTTPException(400, f"estado inválido. Use um destes: {', '.join(ESTADOS)}")
    await mudar_estado(caso_id, estado)
    return {"id": caso_id, "estado": caso.estado}
