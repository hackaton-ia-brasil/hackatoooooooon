"""Ponte para as funções de IA do Gustavo (backend/traducao.py).

Usa as funções de traducao.py. Se der erro ao importar, se a função demorar
mais de 3 s ou se der erro, usa os placeholders daqui.
"""
import asyncio
import inspect
import unicodedata

try:
    from traducao import pergunta_para_icones as _real_pergunta_para_icones
    from traducao import texto_para_frase as _real_texto_para_frase
except Exception:  # traducao.py quebrou ao importar
    _real_pergunta_para_icones = None
    _real_texto_para_frase = None

LIMITE_IA = 3.0  # segundos

# ---------------------------------------------------------------------------
# Placeholders: perguntas comuns com ícones prontos
# ---------------------------------------------------------------------------
SIM_NAO = [
    {"id": "sim", "icone": "✅", "rotulo": "Sim"},
    {"id": "nao", "icone": "❌", "rotulo": "Não"},
    {"id": "nao_sei", "icone": "❓", "rotulo": "Não sei"},
]

# (palavras-chave sem acento, pergunta simples, opções)
CACHE = [
    (["arma", "armado", "faca", "revolver"], "Ele tem arma?", [
        {"id": "arma", "icone": "🔫", "rotulo": "Tem arma"},
        {"id": "sem_arma", "icone": "✋", "rotulo": "Sem arma"},
        {"id": "nao_sei", "icone": "❓", "rotulo": "Não sei"},
    ]),
    (["agressor", "ainda esta ai", "ainda esta no local", "ele esta ai"], "O agressor ainda está aí?", [
        {"id": "sim", "icone": "🧍", "rotulo": "Sim, está aqui"},
        {"id": "nao", "icone": "🏃", "rotulo": "Não, foi embora"},
        {"id": "nao_sei", "icone": "❓", "rotulo": "Não sei"},
    ]),
    (["respirando", "respira"], "A pessoa está respirando?", [
        {"id": "sim", "icone": "🫁", "rotulo": "Sim, respira"},
        {"id": "nao", "icone": "🚫", "rotulo": "Não respira"},
        {"id": "nao_sei", "icone": "❓", "rotulo": "Não sei"},
    ]),
    (["acordad", "consciente", "desmaiad", "responde"], "A pessoa está acordada?", [
        {"id": "sim", "icone": "👀", "rotulo": "Sim, acordada"},
        {"id": "nao", "icone": "😵", "rotulo": "Não, desmaiada"},
        {"id": "nao_sei", "icone": "❓", "rotulo": "Não sei"},
    ]),
    (["ferid", "machucad", "sangr"], "Alguém está ferido?", [
        {"id": "sim", "icone": "🩸", "rotulo": "Sim, tem ferido"},
        {"id": "nao", "icone": "👍", "rotulo": "Ninguém ferido"},
        {"id": "nao_sei", "icone": "❓", "rotulo": "Não sei"},
    ]),
]


def _sem_acento(texto: str) -> str:
    texto = unicodedata.normalize("NFD", texto.lower())
    return "".join(c for c in texto if unicodedata.category(c) != "Mn")


def placeholder_pergunta(pergunta: str) -> dict:
    """Procura a pergunta no cache; se não achar, vira Sim/Não/Não sei."""
    normal = _sem_acento(pergunta)
    simples, opcoes = pergunta, SIM_NAO
    for chaves, simples_cache, opcoes_cache in CACHE:
        if any(chave in normal for chave in chaves):
            simples, opcoes = simples_cache, opcoes_cache
            break
    return {
        "tipo": "pergunta",
        "pergunta_original": pergunta,
        "pergunta_simples": simples,
        "opcoes": opcoes,
        "permite_texto_livre": True,
    }


def placeholder_frase(texto: str) -> str:
    # Sem prefixo: o agente já fala "Ela respondeu: ..." antes da frase.
    return texto.strip()


# ---------------------------------------------------------------------------
# Funções usadas pelo backend
# ---------------------------------------------------------------------------
async def _chamar_com_limite(funcao, *args):
    """Roda a função (síncrona numa thread, ou async) com limite de 3 s."""
    if asyncio.iscoroutinefunction(funcao):
        return await asyncio.wait_for(funcao(*args), LIMITE_IA)
    return await asyncio.wait_for(asyncio.to_thread(funcao, *args), LIMITE_IA)


async def pergunta_para_icones(pergunta: str, caso: dict) -> dict:
    if _real_pergunta_para_icones is not None:
        try:
            resultado = await _chamar_com_limite(_real_pergunta_para_icones, pergunta, caso)
            if isinstance(resultado, dict) and resultado.get("opcoes"):
                resultado["tipo"] = "pergunta"
                resultado.setdefault("pergunta_original", pergunta)
                resultado.setdefault("pergunta_simples", pergunta)
                resultado.setdefault("permite_texto_livre", True)
                return resultado
        except Exception:
            pass  # timeout ou erro -> fallback
    return placeholder_pergunta(pergunta)


def _aceita_pergunta(funcao) -> bool:
    """True se a função do Gustavo aceita o 3º argumento (pergunta)."""
    try:
        return len(inspect.signature(funcao).parameters) >= 3
    except (TypeError, ValueError):
        return False


async def texto_para_frase(texto: str, caso: dict, pergunta: str = "") -> str:
    """`pergunta` = pergunta original do atendente; ajuda a saber de quem a pessoa
    fala quando omite o sujeito (ver contrato/escrita_libras.md)."""
    if _real_texto_para_frase is not None:
        try:
            args = (texto, caso, pergunta) if _aceita_pergunta(_real_texto_para_frase) else (texto, caso)
            frase = await _chamar_com_limite(_real_texto_para_frase, *args)
            if isinstance(frase, str) and frase.strip():
                return frase
        except Exception:
            pass
    return placeholder_frase(texto)
