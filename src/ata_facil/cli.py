"""CLI do Ata Fácil: texto da reunião -> ata revisável, 100% local."""

from __future__ import annotations

import argparse
import json
import sys
from datetime import date
from pathlib import Path
from typing import TextIO

from .avaliacao import avaliar
from .extracao import extrair_ata
from .render import ata_para_html, ata_para_markdown
from .validacao import LIMITE_CARACTERES, EntradaInvalida


def _data(valor: str) -> date:
    try:
        return date.fromisoformat(valor)
    except ValueError:
        raise argparse.ArgumentTypeError(f"data inválida: {valor!r} (use AAAA-MM-DD)") from None


def _ler_com_teto(fluxo: TextIO) -> str:
    """Lê no máximo LIMITE+1 caracteres: arquivo gigante é recusado pelo
    limite sem antes ocupar a memória inteira (o +1 prova o excesso)."""
    return fluxo.read(LIMITE_CARACTERES + 1)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="ata-facil",
        description=(
            "Gera ata de reunião a partir da transcrição colada, sem nuvem: "
            "decisões, itens de ação com responsável e prazo, participantes, "
            "pauta e pendências — tudo na sua máquina."
        ),
    )
    sub = parser.add_subparsers(dest="comando", required=True)

    gerar = sub.add_parser("gerar", help="gerar a ata de uma transcrição")
    gerar.add_argument("arquivo", nargs="?", help="arquivo .txt/.md (omitir = ler do stdin)")
    gerar.add_argument("--titulo", default="", help="título da reunião")
    gerar.add_argument("--data", type=_data, default=None, help="data da reunião (AAAA-MM-DD)")
    gerar.add_argument("--formato", choices=["markdown", "html", "json"], default="markdown")
    gerar.add_argument("-o", "--saida", default="", help="arquivo de saída (omitir = stdout)")

    avaliar_cmd = sub.add_parser("avaliar", help="rodar o conjunto dourado de avaliação")
    avaliar_cmd.add_argument(
        "arquivo",
        nargs="?",
        default=None,
        help="caminho do conjunto dourado (omitir = conjunto embutido no pacote)",
    )

    args = parser.parse_args(argv)
    try:
        if args.comando == "avaliar":
            caminho = Path(args.arquivo) if args.arquivo else None
            if caminho is not None and not caminho.is_file():
                print(f"Erro: conjunto dourado não encontrado: {caminho}", file=sys.stderr)
                return 2
            ok, total, falhas = avaliar(caminho)
            for falha in falhas:
                print(f"FALHA: {falha}", file=sys.stderr)
            print(f"Avaliação: {ok}/{total} casos do conjunto dourado aprovados.")
            return 0 if ok == total else 3

        if args.arquivo:
            caminho = Path(args.arquivo)
            if caminho.suffix.lower() not in (".txt", ".md", ".markdown"):
                print("Erro: use arquivo .txt ou .md com a transcrição.", file=sys.stderr)
                return 2
            with caminho.open(encoding="utf-8", errors="strict") as arquivo:
                texto = _ler_com_teto(arquivo)
        else:
            texto = _ler_com_teto(sys.stdin)
        ata = extrair_ata(texto, titulo=args.titulo, data_reuniao=args.data)
        if args.formato == "html":
            saida = ata_para_html(ata)
        elif args.formato == "json":
            saida = json.dumps(ata.para_dict(), ensure_ascii=False, indent=2)
        else:
            saida = ata_para_markdown(ata)
        for aviso in ata.avisos:
            print(f"Aviso: {aviso}", file=sys.stderr)
        if args.saida:
            Path(args.saida).write_text(saida, encoding="utf-8")
            print(f"Ata escrita em {args.saida} — revise antes de compartilhar.")
        else:
            print(saida)
        return 0
    except EntradaInvalida as erro:
        print(f"Erro: {erro}", file=sys.stderr)
        return 2
    except (OSError, UnicodeDecodeError):
        print(
            "Erro: não foi possível ler ou escrever o arquivo (caminho ou codificação).",
            file=sys.stderr,
        )
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
