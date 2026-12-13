"""Profundidade (auditoria frente 4/4): bordas de prazos/validação/render/
CLI/avaliação que a suíte original não cobria — limites exatos, ano
bissexto, códigos de saída e schema do conjunto dourado.
"""

import json
from datetime import date, datetime

import pytest

from ata_facil.avaliacao import avaliar
from ata_facil.cli import main
from ata_facil.extracao import extrair_ata
from ata_facil.modelos import Ata, ItemAcao, ItemExtraido
from ata_facil.prazos import resolver_prazo, sem_acento
from ata_facil.render import ata_para_html, ata_para_markdown
from ata_facil.validacao import (
    LIMITE_CARACTERES,
    LIMITE_LINHAS,
    LIMITE_TITULO,
    EntradaInvalida,
    remover_invisiveis,
    validar_titulo,
    validar_transcricao,
)

REF = date(2026, 12, 10)  # quinta-feira

# ----------------------------------------------------------------- prazos


@pytest.mark.parametrize(
    ("texto", "ref", "iso"),
    [
        ("29/02/2028", REF, "2028-02-29"),  # bissexto existe
        ("29/02/2026", REF, ""),  # 2026 não é bissexto: não inventa
        ("31/04/2027", REF, ""),
        ("20/13/2026", REF, ""),
        ("00/12/2026", REF, ""),
        ("20/12/999", REF, ""),  # ano de 3 dígitos não vira ano 999
        ("5 de março de 2027", REF, "2027-03-05"),
        ("5 DE MARÇO", REF, "2027-03-05"),  # caixa + já passou: ano seguinte
        ("sábado", REF, "2026-12-12"),
        ("domingo", REF, "2026-12-13"),
        ("segunda-feira", REF, "2026-12-14"),
        ("semana que vem", REF, "2026-12-17"),
        ("final do mês", REF, "2026-12-31"),
        ("fim do mês", date(2028, 2, 10), "2028-02-29"),
        ("fim do mês", date(2026, 2, 10), "2026-02-28"),
        ("em 1 dia", REF, "2026-12-11"),
        ("em 0 dias", REF, "2026-12-10"),
        ("em 999 dias", REF, "2029-09-04"),
        ("amanhã", date(2026, 12, 31), "2027-01-01"),
        ("10/12", REF, "2026-12-10"),  # hoje não pula para o ano seguinte
        ("09/12", REF, "2027-12-09"),  # ontem dito hoje: ano seguinte
        ("quando der", REF, ""),
        ("20/12", None, ""),  # sem ano e sem referência: não inventa
        ("20 de dezembro de 2026", None, "2026-12-20"),
    ],
)
def test_prazos_bordas(texto, ref, iso):
    _, resolvido = resolver_prazo(texto, ref)
    assert resolvido == iso


def test_sem_acento():
    assert sem_acento("Decisão ÀÉÎÕÜ") == "decisao aeiou"
    assert sem_acento("") == ""


# -------------------------------------------------------------- validação


def test_transcricao_no_limite_exato_e_acima():
    assert validar_transcricao("a" * LIMITE_CARACTERES)
    with pytest.raises(EntradaInvalida):
        validar_transcricao("a" * (LIMITE_CARACTERES + 1))


def test_transcricao_limite_de_linhas():
    ok = "\n".join(["linha"] * LIMITE_LINHAS)
    assert validar_transcricao(ok)
    with pytest.raises(EntradaInvalida):
        validar_transcricao(ok + "\nlinha")


@pytest.mark.parametrize("entrada", [None, 42, b"texto", ["linha"], {"a": 1}])
def test_transcricao_tipo_errado(entrada):
    with pytest.raises(EntradaInvalida):
        validar_transcricao(entrada)


def test_transcricao_so_invisiveis_e_vazia():
    with pytest.raises(EntradaInvalida):
        validar_transcricao("\u200b\u202e\ufeff  \n ")


def test_remover_invisiveis_preserva_tab_e_quebras():
    assert remover_invisiveis("a\tb\nc\rd") == "a\tb\nc\rd"
    assert remover_invisiveis("a\x00b\x07c\x7fd") == "abcd"


