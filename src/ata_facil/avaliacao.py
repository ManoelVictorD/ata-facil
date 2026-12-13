"""Avaliação contra o conjunto dourado (examples/avaliacao.json).

Cada caso declara o que a extração DEVE encontrar (trechos, responsáveis
e prazos). A avaliação falha alto se uma regra regredir — é o contrato
de qualidade da extração determinística, sem promessa de mágica.
"""

from __future__ import annotations

import json
from datetime import date
from pathlib import Path

from .extracao import extrair_ata
from .prazos import sem_acento


def avaliar(caminho: Path) -> tuple[int, int, list[str]]:
    casos = json.loads(caminho.read_text(encoding="utf-8"))
    falhas: list[str] = []
    for caso in casos:
        referencia = None
        if caso.get("data_reuniao"):
            referencia = date.fromisoformat(caso["data_reuniao"])
        ata = extrair_ata(caso["transcricao"], data_reuniao=referencia)
        esperado = caso.get("esperado", {})
        nome = caso.get("nome", "?")

        def contem(itens: list[str], trecho: str) -> bool:
            return any(sem_acento(trecho) in sem_acento(i) for i in itens)

        for trecho in esperado.get("decisoes_contem", []):
            if not contem([d.texto for d in ata.decisoes], trecho):
                falhas.append(f"{nome}: decisão ausente: {trecho!r}")
        for trecho in esperado.get("pendencias_contem", []):
            if not contem([p.texto for p in ata.pendencias], trecho):
                falhas.append(f"{nome}: pendência ausente: {trecho!r}")
        for trecho in esperado.get("pauta_contem", []):
            if not contem([p.texto for p in ata.pauta], trecho):
                falhas.append(f"{nome}: pauta ausente: {trecho!r}")
        for pessoa in esperado.get("participantes_contem", []):
            if pessoa not in ata.participantes:
                falhas.append(f"{nome}: participante ausente: {pessoa!r}")
        for acao_esperada in esperado.get("acoes", []):
            achou = any(
                sem_acento(acao_esperada["descricao_contem"]) in sem_acento(a.descricao)
                and a.responsavel == acao_esperada.get("responsavel", a.responsavel)
                and a.prazo_iso == acao_esperada.get("prazo_iso", a.prazo_iso)
                for a in ata.acoes
            )
            if not achou:
                falhas.append(f"{nome}: ação ausente/divergente: {acao_esperada!r}")
    return len(casos) - len({f.split(":")[0] for f in falhas}), len(casos), falhas
