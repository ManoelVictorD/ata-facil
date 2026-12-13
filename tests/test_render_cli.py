"""Renderização (Markdown/HTML escapado) e CLI de ponta a ponta."""

import json
from datetime import date
from pathlib import Path

from ata_facil import ata_para_html, ata_para_markdown, extrair_ata
from ata_facil.cli import main

REF = date(2026, 12, 10)
TEXTO = (
    "Participantes: Ana Silva\n"
    "Ana Silva: Ficou decidido que o relatório sai.\n"
    "Ana Silva: Ana vai enviar o relatório até 17/12/2026.\n"
)


def test_markdown_estrutura():
    md = ata_para_markdown(extrair_ata(TEXTO, data_reuniao=REF))
    assert "# Ata de reunião" in md
    assert "## Decisões" in md
    assert "| Enviar o relatório | Ana | 17/12/2026 |" in md
    assert "Nenhum dado saiu da máquina" in md


def test_html_escapa_xss_da_transcricao():
    malicioso = (
        "Participantes: Ana Silva\n"
        "Ana Silva: Ficou decidido <script>alert(1)</script> testar.\n"
        "Ana Silva: Ação: <img src=x onerror=alert(2)> revisar — responsável: Ana Silva\n"
    )
    html = ata_para_html(extrair_ata(malicioso, data_reuniao=REF))
    assert "<script>alert(1)</script>" not in html
    assert "onerror=alert(2)>" not in html
    assert "&lt;script&gt;" in html
    assert "default-src 'none'" in html


def test_markdown_neutraliza_tabela():
    texto = "Ação: revisar a|b da planilha — responsável: Ana Silva — prazo: 20/12/2026"
    md = ata_para_markdown(extrair_ata(texto, data_reuniao=REF))
    assert "a\\|b" in md


def test_cli_gerar_arquivo(tmp_path, capsys):
    entrada = tmp_path / "reuniao.txt"
    entrada.write_text(TEXTO, encoding="utf-8")
    saida = tmp_path / "ata.md"
    assert main(["gerar", str(entrada), "--data", "2026-12-10", "-o", str(saida)]) == 0
    assert "## Itens de ação" in saida.read_text(encoding="utf-8")


def test_cli_json_stdout(tmp_path, capsys):
    entrada = tmp_path / "reuniao.txt"
    entrada.write_text(TEXTO, encoding="utf-8")
    assert main(["gerar", str(entrada), "--formato", "json"]) == 0
    dados = json.loads(capsys.readouterr().out)
    assert dados["participantes"] == ["Ana Silva"]
    assert dados["acoes"][0]["prazo_iso"] == "2026-12-17"


def test_cli_avaliar(capsys):
    caminho = Path(__file__).resolve().parents[1] / "examples" / "avaliacao.json"
    assert main(["avaliar", str(caminho)]) == 0
    assert "5/5" in capsys.readouterr().out


def test_cli_arquivo_inexistente(tmp_path):
    assert main(["gerar", str(tmp_path / "nada.txt")]) == 2


def test_cli_extensao_recusada(tmp_path):
    entrada = tmp_path / "reuniao.exe"
    entrada.write_text(TEXTO, encoding="utf-8")
    assert main(["gerar", str(entrada)]) == 2
