"""Fuzz na transcrição colada (XSS, tamanho, lixo) + prova de zero rede.

ATA_FUZZ_ENTRADAS amplia a contagem (workflow fuzz.yml roda 5.000;
o CI comum fica em 500 para continuar rápido).
"""

import os
import random
import re
import string
from datetime import date
from pathlib import Path

import pytest

from ata_facil import ata_para_html, ata_para_markdown, extrair_ata
from ata_facil.validacao import LIMITE_CARACTERES, EntradaInvalida, validar_transcricao

REF = date(2026, 12, 10)
RAIZ = Path(__file__).resolve().parents[1]


def test_fuzz_entradas_nunca_quebra():
    rng = random.Random(20261213)
    alfabeto = string.printable + "áéíóúçãõ<>/\\\"'scriptalert():;|—@"
    for _ in range(int(os.environ.get("ATA_FUZZ_ENTRADAS", "500"))):
        tamanho = rng.randint(1, 2000)
        texto = "".join(rng.choice(alfabeto) for _ in range(tamanho))
        if "\x00" in texto or not texto.strip():
            continue
        ata = extrair_ata(texto, data_reuniao=REF)
        md = ata_para_markdown(ata)
        html = ata_para_html(ata)
        assert "# " in md
        assert "<script>alert" not in html


def test_xss_variantes_escapadas_no_html():
    payloads = [
        "<script>alert(1)</script>",
        '"><svg onload=alert(1)>',
        "<iframe src=javascript:alert(1)>",
        "';alert(1);//",
    ]
    for payload in payloads:
        texto = f"Ana Silva: Ficou decidido que {payload} será testado."
        html = ata_para_html(extrair_ata(texto, data_reuniao=REF))
        assert payload not in html


def test_tamanho_acima_do_limite_recusado():
    with pytest.raises(EntradaInvalida):
        validar_transcricao("a" * (LIMITE_CARACTERES + 1))


def test_binario_e_vazio_recusados():
    with pytest.raises(EntradaInvalida):
        validar_transcricao("texto\x00binario")
    with pytest.raises(EntradaInvalida):
        validar_transcricao("   \n  ")
    with pytest.raises(EntradaInvalida):
        validar_transcricao(None)  # type: ignore[arg-type]


def test_controles_removidos_sem_quebrar():
    ata = extrair_ata("Ana Silva:\x01\x02 Ficou decidido que sim, o plano segue.", data_reuniao=REF)
    assert len(ata.decisoes) == 1


def test_nucleo_sem_import_de_rede():
    proibido = re.compile(
        r"^\s*(?:import|from)\s+(socket|urllib|http\.client|requests|httpx|aiohttp|ftplib|smtplib)\b",
        re.MULTILINE,
    )
    for arquivo in (RAIZ / "src").rglob("*.py"):
        assert not proibido.search(arquivo.read_text(encoding="utf-8")), arquivo


def test_demo_sem_api_de_rede_e_csp_fechada():
    app = (RAIZ / "docs" / "app.js").read_text(encoding="utf-8")
    assert not re.search(r"\b(fetch|XMLHttpRequest|WebSocket|EventSource|sendBeacon)\b", app)
    assert "innerHTML" not in app
    index = (RAIZ / "docs" / "index.html").read_text(encoding="utf-8")
    assert "connect-src 'none'" in index
    assert "frame-ancestors" not in index
