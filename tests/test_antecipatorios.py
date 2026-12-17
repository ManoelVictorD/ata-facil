"""Testes antecipatórios (A109, 17/12/2026): metamórfico, golden e
combinatorial sobre a extração determinística da ata."""

from ata_facil.extracao import extrair_ata

TEXTO = (
    "Ana: Ficou decidido lançar o piloto em março.\n"
    "Bruno: Ação: enviar o relatório até sexta.\n"
    "Ana: Combinado, a reunião de acompanhamento é semanal."
)


def test_metamorfico_espacos_e_linhas_em_branco_nao_mudam_a_ata():
    base = extrair_ata(TEXTO)
    com_espacos = extrair_ata("\n\n" + TEXTO.replace("\n", "  \n\n") + "\n")
    assert [d.texto for d in com_espacos.decisoes] == [d.texto for d in base.decisoes]
    assert len(com_espacos.acoes) == len(base.acoes)


def test_golden_decisao_e_acao_do_exemplo():
    ata = extrair_ata(TEXTO)
    assert any("piloto" in d.texto.lower() for d in ata.decisoes)
    assert ata.acoes, "compromisso do Bruno vira ação"


def test_combinatorial_textos_vazios_e_curtos_nao_quebram():
    for texto in ["oi", "Ana: oi", "sem falante nem decisão"]:
        ata = extrair_ata(texto)
        assert ata.decisoes is not None and ata.acoes is not None
    for texto in ["", "   "]:
        try:
            extrair_ata(texto)
        except Exception as erro:  # vazio reprova alto, nunca ata fantasma
            assert "vazia" in str(erro).lower()
        else:
            raise AssertionError("transcrição vazia deveria reprovar")
