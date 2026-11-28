"""Tradução IA <-> ícones (Gustavo).

pergunta_para_icones: fala do atendente -> pergunta simples + ícones (contrato/pergunta.json).
texto_para_frase: texto livre da pessoa -> frase clara para o agente falar.

Estilo de escrita da pessoa surda (gramática da Libras): contrato/escrita_libras.md.
Os exemplos de contrato/exemplos_libras.json entram no prompt do Gemini (few-shot).

Estratégia de pergunta_para_icones:
1. O Gemini classifica a fala do atendente em:
   - "catalogo": pergunta conhecida -> usamos os ícones revisados do CATALOGO;
   - "instrucao": ordem para a pessoa ("peça pra ela sair") -> Entendi / Não consigo;
   - "aberta": nome, descrição, cor... -> texto livre é o caminho principal;
   - "nova": pergunta de resposta curta fora do catálogo (inclui quantidade e tempo)
     -> ícones gerados pelo Gemini.
2. Se o Gemini falhar ou passar de GEMINI_TIMEOUT_S, cai no fallback por
   palavra-chave (sem LLM), que sempre devolve algo no formato do contrato.

A ponte em app/services/ia.py roda estas funções numa thread com limite de 3 s.
"""
import json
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

RAIZ = Path(__file__).resolve().parent.parent
load_dotenv(RAIZ / ".env")

# 3.5-flash deu 503 (alta demanda) nos testes de 28/11; flash-lite respondeu em ~1 s.
GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite")
# Abaixo dos 3 s da ponte, para sobrar tempo para o fallback.
GEMINI_TIMEOUT_S = float(os.getenv("GEMINI_TIMEOUT_S", "2.6"))


# ---------------------------------------------------------------------------
# Opções e catálogo (ícones revisados pela equipe; estilo do guia Libras:
# pergunta com até 5 palavras, rótulo com 1 ou 2 palavras)
# ---------------------------------------------------------------------------
def _op(id: str, icone: str, rotulo: str) -> dict:
    return {"id": id, "icone": icone, "rotulo": rotulo}


NAO_SEI = _op("nao_sei", "❓", "Não sei")
OPCOES_INSTRUCAO = [_op("entendi", "✅", "Entendi"), _op("nao_consigo", "🚫", "Não consigo"), NAO_SEI]
OPCOES_ABERTA = [_op("nao_quero_dizer", "🤐", "Prefiro não"), NAO_SEI]
OPCOES_SIM_NAO = [_op("sim", "👍", "Sim"), _op("nao", "👎", "Não"), NAO_SEI]
OPCOES_QUANTIDADE = [_op("um", "1️⃣", "1"), _op("dois", "2️⃣", "2"), _op("mais", "👥", "Mais"), NAO_SEI]
OPCOES_TEMPO = [_op("agora", "⏱️", "Agora"), _op("minutos", "🕒", "Minutos"), _op("horas", "🕰️", "Horas"), NAO_SEI]

