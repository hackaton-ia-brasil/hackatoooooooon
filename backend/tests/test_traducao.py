"""Testes do traducao.py (Gustavo) sem rede: fallback, frase literal e falhas do Gemini simuladas."""
import time

import pytest

import traducao

INSTRUCAO = ["entendi", "nao_consigo", "nao_sei"]


def ids(mensagem: dict) -> list:
    return [o["id"] for o in mensagem["opcoes"]]


def checa_contrato(m: dict) -> None:
    assert m["tipo"] == "pergunta"
    assert m["permite_texto_livre"] is True
    assert 2 <= len(m["opcoes"]) <= 4
    assert "nao_sei" in ids(m)
    assert len(ids(m)) == len(set(ids(m)))
    assert all(o["id"] and o["icone"] and o["rotulo"] for o in m["opcoes"])


# --- Fallback: pergunta -> ícones ------------------------------------------------

@pytest.mark.parametrize("pergunta, simples, opcoes", [
    # Revisão do #7 (Sofia): "pra mim" / "para a gente" não é instrução
    ("fala pra mim se ele tá armado", "Ele tem arma?", ["arma", "sem_arma", "nao_sei"]),
    ("diz pra mim onde você está", "Você está onde?", ["quarto", "banheiro", "fora", "nao_sei"]),
    ("fala para a gente quantas pessoas tem aí", "Quantas pessoas tem aí", ["um", "dois", "mais", "nao_sei"]),
    # Tema do catálogo, mas a pergunta é outra
    ("tem algum armário onde ela possa se esconder?", "Tem algum armário onde ela possa se esconder?",
     ["sim", "nao", "nao_sei"]),
    ("como é o agressor? qual a roupa?", "Como é o agressor? qual a roupa?", ["nao_quero_dizer", "nao_sei"]),
    ("que tipo de arma ele tem?", "Que tipo de arma ele tem?", ["nao_quero_dizer", "nao_sei"]),
    ("ela respira com dificuldade?", "Ela respira com dificuldade?", ["sim", "nao", "nao_sei"]),
    # Casos que já funcionavam
    ("o cara tá armado?", "Ele tem arma?", ["arma", "sem_arma", "nao_sei"]),
    ("a vítima tá respirando?", "Pessoa respira?", ["respira", "nao_respira", "nao_sei"]),
    ("ele ainda tá aí na casa?", "Agora ele ainda lá?", ["esta", "foi_embora", "nao_sei"]),
    ("me diz se ele tá sozinho", "Ele tá sozinho", ["sim", "nao", "nao_sei"]),
    ("ele fala?", "Ele fala?", ["sim", "nao", "nao_sei"]),
    ("ele bebeu?", "Ele bebeu?", ["sim", "nao", "nao_sei"]),
    ("o senhor sabe me dizer se ele usou drogas ou bebeu?", "Ele usou drogas ou bebeu?", ["sim", "nao", "nao_sei"]),
    ("qual o nome dela?", "Qual o nome dela?", ["nao_quero_dizer", "nao_sei"]),
    ("tem quantas crianças aí?", "Tem quantas crianças aí?", ["um", "dois", "mais", "nao_sei"]),
    ("há quanto tempo isso aconteceu?", "Aconteceu quando?", ["agora", "minutos", "horas", "nao_sei"]),
    ("faz quanto tempo que ela está sem comer?", "Ela está sem comer desde quando?",
     ["agora", "minutos", "horas", "nao_sei"]),
    ("o fogo já chegou no segundo andar?", "O fogo já chegou no segundo andar?", ["sim", "nao", "nao_sei"]),
])
def test_fallback_pergunta(pergunta, simples, opcoes):
    m = traducao._fallback(pergunta)
    checa_contrato(m)
    assert m["pergunta_original"] == pergunta
    assert m["pergunta_simples"] == simples
    assert ids(m) == opcoes


@pytest.mark.parametrize("pergunta, ordem", [
    ("peça pra ela sair de casa", "Sair casa."),
    ("fala pra ele se trancar no banheiro", "Trancar banheiro."),
    ("peça para ela se afastar do fogo e não usar o elevador", "Afastar fogo. Não usar elevador."),
    ("manda ele largar a faca", "Largar faca."),
    ("diz pra vítima não se mexer", "Vítima não se mexer."),
    ("peça para a vítima não se mexer", "Vítima não se mexer."),
])
def test_fallback_instrucao(pergunta, ordem):
    m = traducao._fallback(pergunta)
    checa_contrato(m)
    assert m["pergunta_simples"] == ordem
    assert ids(m) == INSTRUCAO


