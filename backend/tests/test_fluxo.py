"""Teste do fluxo completo: caso -> ligar -> WebSocket -> tool -> resposta."""
import time
from concurrent.futures import ThreadPoolExecutor

import pytest
from fastapi.testclient import TestClient

from app import config, store
from app.main import app
from app.routes.tools import NAO_ENTENDEU, SEM_RESPOSTA

CASO = {
    "tipo": "policia",
    "num_pessoas": 2,
    "endereco": "Praça da Sé, São Paulo - SP",
    "complemento": "perto da escadaria",
    "referencia": "em frente à catedral",
}
NUMERO_TESTE = "+5511999999999"


@pytest.fixture(autouse=True)
def numero_de_teste(monkeypatch):
    monkeypatch.setattr(config, "NUMERO_CENTRAL_TESTE", NUMERO_TESTE)


@pytest.fixture(autouse=True)
def sem_chaves_reais(monkeypatch):
    """Testes NUNCA ligam de verdade, mesmo com chaves no .env (modo stub)."""
    monkeypatch.setattr(config, "ELEVENLABS_API_KEY", "")
    monkeypatch.setattr(config, "ELEVENLABS_AGENT_ID", "")
    monkeypatch.setattr(config, "ELEVENLABS_PHONE_NUMBER_ID", "")
    monkeypatch.setattr(config, "TWILIO_ACCOUNT_SID", "")
    monkeypatch.setattr(config, "TWILIO_AUTH_TOKEN", "")


@pytest.fixture
def client():
    # "with" garante que HTTP e WebSocket rodam no MESMO event loop
    # (senão o Future criado na tool não seria visto pelo WebSocket).
    store.casos.clear()  # cada teste começa sem ligações de outros testes
    with TestClient(app) as c:
        yield c


@pytest.fixture
def em_paralelo():
    with ThreadPoolExecutor(max_workers=2) as executor:
        yield executor


def criar_e_ligar(client) -> str:
    r = client.post("/casos", json=CASO)
    assert r.status_code == 200
    caso = r.json()
    assert caso["estado"] == "montado"

    r = client.post(f"/casos/{caso['id']}/ligar")
    assert r.status_code == 200
    corpo = r.json()["seria_enviado"]
    assert corpo["to_number"] == NUMERO_TESTE
    assert corpo["conversation_initiation_client_data"]["dynamic_variables"] == {
        "caso_id": caso["id"],
        "tipo": "policia",
        "servico": "ajuda da polícia",
        "num_pessoas": 2,
        "endereco": "Praça da Sé, São Paulo - SP",
        "complemento": "perto da escadaria",
        "referencia": "em frente à catedral",
        "lat": "",
        "lon": "",
        "triagem": "",
    }
    return caso["id"]


def perguntar(client, caso_id, pergunta):
    return client.post("/tools/perguntar_pessoa", json={"caso_id": caso_id, "pergunta": pergunta})


def test_fluxo_completo(client, em_paralelo):
    caso_id = criar_e_ligar(client)

    with client.websocket_connect(f"/ws/{caso_id}") as ws:
        assert ws.receive_json() == {"tipo": "estado", "estado": "ligando"}

        # Agente chama a tool em paralelo (ela fica esperando a vítima)
        chamada = em_paralelo.submit(perguntar, client, caso_id, "o cara tá armado?")

        msg = ws.receive_json()
        assert msg["tipo"] == "pergunta"
        assert msg["pergunta_original"] == "o cara tá armado?"
        assert msg["permite_texto_livre"] is True
        assert all({"id", "icone", "rotulo"} <= set(o) for o in msg["opcoes"])

        # Vítima toca na primeira opção
        opcao = msg["opcoes"][0]
        ws.send_json({"tipo": "opcao", "id": opcao["id"]})

        r = chamada.result(timeout=5)
        assert r.status_code == 200
        assert r.json() == {"resposta": opcao["rotulo"]}

        # Central mudando o estado -> app recebe pelo WebSocket
        r = client.post(f"/casos/{caso_id}/estado/socorro_confirmado")
        assert r.status_code == 200
        assert ws.receive_json() == {"tipo": "estado", "estado": "socorro_confirmado"}

    assert client.get(f"/casos/{caso_id}").json()["estado"] == "socorro_confirmado"


