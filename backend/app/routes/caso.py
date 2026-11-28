"""Rotas do caso: criar, consultar, ligar e mudar estado."""
import secrets

from fastapi import APIRouter, HTTPException

from app import store
from app.models import Caso, CasoEntrada
from app.services import acompanhar, elevenlabs, tempos, triagem
from app.services.estados import ESTADOS, mudar_estado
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
        ligacao = await elevenlabs.iniciar_ligacao(caso)
    except NumeroProibido as e:
        raise HTTPException(403, str(e))
    except elevenlabs.ErroLigacao as e:
        raise HTTPException(502, str(e))  # estado continua "montado"
    finally:
        store.discando.discard(caso_id)
    await mudar_estado(caso_id, "ligando")
    if not ligacao.get("stub"):
        caso.conversation_id = ligacao.get("conversation_id")
        caso.call_sid = ligacao.get("call_sid")
        if caso.conversation_id:
            acompanhar.iniciar(caso_id, caso.conversation_id)  # detecta o fim da ligação
    return ligacao


@router.post("/casos/{caso_id}/estado/{estado}")
async def trocar_estado(caso_id: str, estado: str):
    caso = _pegar_caso(caso_id)
    if estado not in ESTADOS:
        raise HTTPException(400, f"estado inválido. Use um destes: {', '.join(ESTADOS)}")
    await mudar_estado(caso_id, estado)
    return {"id": caso_id, "estado": caso.estado}
