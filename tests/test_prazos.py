"""Prazos pt-BR: absolutos, relativos e honestidade sem referência."""

from datetime import date

import pytest

from ata_facil.prazos import resolver_prazo

REF = date(2026, 12, 10)  # quinta-feira


@pytest.mark.parametrize(
    ("texto", "iso"),
    [
        ("20/12/2026", "2026-12-20"),
        ("20/12/26", "2026-12-20"),
        ("20/12", "2026-12-20"),
        ("05/01", "2027-01-05"),  # janeiro dito em dezembro: ano seguinte
        ("20 de dezembro", "2026-12-20"),
        ("5 de janeiro de 2027", "2027-01-05"),
        ("amanhã", "2026-12-11"),
        ("depois de amanhã", "2026-12-12"),
        ("hoje", "2026-12-10"),
        ("em 3 dias", "2026-12-13"),
        ("sexta-feira", "2026-12-11"),
        ("quinta-feira", "2026-12-17"),  # mesmo dia da semana: próxima
        ("próxima semana", "2026-12-17"),
        ("fim do mês", "2026-12-31"),
    ],
)
def test_prazos_resolvidos(texto, iso):
    _, resolvido = resolver_prazo(texto, REF)
    assert resolvido == iso


def test_data_invalida_nao_inventa():
    _, iso = resolver_prazo("31/02/2026", REF)
    assert iso == ""


def test_sem_referencia_nao_inventa_relativo():
    texto, iso = resolver_prazo("amanhã", None)
    assert texto == "amanhã"
    assert iso == ""


def test_sem_referencia_mantem_absoluto_com_ano():
    _, iso = resolver_prazo("20/12/2026", None)
    assert iso == "2026-12-20"


def test_texto_vazio():
    assert resolver_prazo("", REF) == ("", "")
