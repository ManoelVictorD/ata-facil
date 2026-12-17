"""Regressões da auditoria quíntupla de 13/12/2026 (P3/P4 + cético).

Cada teste prende uma correção: B1 desempenho, B2 trava de CI, I1
injeção de Markdown, I2 negação/pergunta, I3 paridade de datas da demo,
I4 leitura com teto e schema do avaliar, I5 conjunto embutido, I6
perdas silenciosas, I7/I8 workflows e supply-chain, e as melhorias
(overflow de prazo, bidi/C1/zero-width, título/data na borda).
"""

import io
import json
import re
import shutil
import subprocess
import time
from datetime import date
from pathlib import Path

import pytest

from ata_facil import ata_para_markdown, extrair_ata
from ata_facil.avaliacao import avaliar
from ata_facil.cli import _ler_com_teto, main
from ata_facil.prazos import resolver_prazo
from ata_facil.validacao import LIMITE_CARACTERES, EntradaInvalida, validar_transcricao

REF = date(2026, 12, 10)
RAIZ = Path(__file__).resolve().parents[1]


# B1 — desempenho dentro dos limites declarados
def test_b1_desempenho_muitos_participantes():
    nomes = [f"Pessoa{i} Silva{i}" for i in range(200)]
    linhas = ["Participantes: " + ", ".join(nomes)]
    for i in range(2000):
        linhas.append(
            f"{nomes[i % 200]}: {nomes[(i + 1) % 200]} vai enviar o relatório {i} até amanhã."
        )
    inicio = time.perf_counter()
    ata = extrair_ata("\n".join(linhas), data_reuniao=REF)
    duracao = time.perf_counter() - inicio
    assert len(ata.acoes) == 2000
    assert duracao < 2.0, f"extração levou {duracao:.2f}s (teto 2s)"


def test_b1_limite_de_participantes_com_aviso():
    nomes = [f"Pessoa{i} Silva{i}" for i in range(1100)]
    texto = "Participantes: " + ", ".join(nomes) + "\nAna Silva: Ficou decidido que sim."
    ata = extrair_ata(texto, data_reuniao=REF)
    assert len(ata.participantes) == 1000
    assert any("truncada" in aviso for aviso in ata.avisos)


# B2 — trava de script inline dispara de verdade
def test_b2_trava_grep_sem_matchers_conflitantes(tmp_path):
    ci = (RAIZ / ".github/workflows/ci.yml").read_text(encoding="utf-8")
    assert "grep -qP '<script(?![^>]*src=)'" in ci
    assert "grep -qE '<script" not in ci
    assert "fixture-inline" in ci  # auto-teste da trava no job
    inline = tmp_path / "inline.html"
    inline.write_text("<script>alert(1)</script>", encoding="utf-8")
    com_src = tmp_path / "src.html"
    com_src.write_text('<script src="app.js"></script>', encoding="utf-8")
    padrao = r"<script(?![^>]*src=)"
    assert subprocess.run(["grep", "-qP", padrao, str(inline)]).returncode == 0
    assert subprocess.run(["grep", "-qP", padrao, str(com_src)]).returncode == 1


# I1 — injeção de Markdown em todos os campos
def test_i1_markdown_escapa_todos_os_campos():
    texto = (
        "Participantes: ![tracker](https://evil.example/p.png), Ana Silva\n"
        "Ana Silva: Ficou decidido <img src=x onerror=alert(1)> testar "
        "[clique](javascript:alert(2)).\n"
        "Ana Silva: A pauta ![x](https://evil.example/q.png) está pendente."
    )
    ata = extrair_ata(
        texto,
        titulo="Reunião\n# Título injetado\n<script>alert(9)</script>",
        data_reuniao=REF,
    )
    md = ata_para_markdown(ata)
    assert "![tracker]" not in md
    assert "<script>" not in md
    assert "\\<img" in md  # escapado, não é HTML cru
    assert "[clique](javascript:" not in md
    assert "\n# Título injetado" not in md


