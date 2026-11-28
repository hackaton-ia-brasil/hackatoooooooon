"""Tradução IA <-> ícones (Gustavo).

pergunta_para_icones: fala do atendente -> pergunta simples + ícones (contrato/pergunta.json).
texto_para_frase: texto livre da pessoa -> frase clara para o agente falar.

Estratégia de pergunta_para_icones:
1. O Gemini classifica a fala do atendente em:
   - "catalogo": pergunta conhecida -> usamos os ícones revisados do CATALOGO;
   - "instrucao": ordem para a pessoa ("peça pra ela sair") -> Entendi / Não consigo;
   - "aberta": pede nome, descrição etc. -> texto livre é o caminho principal;
   - "nova": pergunta fechada fora do catálogo -> ícones gerados pelo Gemini.
2. Se o Gemini falhar ou passar de GEMINI_TIMEOUT_S, cai no fallback por
   palavra-chave (sem LLM), que sempre devolve algo no formato do contrato.

A ponte em app/services/ia.py roda estas funções numa thread com limite de 3 s.
"""
import os
import re
import time
import unicodedata
from concurrent.futures import ThreadPoolExecutor
from functools import lru_cache
from pathlib import Path
from typing import List, Literal, Optional

from dotenv import load_dotenv
from pydantic import BaseModel

load_dotenv(Path(__file__).resolve().parent.parent / ".env")

# 3.5-flash deu 503 (alta demanda) nos testes de 28/11; flash-lite respondeu em ~1 s.
GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite")
# Abaixo dos 3 s da ponte, para sobrar tempo para o fallback.
GEMINI_TIMEOUT_S = float(os.getenv("GEMINI_TIMEOUT_S", "2.3"))


# ---------------------------------------------------------------------------
# Opções e catálogo (ícones revisados pela equipe)
# ---------------------------------------------------------------------------
def _op(id: str, icone: str, rotulo: str) -> dict:
    return {"id": id, "icone": icone, "rotulo": rotulo}


NAO_SEI = _op("nao_sei", "❓", "Não sei")
OPCOES_INSTRUCAO = [_op("entendi", "✅", "Entendi"), _op("nao_consigo", "🚫", "Não consigo"), NAO_SEI]
OPCOES_ABERTA = [_op("nao_quero_dizer", "🤐", "Não quero dizer"), NAO_SEI]
OPCOES_SIM_NAO = [_op("sim", "👍", "Sim"), _op("nao", "👎", "Não"), NAO_SEI]

# id -> pergunta simples, opções (sem o "não sei"), palavras-chave sem acento (fallback)
CATALOGO = {
    "agressor_armado": {
        "pergunta": "Ele tem arma?",
        "opcoes": [_op("arma", "🔫", "Tem arma"), _op("sem_arma", "✋", "Sem arma")],
        "chaves": ["arma", "armado", "faca", "revolver", "pistola", "facao"],
    },
    "agressor_presente": {
        "pergunta": "O agressor ainda está aí?",
        "opcoes": [_op("esta_aqui", "🧍", "Está aqui"), _op("foi_embora", "🚪", "Foi embora")],
        "chaves": ["agressor", "ainda (esta|ta) ai", "continua ai", "foi embora", "fugiu", "(ele|ela) (esta|ta) ai"],
    },
    "vitima_respira": {
        "pergunta": "Está respirando?",
        "opcoes": [_op("respira", "🫁", "Respirando"), _op("nao_respira", "🚫", "Não respira")],
        "chaves": ["respir"],
    },
    "vitima_acordada": {
        "pergunta": "Está acordado?",
        "opcoes": [_op("acordado", "👀", "Acordado"), _op("desmaiado", "😵", "Desmaiado")],
        "chaves": ["acordad", "consciente", "desmai", "desacordad"],
    },
    "alguem_ferido": {
        "pergunta": "Alguém está ferido?",
        "opcoes": [_op("ferido", "🩸", "Tem ferido"), _op("ninguem_ferido", "👍", "Ninguém ferido")],
        "chaves": ["ferid", "machucad", "sangr", "lesionad"],
    },
    "onde_esta": {
        "pergunta": "Onde você está?",
        "opcoes": [
            _op("quarto", "🛏️", "Quarto"),
            _op("banheiro", "🚿", "Banheiro"),
            _op("fora", "🌳", "Fora de casa"),
        ],
        "chaves": ["(ta|esta|estao|tao) onde", "onde (ela|ele|voce|a senhora|o senhor) (ta|esta)", "qual comodo",
                   "em que parte", "escondid"],
    },
    "consegue_sair": {
        "pergunta": "Você consegue sair?",
        "opcoes": [_op("consigo_sair", "🏃", "Consigo sair"), _op("preso", "🔒", "Estou preso")],
        "chaves": ["consegue sair", "presas?\\b", "presos?\\b", "trancad"],
    },
    "fogo_aumentando": {
        "pergunta": "O fogo está aumentando?",
        "opcoes": [_op("aumentando", "🔥", "Aumentando"), _op("controlado", "🧯", "Controlado")],
        "chaves": ["fogo", "chamas\\b", "incendio", "fumaca"],
    },
    "criancas_no_local": {
        "pergunta": "Tem criança aí?",
        "opcoes": [_op("tem_crianca", "👶", "Tem criança"), _op("sem_crianca", "🚫", "Não tem")],
        "chaves": ["crianca", "bebes?\\b", "menor de idade"],
    },
}

