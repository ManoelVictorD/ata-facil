"""Regressões da auditoria quíntupla de 14/12/2026 (frente 1, bloco A).

A39: o frame-buster não pode lançar SecurityError em iframe sandboxed
(console silencioso) e o job de console tem que ler o console real via
CDP (scripts/console-check.mjs), não só grep estático.
"""

import shutil
import subprocess
from pathlib import Path

import pytest

RAIZ = Path(__file__).resolve().parents[1]


@pytest.mark.skipif(shutil.which("node") is None, reason="node indisponível")
def test_frame_buster_sandboxed_nao_lanca(tmp_path):
    harness = tmp_path / "harness.js"
    harness.write_text(
        """
const fs = require("fs");
const codigo = fs.readFileSync(process.argv[2], "utf8");
// Iframe sandboxed sem allow-top-navigation: escrever em top.location lança.
const self = { location: { href: "https://exemplo.invalid/ata-facil/" } };
const top = {};
Object.defineProperty(top, "location", {
  get() { return { href: "https://exemplo.invalid/" }; },
  set() { throw new Error("SecurityError: sandboxed"); },
});
global.window = { top, self };
eval(codigo); // não pode lançar (A39: console silencioso)
console.log("OK");
""",
        encoding="utf-8",
    )
    resultado = subprocess.run(
        ["node", str(harness), str(RAIZ / "docs/frame-buster.js")],
        capture_output=True,
        text=True,
        timeout=30,
    )
    assert resultado.returncode == 0, resultado.stderr
    assert "OK" in resultado.stdout


def test_console_check_real_ligado_no_ci():
    script = RAIZ / "scripts/console-check.mjs"
    assert script.is_file()
    texto = script.read_text(encoding="utf-8")
    # Leitura real via CDP: console API, exceções e domínio Log.
    for marcador in (
        "Runtime.consoleAPICalled",
        "Runtime.exceptionThrown",
        "Log.entryAdded",
        "Page.navigate",
    ):
        assert marcador in texto
    ci = (RAIZ / ".github/workflows/ci.yml").read_text(encoding="utf-8")
    assert "node scripts/console-check.mjs --url http://127.0.0.1:4173/" in ci
    assert "--directory docs" in ci
    # uses: novo exige entrada correspondente no actions.lock.
    lock = (RAIZ / ".github/workflows/actions.lock").read_text(encoding="utf-8")
    assert "actions/setup-node@8fccf151e3ba8038c300f83b40c8fd1e94f9c5ce" in ci
    assert lock.count("actions/setup-node@8fccf151e3ba8038c300f83b40c8fd1e94f9c5ce") == 2


def test_extracao_no_teto_de_entrada_sem_explosao_de_tempo():
    """Needs_validation 14/12: transcrição adversarial perto do teto de
    200k caracteres extrai em tempo linear (medido local: ~0,4 s)."""
    import time

    from ata_facil import extrair_ata

    linhas = [
        "Participantes: " + ", ".join(f"Pessoa{i} Silva{i}" for i in range(200))
    ]
    i = 0
    while sum(len(linha) + 1 for linha in linhas) < 195_000:
        linhas.append(
            f"Pessoa{i % 200} Silva{i % 200}: ficou decidido que "
            f"Pessoa{(i + 1) % 200} Silva{(i + 1) % 200} vai enviar o "
            f"relatório {i} até amanhã, está pendente aguardando revisão."
        )
        i += 1
    texto = "\n".join(linhas)[:200_000]
    inicio = time.perf_counter()
    ata = extrair_ata(texto)
    duracao = time.perf_counter() - inicio
    assert ata.pendencias  # extraiu de verdade, não retornou vazio
    assert duracao < 5.0, f"extração no teto levou {duracao:.2f}s"