# I2 — negação/pergunta não são decisão
@pytest.mark.parametrize(
    "frase",
    [
        "Não foi aprovado o orçamento.",
        "Não decidimos nada.",
        "Nunca acordamos esse desconto.",
        "O cliente perguntou se foi aprovado o contrato.",
        "Foi aprovado o orçamento?",
    ],
)
def test_i2_negacao_e_pergunta_viram_pendencia(frase):
    ata = extrair_ata(f"Ana Silva: {frase}", data_reuniao=REF)
    assert ata.decisoes == []
    assert len(ata.pendencias) == 1


def test_i2_decisao_de_nao_fazer_continua_decisao():
    ata = extrair_ata("Ana Silva: Decidimos não adotar a ferramenta cara.", data_reuniao=REF)
    assert len(ata.decisoes) == 1
    assert ata.pendencias == []


# I4 — leitura com teto e avaliar sem traceback
def test_i4_leitura_com_teto():
    class FluxoEspiao(io.StringIO):
        pedido = None

        def read(self, tamanho=-1):
            FluxoEspiao.pedido = tamanho
            return super().read(tamanho)

    texto = _ler_com_teto(FluxoEspiao("a" * (LIMITE_CARACTERES + 5000)))
    assert FluxoEspiao.pedido == LIMITE_CARACTERES + 1
    assert len(texto) == LIMITE_CARACTERES + 1
    with pytest.raises(EntradaInvalida):
        validar_transcricao(texto)


def test_i4_cli_arquivo_gigante_recusado(tmp_path):
    entrada = tmp_path / "grande.txt"
    entrada.write_text("Ana Silva: oi.\n" * 30000, encoding="utf-8")
    assert main(["gerar", str(entrada)]) == 2


@pytest.mark.parametrize(
    "conteudo",
    [
        "{json quebrado",
        '{"transcricao": "x"}',
        '[{"nome": "x"}]',
        '[{"transcricao": 123}]',
        '[{"transcricao": "Ana: oi.", "data_reuniao": "ontem"}]',
        '[{"transcricao": "Ana: oi.", "esperado": {"acoes": [{"responsavel": "Ana"}]}}]',
        '"só uma string"',
    ],
)
def test_i4_avaliar_schema_invalido_sem_traceback(tmp_path, capsys, conteudo):
    caminho = tmp_path / "avaliacao.json"
    caminho.write_text(conteudo, encoding="utf-8")
    assert main(["avaliar", str(caminho)]) == 2
    assert "Traceback" not in capsys.readouterr().err


# I5 — conjunto dourado embutido funciona fora do clone
def test_i5_avaliar_embutido(tmp_path, monkeypatch, capsys):
    monkeypatch.chdir(tmp_path)
    assert main(["avaliar"]) == 0
    assert "5/5" in capsys.readouterr().out
    ok, total, falhas = avaliar()
    assert (ok, total, falhas) == (5, 5, [])
    embutido = RAIZ / "src/ata_facil/avaliacao.json"
    exemplo = RAIZ / "examples/avaliacao.json"
    assert json.loads(embutido.read_text(encoding="utf-8")) == json.loads(
        exemplo.read_text(encoding="utf-8")
    )


# I6 — perdas silenciosas
def test_i6_acao_com_pendente_na_frase_continua_acao():
    texto = (
        "Participantes: Ana Silva\nAna Silva: Ana vai enviar o relatório até amanhã, está pendente."
    )
    ata = extrair_ata(texto, data_reuniao=REF)
    assert len(ata.acoes) == 1
    assert ata.acoes[0].responsavel == "Ana"
    assert ata.acoes[0].prazo_iso == "2026-12-11"
    assert ata.pendencias == []


def test_i6_dedup_respeita_prazo_diferente():
    texto = (
        "Ação: enviar relatório — responsável: Ana — prazo: 17/12/2026\n"
        "Ação: enviar relatório — responsável: Ana — prazo: 20/12/2026"
    )
    ata = extrair_ata(texto, data_reuniao=REF)
    assert [a.prazo_iso for a in ata.acoes] == ["2026-12-17", "2026-12-20"]


def test_i6_rotulos_informativos_sao_conteudo():
    texto = "Resumo: ficou decidido que o plano muda.\nNota: foi aprovado o orçamento."
    ata = extrair_ata(texto, data_reuniao=REF)
    assert len(ata.decisoes) == 2


