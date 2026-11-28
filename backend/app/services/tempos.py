"""Quanto tempo a ligação leva, etapa por etapa (para provar que é rápida).

Tudo é contado a partir do momento em que a ligação começou ("ligando").
"""
from statistics import mean
from typing import Optional

from app.models import Caso

# etapa -> estado que marca o fim dela
ETAPAS = {
    "ate_atender_s": "atendeu",
    "ate_dados_repassados_s": "dados_repassados",
    "ate_socorro_confirmado_s": "socorro_confirmado",
}


def _seg(valor: Optional[float]) -> Optional[float]:
    return None if valor is None else round(valor, 1)


def do_caso(caso: Caso) -> dict:
    linha = caso.linha_do_tempo
    inicio = linha.get("ligando")
    if inicio is None:
        return {"id": caso.id, "estado": caso.estado, "ligou": False}

    resumo = {"id": caso.id, "tipo": caso.tipo, "estado": caso.estado, "ligou": True}
    for etapa, estado in ETAPAS.items():
        resumo[etapa] = _seg(linha[estado] - inicio) if estado in linha else None

    fim = linha.get("socorro_confirmado") or linha.get("sem_confirmacao")
    resumo["total_s"] = _seg(fim - inicio) if fim else None

    paradas = [p for p in caso.perguntas if p.resultado != "triagem"]
    resumo["perguntas"] = [p.model_dump() for p in caso.perguntas]
    resumo["perguntas_feitas_ao_app"] = len(paradas)
    resumo["respondidas_pela_triagem"] = len(caso.perguntas) - len(paradas)
    resumo["tempo_parado_esperando_s"] = _seg(sum(p.segundos for p in paradas))
    resumo["respostas_na_triagem"] = len(caso.triagem)
    return resumo


def geral(casos: list[Caso]) -> dict:
    """Médias de todas as ligações feitas desde que o backend subiu."""
    resumos = [do_caso(c) for c in casos]
    ligaram = [r for r in resumos if r["ligou"]]

    def media(campo: str) -> Optional[float]:
        valores = [r[campo] for r in ligaram if r.get(campo) is not None]
        return _seg(mean(valores)) if valores else None

    esperas = [p["segundos"] for r in ligaram for p in r["perguntas"] if p["resultado"] != "triagem"]
    return {
        "ligacoes": len(ligaram),
        "confirmadas": sum(1 for r in ligaram if r["estado"] == "socorro_confirmado"),
        "media_ate_atender_s": media("ate_atender_s"),
        "media_ate_dados_repassados_s": media("ate_dados_repassados_s"),
        "media_ate_socorro_confirmado_s": media("ate_socorro_confirmado_s"),
        "media_total_s": media("total_s"),
        "media_espera_por_pergunta_s": _seg(mean(esperas)) if esperas else None,
        "perguntas_respondidas_pela_triagem": sum(r["respondidas_pela_triagem"] for r in ligaram),
        "perguntas_feitas_ao_app": sum(r["perguntas_feitas_ao_app"] for r in ligaram),
        "casos": ligaram,
    }
