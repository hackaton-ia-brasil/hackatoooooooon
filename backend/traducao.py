"""Tradução IA <-> ícones (Gustavo).

TODO (Gustavo): trocar os mocks por chamadas ao Gemini (GEMINI_API_KEY em config.py).
Contrato da saída de pergunta_para_icones: ver contrato/pergunta.json.
"""


def pergunta_para_icones(pergunta: str, caso: dict) -> dict:
    """Pergunta do atendente -> mensagem 'pergunta' para o app. MOCK."""
    return {
        "tipo": "pergunta",
        "pergunta_original": pergunta,
        "pergunta_simples": "Ele tem arma?",
        "opcoes": [
            {"id": "arma", "icone": "🔫", "rotulo": "Tem arma"},
            {"id": "sem_arma", "icone": "✋", "rotulo": "Sem arma"},
            {"id": "nao_sei", "icone": "❓", "rotulo": "Não sei"},
        ],
        "permite_texto_livre": True,
    }


def texto_para_frase(texto: str, caso: dict) -> str:
    """Texto livre digitado pela pessoa -> frase clara para a IA falar. MOCK."""
    return f"A pessoa escreveu: {texto.strip()}"