@pytest.mark.parametrize(
    ("segmento", "iso"),
    [("20-12-2026", "2026-12-20"), ("sexta-feira", "2026-12-11")],
)
def test_i6_prazo_com_hifen(segmento, iso):
    texto = f"Ação: enviar relatório — responsável: Ana — prazo: {segmento}"
    ata = extrair_ata(texto, data_reuniao=REF)
    assert ata.acoes[0].descricao == "Enviar relatório"
    assert ata.acoes[0].prazo_iso == iso


# Melhorias — overflow, ano de 3 dígitos, invisíveis, título/data
def test_melhoria_overflow_de_prazo_nao_quebra():
    assert resolver_prazo("amanhã", date(9999, 12, 31)) == ("amanhã", "")
    assert resolver_prazo("em 999 dias", date(9999, 12, 31))[1] == ""
    assert resolver_prazo("20/12/999", REF)[1] == ""
    assert resolver_prazo("20-12-2026", REF)[1] == "2026-12-20"


def test_melhoria_bidi_c1_zero_width_removidos():
    texto = "Ana Silva: Ficou decidido que o plano\u202e segue\u0085 bem\u200b."
    ata = extrair_ata(texto, data_reuniao=REF)
    assert ata.decisoes[0].texto == "Ficou decidido que o plano segue bem"


def test_melhoria_titulo_e_data_validados_na_borda():
    with pytest.raises(EntradaInvalida):
        extrair_ata("Ana Silva: oi.", titulo=123)  # type: ignore[arg-type]
    with pytest.raises(EntradaInvalida):
        extrair_ata("Ana Silva: oi.", titulo="x" * 201)
    with pytest.raises(EntradaInvalida):
        extrair_ata("Ana Silva: oi.", data_reuniao="2026-12-10")  # type: ignore[arg-type]
    ata = extrair_ata("Ana Silva: oi.", titulo="Reunião\ncom quebra", data_reuniao=REF)
    assert ata.titulo == "Reunião com quebra"


# I7/I8 + gaps P1 — workflows e supply-chain
def test_i7_i8_workflows():
    wf = RAIZ / ".github/workflows"
    codeql = (wf / "codeql.yml").read_text(encoding="utf-8")
    assert "languages: python, javascript-typescript" in codeql
    ci = (wf / "ci.yml").read_text(encoding="utf-8")
    assert "semgrep==1.188.0" in ci
    assert "aquasecurity/setup-trivy@3fb12ec12f41e471780db15c232d5dd185dcb514" in ci
    assert "pip install --upgrade" not in ci
    assert not re.search(r"pip install (?!-)", ci.replace("sfw pip install --require-hashes", ""))
    assert "sfw pip install --require-hashes" in ci
    assert "--pin v0.5.1" in ci
    assert "issues: write" not in (wf / "zap.yml").read_text(encoding="utf-8")
    assert "pull-requests: write" not in (wf / "dependency-review.yml").read_text(encoding="utf-8")
    assert "ubuntu-latest" not in (wf / "uptime.yml").read_text(encoding="utf-8")
    assert (wf / "pre-commit.yml").is_file()
    assert (wf / "fuzz.yml").is_file()
    lock = (wf / "actions.lock").read_text(encoding="utf-8")
    for nome in ("pre-commit.yml", "fuzz.yml"):
        assert f"'.github/workflows/{nome}':" in lock
    assert "pre-commit/action@2c7b3805fd2a0fd8c1884dcaebf91fc102a13ecd" in lock
    assert "'aquasecurity/setup-trivy@v0.2.6'" not in lock
    dependabot = (RAIZ / ".github/dependabot.yml").read_text(encoding="utf-8")
    assert dependabot.count("default-days: 7") >= 2  # ecossistemas crescem (tools-qa)


