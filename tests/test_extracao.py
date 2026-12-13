"""Extração: decisões, ações, responsáveis, prazos, pauta, pendências."""

from datetime import date
from pathlib import Path

from ata_facil import extrair_ata
from ata_facil.avaliacao import avaliar

REF = date(2026, 12, 10)  # quinta-feira
EXEMPLO = (Path(__file__).resolve().parents[1] / "examples" / "transcricao-exemplo.txt").read_text(
    encoding="utf-8"
)


def test_exemplo_completo():
    ata = extrair_ata(EXEMPLO, data_reuniao=REF)
    assert ata.titulo == "Reunião de planejamento do trimestre"
    assert ata.participantes == ["Ana Silva", "Bruno Costa", "Carla Mendes"]
    assert [p.texto for p in ata.pauta] == [
        "Orçamento do trimestre",
        "Contratação de suporte",
        "Calendário de entregas",
    ]
    assert len(ata.decisoes) == 3
    assert len(ata.acoes) == 4
    assert len(ata.pendencias) == 2


def test_acao_com_responsavel_e_prazo_absoluto():
    ata = extrair_ata(EXEMPLO, data_reuniao=REF)
    acao = next(a for a in ata.acoes if "planilha" in a.descricao)
    assert acao.responsavel == "Bruno"
    assert acao.prazo_iso == "2026-12-17"
    assert acao.linha > 0


def test_acao_explicita_segmentos():
    ata = extrair_ata(EXEMPLO, data_reuniao=REF)
    acao = next(a for a in ata.acoes if "contrato do fornecedor" in a.descricao)
    assert acao.responsavel == "Ana Silva"
    assert acao.prazo_iso == "2026-12-20"


def test_mencao_vira_acao():
    ata = extrair_ata(EXEMPLO, data_reuniao=REF)
    acao = next(a for a in ata.acoes if "ata anterior" in a.descricao)
    assert acao.responsavel == "Carla Mendes"
    assert acao.prazo_iso == "2026-12-11"  # amanhã


def test_falantes_com_timestamp():
    texto = "[00:01] Marina Lopes: Olá.\n[00:02] Pedro Alves: Oi, Marina."
    ata = extrair_ata(texto, data_reuniao=REF)
    assert ata.participantes == ["Marina Lopes", "Pedro Alves"]


def test_pauta_inline():
    ata = extrair_ata("Pauta: orçamento; contratação; entregas\nAna: oi.", data_reuniao=REF)
    assert [p.texto for p in ata.pauta] == ["Orçamento", "Contratação", "Entregas"]


def test_decisao_negada_vira_pendencia_nao_decisao():
    ata = extrair_ata("Ana Silva: O tema ainda não foi decidido.", data_reuniao=REF)
    assert ata.decisoes == []
    assert len(ata.pendencias) == 1


def test_sem_inventar_acao_de_frase_comum():
    texto = "Participantes: Ana Silva\nAna Silva: O sistema vai passar por manutenção."
    ata = extrair_ata(texto, data_reuniao=REF)
    assert ata.acoes == []


def test_deduplicacao():
    texto = (
        "Ana Silva: Ficou decidido que o prazo muda.\nBruno Costa: Ficou decidido que o prazo muda."
    )
    ata = extrair_ata(texto, data_reuniao=REF)
    assert len(ata.decisoes) == 1


def test_avisos_quando_falta_responsavel():
    ata = extrair_ata("Ação: enviar o relatório geral da área", data_reuniao=REF)
    assert any("sem responsável" in a for a in ata.avisos)
    assert any("sem prazo" in a for a in ata.avisos)


def test_data_do_cabecalho_resolve_prazo_relativo():
    texto = "Data: 10/12/2026\nParticipantes: Ana Silva\nAna Silva: Ana vai enviar tudo até amanhã."
    ata = extrair_ata(texto)
    assert ata.data_iso == "2026-12-10"
    assert ata.acoes[0].prazo_iso == "2026-12-11"


def test_conjunto_dourado():
    caminho = Path(__file__).resolve().parents[1] / "examples" / "avaliacao.json"
    ok, total, falhas = avaliar(caminho)
    assert falhas == []
    assert ok == total == 4