# id -> pergunta simples, opções (sem o "não sei"), palavras-chave do fallback
# (fragmentos de regex, casados no início de palavra, em texto minúsculo e sem acento)
CATALOGO = {
    "agressor_armado": {
        "pergunta": "Ele tem arma?",
        "opcoes": [_op("arma", "🔫", "Tem arma"), _op("sem_arma", "✋", "Sem arma")],
        "chaves": ["arma(s|do|da|dos|das)?\\b", "faca", "revolver", "pistola", "facao"],
    },
    "agressor_presente": {
        "pergunta": "Agora ele ainda lá?",
        "opcoes": [_op("esta", "🧍", "Está lá"), _op("foi_embora", "🏃", "Foi embora")],
        "chaves": ["agressor", "ainda (esta|ta) ai", "continua ai", "foi embora", "fugiu", "(ele|ela) (esta|ta) ai"],
    },
    "vitima_respira": {
        "pergunta": "Pessoa respira?",
        "opcoes": [_op("respira", "🫁", "Respira"), _op("nao_respira", "🚫", "Não respira")],
        "chaves": ["respir"],
    },
    "vitima_acordada": {
        "pergunta": "Pessoa acordada?",
        "opcoes": [_op("acordada", "👀", "Acordada"), _op("desmaiada", "😵", "Desmaiada")],
        "chaves": ["acordad", "consciente", "desmai", "desacordad"],
    },
    "alguem_ferido": {
        "pergunta": "Alguém machucado?",
        "opcoes": [_op("ferido", "🩸", "Tem machucado"), _op("ninguem_ferido", "👍", "Ninguém")],
        "chaves": ["ferid", "machucad", "sangr", "lesionad"],
    },
    "onde_esta": {
        "pergunta": "Você está onde?",
        "opcoes": [_op("quarto", "🛏️", "Quarto"), _op("banheiro", "🚿", "Banheiro"), _op("fora", "🌳", "Fora")],
        "chaves": ["(ta|esta|estao|tao) onde", "onde (ela|ele|voce|a senhora|o senhor) (ta|esta)", "qual comodo",
                   "em que parte", "escondid"],
    },
    "consegue_sair": {
        "pergunta": "Você consegue sair?",
        "opcoes": [_op("consigo_sair", "🏃", "Consigo"), _op("preso", "🔒", "Preso")],
        "chaves": ["consegue sair", "presas?\\b", "presos?\\b", "trancad"],
    },
    "fogo_aumentando": {
        "pergunta": "Fogo aumentando?",
        "opcoes": [_op("aumentando", "🔥", "Aumentando"), _op("controlado", "🧯", "Controlado")],
        "chaves": ["(fogo|chamas|incendio).*(aument|espalh|cresc|piora|maior)"],
    },
    "criancas_no_local": {
        "pergunta": "Tem criança?",
        "opcoes": [_op("tem_crianca", "👶", "Tem"), _op("sem_crianca", "🚫", "Não tem")],
        "chaves": ["crianca", "bebes?\\b", "menor de idade"],
    },
}

# Verbo de pedido + destinatário ("peça pra ela", "fala pra ele", "manda ela"): só o verbo ("me diz se") não basta.
# "pra mim", "para nós", "pra gente" não são destinatário: aí é o atendente pedindo uma resposta.
PREFIXO_INSTRUCAO = (r"(peca|pede|fala|diga|diz|avisa|manda|orienta)\s+"
                     r"(((pra|para|a)\s+)?(ela|ele)|(pra|para)(?!\s+(mim|nos|a gente|gente)\b))\b")
CHAVES_INSTRUCAO = [PREFIXO_INSTRUCAO]
CHAVES_TEMPO = ["quanto tempo", "quando", "que horas", "faz tempo"]
CHAVES_QUANTIDADE = ["quant(o|a)s\\b"]
CHAVES_ABERTA = ["qual", "quais", "como", "quem", "o que", "que cor", "por que", "descrev"]
# Checadas ANTES do catálogo: o tema bate ("agressor", "arma"), mas a pergunta é outra.
CHAVES_DESCRICAO = ["como (e|eh|ele|ela|era)\\b", "que tipo", "qual (a|o) (cor|roupa|tipo|marca|nome|idade)", "descrev"]
CHAVES_QUALIFICA = ["dificuldade", "com dor", "direito\\b"]


def _sem_acento(texto: str) -> str:
    texto = unicodedata.normalize("NFD", texto.lower())
    return "".join(c for c in texto if unicodedata.category(c) != "Mn")


