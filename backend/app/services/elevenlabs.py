"""Integração com a ElevenLabs: ligação de saída pela integração nativa com o Twilio."""
import httpx

from app import config
from app.models import Caso
from app.services import triagem
from app.services.seguranca import validar_numero_para_ligar


# Como o agente fala cada tipo de serviço (vai como dynamic variable "servico").
SERVICO_FALADO = {
    "policia": "ajuda da polícia",
    "bombeiro": "ajuda dos bombeiros",
    "samu": "uma ambulância do SAMU",
}


def variaveis_dinamicas(caso: Caso) -> dict:
    """Variáveis que o prompt do agente usa ({{caso_id}}, {{tipo}}, ...)."""
    return {
        "caso_id": caso.id,
        "tipo": caso.tipo,
        "servico": SERVICO_FALADO[caso.tipo],
        "num_pessoas": caso.num_pessoas,
        "endereco": caso.endereco,
        "complemento": caso.complemento,
        "referencia": caso.referencia,
        # Sem localização: "" em vez de null (o prompt pula campo vazio).
        "lat": "" if caso.lat is None else caso.lat,
        "lon": "" if caso.lon is None else caso.lon,
        # Respostas dadas no app antes de ligar ("Arma: Sem arma. ..."); "" se nenhuma.
        "triagem": triagem.texto_para_agente(caso.tipo, caso.triagem),
    }


class ErroLigacao(Exception):
    """A ElevenLabs recusou ou não respondeu ao pedido de ligação."""


URL_OUTBOUND = "https://api.elevenlabs.io/v1/convai/twilio/outbound-call"


def _faltando() -> list[str]:
    """Variáveis do .env que faltam para ligar de verdade."""
    nomes = {
        "ELEVENLABS_API_KEY": config.ELEVENLABS_API_KEY,
        "ELEVENLABS_AGENT_ID": config.ELEVENLABS_AGENT_ID,
        "ELEVENLABS_PHONE_NUMBER_ID": config.ELEVENLABS_PHONE_NUMBER_ID,
    }
    return [nome for nome, valor in nomes.items() if not valor]


def _cliente() -> httpx.AsyncClient:
    """Cliente HTTP (função separada para os testes trocarem por um falso)."""
    return httpx.AsyncClient(timeout=15)


async def iniciar_ligacao(caso: Caso) -> dict:
    """Pede à ElevenLabs para o agente ligar para a central de TESTE.

    Sem as chaves no .env, não liga: devolve só o que seria enviado (modo stub).
    Levanta NumeroProibido se o número não for o de teste, e ErroLigacao se a
    ElevenLabs recusar.
    """
    # Plano B: sem telefone. A central atende pelo navegador em /central (ver routes/central.py).
    if config.MODO_LIGACAO == "navegador":
        return {"stub": False, "modo": "navegador", "central_url": f"{config.PUBLIC_BASE_URL}/central/{caso.id}"}

    # Trava de segurança: só o número de teste, nunca emergência real.
    numero = validar_numero_para_ligar(config.NUMERO_CENTRAL_TESTE)

    # Formato conferido na doc (api-reference/twilio/outbound-call) e no SDK oficial.
    corpo = {
        "agent_id": config.ELEVENLABS_AGENT_ID,
        "agent_phone_number_id": config.ELEVENLABS_PHONE_NUMBER_ID,
        "to_number": numero,
        "conversation_initiation_client_data": {
            "dynamic_variables": variaveis_dinamicas(caso),
        },
    }

    faltando = _faltando()
    if faltando:
        return {"stub": True, "faltando_no_env": faltando, "seria_enviado": corpo}

    try:
        async with _cliente() as cliente:
            r = await cliente.post(
                URL_OUTBOUND,
                json=corpo,
                headers={"xi-api-key": config.ELEVENLABS_API_KEY},
            )
    except httpx.HTTPError as e:
        raise ErroLigacao(f"sem resposta da ElevenLabs: {e}") from e

    try:
        dados = r.json()
    except ValueError:
        dados = {}
    if r.status_code != 200 or not dados.get("success"):
        detalhe = dados.get("message") or dados.get("detail") or r.text[:300]
        raise ErroLigacao(f"ElevenLabs recusou a ligação ({r.status_code}): {detalhe}")

    return {
        "stub": False,
        "conversation_id": dados.get("conversation_id"),
        "call_sid": dados.get("callSid"),
        "mensagem": dados.get("message", ""),
    }
