"""Triagem: perguntas que a pessoa responde no app ANTES da ligação.

São as perguntas que o atendente quase sempre faz (protocolo de cada serviço).
Com elas respondidas antes, o agente já fala tudo de uma vez e não precisa
parar a ligação para perguntar pelo app (cada parada leva de 10 a 20 s).

- GET /triagem/{tipo} devolve as perguntas no formato do contrato (com "id").
- O app manda as respostas em POST /casos: "triagem": [{"id": "arma", "opcao": "sem_arma"}].
- O agente recebe as respostas na dynamic variable {{triagem}}.
- Se o atendente perguntar algo já respondido, perguntar_pessoa responde na hora.
"""
import re
import unicodedata
from typing import Optional

NAO_SEI = {"id": "nao_sei", "icone": "❓", "rotulo": "Não sei"}

# assunto = como o agente fala o dado ("Arma: sem arma").
# chaves = palavras ou expressões inteiras (regex, minúsculas, sem acento) que reconhecem
# a pergunta do atendente. Só palavras específicas do assunto: "agressor" ou "chama"
# sozinhos aparecem em perguntas de outros assuntos ("o agressor está armado?",
# "como ela se chama?") e fariam o agente responder errado sem perguntar à pessoa.
PERGUNTAS = {
    "policia": [
        {"id": "arma", "assunto": "Arma", "pergunta_simples": "Agressor tem arma?",
         "chaves": ["armas?", "armad[oa]s?", "facas?", "facao", "revolver", "pistola", "tiro"],
         "opcoes": [{"id": "arma", "icone": "🔫", "rotulo": "Tem arma"},
                    {"id": "sem_arma", "icone": "✋", "rotulo": "Sem arma"}, NAO_SEI]},
        {"id": "agressor_no_local", "assunto": "Agressor no local", "pergunta_simples": "Agressor ainda aí?",
         "chaves": [r"(ainda|continua) (esta |ta )?(ai|la|no local|na casa)", "foi embora", "fugiu",
                    "saiu do local"],
         "opcoes": [{"id": "sim", "icone": "🧍", "rotulo": "Ainda está aqui"},
                    {"id": "nao", "icone": "🏃", "rotulo": "Foi embora"}, NAO_SEI]},
        {"id": "ferido", "assunto": "Feridos", "pergunta_simples": "Alguém machucado?",
         "chaves": ["ferid[oa]s?", "machucad[oa]s?"],
         "opcoes": [{"id": "sim", "icone": "🩸", "rotulo": "Tem ferido"},
                    {"id": "nao", "icone": "👍", "rotulo": "Ninguém ferido"}, NAO_SEI]},
    ],
    "samu": [
        {"id": "acordada", "assunto": "Consciência", "pergunta_simples": "Pessoa acordada?",
         "chaves": ["acordad[oa]", "consciente", "inconsciente", "desmaiad[oa]", "desmaiou", "desacordad[oa]"],
         "opcoes": [{"id": "sim", "icone": "👀", "rotulo": "Acordada"},
                    {"id": "nao", "icone": "😵", "rotulo": "Desmaiada"}, NAO_SEI]},
        {"id": "respira", "assunto": "Respiração", "pergunta_simples": "Pessoa respira?",
         "chaves": ["respira", "respirando", "respirar"],
         "opcoes": [{"id": "sim", "icone": "🫁", "rotulo": "Respira"},
                    {"id": "nao", "icone": "🚫", "rotulo": "Não respira"}, NAO_SEI]},
        {"id": "sangramento", "assunto": "Sangramento", "pergunta_simples": "Sangue muito?",
         "chaves": ["sangra", "sangrando", "sangramento", "hemorragia"],
         "opcoes": [{"id": "sim", "icone": "🩸", "rotulo": "Sangra muito"},
                    {"id": "nao", "icone": "👍", "rotulo": "Sem sangramento"}, NAO_SEI]},
    ],
    "bombeiro": [
        {"id": "fogo", "assunto": "Fogo", "pergunta_simples": "Tem fogo?",
         "chaves": ["fogo", "incendio", "chamas", "fumaca"],
         "opcoes": [{"id": "sim", "icone": "🔥", "rotulo": "Tem fogo"},
                    {"id": "nao", "icone": "💧", "rotulo": "Sem fogo"}, NAO_SEI]},
        {"id": "preso", "assunto": "Pessoa presa", "pergunta_simples": "Alguém preso?",
         "chaves": ["pres[oa]s?", "encurralad[oa]s?", "trancad[oa]s?", "nao consegue(m)? sair"],
         "opcoes": [{"id": "sim", "icone": "🚪", "rotulo": "Alguém preso"},
                    {"id": "nao", "icone": "🏃", "rotulo": "Todos saíram"}, NAO_SEI]},
        {"id": "ferido", "assunto": "Feridos", "pergunta_simples": "Alguém machucado?",
         "chaves": ["ferid[oa]s?", "machucad[oa]s?"],
         "opcoes": [{"id": "sim", "icone": "🩸", "rotulo": "Tem ferido"},
                    {"id": "nao", "icone": "👍", "rotulo": "Ninguém ferido"}, NAO_SEI]},
    ],
}


def perguntas(tipo: str) -> list[dict]:
    """Perguntas da triagem no formato do contrato (sem as chaves internas)."""
    return [
        {"tipo": "pergunta", "id": p["id"], "pergunta_original": p["pergunta_simples"],
         "pergunta_simples": p["pergunta_simples"], "opcoes": p["opcoes"],
         "permite_texto_livre": False}
        for p in PERGUNTAS.get(tipo, [])
    ]


def respondidas(tipo: str, respostas: list) -> list[dict]:
    """Junta cada resposta do app com a sua pergunta. Ignora id/opção desconhecidos."""
    por_id = {p["id"]: p for p in PERGUNTAS.get(tipo, [])}
    saida = []
    for r in respostas:
        p = por_id.get(r.id)
        opcao = next((o for o in p["opcoes"] if o["id"] == r.opcao), None) if p else None
        if opcao:
            saida.append({"id": p["id"], "assunto": p["assunto"], "opcao": opcao["id"], "rotulo": opcao["rotulo"]})
    return saida


def texto_para_agente(tipo: str, respostas: list) -> str:
    """Dynamic variable {{triagem}}: "Arma: Sem arma. Agressor no local: Foi embora." ("" se nada)."""
    return " ".join(f"{r['assunto']}: {r['rotulo']}." for r in respondidas(tipo, respostas))


def _sem_acento(texto: str) -> str:
    texto = unicodedata.normalize("NFD", texto.lower())
    return "".join(c for c in texto if unicodedata.category(c) != "Mn")


def _casa(normal: str, chaves: list) -> bool:
    return any(re.search(r"\b(?:" + chave + r")\b", normal) for chave in chaves)


def resposta_pronta(tipo: str, respostas: list, pergunta: str) -> Optional[str]:
    """Se a pergunta do atendente já foi respondida na triagem, devolve a resposta.

    Na dúvida, devolve None e a pergunta vai para a pessoa no app:
    - a pergunta não casa com nenhum item da triagem, ou casa com mais de um;
    - o item não foi respondido, ou a resposta foi "Não sei" (agora ela pode saber).
    """
    normal = _sem_acento(pergunta)
    itens = [p["id"] for p in PERGUNTAS.get(tipo, []) if _casa(normal, p["chaves"])]
    if len(itens) != 1:
        return None
    resposta = next((r for r in respondidas(tipo, respostas) if r["id"] == itens[0]), None)
    if resposta is None or resposta["opcao"] == NAO_SEI["id"]:
        return None
    return resposta["rotulo"]