def test_titulo_bordas():
    assert validar_titulo(None) == ""
    assert validar_titulo("  Reunião\n  semanal\t") == "Reunião semanal"
    assert validar_titulo("x" * LIMITE_TITULO) == "x" * LIMITE_TITULO
    with pytest.raises(EntradaInvalida):
        validar_titulo("x" * (LIMITE_TITULO + 1))
    with pytest.raises(EntradaInvalida):
        validar_titulo(42)


# ----------------------------------------------------------------- render


def test_render_ata_vazia_tem_placeholders_honestos():
    md = ata_para_markdown(Ata())
    assert "(não identificados)" in md
    assert "(sem pauta registrada)" in md
    assert "(nenhuma decisão registrada)" in md
    assert "(nenhum item de ação registrado)" in md
    assert "(nenhuma pendência registrada)" in md
    html = ata_para_html(Ata())
    assert "(não identificados)" in html
    assert "Content-Security-Policy" in html
    assert "frame-ancestors" not in html


def test_render_prazo_texto_quando_sem_iso_e_a_definir():
    ata = Ata(
        acoes=[
            ItemAcao(descricao="Enviar", prazo_texto="quando der"),
            ItemAcao(descricao="Ligar"),
        ]
    )
    md = ata_para_markdown(ata)
    assert "quando der" in md
    assert "a definir" in md


def test_render_data_iso_vira_br_e_data_estranha_nao_quebra():
    assert "10/12/2026" in ata_para_markdown(Ata(data_iso="2026-12-10"))
    assert "dezembro" in ata_para_markdown(Ata(data_iso="dezembro"))


def test_para_dict_serializavel():
    ata = Ata(
        participantes=["Ana"],
        pauta=[ItemExtraido("Orçamento", 3)],
        acoes=[ItemAcao(descricao="Enviar", responsavel="Ana")],
    )
    dados = json.loads(json.dumps(ata.para_dict(), ensure_ascii=False))
    assert dados["participantes"] == ["Ana"]
    assert dados["pauta"][0] == {"texto": "Orçamento", "linha": 3}
    assert dados["acoes"][0]["responsavel"] == "Ana"


# --------------------------------------------------------------- extração


def test_extracao_datetime_vira_data_e_tipo_errado_recusado():
    ata = extrair_ata("Ana: decidimos adotar o plano.", data_reuniao=datetime(2026, 12, 10, 15, 30))
    assert ata.data_iso == "2026-12-10"
    with pytest.raises(EntradaInvalida):
        extrair_ata("Ana: decidimos adotar o plano.", data_reuniao="2026-12-10")


def test_extracao_titulo_do_cabecalho_e_precedencia():
    texto = "Título: Reunião de orçamento\nAna: decidimos adotar o plano."
    assert extrair_ata(texto).titulo == "Reunião de orçamento"
    assert extrair_ata(texto, titulo="Outro").titulo == "Outro"


def test_extracao_data_invalida_no_cabecalho_nao_inventa():
    ata = extrair_ata("Data: 31/02/2026\nAna: decidimos adotar o plano.")
    assert ata.data_iso == ""


def test_extracao_avisos_quando_nada_reconhecido():
    ata = extrair_ata("Conversa solta sobre o tempo e o café da manhã.")
    assert any("participante" in a for a in ata.avisos)
    assert any("decisão" in a for a in ata.avisos)


def test_extracao_dedup_ignora_acento_e_caixa():
    texto = "Ana: decidimos adotar o plano novo.\nBruno: DECIDIMOS ADOTAR O PLANO NOVO."
    ata = extrair_ata(texto)
    assert len(ata.decisoes) == 1


# -------------------------------------------------------------------- CLI

TRANSCRICAO = (
    "Participantes: Ana, Bruno\n"
    "Ana: decidimos adotar o plano novo.\n"
    "Bruno: eu vou enviar o relatório até amanhã."
)


def test_cli_stdin_markdown(monkeypatch, capsys):
    import io
    import sys

    monkeypatch.setattr(sys, "stdin", io.StringIO(TRANSCRICAO))
    assert main(["gerar", "--data", "2026-12-10"]) == 0
    saida = capsys.readouterr().out
    assert "adotar o plano" in saida


def test_cli_formato_html_e_saida_em_arquivo(tmp_path, capsys):
    entrada = tmp_path / "reuniao.MD"  # extensão maiúscula é aceita
    entrada.write_text(TRANSCRICAO, encoding="utf-8")
    saida = tmp_path / "ata.html"
    codigo = main(
        ["gerar", str(entrada), "--formato", "html", "--data", "2026-12-10", "-o", str(saida)]
    )
    assert codigo == 0
    html = saida.read_text(encoding="utf-8")
    assert "<!DOCTYPE html>" in html
    assert "adotar o plano" in html
    assert "revise antes de compartilhar" in capsys.readouterr().out