def test_opcoes_sao_copias():
    """Alterar a resposta de uma pergunta não pode mudar as próximas."""
    a = traducao._fallback("o cara tá armado?")
    a["opcoes"][0]["rotulo"] = "ALTERADO"
    assert traducao._fallback("o cara tá armado?")["opcoes"][0]["rotulo"] == "Tem arma"


# --- Fallback: texto livre -> frase -------------------------------------------------

@pytest.mark.parametrize("texto, frase", [
    # Revisão do #7 (Sofia): não perder a vítima
    ("ele bater eu", "ele bater a pessoa"),
    ("marido bater eu cabeca", "marido bater a pessoa cabeca"),
    # "eu" no começo é sujeito: fica oculto
    ("eu escondida quarto", "escondida quarto"),
    ("Eu sair casa ja ok", "sair casa ja ok"),
    ("eu medo ele volta", "medo ele volta"),
    ("homem faca", "homem faca"),
    ("europa", "europa"),
])
def test_frase_literal(texto, frase):
    assert traducao._frase_literal(texto) == frase


# --- Gemini simulado: falha, demora e respostas ruins ---------------------------------

def test_gemini_falha_usa_fallback(monkeypatch):
    def quebra(*a):
        raise RuntimeError("503")
    monkeypatch.setattr(traducao, "_gemini", quebra)
    assert traducao.pergunta_para_icones("o cara tá armado?", {})["pergunta_simples"] == "Ele tem arma?"
    assert traducao.texto_para_frase("ele bater eu", {}, "") == "ele bater a pessoa"


def test_gemini_lento_usa_fallback(monkeypatch):
    monkeypatch.setattr(traducao, "GEMINI_TIMEOUT_S", 0.2)
    monkeypatch.setattr(traducao, "_gemini", lambda *a: time.sleep(1))
    inicio = time.perf_counter()
    m = traducao.pergunta_para_icones("a vítima tá respirando?", {})
    assert time.perf_counter() - inicio < 0.6
    assert m["pergunta_simples"] == "Pessoa respira?"


def test_frase_longa_demais_e_descartada(monkeypatch):
    monkeypatch.setattr(traducao, "_gemini", lambda *a: traducao._Frase(frase="x" * 500))
    assert traducao.texto_para_frase("homem faca", {}, "") == "homem faca"


def test_gemini_catalogo_usa_icones_revisados(monkeypatch):
    c = traducao._Classificacao(tipo="catalogo", catalogo_id="agressor_armado", pergunta_simples="Arma?")
    monkeypatch.setattr(traducao, "_gemini", lambda *a: c)
    m = traducao.pergunta_para_icones("ele tá armado?", {})
    assert m["pergunta_simples"] == "Ele tem arma?"
    assert ids(m) == ["arma", "sem_arma", "nao_sei"]


def test_gemini_catalogo_inexistente_cai_no_fallback(monkeypatch):
    c = traducao._Classificacao(tipo="catalogo", catalogo_id="nao_existe", pergunta_simples="?")
    monkeypatch.setattr(traducao, "_gemini", lambda *a: c)
    assert traducao.pergunta_para_icones("o cara tá armado?", {})["pergunta_simples"] == "Ele tem arma?"


def test_gemini_nova_valida_opcoes(monkeypatch):
    c = traducao._Classificacao(tipo="nova", pergunta_simples="Ele bebeu?", opcoes=[
        traducao._OpcaoGerada(id="bebeu", icone="🍺", rotulo="Bebeu"),
        traducao._OpcaoGerada(id="bebeu", icone="🍺", rotulo="Repetida"),
        traducao._OpcaoGerada(id="nao_sei", icone="❓", rotulo="Não sei"),
        traducao._OpcaoGerada(id="nao bebeu", icone="texto em vez de emoji", rotulo="Não bebeu"),
    ])
    monkeypatch.setattr(traducao, "_gemini", lambda *a: c)
    m = traducao.pergunta_para_icones("ele bebeu?", {})
    checa_contrato(m)
    assert ids(m) == ["bebeu", "nao_bebeu", "nao_sei"]
    assert m["opcoes"][1]["icone"] == "▫️"


def test_gemini_nova_com_uma_opcao_cai_no_fallback(monkeypatch):
    c = traducao._Classificacao(tipo="nova", pergunta_simples="Ele bebeu?",
                                opcoes=[traducao._OpcaoGerada(id="bebeu", icone="🍺", rotulo="Bebeu")])
    monkeypatch.setattr(traducao, "_gemini", lambda *a: c)
    assert ids(traducao.pergunta_para_icones("ele bebeu?", {})) == ["sim", "nao", "nao_sei"]


def test_texto_vazio():
    assert traducao.texto_para_frase("   ", {}, "") == ""
