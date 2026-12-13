"""Avaliação contra o conjunto dourado.

Cada caso declara o que a extração DEVE encontrar (trechos, responsáveis
e prazos) e o que NÃO pode encontrar (decisoes_ausentes). A avaliação
falha alto se uma regra regredir — é o contrato de qualidade da extração
determinística, sem promessa de mágica.

O conjunto padrão vai EMBUTIDO no pacote (avaliacao.json ao lado deste
módulo, via importlib.resources): `ata-facil avaliar` funciona depois do
`pip install`, fora do clone. Um caminho explícito continua aceito.

O JSON é entrada não confiável como qualquer outra: tamanho com teto e
schema validado campo a campo. Qualquer desvio vira EntradaInvalida com
mensagem genérica — nunca traceback com caminho interno.
"""

from __future__ import annotations

import json
from datetime import date
from importlib import resources  # nosemgrep: python.lang.compatibility.python37.python37-compatibility-importlib2 -- requires-python >=3.12 (pyproject.toml)  # nosemgrep: python.lang.compatibility.python37.python37-compatibility-importlib2 -- requires-python >=3.12 (pyproject.toml)
from pathlib import Path

from .extracao import extrair_ata
from .prazos import sem_acento
from .validacao import EntradaInvalida

LIMITE_AVALIACAO_CARACTERES = 1_000_000
_LISTAS_ESPERADO = (
    "decisoes_contem",
    "decisoes_ausentes",
    "pendencias_contem",
    "pauta_contem",
    "participantes_contem",
)


def _erro() -> EntradaInvalida:
    return EntradaInvalida(
        "Conjunto de avaliação inválido: esperado uma lista de casos com "
        "'nome', 'transcricao' e 'esperado' nos formatos documentados."
    )


def _ler_texto(caminho: Path | None) -> str:
    if caminho is None:
        texto = resources.files("ata_facil").joinpath("avaliacao.json").read_text(encoding="utf-8")
    else:
        with caminho.open(encoding="utf-8") as arquivo:
            texto = arquivo.read(LIMITE_AVALIACAO_CARACTERES + 1)
    if len(texto) > LIMITE_AVALIACAO_CARACTERES:
        raise EntradaInvalida("Conjunto de avaliação acima do limite de tamanho.")
    return texto


def _validar_casos(dados: object) -> list[dict]:
    if not isinstance(dados, list) or not dados:
        raise _erro()
    for caso in dados:
        if not isinstance(caso, dict):
            raise _erro()
        if not isinstance(caso.get("transcricao"), str) or not caso["transcricao"].strip():
            raise _erro()
        if "nome" in caso and not isinstance(caso["nome"], str):
            raise _erro()
        if "data_reuniao" in caso and caso["data_reuniao"] is not None:
            if not isinstance(caso["data_reuniao"], str):
                raise _erro()
            try:
                date.fromisoformat(caso["data_reuniao"])
            except ValueError:
                raise _erro() from None
        esperado = caso.get("esperado", {})
        if not isinstance(esperado, dict):
            raise _erro()
        for chave in _LISTAS_ESPERADO:
            valor = esperado.get(chave, [])
            if not isinstance(valor, list) or not all(isinstance(v, str) for v in valor):
                raise _erro()
        acoes = esperado.get("acoes", [])
        if not isinstance(acoes, list):
            raise _erro()
        for acao in acoes:
            if not isinstance(acao, dict) or not isinstance(acao.get("descricao_contem"), str):
                raise _erro()
            for chave in ("responsavel", "prazo_iso"):
                if chave in acao and not isinstance(acao[chave], str):
                    raise _erro()
    return dados


def avaliar(caminho: Path | None = None) -> tuple[int, int, list[str]]:
    try:
        dados = json.loads(_ler_texto(caminho))
    except json.JSONDecodeError:
        raise _erro() from None
    casos = _validar_casos(dados)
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
        for trecho in esperado.get("decisoes_ausentes", []):
            if contem([d.texto for d in ata.decisoes], trecho):
                falhas.append(f"{nome}: decisão indevida presente: {trecho!r}")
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
