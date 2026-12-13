"""Validação da transcrição colada: limites, binário e controles.

A transcrição é entrada não confiável (pode vir de qualquer ferramenta).
Ela é tratada sempre como DADO: nunca executada, nunca interpretada como
HTML e nunca enviada para fora da máquina — este pacote não importa
nenhum módulo de rede (provado em tests/test_fuzz_sem_rede.py).
"""

from __future__ import annotations

import re

LIMITE_CARACTERES = 200_000
LIMITE_LINHAS = 20_000
LIMITE_PARTICIPANTES = 1_000
LIMITE_TITULO = 200

# Controles C0 (exceto tab/quebra de linha), DEL, controles C1
# (U+0080–U+009F), BOM, zero-width (U+200B–U+200F, U+2060) e controles
# bidirecionais (U+202A–U+202E, U+2066–U+2069 — Trojan Source): nenhum
# deles tem papel numa ata e todos servem para confundir parsers e
# leitores. São removidos na borda, antes de qualquer extração.
_FAIXAS_INVISIVEIS = [
    (0x00, 0x08),
    (0x0B, 0x0C),
    (0x0E, 0x1F),
    (0x7F, 0x9F),
    (0x200B, 0x200F),
    (0x202A, 0x202E),
    (0x2060, 0x2060),
    (0x2066, 0x2069),
    (0xFEFF, 0xFEFF),
]
_RE_INVISIVEIS = re.compile(
    "[" + "".join(f"{chr(a)}-{chr(b)}" if a < b else chr(a) for a, b in _FAIXAS_INVISIVEIS) + "]"
)


def remover_invisiveis(texto: str) -> str:
    """Remove controles/bidi/zero-width preservando tab e quebras de linha."""
    return _RE_INVISIVEIS.sub("", texto)


class EntradaInvalida(ValueError):
    """Entrada recusada com mensagem segura para mostrar ao usuário."""


def validar_transcricao(texto: object) -> str:
    if not isinstance(texto, str):
        raise EntradaInvalida("A transcrição precisa ser texto.")
    if len(texto) > LIMITE_CARACTERES:
        raise EntradaInvalida(
            f"Transcrição acima do limite de {LIMITE_CARACTERES} caracteres. "
            "Divida a reunião em partes menores."
        )
    if "\x00" in texto:
        raise EntradaInvalida("A transcrição contém bytes nulos (arquivo binário?).")
    linhas = texto.splitlines()
    if len(linhas) > LIMITE_LINHAS:
        raise EntradaInvalida(f"Transcrição acima do limite de {LIMITE_LINHAS} linhas.")
    limpo = remover_invisiveis(texto)
    if not limpo.strip():
        raise EntradaInvalida("Transcrição vazia: cole o texto da reunião.")
    return limpo


def validar_titulo(titulo: object) -> str:
    """Título validado na borda: texto, uma linha só, com teto de tamanho."""
    if titulo is None:
        return ""
    if not isinstance(titulo, str):
        raise EntradaInvalida("O título precisa ser texto.")
    limpo = re.sub(r"\s+", " ", remover_invisiveis(titulo)).strip()
    if len(limpo) > LIMITE_TITULO:
        raise EntradaInvalida(f"Título acima do limite de {LIMITE_TITULO} caracteres.")
    return limpo