def _mensagem(pergunta_original: str, pergunta_simples: str, opcoes: list) -> dict:
    return {
        "tipo": "pergunta",
        "pergunta_original": pergunta_original,
        "pergunta_simples": pergunta_simples,
        "opcoes": [dict(o) for o in opcoes],  # cópia: as listas de opções são compartilhadas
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


def _tirar_prefixo(texto: str, padrao: str) -> str:
    """Remove `padrao` do começo de `texto` (casado sem acento; sem_acento preserva o tamanho)."""
    m = re.match(padrao, _sem_acento(texto))
    return texto[m.end():] if m else texto


def _maiuscula(texto: str) -> str:
    return texto[:1].upper() + texto[1:]


# Enchimento educado do atendente: "o senhor sabe me dizer se ...", "me diz ...", "por favor, ..."
ENCHIMENTO = (r"\s*(por favor,?\s*)?((o senhor|a senhora|voce|vc)\s+)?((sabe|consegue|pode)\s+)?"
              r"((me|nos)\s+)?(dizer|diz|diga|fala|falar|informar|informa|conta)\s+"
              r"((pra|para)\s+(mim|nos|a gente|gente)\s+)?(se\s+)?")
# Palavras que a gramática da Libras não usa (artigo, preposição); tiradas das ordens curtas.
FUNCIONAIS = r"\b(o|a|os|as|do|da|dos|das|de|no|na|nos|nas|um|uma|pra|para|ao|aos)\b\s*"


def _pergunta_curta(pergunta: str) -> str:
    """'o senhor sabe me dizer se ele bebeu?' -> 'Ele bebeu?'."""
    resto = _tirar_prefixo(pergunta.strip(), ENCHIMENTO).strip()
    return _maiuscula(resto or pergunta.strip())


def _ordem_curta(pergunta: str) -> str:
    """'peça para ela se afastar do fogo e não usar o elevador' -> 'Afastar fogo. Não usar elevador.'"""
    resto = _tirar_prefixo(pergunta.strip(), PREFIXO_INSTRUCAO + r"\s*(se\s+)?").strip(" .?!")
    partes = [re.sub(FUNCIONAIS, "", p, flags=re.IGNORECASE).strip() for p in re.split(r"\s+e\s+|,\s*", resto)]
    partes = [_maiuscula(p) for p in partes if p]
    return ". ".join(partes) + "." if partes else _maiuscula(pergunta.strip())


def _fallback(pergunta: str) -> dict:
    normal = _sem_acento(pergunta)
    if _casa(normal, CHAVES_INSTRUCAO):
        return _mensagem(pergunta, _ordem_curta(pergunta), OPCOES_INSTRUCAO)
    if _casa(normal, CHAVES_TEMPO):
        m = re.search(r"\b(faz|ha|tem) quanto tempo (que )?", normal)
        if _casa(normal, ["aconteceu", "ocorreu"]):
            simples = "Aconteceu quando?"
        elif m and pergunta.strip()[m.end():].strip(" ?"):  # "faz quanto tempo que X?" -> "X desde quando?"
            simples = _maiuscula(pergunta.strip()[m.end():].strip(" ?")) + " desde quando?"
        else:
            simples = _pergunta_curta(pergunta)
        return _mensagem(pergunta, simples, OPCOES_TEMPO)
    if _casa(normal, CHAVES_QUANTIDADE):
        return _mensagem(pergunta, _pergunta_curta(pergunta), OPCOES_QUANTIDADE)
    if _casa(normal, CHAVES_DESCRICAO):
        return _mensagem(pergunta, _pergunta_curta(pergunta), OPCOES_ABERTA)
    if _casa(normal, CHAVES_QUALIFICA):  # "respira com dificuldade?" não é "Pessoa respira?"
        return _mensagem(pergunta, _pergunta_curta(pergunta), OPCOES_SIM_NAO)
    for catalogo_id, item in CATALOGO.items():
        if _casa(normal, item["chaves"]):
            return _do_catalogo(catalogo_id, pergunta)
    if _casa(normal, CHAVES_ABERTA):
        return _mensagem(pergunta, _pergunta_curta(pergunta), OPCOES_ABERTA)
    return _mensagem(pergunta, _pergunta_curta(pergunta), OPCOES_SIM_NAO)


def _frase_literal(texto: str) -> str:
    """Fallback da frase: o texto como veio, sem gênero e sem perder a vítima.

    "eu" no começo é o sujeito e fica oculto ("eu escondida quarto" -> "escondida quarto");
    no meio é objeto e vira "a pessoa" ("ele bater eu" -> "ele bater a pessoa").
    """
    frase = re.sub(r"^\s*eu\b\s*", "", texto, flags=re.IGNORECASE)
    frase = re.sub(r"\beu\b", "a pessoa", frase, flags=re.IGNORECASE).strip()
    return frase or texto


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


def _exemplos_libras() -> str:
    """Exemplos de estilo da Sofia (contrato/exemplos_libras.json), se o arquivo existir."""
    try:
        dados = json.loads((RAIZ / "contrato" / "exemplos_libras.json").read_text(encoding="utf-8"))
        linhas = []
        for e in dados.get("pergunta_para_icones", []):
            rotulos = " / ".join(o["rotulo"] for o in e["opcoes"] if o["id"] != "nao_sei")
            linhas.append(f'"{e["pergunta"]}" -> "{e["pergunta_simples"]}" ({rotulos})')
        return "\n".join(linhas)
    except Exception:
        return ""


_SYSTEM = f"""Você ajuda uma pessoa surda a responder um atendente de emergência (190, 192, 193).
A pessoa tem a Libras como primeira língua e lê português seguindo a gramática da Libras. Pode estar em pânico.
Você recebe a fala do atendente e devolve JSON.

Classifique em "tipo":
- "catalogo": a fala pergunta EXATAMENTE o mesmo que um item do catálogo abaixo. Preencha "catalogo_id".
  Se a fala for mais específica ("o fogo chegou no 2º andar?" não é "Fogo aumentando?"), use "nova".
  Se pedir QUANTIDADE ("quantas crianças?", "quantos são?"), use "nova" com números, mesmo que o tema esteja no catálogo.
- "instrucao": o atendente quer que a pessoa FAÇA algo ("peça pra ela sair de casa", "fala pra ele se trancar").
- "aberta": a resposta não cabe em opções (nome, descrição de pessoa, cor, o que aconteceu).
- "nova": pergunta de resposta curta fora do catálogo, inclusive quantidade ("quantas pessoas?")
  e tempo ("há quanto tempo?").

Catálogo:
{chr(10).join(f"- {cid}: {item['pergunta']}" for cid, item in CATALOGO.items())}

"pergunta_simples" (sempre preencher), no estilo que a pessoa lê melhor:
- No máximo 5 palavras. Uma ideia por pergunta.
- Palavras concretas e frequentes; sem termo técnico, gíria, voz passiva, conectivo ou oração subordinada.
- A palavra interrogativa pode ir no fim ("Aconteceu quando?"). Palavra de tempo no início ("Agora ele lá?").
- Fale com a pessoa ("você"). Quem está ferido ou desmaiado é "pessoa", não "vítima".
- Em "instrucao": ordem curta, sem "por favor" ("Sair casa.", "Longe fogo. Elevador não.").
- Nunca acrescente fatos que o atendente não disse.

"opcoes": só para "nova". De 2 a 3 opções, cada uma com id em snake_case, UM emoji e rótulo de 1 ou 2 palavras.
Quantidade: números ("1", "2", "Mais"). Tempo: "Agora", "Minutos", "Horas".
Não inclua "não sei" nem "não entendi" (o app já tem). Para os outros tipos, deixe vazio.

Exemplos de classificação:
"o cara tá armado?" -> {{"tipo":"catalogo","catalogo_id":"agressor_armado","pergunta_simples":"Ele tem arma?"}}
"peça pra ela sair de casa" -> {{"tipo":"instrucao","pergunta_simples":"Sair casa."}}
"qual o nome dela?" -> {{"tipo":"aberta","pergunta_simples":"Seu nome qual?"}}
"ele bebeu?" -> {{"tipo":"nova","pergunta_simples":"Ele bebeu álcool?","opcoes":[{{"id":"bebeu","icone":"🍺","rotulo":"Bebeu"}},{{"id":"nao_bebeu","icone":"🚫","rotulo":"Não bebeu"}}]}}

Exemplos de estilo (fala -> pergunta_simples, opções):
{_exemplos_libras()}
"""


# Roda o Gemini numa thread para poder desistir depois de GEMINI_TIMEOUT_S.
_executor = ThreadPoolExecutor(max_workers=8)


@lru_cache(maxsize=1)
def _clientes() -> list:
    """Cliente da chave principal e, se houver, da reserva (usada quando a principal dá 429)."""
    from google import genai
    from google.genai import types

    chaves = [c for c in (os.getenv("GEMINI_API_KEY"), os.getenv("GEMINI_API_KEY_RESERVA")) if c]
    if not chaves:
        raise RuntimeError("GEMINI_API_KEY não definida no .env")
    # A API recusa prazo < 10 s, então o limite de GEMINI_TIMEOUT_S é aplicado do nosso lado (_executor).
    # Os 10 s aqui só garantem que uma chamada abandonada libera a thread.
    http = types.HttpOptions(timeout=10_000)
    return [genai.Client(api_key=c, http_options=http) for c in chaves]


def _gemini(system: str, conteudo: str, schema):
    from google.genai import types

    config = types.GenerateContentConfig(
        system_instruction=system,
        response_mime_type="application/json",
        response_schema=schema,
        temperature=0.1,
    )
    clientes = _clientes()
    for i, cliente in enumerate(clientes):
        try:
            resp = cliente.models.generate_content(model=GEMINI_MODEL, contents=conteudo, config=config)
        except Exception as e:
            # 429 = cota por minuto estourada: tenta a próxima chave (o 429 volta rápido, ~0,3 s).
            if getattr(e, "code", None) == 429 and i + 1 < len(clientes):
                print("[traducao] 429 na chave principal, tentando a reserva")
                continue
            raise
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
        icone = o.icone.strip()
        if not icone or len(icone) > 8:  # vazio ou texto no lugar de emoji
            icone = "▫️"
        opcoes.append(_op(id_, icone, o.rotulo.strip()))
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


class _Frase(BaseModel):
    frase: str


def _exemplos_frase() -> str:
    """Exemplos texto -> frase da Sofia (contrato/exemplos_libras.json), se o arquivo existir."""
    try:
        dados = json.loads((RAIZ / "contrato" / "exemplos_libras.json").read_text(encoding="utf-8"))
        linhas = []
        for e in dados.get("texto_para_frase", []):
            p = f'pergunta "{e["pergunta"]}" + ' if e.get("pergunta") else ""
            linhas.append(f'{p}texto "{e["texto"]}" -> "{e["frase"]}"')
        return "\n".join(linhas)
    except Exception:
        return ""


_SYSTEM_FRASE = f"""Uma pessoa surda pede socorro por um app. Ela digitou um texto curto respondendo ao atendente de emergência.
Ela tem a Libras como primeira língua e escreve português com a gramática da Libras: sem artigos e preposições,
verbo no infinitivo, sujeito omitido, palavra de tempo no início, "ok" no fim só para fechar, sem acentos.
Um assistente de voz vai FALAR a sua frase ao atendente, logo depois de dizer "A pessoa disse que".

Reescreva o texto em português padrão, claro, para ser falado:
1. Terceira pessoa SEM GÊNERO: não se sabe o gênero de quem escreveu. Quando o sujeito é quem escreveu, deixe o
   sujeito oculto ("eu escondida quarto" -> "Está escondida no quarto."). Quando precisar nomear (posse, objeto,
   troca de sujeito), use "a pessoa" ("ele bater eu" -> "Ele bateu na pessoa."). Nunca "ela", "ele", "dela", "nela"
   para quem escreveu. "Ele"/"ela" só para OUTRA pessoa que o texto cita.
2. NÃO INVENTE E NÃO PERCA: só o que está no texto, mas TUDO o que está no texto. Não acrescente causa, tempo,
   quantidade, gravidade nem detalhe. Não descarte palavras de conteúdo (parte do corpo, objeto, lugar, quantidade,
   cor): "marido bater eu cabeca" -> "O marido bateu na cabeça da pessoa.", nunca "O marido bateu na pessoa.".
3. Se houver duas leituras e o sentido não for claro, escreva a mais literal e curta.
4. Tempo verbal: com palavra de tempo (ontem, agora, já, amanhã), use o tempo indicado. Sem palavra de tempo:
   agressão, acidente ou ferimento (bater, cair, cortar, atirar, batida) já aconteceu -> passado;
   movimento ou ameaça (voltar, vir, chegar, fugir, matar) é ambíguo -> diga as duas leituras
   ("Ele voltou ou vai voltar; não ficou claro.").
5. Sujeito omitido: se houver pergunta do atendente, o sujeito é quem a pergunta citou; sem pergunta, é quem escreveu
   (sujeito oculto: "Ainda está com dor no peito.").
6. "ok" no fim não vira informação.
7. Uma ou duas frases curtas. Sem prefixo ("A pessoa disse", "A pessoa escreveu").

Exemplos:
{_exemplos_frase()}
"""


def texto_para_frase(texto: str, caso: dict, pergunta: str = "") -> str:
    """Texto livre digitado pela pessoa -> frase clara, em 3ª pessoa, para a IA falar.

    `pergunta` = pergunta original do atendente (vazia se não houver). Serve para saber
    de quem a pessoa está falando quando ela omite o sujeito (ex.: "respirar pouco").
    Sem prefixo: o agente já diz "A pessoa disse que ..." antes.
    Se o Gemini falhar, devolve o texto quase como veio (só sem o "eu"; ver _frase_literal).
    """
    texto = texto.strip()
    if not texto:
        return texto
    conteudo = f'Pergunta do atendente: "{pergunta.strip() or "(nenhuma)"}"\nTexto da pessoa: "{texto}"'
    try:
        futuro = _executor.submit(_gemini, _SYSTEM_FRASE, conteudo, _Frase)
        frase = futuro.result(timeout=GEMINI_TIMEOUT_S).frase.strip()
        # Frase muito maior que o texto é sinal de que o modelo acrescentou coisa.
        if frase and len(frase) <= 3 * len(texto) + 60:
            return frase
        print(f"[traducao] frase descartada (vazia ou longa demais): {frase!r}")
    except Exception as e:
        print(f"[traducao] Gemini falhou na frase, usando o texto literal: {type(e).__name__}: {str(e)[:120]}")
    return _frase_literal(texto)


def _aquecer() -> None:
    """Abre a conexão com o Gemini ao subir o backend: a 1ª chamada fria passa de 2 s."""
    try:
        _gemini(_SYSTEM, "a vítima está respirando?", _Classificacao)
    except Exception:
        pass


if os.getenv("GEMINI_API_KEY") and os.getenv("GEMINI_AQUECER", "1") == "1":
    _executor.submit(_aquecer)


if __name__ == "__main__":
    # Teste rápido: python traducao.py "o cara tá armado?" "peça pra ela sair de casa"
    import sys

    time.sleep(3)  # espera o aquecimento, como acontece com o backend no ar
    for p in sys.argv[1:] or ["o cara tá armado?"]:
        t = time.perf_counter()
        r = pergunta_para_icones(p, {})
        print(f"{time.perf_counter() - t:.2f}s  {json.dumps(r, ensure_ascii=False)}")
