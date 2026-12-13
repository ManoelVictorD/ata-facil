"""Resolução determinística de prazos em português brasileiro.

Aceita datas absolutas (20/12/2026, 20 de dezembro, 20/12) e relativas
à data da reunião (amanhã, sexta-feira, em 3 dias, próxima semana,
fim do mês). Quando não dá para resolver com certeza, devolve o texto
original sem inventar uma data — honestidade acima de completude.
"""

from __future__ import annotations

import re
import unicodedata
from datetime import date, timedelta

MESES = {
    "janeiro": 1,
    "fevereiro": 2,
    "marco": 3,
    "abril": 4,
    "maio": 5,
    "junho": 6,
    "julho": 7,
    "agosto": 8,
    "setembro": 9,
    "outubro": 10,
    "novembro": 11,
    "dezembro": 12,
}
DIAS_SEMANA = {
    "segunda": 0,
    "terca": 1,
    "quarta": 2,
    "quinta": 3,
    "sexta": 4,
    "sabado": 5,
    "domingo": 6,
}

_RE_DATA_NUM = re.compile(r"\b(\d{1,2})/(\d{1,2})(?:/(\d{2,4}))?\b")
_RE_DATA_EXT = re.compile(
    r"\b(\d{1,2})\s+de\s+(janeiro|fevereiro|mar[cç]o|abril|maio|junho|julho|"
    r"agosto|setembro|outubro|novembro|dezembro)(?:\s+de\s+(\d{4}))?\b",
    re.IGNORECASE,
)
_RE_EM_DIAS = re.compile(r"\bem\s+(\d{1,3})\s+dias?\b", re.IGNORECASE)
_RE_DIA_SEMANA = re.compile(
    r"\b(?:na|no|ate|até|para|pra)?\s*(segunda|ter[cç]a|quarta|quinta|sexta|"
    r"s[aá]bado|domingo)(?:-feira)?\b",
    re.IGNORECASE,
)


def sem_acento(texto: str) -> str:
    return "".join(
        c for c in unicodedata.normalize("NFD", texto.lower()) if unicodedata.category(c) != "Mn"
    )


def _data_segura(ano: int, mes: int, dia: int) -> date | None:
    try:
        return date(ano, mes, dia)
    except ValueError:
        return None


def resolver_prazo(texto: str, referencia: date | None) -> tuple[str, str]:
    """Devolve (prazo_texto_original, prazo_iso_ou_vazio)."""
    if not texto:
        return "", ""
    original = texto.strip().strip(" .,;")
    plano = sem_acento(original)

    m = _RE_DATA_NUM.search(original)
    if m:
        dia, mes = int(m.group(1)), int(m.group(2))
        ano_bruto = m.group(3)
        if ano_bruto:
            ano = int(ano_bruto) + (2000 if len(ano_bruto) == 2 else 0)
        elif referencia:
            ano = referencia.year
            candidato = _data_segura(ano, mes, dia)
            if candidato and candidato < referencia:
                ano += 1  # 05/01 dito em dezembro é janeiro do ano seguinte
        else:
            return original, ""
        resolvida = _data_segura(ano, mes, dia)
        return original, resolvida.isoformat() if resolvida else ""

    m = _RE_DATA_EXT.search(original)
    if m:
        dia = int(m.group(1))
        mes = MESES[sem_acento(m.group(2))]
        if m.group(3):
            ano = int(m.group(3))
        elif referencia:
            ano = referencia.year
            candidato = _data_segura(ano, mes, dia)
            if candidato and candidato < referencia:
                ano += 1
        else:
            return original, ""
        resolvida = _data_segura(ano, mes, dia)
        return original, resolvida.isoformat() if resolvida else ""

    if referencia is None:
        return original, ""
    if "depois de amanha" in plano:
        return original, (referencia + timedelta(days=2)).isoformat()
    if "amanha" in plano:
        return original, (referencia + timedelta(days=1)).isoformat()
    if "hoje" in plano:
        return original, referencia.isoformat()
    m = _RE_EM_DIAS.search(plano)
    if m:
        return original, (referencia + timedelta(days=int(m.group(1)))).isoformat()
    if "proxima semana" in plano or "semana que vem" in plano:
        return original, (referencia + timedelta(days=7)).isoformat()
    if "fim do mes" in plano or "final do mes" in plano:
        if referencia.month == 12:
            fim = date(referencia.year, 12, 31)
        else:
            fim = date(referencia.year, referencia.month + 1, 1) - timedelta(days=1)
        return original, fim.isoformat()
    m = _RE_DIA_SEMANA.search(plano)
    if m:
        alvo = DIAS_SEMANA[sem_acento(m.group(1))]
        delta = (alvo - referencia.weekday()) % 7
        if delta == 0:
            delta = 7  # "até sexta" dito na sexta é a próxima sexta
        return original, (referencia + timedelta(days=delta)).isoformat()
    return original, ""