def test_cli_data_invalida_e_erro_de_uso(tmp_path):
    entrada = tmp_path / "reuniao.txt"
    entrada.write_text(TRANSCRICAO, encoding="utf-8")
    with pytest.raises(SystemExit) as exc:
        main(["gerar", str(entrada), "--data", "10/12/2026"])
    assert exc.value.code == 2


def test_cli_utf8_invalido_retorna_2_sem_traceback(tmp_path, capsys):
    entrada = tmp_path / "reuniao.txt"
    entrada.write_bytes(b"Ana: decis\xe3o tomada \xff\xfe")
    assert main(["gerar", str(entrada)]) == 2
    assert "Erro:" in capsys.readouterr().err


def test_cli_avaliar_arquivo_inexistente_retorna_2(tmp_path, capsys):
    assert main(["avaliar", str(tmp_path / "nada.json")]) == 2
    assert "não encontrado" in capsys.readouterr().err


def test_cli_avaliar_caso_que_falha_retorna_3(tmp_path, capsys):
    conjunto = tmp_path / "casos.json"
    conjunto.write_text(
        json.dumps(
            [
                {
                    "nome": "impossivel",
                    "transcricao": "Ana: conversa solta sobre o café.",
                    "esperado": {"decisoes_contem": ["adotar o plano"]},
                }
            ]
        ),
        encoding="utf-8",
    )
    assert main(["avaliar", str(conjunto)]) == 3
    capturado = capsys.readouterr()
    assert "FALHA:" in capturado.err
    assert "0/1" in capturado.out


# -------------------------------------------------------------- avaliação


@pytest.mark.parametrize(
    "conteudo",
    [
        "[]",
        "{}",
        '"texto"',
        "[42]",
        '[{"transcricao": ""}]',
        '[{"transcricao": "Ana: oi.", "nome": 42}]',
        '[{"transcricao": "Ana: oi.", "data_reuniao": "ontem"}]',
        '[{"transcricao": "Ana: oi.", "data_reuniao": 20261210}]',
        '[{"transcricao": "Ana: oi.", "esperado": []}]',
        '[{"transcricao": "Ana: oi.", "esperado": {"decisoes_contem": "x"}}]',
        '[{"transcricao": "Ana: oi.", "esperado": {"decisoes_contem": [1]}}]',
        '[{"transcricao": "Ana: oi.", "esperado": {"acoes": [{}]}}]',
        '[{"transcricao": "Ana: oi.", "esperado":'
        ' {"acoes": [{"descricao_contem": "x", "prazo_iso": 1}]}}]',
        "não é json",
    ],
)
def test_avaliar_schema_invalido(tmp_path, conteudo):
    conjunto = tmp_path / "casos.json"
    conjunto.write_text(conteudo, encoding="utf-8")
    with pytest.raises(EntradaInvalida):
        avaliar(conjunto)


def test_avaliar_acima_do_teto(tmp_path):
    conjunto = tmp_path / "casos.json"
    conjunto.write_text("[" + " " * 1_000_001 + "]", encoding="utf-8")
    with pytest.raises(EntradaInvalida):
        avaliar(conjunto)


def test_avaliar_caso_minimo_aprova_e_conta():
    import tempfile
    from pathlib import Path

    with tempfile.TemporaryDirectory() as tmp:
        conjunto = Path(tmp) / "casos.json"
        conjunto.write_text(
            json.dumps(
                [
                    {
                        "nome": "ok",
                        "transcricao": "Ana: decidimos adotar o plano.",
                        "esperado": {
                            "decisoes_contem": ["adotar o plano"],
                            "participantes_contem": ["Ana"],
                        },
                    },
                    {
                        "nome": "falha",
                        "transcricao": "Ana: conversa solta.",
                        "esperado": {"decisoes_contem": ["adotar o plano"]},
                    },
                ]
            ),
            encoding="utf-8",
        )
        ok, total, falhas = avaliar(conjunto)
    assert (ok, total) == (1, 2)
    assert len(falhas) == 1
    assert falhas[0].startswith("falha:")