def test_timeout(client, em_paralelo, monkeypatch):
    monkeypatch.setattr(config, "TIMEOUT_RESPOSTA_S", 0.3)
    caso_id = criar_e_ligar(client)

    with client.websocket_connect(f"/ws/{caso_id}") as ws:
        ws.receive_json()  # estado inicial
        chamada = em_paralelo.submit(perguntar, client, caso_id, "Alguém está ferido?")
        assert ws.receive_json()["tipo"] == "pergunta"

        # Vítima não responde...
        assert chamada.result(timeout=5).json() == {"resposta": SEM_RESPOSTA}

    # ...mas a ligação continua: uma pergunta sem resposta não muda o estado.
    assert client.get(f"/casos/{caso_id}").json()["estado"] == "ligando"


def test_nao_entendi(client, em_paralelo):
    caso_id = criar_e_ligar(client)
    with client.websocket_connect(f"/ws/{caso_id}") as ws:
        ws.receive_json()
        chamada = em_paralelo.submit(perguntar, client, caso_id, "Qual a cor da camisa dele?")
        ws.receive_json()
        ws.send_json({"tipo": "nao_entendi"})
        assert chamada.result(timeout=5).json()["resposta"] == NAO_ENTENDEU


def test_texto_livre_frase_reserva(client, em_paralelo, monkeypatch):
    """Sem a função do Gustavo, a frase reserva repassa o texto sem prefixo."""
    from app.services import ia
    monkeypatch.setattr(ia, "_real_texto_para_frase", None)
    caso_id = criar_e_ligar(client)
    with client.websocket_connect(f"/ws/{caso_id}") as ws:
        ws.receive_json()
        chamada = em_paralelo.submit(perguntar, client, caso_id, "Qual a cor da camisa dele?")
        ws.receive_json()
        ws.send_json({"tipo": "texto", "texto": "camisa vermelha"})
        resposta = chamada.result(timeout=5).json()["resposta"]
        assert "camisa vermelha" in resposta
        # sem prefixo: o agente já fala "Ela respondeu: ..."
        assert "A pessoa escreveu" not in resposta


def test_texto_livre_recebe_a_pergunta(client, em_paralelo, monkeypatch):
    """texto_para_frase recebe a pergunta original (sujeito omitido na escrita em Libras)."""
    from app.services import ia
    recebido = {}

    def falso(texto, caso, pergunta):
        recebido["pergunta"] = pergunta
        return "A vítima está respirando pouco."

    monkeypatch.setattr(ia, "_real_texto_para_frase", falso)
    caso_id = criar_e_ligar(client)
    with client.websocket_connect(f"/ws/{caso_id}") as ws:
        ws.receive_json()
        chamada = em_paralelo.submit(perguntar, client, caso_id, "A vítima está respirando?")
        ws.receive_json()
        ws.send_json({"tipo": "texto", "texto": "respirar pouco"})
        assert chamada.result(timeout=5).json()["resposta"] == "A vítima está respirando pouco."
    assert recebido["pergunta"] == "A vítima está respirando?"


def test_texto_livre_funcao_antiga_com_dois_argumentos(client, em_paralelo, monkeypatch):
    from app.services import ia
    monkeypatch.setattr(ia, "_real_texto_para_frase", lambda texto, caso: "Ele fugiu de carro.")
    caso_id = criar_e_ligar(client)
    with client.websocket_connect(f"/ws/{caso_id}") as ws:
        ws.receive_json()
        chamada = em_paralelo.submit(perguntar, client, caso_id, "Como ele fugiu?")
        ws.receive_json()
        ws.send_json({"tipo": "texto", "texto": "carro"})
        assert chamada.result(timeout=5).json()["resposta"] == "Ele fugiu de carro."


def test_sem_app_conectado(client):
    caso_id = criar_e_ligar(client)
    assert perguntar(client, caso_id, "Tem arma?").json() == {"resposta": SEM_RESPOSTA}
    assert client.get(f"/casos/{caso_id}").json()["estado"] == "ligando"


def test_caso_inexistente(client):
    assert perguntar(client, "naoexiste", "Tem arma?").json() == {"resposta": SEM_RESPOSTA}
    assert client.get("/casos/naoexiste").status_code == 404


def test_estado_invalido(client):
    caso_id = criar_e_ligar(client)
    assert client.post(f"/casos/{caso_id}/estado/voando").status_code == 400


