"""Estados do caso e aviso ao app a cada mudança (contrato: contrato/estado.json)."""
import time

from app import store

ESTADOS = [
    "montado",             # vítima montou o pedido no app
    "ligando",             # agente está ligando para a central
    "atendeu",             # atendente humano atendeu
    "dados_repassados",    # agente passou os dados do caso
    "socorro_confirmado",  # central confirmou o envio de socorro
    "sem_confirmacao",     # ligação terminou sem socorro confirmado
]

# Depois de um destes, o estado não muda mais.
ESTADOS_FINAIS = {"socorro_confirmado", "sem_confirmacao"}


async def avisar_app(caso_id: str, mensagem: dict) -> bool:
    """Manda uma mensagem pro app da vítima, se ele estiver conectado."""
    ws = store.conexoes.get(caso_id)
    if ws is None:
        return False
    try:
        await ws.send_json(mensagem)
        return True
    except Exception:
        # Conexão caiu no meio do caminho: esquece ela.
        store.conexoes.pop(caso_id, None)
        return False


async def mudar_estado(caso_id: str, estado: str) -> None:
    """Muda o estado do caso e avisa o app. Levanta ValueError se for inválido."""
    if estado not in ESTADOS:
        raise ValueError(f"Estado inválido: {estado}")
    caso = store.casos.get(caso_id)
    if caso is None:
        raise KeyError(caso_id)
    caso.estado = estado
    caso.linha_do_tempo.setdefault(estado, time.time())  # medição: GET /casos/{id}/tempos
    await avisar_app(caso_id, {"tipo": "estado", "estado": estado})