# Fragmentos de regex, casados no início de palavra, em texto minúsculo e sem acento.
CHAVES_INSTRUCAO = ["(peca|pede|fala|diga|diz|avisa|manda) (pra|para|a|a ela|a ele|ela|ele)\\b", "orient"]
CHAVES_ABERTA = ["qual", "quais", "quant", "como", "quem", "o que", "que cor", "por que", "descrev"]


def _sem_acento(texto: str) -> str:
    texto = unicodedata.normalize("NFD", texto.lower())
    return "".join(c for c in texto if unicodedata.category(c) != "Mn")


def _mensagem(pergunta_original: str, pergunta_simples: str, opcoes: list) -> dict:
    return {
        "tipo": "pergunta",
        "pergunta_original": pergunta_original,
        "pergunta_simples": pergunta_simples,
        "opcoes": opcoes,
        "permite_texto_livre": True,
    }


def _do_catalogo(catalogo_id: str, pergunta: str) -> dict:
    item = CATALOGO[catalogo_id]
    return _mensagem(pergunta, item["pergunta"], [*item["opcoes"], NAO_SEI])


# ---------------------------------------------------------------------------
# Fallback sem LLM
# ---------------------------------------------------------------------------
def _casa(normal: str, chaves: list) -> bool:
    return any(re.search(r"\b(?:" + chave + ")", normal) for chave in chaves)


def _fallback(pergunta: str) -> dict:
    normal = _sem_acento(pergunta)
    if _casa(normal, CHAVES_INSTRUCAO):
        return _mensagem(pergunta, pergunta.strip(), OPCOES_INSTRUCAO)
    for catalogo_id, item in CATALOGO.items():
        if _casa(normal, item["chaves"]):
            return _do_catalogo(catalogo_id, pergunta)
    if _casa(normal, CHAVES_ABERTA):
        return _mensagem(pergunta, pergunta.strip(), OPCOES_ABERTA)
    return _mensagem(pergunta, pergunta.strip(), OPCOES_SIM_NAO)


# ---------------------------------------------------------------------------
# Gemini
# ---------------------------------------------------------------------------
class _OpcaoGerada(BaseModel):
    id: str
    icone: str
    rotulo: str


class _Classificacao(BaseModel):
    tipo: Literal["catalogo", "instrucao", "aberta", "nova"]
    catalogo_id: Optional[str] = None
    pergunta_simples: str
    opcoes: List[_OpcaoGerada] = []


_SYSTEM = f"""Você ajuda uma pessoa surda a responder um atendente de emergência (190, 192, 193).
A pessoa lê português como segunda língua (a primeira é Libras) e pode estar em pânico.
Você recebe a fala do atendente e devolve JSON.

Classifique em "tipo":
- "catalogo": a fala pergunta o mesmo que um item do catálogo abaixo. Preencha "catalogo_id".
- "instrucao": o atendente quer que a pessoa FAÇA algo ("peça pra ela sair de casa", "fala pra ele se trancar").
- "aberta": a resposta não cabe em opções (nome, descrição, o que aconteceu, cor, idade).
- "nova": pergunta de resposta curta que não está no catálogo.

Catálogo:
{chr(10).join(f"- {cid}: {item['pergunta']}" for cid, item in CATALOGO.items())}

"pergunta_simples" (sempre preencher):
- No máximo 6 palavras, ordem direta, palavras do dia a dia, sem gíria, sem negação.
- Fale direto com a pessoa ("você"), nunca "ela" ou "a vítima" quando se refere a quem está no celular.
- Em "instrucao", use o imperativo: "Saia da casa.", "Tranque a porta.".
- Nunca acrescente fatos que o atendente não disse.

"opcoes": só para "nova". De 2 a 3 opções, cada uma com id em snake_case, UM emoji e rótulo de até 3 palavras.
Não inclua "não sei" nem "não entendi" (o app já tem). Para os outros tipos, deixe vazio.

Exemplos:
"o cara tá armado?" -> {{"tipo":"catalogo","catalogo_id":"agressor_armado","pergunta_simples":"Ele tem arma?"}}
"peça pra ela sair de casa" -> {{"tipo":"instrucao","pergunta_simples":"Saia da casa."}}
"qual o nome dela?" -> {{"tipo":"aberta","pergunta_simples":"Qual é o seu nome?"}}
"ele bebeu?" -> {{"tipo":"nova","pergunta_simples":"Ele bebeu álcool?","opcoes":[{{"id":"bebeu","icone":"🍺","rotulo":"Bebeu"}},{{"id":"nao_bebeu","icone":"🚫","rotulo":"Não bebeu"}}]}}
"""


