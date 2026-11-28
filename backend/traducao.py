"""Tradução IA <-> ícones (Gustavo).

TODO (Gustavo): trocar os mocks por chamadas ao Gemini (GEMINI_API_KEY em config.py).
Contrato da saída de pergunta_para_icones: ver contrato/pergunta.json.
Estilo de escrita da pessoa surda (gramática da Libras), regras e exemplos para o prompt do Gemini:
contrato/escrita_libras.md e contrato/exemplos_libras.json.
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


def texto_para_frase(texto: str, caso: dict, pergunta: str = "") -> str:
    """Texto livre digitado pela pessoa -> frase clara, em 3ª pessoa, para a IA falar. MOCK.

    `pergunta` = pergunta original do atendente (vazia se não houver). Serve para saber
    de quem a pessoa está falando quando ela omite o sujeito (ex.: "respirar pouco").
    Sem prefixo: o agente já diz "Ela respondeu: ..." antes.
    """
    return texto.strip()
