#!/usr/bin/env python3
"""mutation_check.py — elevação onda 12 (16/12/2026, piso A83): mutação
dirigida nos módulos críticos. Cada mutant nomeado é aplicado numa cópia
temporária do repo e a suíte alvo tem que matá-lo (falhar). Mutant vivo
= teste fraco = exit 1. Break = 100% dos mutantes dirigidos mortos;
ampliar a lista é a próxima subida do ratchet (meta na matriz)."""

import os
import pathlib
import shutil
import subprocess
import sys
import tempfile

RAIZ = pathlib.Path(__file__).resolve().parent.parent
CONFIG = {
    "thresholds": {"break": 100},
    "mutants": [
        [
            "src/ata_facil/prazos.py",
            "return original, _somar(referencia, 1)",
            "return original, _somar(referencia, 10)",
            "amanhã vira daqui a 10 dias",
        ],
        [
            "src/ata_facil/prazos.py",
            "delta = (alvo - referencia.weekday()) % 7",
            "delta = (alvo - referencia.weekday()) % 5",
            "dia da semana calculado módulo 5",
        ],
        [
            "src/ata_facil/prazos.py",
            "ano = int(ano_bruto) + (2000 if len(ano_bruto) == 2 else 0)",
            "ano = int(ano_bruto) + (1900 if len(ano_bruto) == 2 else 0)",
            "ano de 2 dígitos vira século passado",
        ],
    ],
    "test_args": ["tests/test_prazos.py", "tests/test_elevacao_guard.py"],
    "pythonpath": "src",
}


def main():
    vivos = 0
    for arquivo, original, mutado, descricao in CONFIG["mutants"]:
        with tempfile.TemporaryDirectory(prefix="onda12-mut-") as tmp:
            destino = pathlib.Path(tmp) / "repo"
            shutil.copytree(
                RAIZ,
                destino,
                ignore=shutil.ignore_patterns(
                    ".git",
                    "__pycache__",
                    ".venv",
                    "coverage",
                    "node_modules",
                    ".pytest_cache",
                    ".coverage",
                ),
            )
            alvo = destino / arquivo
            fonte = alvo.read_text(encoding="utf-8")
            if original not in fonte:
                print(
                    f"ERRO: trecho do mutant não encontrado em {arquivo}: {original}",
                    file=sys.stderr,
                )
                return 2
            alvo.write_text(fonte.replace(original, mutado, 1), encoding="utf-8")
            env = dict(os.environ)
            if CONFIG.get("pythonpath"):
                env["PYTHONPATH"] = str(destino / CONFIG["pythonpath"])
            proc = subprocess.run(  # noqa: S603 — comando fixo, sem entrada externa
                [sys.executable, "-m", "pytest", *CONFIG["test_args"], "-q"],
                cwd=destino,
                env=env,
                capture_output=True,
                text=True,
                timeout=300,
            )
            morto = proc.returncode != 0
            print(f"{'MORTO' if morto else 'VIVO '} — {descricao}")
            if not morto:
                vivos += 1
    total = len(CONFIG["mutants"])
    score = (total - vivos) / total * 100
    print(f"mutation score dirigido: {score:.1f}% (break {CONFIG['thresholds']['break']}%)")
    if score < CONFIG["thresholds"]["break"]:
        print(f"FALHA: {vivos} mutant(s) vivo(s).", file=sys.stderr)
        return 1
    print(f"OK: {total}/{total} mutantes mortos.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