@pytest.mark.parametrize("numero", ["190", "+55 192", "911", ""])
def test_nunca_liga_para_emergencia(client, monkeypatch, numero):
    monkeypatch.setattr(config, "NUMERO_CENTRAL_TESTE", numero)
    caso_id = client.post("/casos", json=CASO).json()["id"]
    assert client.post(f"/casos/{caso_id}/ligar").status_code == 403
    assert client.get(f"/casos/{caso_id}").json()["estado"] == "montado"


def test_agente_atualiza_estado(client):
    caso_id = criar_e_ligar(client)
    with client.websocket_connect(f"/ws/{caso_id}") as ws:
        ws.receive_json()
        r = client.post("/tools/atualizar_estado", json={"caso_id": caso_id, "estado": "atendeu"})
        assert r.json() == {"ok": True, "triagem_durante_chamada": ""}
        assert ws.receive_json() == {"tipo": "estado", "estado": "atendeu"}

    # "ligando" é do backend, não do agente
    r = client.post("/tools/atualizar_estado", json={"caso_id": caso_id, "estado": "ligando"})
    assert r.json()["ok"] is False
    r = client.post("/tools/atualizar_estado", json={"caso_id": "naoexiste", "estado": "atendeu"})
    assert r.json() == {"ok": False, "erro": "caso não encontrado"}


def test_estado_so_anda_para_frente(client):
    caso_id = criar_e_ligar(client)

    def estado(e):
        return client.post("/tools/atualizar_estado", json={"caso_id": caso_id, "estado": e}).json()

    assert estado("atendeu") == {"ok": True, "triagem_durante_chamada": ""}
    assert estado("socorro_confirmado") == {"ok": True}
    # depois de um estado final, nada volta atrás nem troca de final
    assert estado("atendeu")["ignorado"]
    assert estado("sem_confirmacao")["ignorado"]
    assert client.get(f"/casos/{caso_id}").json()["estado"] == "socorro_confirmado"


# ---------------------------------------------------------------------------
# Ligação real (ElevenLabs simulada com um transporte falso do httpx)
# ---------------------------------------------------------------------------
@pytest.fixture
def elevenlabs_falsa(monkeypatch):
    """Liga o modo real com chaves falsas e troca a rede por uma resposta fixa."""
    import httpx
    from app.services import elevenlabs

    monkeypatch.setattr(config, "ELEVENLABS_API_KEY", "chave-falsa")
    monkeypatch.setattr(config, "ELEVENLABS_AGENT_ID", "agente-falso")
    monkeypatch.setattr(config, "ELEVENLABS_PHONE_NUMBER_ID", "numero-falso")
    pedidos = []
    resposta = {"status": 200, "json": {"success": True, "message": "ok",
                                        "conversation_id": "conv_123", "callSid": "CA123"}}

    def responder(request):
        pedidos.append(request)
        return httpx.Response(resposta["status"], json=resposta["json"])

    monkeypatch.setattr(elevenlabs, "_cliente",
                        lambda: httpx.AsyncClient(transport=httpx.MockTransport(responder)))
    return pedidos, resposta


def test_ligacao_real(client, elevenlabs_falsa):
    import json
    pedidos, _ = elevenlabs_falsa
    caso_id = client.post("/casos", json=CASO).json()["id"]

    r = client.post(f"/casos/{caso_id}/ligar")
    assert r.status_code == 200
    assert r.json() == {"stub": False, "conversation_id": "conv_123", "call_sid": "CA123", "mensagem": "ok"}

    (pedido,) = pedidos
    assert str(pedido.url) == "https://api.elevenlabs.io/v1/convai/twilio/outbound-call"
    assert pedido.headers["xi-api-key"] == "chave-falsa"
    corpo = json.loads(pedido.content)
    assert corpo["to_number"] == NUMERO_TESTE
    assert corpo["conversation_initiation_client_data"]["dynamic_variables"]["caso_id"] == caso_id

    caso = client.get(f"/casos/{caso_id}").json()
    assert caso["estado"] == "ligando"
    assert (caso["conversation_id"], caso["call_sid"]) == ("conv_123", "CA123")


def test_ligacao_recusada(client, elevenlabs_falsa):
    _, resposta = elevenlabs_falsa
    resposta.update(status=422, json={"detail": "agent_id inválido"})
    caso_id = client.post("/casos", json=CASO).json()["id"]

    r = client.post(f"/casos/{caso_id}/ligar")
    assert r.status_code == 502
    assert "agent_id inválido" in r.json()["detail"]
    assert client.get(f"/casos/{caso_id}").json()["estado"] == "montado"


