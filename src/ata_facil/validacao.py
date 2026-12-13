"""Validação da transcrição colada: limites, binário e controles.

A transcrição é entrada não confiável (pode vir de qualquer ferramenta).
Ela é tratada sempre como DADO: nunca executada, nunca interpretada como
HTML e nunca enviada para fora da máquina — este pacote não importa
nenhum módulo de rede (provado em tests/test_sem_rede.py).
"""

from __future__ import annotations

LIMITE_CARACTERES = 200_000
LIMITE_LINHAS = 20_000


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
    # Remove caracteres de controle (exceto tab/quebra de linha) e o BOM:
    # eles não têm papel numa ata e só servem para confundir parsers.
    limpo = "".join(c for c in texto if c in "\n\r\t" or (ord(c) >= 32 and ord(c) != 127)).replace(
        "\ufeff", ""
    )
    if not limpo.strip():
        raise EntradaInvalida("Transcrição vazia: cole o texto da reunião.")
    return limpo