# Roda o Gemini numa thread para poder desistir depois de GEMINI_TIMEOUT_S.
_executor = ThreadPoolExecutor(max_workers=4)


@lru_cache(maxsize=1)
def _cliente():
    from google import genai

    chave = os.getenv("GEMINI_API_KEY")
    if not chave:
        raise RuntimeError("GEMINI_API_KEY não definida no .env")
    # A API recusa prazo < 10 s, então o limite de GEMINI_TIMEOUT_S é aplicado do nosso lado (_executor).
    return genai.Client(api_key=chave)


def _gemini(system: str, conteudo: str, schema):
    from google.genai import types

    resp = _cliente().models.generate_content(
        model=GEMINI_MODEL,
        contents=conteudo,
        config=types.GenerateContentConfig(
            system_instruction=system,
            response_mime_type="application/json",
            response_schema=schema,
            temperature=0.1,
        ),
    )
    if resp.parsed is None:
        raise ValueError(f"Gemini sem JSON válido: {resp.text!r}")
    return resp.parsed


def _montar(pergunta: str, c: _Classificacao) -> Optional[dict]:
    """Converte a classificação do Gemini na mensagem do contrato. None = inválida."""
    simples = c.pergunta_simples.strip()
    if not simples:
        return None
    if c.tipo == "catalogo":
        return _do_catalogo(c.catalogo_id, pergunta) if c.catalogo_id in CATALOGO else None
    if c.tipo == "instrucao":
        return _mensagem(pergunta, simples, OPCOES_INSTRUCAO)
    if c.tipo == "aberta":
        return _mensagem(pergunta, simples, OPCOES_ABERTA)
    # "nova": valida as opções geradas
    opcoes, ids = [], set()
    for o in c.opcoes:
        id_ = _sem_acento(o.id).strip().replace(" ", "_")
        if not id_ or id_ in ids or id_ in ("nao_sei", "nao_entendi") or not o.rotulo.strip():
            continue
        ids.add(id_)
        opcoes.append(_op(id_, o.icone.strip()[:4] or "▫️", o.rotulo.strip()))
    if len(opcoes) < 2:
        return None
    return _mensagem(pergunta, simples, [*opcoes[:3], NAO_SEI])


# ---------------------------------------------------------------------------
# Funções usadas pelo backend
# ---------------------------------------------------------------------------
def pergunta_para_icones(pergunta: str, caso: dict) -> dict:
    """Fala do atendente -> mensagem 'pergunta' para o app (contrato/pergunta.json)."""
    try:
        futuro = _executor.submit(_gemini, _SYSTEM, pergunta, _Classificacao)
        classificacao = futuro.result(timeout=GEMINI_TIMEOUT_S)
        mensagem = _montar(pergunta, classificacao)
        if mensagem is not None:
            return mensagem
    except Exception as e:  # timeout, 503, JSON inválido...
        print(f"[traducao] Gemini falhou, usando fallback: {type(e).__name__}: {str(e)[:120]}")
    return _fallback(pergunta)


def _aquecer() -> None:
    """Abre a conexão com o Gemini ao subir o backend: a 1ª chamada fria passa de 2 s."""
    try:
        _gemini(_SYSTEM, "a vítima está respirando?", _Classificacao)
    except Exception:
        pass


if os.getenv("GEMINI_API_KEY") and os.getenv("GEMINI_AQUECER", "1") == "1":
    _executor.submit(_aquecer)


def texto_para_frase(texto: str, caso: dict) -> str:
    """Texto livre digitado pela pessoa -> frase clara para a IA falar. MOCK."""
    return f"A pessoa escreveu: {texto.strip()}"


if __name__ == "__main__":
    # Teste rápido: python traducao.py "o cara tá armado?" "peça pra ela sair de casa"
    import json
    import sys

    for p in sys.argv[1:] or ["o cara tá armado?"]:
        t = time.perf_counter()
        r = pergunta_para_icones(p, {})
        print(f"{time.perf_counter() - t:.2f}s  {json.dumps(r, ensure_ascii=False)}")
