"""Avalia as funções de tradução (backend/traducao.py) contra o guia de escrita Libras.

Roda pergunta_para_icones e texto_para_frase nos exemplos de contrato/exemplos_libras.json
e em perguntas extras, e confere as regras de contrato/escrita_libras.md:
  - formato do contrato (tipo, opções com id/icone/rotulo, permite_texto_livre)
  - pergunta_simples com no máximo 5 palavras
  - rótulos com 1 ou 2 palavras
  - 2 a 4 opções, sempre com "nao_sei"
  - menos de 3 s (limite da ponte em app/services/ia.py)
  - texto_para_frase sem prefixo ("A pessoa escreveu") e em 3ª pessoa

Uso (na raiz do repo):
  backend/.venv/bin/python agente/avaliar_traducao.py
Com GEMINI_API_KEY no .env usa o Gemini; sem ela, avalia o fallback.
"""
import json
import re
import sys
import time
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ / "backend"))

import traducao  # noqa: E402

LIMITE_S = 3.0

# Perguntas que um atendente faria e que não estão nos exemplos (testa generalização).
EXTRAS = [
    "o senhor sabe me dizer se ele usou drogas ou bebeu?",
    "qual é o nome completo da vítima?",
    "tem criança no local?",
    "o fogo está se espalhando para outros cômodos?",
    "ela consegue mexer as pernas?",
    "peça para ela ficar trancada no quarto e não abrir a porta",
    "faz quanto tempo que ela está sem comer?",
]


def palavras(texto: str) -> int:
    return len(re.findall(r"\w+", texto))


def _igual(a: str, b: str) -> bool:
    return re.sub(r"\W+", " ", a).strip().lower() == re.sub(r"\W+", " ", b).strip().lower()


def checar_pergunta(r: dict, pergunta: str = "") -> list[str]:
    problemas = []
    if pergunta and _igual(r.get("pergunta_simples", ""), pergunta) and palavras(pergunta) > 3:
        problemas.append("não simplificou (repetiu a pergunta do atendente)")
    if r.get("tipo") != "pergunta":
        problemas.append("tipo != pergunta")
    if "permite_texto_livre" not in r:
        problemas.append("sem permite_texto_livre")
    simples = r.get("pergunta_simples", "")
    if palavras(simples) > 5:
        problemas.append(f"pergunta_simples com {palavras(simples)} palavras")
    opcoes = r.get("opcoes") or []
    if not 2 <= len(opcoes) <= 4:
        problemas.append(f"{len(opcoes)} opções")
    for o in opcoes:
        if not all(o.get(k) for k in ("id", "icone", "rotulo")):
            problemas.append(f"opção incompleta: {o}")
        elif palavras(o["rotulo"]) > 2:
            problemas.append(f"rótulo longo: {o['rotulo']!r}")
    if "nao_sei" not in {o.get("id") for o in opcoes}:
        problemas.append("sem nao_sei")
    return problemas


def checar_frase(frase: str, texto: str = "") -> list[str]:
    problemas = []
    if texto and _igual(frase, texto):
        problemas.append("não traduziu (devolveu o texto literal: Gemini falhou?)")
    if not frase.strip():
        problemas.append("vazia")
    if "pessoa escreveu" in frase.lower():
        problemas.append("tem prefixo")
    if re.match(r"\s*eu\b", frase, re.IGNORECASE):
        problemas.append("1ª pessoa")
    return problemas


def cronometrar(funcao, *args):
    inicio = time.perf_counter()
    try:
        return funcao(*args), time.perf_counter() - inicio, None
    except Exception as e:  # noqa: BLE001 - queremos ver qualquer erro
        return None, time.perf_counter() - inicio, f"{type(e).__name__}: {e}"


def main() -> int:
    exemplos = json.loads((RAIZ / "contrato" / "exemplos_libras.json").read_text(encoding="utf-8"))
    falhas = 0
    tempos = []

    print("=== pergunta_para_icones ===")
    perguntas = [(e["pergunta"], e["pergunta_simples"]) for e in exemplos["pergunta_para_icones"]]
    perguntas += [(p, None) for p in EXTRAS]
    for pergunta, esperado in perguntas:
        r, s, erro = cronometrar(traducao.pergunta_para_icones, pergunta, {})
        tempos.append(s)
        problemas = [erro] if erro else checar_pergunta(r, pergunta)
        if s > LIMITE_S:
            problemas.append(f"{s:.1f} s (limite {LIMITE_S:.0f} s)")
        falhas += bool(problemas)
        marca = "OK " if not problemas else "XX "
        print(f"{marca}{s:4.1f}s  {pergunta}")
        if r:
            ops = " | ".join(f"{o.get('icone', '')} {o.get('rotulo', '')}" for o in r.get("opcoes", []))
            print(f"         -> {r.get('pergunta_simples')!r}   [{ops}]")
        if esperado:
            print(f"         (exemplo: {esperado!r})")
        for p in problemas:
            print(f"         ! {p}")

    print("\n=== texto_para_frase ===")
    for e in exemplos["texto_para_frase"]:
        args = (e["texto"], {}, e.get("pergunta", ""))
        frase, s, erro = cronometrar(traducao.texto_para_frase, *args)
        tempos.append(s)
        problemas = [erro] if erro else checar_frase(frase, e["texto"])
        if s > LIMITE_S:
            problemas.append(f"{s:.1f} s (limite {LIMITE_S:.0f} s)")
        falhas += bool(problemas)
        marca = "OK " if not problemas else "XX "
        contexto = f"  [pergunta: {e['pergunta']}]" if e.get("pergunta") else ""
        print(f"{marca}{s:4.1f}s  {e['texto']!r}{contexto}")
        print(f"         -> {frase!r}")
        print(f"         (exemplo: {e['frase']!r})")
        for p in problemas:
            print(f"         ! {p}")

    total = len(perguntas) + len(exemplos["texto_para_frase"])
    tempos.sort()
    print(f"\n{total - falhas}/{total} sem problemas  ·  tempo mediano {tempos[len(tempos) // 2]:.1f} s"
          f"  ·  pior {tempos[-1]:.1f} s")
    print("Regras checadas automaticamente; leia também as frases para ver se o SENTIDO está certo.")
    print("Atenção: os exemplos de contrato/exemplos_libras.json entram no prompt do Gemini (few-shot);")
    print("as perguntas EXTRAS são o teste justo. Cada rodada faz ~33 chamadas e gasta cota da chave.")
    return 1 if falhas else 0


if __name__ == "__main__":
    sys.exit(main())