@pytest.mark.parametrize("numero", ["190", "+55 193", "112"])
def test_modo_real_nunca_liga_para_emergencia(client, elevenlabs_falsa, monkeypatch, numero):
    pedidos, _ = elevenlabs_falsa
    monkeypatch.setattr(config, "NUMERO_CENTRAL_TESTE", numero)
    caso_id = client.post("/casos", json=CASO).json()["id"]
    assert client.post(f"/casos/{caso_id}/ligar").status_code == 403
    assert pedidos == []  # nem chegou a falar com a ElevenLabs


def test_ligar_duas_vezes_nao_faz_outra_ligacao(client, elevenlabs_falsa):
    """Toque duplo no app: a segunda /ligar dá 409 e não disca de novo."""
    pedidos, _ = elevenlabs_falsa
    caso_id = client.post("/casos", json=CASO).json()["id"]
    assert client.post(f"/casos/{caso_id}/ligar").status_code == 200
    client.post("/tools/atualizar_estado", json={"caso_id": caso_id, "estado": "atendeu"})

    assert client.post(f"/casos/{caso_id}/ligar").status_code == 409
    assert len(pedidos) == 1
    assert client.get(f"/casos/{caso_id}").json()["estado"] == "atendeu"


def test_triagem_durante_a_chamada_vai_para_o_agente_quando_atende(client):
    """O app responde a triagem enquanto a ligação chama; o agente recebe tudo no "atendeu"."""
    caso_id = criar_e_ligar(client)
    with client.websocket_connect(f"/ws/{caso_id}") as ws:
        ws.receive_json()
        pre = {"tipo": "pre_resposta", "pergunta": "A pessoa está respirando?"}
        ws.send_json({**pre, "pergunta_id": "samu_respirando", "id": "sim", "rotulo": "Sim"})
        ws.send_json({**pre, "pergunta_id": "samu_respirando", "id": "nao", "rotulo": "Não"})  # mudou de ideia
        ws.send_json({"tipo": "pre_resposta", "pergunta_id": "samu_sangue", "pergunta": "Tem sangue?",
                      "id": "sim", "rotulo": "Sim"})
        ws.send_json({"tipo": "pre_resposta", "pergunta_id": "incompleta"})  # ignorada
        ws.send_json({"tipo": "pre_resposta", "pergunta_id": "x", "pergunta": "Teste?", "rotulo": 3})  # ignorada
        # espera o backend ler as mensagens (o WebSocket não responde pre_resposta)
        for _ in range(100):
            if len(client.get(f"/casos/{caso_id}").json()["pre_triagem"]) == 2:
                break
            time.sleep(0.01)

        r = client.post("/tools/atualizar_estado", json={"caso_id": caso_id, "estado": "atendeu"})
        assert r.json() == {
            "ok": True,
            "triagem_durante_chamada": "A pessoa está respirando? Não. Tem sangue? Sim.",
        }


def test_pre_triagem_tem_limite_de_perguntas(client):
    """Pergunta nova além do limite é ignorada, mas trocar resposta já guardada continua valendo."""
    from app.routes.ws import LIMITE_PERGUNTAS

    caso_id = criar_e_ligar(client)

    def pre_triagem():
        return client.get(f"/casos/{caso_id}").json()["pre_triagem"]

    with client.websocket_connect(f"/ws/{caso_id}") as ws:
        ws.receive_json()
        for i in range(LIMITE_PERGUNTAS + 5):
            ws.send_json({"tipo": "pre_resposta", "pergunta_id": f"p{i}", "pergunta": f"P{i}?", "rotulo": "Sim"})
        ws.send_json({"tipo": "pre_resposta", "pergunta_id": "p0", "pergunta": "P0?", "rotulo": "Não"})
        for _ in range(100):
            if pre_triagem().get("p0", {}).get("resposta") == "Não":
                break
            time.sleep(0.01)

    guardadas = pre_triagem()
    assert len(guardadas) == LIMITE_PERGUNTAS
    assert f"p{LIMITE_PERGUNTAS}" not in guardadas
    assert guardadas["p0"]["resposta"] == "Não"


