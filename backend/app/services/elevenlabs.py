"""Integração com a ElevenLabs (por enquanto, STUB).

Hoje só monta o corpo da ligação. Depois vira a chamada real via Twilio.
"""
from app import config
from app.models import Caso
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
    }


async def iniciar_ligacao(caso: Caso) -> dict:
    """STUB: não liga de verdade, só devolve o que seria enviado.

    Levanta NumeroProibido se o número não for o de teste.
    """
    # Trava de segurança: só o número de teste, nunca emergência real.
    numero = validar_numero_para_ligar(config.NUMERO_CENTRAL_TESTE)

    # Formato conferido em https://elevenlabs.io/docs/api-reference/twilio/outbound-call
    corpo = {
        "agent_id": config.ELEVENLABS_AGENT_ID,
        "agent_phone_number_id": config.ELEVENLABS_PHONE_NUMBER_ID,
        "to_number": numero,
        "conversation_initiation_client_data": {
            "dynamic_variables": variaveis_dinamicas(caso),
        },
    }

    # TODO (Pierre/Sofia): fazer a chamada de verdade.
    #   POST https://api.elevenlabs.io/v1/convai/twilio/outbound-call  json=corpo
    #   Auth: confirmar o nome do header na doc de autenticação da ElevenLabs
    #   (https://elevenlabs.io/docs/api-reference/authentication) antes de implementar.
    #   Resposta: {"success", "message", "conversation_id", "callSid"}
    return {"stub": True, "seria_enviado": corpo}
