"""Elevação onda 12 (16/12/2026, piso A87/A88/A89): guarda de premissas.

- innerHTML dinâmico: nenhum arquivo de UI atribui innerHTML/outerHTML/
  document.write (dado externo nunca interpolado sem escape).
- Monolito de UI: nenhum arquivo de UI acima de 800 linhas.
- Frescor: N/A por superfície inexistente — sem dado de produção;
  fixtures rotuladas de teste, premissa travada abaixo.
"""

import pathlib
import re

RAIZ = pathlib.Path(__file__).resolve().parent.parent
DIRS = ["docs/app.js", "src"]


def _arquivos():
    out = []
    for d in DIRS:
        base = RAIZ / d
        if base.is_file():
            out.append(base)
        elif base.is_dir():
            out.extend(
                p
                for p in base.rglob("*")
                if p.is_file() and p.suffix in {".js", ".mjs", ".ts", ".html", ".py"}
            )
    return out


def test_sem_innerhtml_dinamico():
    padrao = re.compile(r"\.(innerHTML|outerHTML)\s*\+?=|document\.write\s*\(")
    for arquivo in _arquivos():
        codigo = arquivo.read_text(encoding="utf-8", errors="ignore")
        codigo = re.sub(r"/\*[\s\S]*?\*/", "", codigo)
        codigo = re.sub(r"^\s*//.*$", "", codigo, flags=re.M)
        assert not padrao.search(codigo), arquivo


def test_sem_monolito_ui():
    for arquivo in _arquivos():
        linhas = len(arquivo.read_text(encoding="utf-8", errors="ignore").splitlines())
        assert linhas <= 800, f"{arquivo}: {linhas} linhas"


def test_frescor_na_sem_dado_de_producao():
    # Premissa do N/A de frescor (A87): nenhum diretório de dados de
    # produção; se um dia entrar data/dados, este teste falha e o
    # mecanismo de frescor passa a ser obrigatório.
    for nome in ("data", "dados", "dataset", "datasets"):
        assert not (RAIZ / nome).exists(), nome


def test_prazo_dia_semana_delta_cinco():
    # Mutante morto (onda 12): delta módulo 5 erraria sábado dito na segunda.
    import datetime
    from ata_facil.prazos import resolver_prazo

    _, iso = resolver_prazo("até sábado", datetime.date(2026, 12, 14))
    assert iso == "2026-12-19"