@pytest.fixture
def twilio_falsa(monkeypatch):
    """Chaves falsas da Twilio e rede trocada: guarda cada pedido de desligar."""
    import httpx
    from app.services import twilio

    monkeypatch.setattr(config, "TWILIO_ACCOUNT_SID", "AC_falso")
    monkeypatch.setattr(config, "TWILIO_AUTH_TOKEN", "token-falso")
    pedidos = []

    def responder(request):
        pedidos.append(request)
        return httpx.Response(200, json={"status": "completed"})

    monkeypatch.setattr(twilio, "_cliente",
                        lambda: httpx.AsyncClient(transport=httpx.MockTransport(responder)))
    return pedidos


def test_cancelar_desliga_na_twilio_e_avisa_o_app(client, elevenlabs_falsa, twilio_falsa):
    caso_id = client.post("/casos", json=CASO).json()["id"]
    with client.websocket_connect(f"/ws/{caso_id}") as ws:
        ws.receive_json()
        assert client.post(f"/casos/{caso_id}/ligar").status_code == 200
        assert ws.receive_json() == {"tipo": "estado", "estado": "ligando"}

        r = client.post(f"/casos/{caso_id}/cancelar")
        assert r.json() == {"id": caso_id, "estado": "sem_confirmacao", "cancelado": True, "desligou": True}
        assert ws.receive_json() == {"tipo": "estado", "estado": "sem_confirmacao"}

    (pedido,) = twilio_falsa
    assert str(pedido.url) == "https://api.twilio.com/2010-04-01/Accounts/AC_falso/Calls/CA123.json"
    assert pedido.content == b"Status=completed"
    # caso cancelado não liga de novo
    assert client.post(f"/casos/{caso_id}/ligar").status_code == 409


def test_cancelar_antes_de_ligar_nao_chama_a_twilio(client, twilio_falsa):
    caso_id = client.post("/casos", json=CASO).json()["id"]
    r = client.post(f"/casos/{caso_id}/cancelar").json()
    assert (r["cancelado"], r["desligou"]) == (True, False)
    assert twilio_falsa == []
    assert client.post(f"/casos/{caso_id}/ligar").status_code == 409


def test_cancelar_sem_chaves_da_twilio_encerra_o_caso_mesmo_assim(client):
    caso_id = criar_e_ligar(client)
    r = client.post(f"/casos/{caso_id}/cancelar").json()
    assert (r["estado"], r["desligou"]) == ("sem_confirmacao", False)


def test_cancelar_caso_inexistente(client):
    assert client.post("/casos/naoexiste/cancelar").status_code == 404


def test_ligar_de_novo_desliga_a_ligacao_anterior(client, elevenlabs_falsa, twilio_falsa):
    """Cancelou pelo app mas o aviso não chegou: a ligação nova derruba a antiga."""
    primeiro = client.post("/casos", json=CASO).json()["id"]
    client.post(f"/casos/{primeiro}/ligar")
    segundo = client.post("/casos", json=CASO).json()["id"]
    assert client.post(f"/casos/{segundo}/ligar").status_code == 200

    assert len(twilio_falsa) == 1
    assert client.get(f"/casos/{primeiro}").json()["cancelado"] is True
    assert client.get(f"/casos/{primeiro}").json()["estado"] == "sem_confirmacao"
    assert client.get(f"/casos/{segundo}").json()["estado"] == "ligando"


def test_cancelar_enquanto_disca_desliga_quando_a_elevenlabs_responde(client, elevenlabs_falsa,
                                                                     twilio_falsa, monkeypatch):
    """O toque em Cancelar chega enquanto a ElevenLabs ainda está discando."""
    from app.services import elevenlabs

    caso_id = client.post("/casos", json=CASO).json()["id"]
    original = elevenlabs.iniciar_ligacao

    async def iniciar_e_cancelar_no_meio(caso):
        resultado = await original(caso)
        from app.routes.caso import encerrar
        await encerrar(caso)  # cancelou antes do /ligar terminar (ainda sem call_sid)
        return resultado

    monkeypatch.setattr(elevenlabs, "iniciar_ligacao", iniciar_e_cancelar_no_meio)
    r = client.post(f"/casos/{caso_id}/ligar").json()
    assert r["desligou"] is True
    (pedido,) = twilio_falsa
    assert pedido.url.path.endswith("/Calls/CA123.json")
    assert client.get(f"/casos/{caso_id}").json()["estado"] == "sem_confirmacao"
