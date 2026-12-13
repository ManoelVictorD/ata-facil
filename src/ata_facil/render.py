"""Exportação da ata: Markdown e HTML autossuficiente (imprimir = PDF).

Todo texto vindo da transcrição é escapado no HTML (html.escape) e, no
Markdown, TODOS os campos (título, participantes, pauta, decisões,
pendências e células da tabela) passam por _md: quebras de linha são
achatadas e os caracteres de controle de Markdown/HTML são escapados,
para a transcrição não forjar estrutura, link nem imagem externa
(tracker) na ata exportada. A transcrição é dado, nunca marcação.
"""

from __future__ import annotations

import html
import re

from .modelos import Ata


def _data_br(iso: str) -> str:
    partes = iso.split("-")
    if len(partes) == 3:
        return f"{partes[2]}/{partes[1]}/{partes[0]}"
    return iso


def _prazo_exibicao(acao) -> str:
    if acao.prazo_iso:
        return _data_br(acao.prazo_iso)
    return acao.prazo_texto or "a definir"


def _md(texto: str) -> str:
    # Uma linha só (sem injeção de título/estrutura) e controle escapado:
    # sem imagem ![tracker](...), sem link, sem HTML cru no .md exportado.
    plano = re.sub(r"\s*\n\s*", " ", str(texto))
    return re.sub(r"([\\`*_{}[\]()#+\-.!|<>~])", r"\\\1", plano)


def ata_para_markdown(ata: Ata) -> str:
    linhas = [f"# {_md(ata.titulo)}", ""]
    if ata.data_iso:
        linhas += [f"**Data:** {_md(_data_br(ata.data_iso))}", ""]
    linhas += ["## Participantes", ""]
    linhas += [f"- {_md(p)}" for p in ata.participantes] or ["- (não identificados)"]
    linhas += ["", "## Pauta", ""]
    linhas += [f"- {_md(i.texto)}" for i in ata.pauta] or ["- (sem pauta registrada)"]
    linhas += ["", "## Decisões", ""]
    linhas += [f"- {_md(i.texto)}" for i in ata.decisoes] or ["- (nenhuma decisão registrada)"]
    linhas += ["", "## Itens de ação", ""]
    if ata.acoes:
        linhas += ["| Ação | Responsável | Prazo |", "| --- | --- | --- |"]
        for acao in ata.acoes:
            linhas.append(
                f"| {_md(acao.descricao)} | {_md(acao.responsavel or 'a definir')} "
                f"| {_md(_prazo_exibicao(acao))} |"
            )
    else:
        linhas.append("- (nenhum item de ação registrado)")
    linhas += ["", "## Pendências", ""]
    linhas += [f"- {_md(i.texto)}" for i in ata.pendencias] or ["- (nenhuma pendência registrada)"]
    linhas += [
        "",
        "---",
        "",
        "_Ata gerada localmente pelo Ata Fácil a partir da transcrição, "
        "com revisão humana antes da exportação. Nenhum dado saiu da máquina._",
        "",
    ]
    return "\n".join(linhas)


def ata_para_html(ata: Ata) -> str:
    e = html.escape
    participantes = "".join(f"<li>{e(p)}</li>" for p in ata.participantes) or (
        "<li>(não identificados)</li>"
    )
    pauta = "".join(f"<li>{e(i.texto)}</li>" for i in ata.pauta) or (
        "<li>(sem pauta registrada)</li>"
    )
    decisoes = "".join(f"<li>{e(i.texto)}</li>" for i in ata.decisoes) or (
        "<li>(nenhuma decisão registrada)</li>"
    )
    pendencias = "".join(f"<li>{e(i.texto)}</li>" for i in ata.pendencias) or (
        "<li>(nenhuma pendência registrada)</li>"
    )
    if ata.acoes:
        linhas_acoes = "".join(
            "<tr>"
            f"<td>{e(a.descricao)}</td>"
            f"<td>{e(a.responsavel or 'a definir')}</td>"
            f"<td>{e(_prazo_exibicao(a))}</td>"
            "</tr>"
            for a in ata.acoes
        )
        acoes = (
            "<table><thead><tr><th>Ação</th><th>Responsável</th>"
            f"<th>Prazo</th></tr></thead><tbody>{linhas_acoes}</tbody></table>"
        )
    else:
        acoes = "<p>(nenhum item de ação registrado)</p>"
    data = f"<p><strong>Data:</strong> {e(_data_br(ata.data_iso))}</p>" if ata.data_iso else ""
    return f"""<!DOCTYPE html>
<html lang="pt-BR">
<head>
<meta charset="utf-8">
<title>{e(ata.titulo)}</title>
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'">
<style>
body {{ font-family: Georgia, serif; color: #2e1b12; background: #f3e9d7;
  max-width: 820px; margin: 2rem auto; padding: 0 1.2rem; line-height: 1.55; }}
h1 {{ color: #6b1229; border-bottom: 3px solid #6b1229; padding-bottom: .4rem; }}
h2 {{ color: #6b1229; margin-top: 1.6rem; }}
table {{ border-collapse: collapse; width: 100%; background: #fffaf0; }}
th, td {{ border: 1px solid #cbb894; padding: .5rem .7rem; text-align: left; }}
th {{ background: #6b1229; color: #f3e9d7; }}
footer {{ margin-top: 2rem; font-size: .85rem; color: #5a4232; }}
@media print {{ body {{ background: #fff; }} }}
</style>
</head>
<body>
<h1>{e(ata.titulo)}</h1>
{data}
<h2>Participantes</h2><ul>{participantes}</ul>
<h2>Pauta</h2><ul>{pauta}</ul>
<h2>Decisões</h2><ul>{decisoes}</ul>
<h2>Itens de ação</h2>{acoes}
<h2>Pendências</h2><ul>{pendencias}</ul>
<footer>Ata gerada localmente pelo Ata Fácil, com revisão humana antes da
exportação. Nenhum dado saiu da máquina. Para PDF: imprimir esta página
(Ctrl+P) e escolher “Salvar como PDF”.</footer>
</body>
</html>
"""
