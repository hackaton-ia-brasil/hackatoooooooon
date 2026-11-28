"""Trava de segurança: o app NUNCA liga para emergência de verdade.

Só é permitido discar exatamente NUMERO_CENTRAL_TESTE (do .env).
Números de emergência e qualquer número curto são bloqueados explicitamente.
"""
import re

from app import config

NUMEROS_EMERGENCIA = {"190", "192", "193", "199", "112", "911"}


class NumeroProibido(Exception):
    pass


def _digitos(numero: str) -> str:
    return re.sub(r"\D", "", numero or "")


def validar_numero_para_ligar(numero: str) -> str:
    """Devolve o número se for permitido; senão levanta NumeroProibido."""
    d = _digitos(numero)
    if not d:
        raise NumeroProibido("Número vazio. Configure NUMERO_CENTRAL_TESTE no .env.")
    if d in NUMEROS_EMERGENCIA:
        raise NumeroProibido(f"Número de emergência bloqueado: {numero}")
    # Também pega variações tipo +55 190, 0190, +1 911: número de telefone real tem 8+ dígitos.
    if len(d) < 8:
        raise NumeroProibido(f"Número curto demais (possível emergência): {numero}")
    teste = _digitos(config.NUMERO_CENTRAL_TESTE)
    if not teste or d != teste:
        raise NumeroProibido("Só é permitido ligar para NUMERO_CENTRAL_TESTE.")
    return numero