# I3/I1/I2/I6 — paridade da demo JS (mesmo corpus, via Node)
@pytest.mark.skipif(shutil.which("node") is None, reason="node indisponível")
def test_demo_js_paridade(tmp_path):
    harness = tmp_path / "harness.js"
    harness.write_text(
        """
const fs = require("fs");
global.document = { getElementById: () => ({ addEventListener() {}, value: "" }) };
eval(fs.readFileSync(process.argv[2], "utf8") +
  "\\n;globalThis.__x={resolverPrazo,extrair,paraMarkdown,EXEMPLO};");
const { resolverPrazo, extrair, paraMarkdown, EXEMPLO } = globalThis.__x;
const ref = new Date(2026, 11, 10);
const out = {};
out.datas = ["10/13", "31 de fevereiro", "31/02/2026", "20/12/999", "20-12-2026", "17/12/2026"]
  .map((d) => resolverPrazo(d, ref));
out.overflow = resolverPrazo("amanhã", new Date(9999, 11, 31));
const cab = extrair("Data: 31/02/2026\\nParticipantes: Ana Silva\\n" +
  "Ana Silva: Ana vai enviar tudo até amanhã.", null);
out.cabecalhoInvalido = [cab.dataIso, cab.acoes[0].prazo];
const exemplo = extrair(EXEMPLO, null);
out.exemplo = [exemplo.decisoes.length, exemplo.acoes.length, exemplo.pendencias.length];
out.negacoes = ["Não foi aprovado o orçamento.", "Não decidimos nada.",
  "Nunca acordamos esse desconto.", "O cliente perguntou se foi aprovado o contrato.",
  "Decidimos não adotar a ferramenta."].map((f) => {
    const a = extrair("Ana Silva: " + f, ref);
    return [a.decisoes.length, a.pendencias.length];
  });
const rotulos = extrair("Resumo: ficou decidido que o plano muda.\\n" +
  "Ação: enviar relatório — responsável: Ana — prazo: sexta-feira\\n" +
  "Ação: enviar relatório — responsável: Ana — prazo: 20-12-2026", ref);
out.rotulos = [rotulos.decisoes.length, rotulos.acoes.map((a) => a.prazo)];
const pend = extrair("Participantes: Ana Silva\\n" +
  "Ana Silva: Ana vai enviar o relatório até amanhã, está pendente.", ref);
out.acaoPendente = [pend.acoes.length, pend.pendencias.length, pend.acoes[0].prazo];
out.md = paraMarkdown({ titulo: "T\\n# Injetado\\n<script>alert(9)</script>",
  dataIso: "2026-12-10", participantes: ["![tracker](https://evil.example/p.png)"],
  pauta: [], decisoes: ["<img onerror=alert(1)>"], acoes: [], pendencias: [] });
const nomes = Array.from({ length: 1000 }, (_, i) => `Pessoa${i} Silva${i}`);
const linhas = ["Participantes: " + nomes.join(", ")];
for (let i = 0; i < 1000; i++) {
  linhas.push(`${nomes[i]}: ${nomes[(i + 1) % 1000]} vai enviar item ${i} até amanhã.`);
}
const t0 = Date.now();
out.perfAcoes = extrair(linhas.join("\\n"), ref).acoes.length;
out.perfMs = Date.now() - t0;
console.log(JSON.stringify(out));
""",
        encoding="utf-8",
    )
    resultado = subprocess.run(
        ["node", str(harness), str(RAIZ / "docs/app.js")],
        capture_output=True,
        text=True,
        timeout=60,
    )
    assert resultado.returncode == 0, resultado.stderr
    dados = json.loads(resultado.stdout)
    assert dados["datas"] == ["", "", "", "", "2026-12-20", "2026-12-17"]
    assert dados["overflow"] == ""
    assert dados["cabecalhoInvalido"] == ["", "amanhã"]
    assert dados["exemplo"] == [3, 4, 2]
    assert dados["negacoes"] == [[0, 1], [0, 1], [0, 1], [0, 1], [1, 0]]
    assert dados["rotulos"] == [1, ["2026-12-11", "2026-12-20"]]
    assert dados["acaoPendente"] == [1, 0, "2026-12-11"]
    assert "![tracker]" not in dados["md"]
    assert "<script>" not in dados["md"]
    assert "\n# Injetado" not in dados["md"]
    assert dados["perfAcoes"] == 1000
    assert dados["perfMs"] < 2000
