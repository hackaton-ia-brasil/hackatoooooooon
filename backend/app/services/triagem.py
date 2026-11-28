"""Triagem: perguntas que a pessoa responde no app ANTES da ligação.

São as perguntas que o atendente quase sempre faz (protocolo de cada serviço).
Com elas respondidas antes, o agente já fala tudo de uma vez e não precisa
parar a ligação para perguntar pelo app (cada parada leva de 10 a 20 s).

- GET /triagem/{tipo} devolve as perguntas no formato do contrato (com "id").
- O app manda as respostas em POST /casos: "triagem": [{"id": "arma", "opcao": "sem_arma"}].
- O agente recebe as respostas na dynamic variable {{triagem}}.
- O agente fala as respostas logo depois dos dados e responde sozinho o que já está nelas.
  perguntar_pessoa não consulta a triagem: tudo que chega lá vai para a pessoa
  (detalhes como "que tipo de arma?" ou "respira com dificuldade?" não cabem na triagem).
"""

NAO_SEI = {"id": "nao_sei", "icone": "❓", "rotulo": "Não sei"}

# assunto = como o agente fala o dado ("Arma: sem arma").
PERGUNTAS = {
    "policia": [
        {"id": "arma", "assunto": "Arma", "pergunta_simples": "Agressor tem arma?",
         "opcoes": [{"id": "arma", "icone": "🔫", "rotulo": "Tem arma"},
                    {"id": "sem_arma", "icone": "✋", "rotulo": "Sem arma"}, NAO_SEI]},
        {"id": "agressor_no_local", "assunto": "Agressor no local", "pergunta_simples": "Agressor ainda aí?",
         "opcoes": [{"id": "sim", "icone": "🧍", "rotulo": "Ainda está aqui"},
                    {"id": "nao", "icone": "🏃", "rotulo": "Foi embora"}, NAO_SEI]},
        {"id": "ferido", "assunto": "Feridos", "pergunta_simples": "Alguém machucado?",
         "opcoes": [{"id": "sim", "icone": "🩸", "rotulo": "Tem ferido"},
                    {"id": "nao", "icone": "👍", "rotulo": "Ninguém ferido"}, NAO_SEI]},
    ],
    "samu": [
        {"id": "acordada", "assunto": "Consciência", "pergunta_simples": "Pessoa acordada?",
         "opcoes": [{"id": "sim", "icone": "👀", "rotulo": "Acordada"},
                    {"id": "nao", "icone": "😵", "rotulo": "Desmaiada"}, NAO_SEI]},
        {"id": "respira", "assunto": "Respiração", "pergunta_simples": "Pessoa respira?",
         "opcoes": [{"id": "sim", "icone": "🫁", "rotulo": "Respira"},
                    {"id": "nao", "icone": "🚫", "rotulo": "Não respira"}, NAO_SEI]},
        {"id": "sangramento", "assunto": "Sangramento", "pergunta_simples": "Sangue muito?",
         "opcoes": [{"id": "sim", "icone": "🩸", "rotulo": "Sangra muito"},
                    {"id": "nao", "icone": "👍", "rotulo": "Sem sangramento"}, NAO_SEI]},
    ],
    "bombeiro": [
        {"id": "fogo", "assunto": "Fogo", "pergunta_simples": "Tem fogo?",
         "opcoes": [{"id": "sim", "icone": "🔥", "rotulo": "Tem fogo"},
                    {"id": "nao", "icone": "💧", "rotulo": "Sem fogo"}, NAO_SEI]},
        {"id": "preso", "assunto": "Pessoa presa", "pergunta_simples": "Alguém preso?",
         "opcoes": [{"id": "sim", "icone": "🚪", "rotulo": "Alguém preso"},
                    {"id": "nao", "icone": "🏃", "rotulo": "Todos saíram"}, NAO_SEI]},
        {"id": "ferido", "assunto": "Feridos", "pergunta_simples": "Alguém machucado?",
         "opcoes": [{"id": "sim", "icone": "🩸", "rotulo": "Tem ferido"},
                    {"id": "nao", "icone": "👍", "rotulo": "Ninguém ferido"}, NAO_SEI]},
    ],
}


def perguntas(tipo: str) -> list[dict]:
    """Perguntas da triagem no formato do contrato."""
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
            saida.append({"assunto": p["assunto"], "rotulo": opcao["rotulo"]})
    return saida


def texto_para_agente(tipo: str, respostas: list) -> str:
    """Dynamic variable {{triagem}}: "Arma: Sem arma. Agressor no local: Foi embora." ("" se nada)."""
    return " ".join(f"{r['assunto']}: {r['rotulo']}." for r in respondidas(tipo, respostas))


def texto_pre_triagem(pre_triagem: dict) -> str:
    """Respostas dadas enquanto a ligação chamava: "A pessoa está respirando? Não. Tem sangue? Sim." ("" se nada)."""
    return " ".join(f"{p.pergunta.strip()} {p.resposta.strip()}." for p in pre_triagem.values())
