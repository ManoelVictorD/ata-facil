"""Regressão design 16/12/2026: campo de data mm/dd/yyyy (inglês) em pt-BR.

O <input type="date"> renderiza conforme o locale do navegador
(mm/dd/yyyy na captura da auditoria). A demo usa texto mascarado
dd/mm/aaaa com parse validado para ISO — em qualquer navegador.
"""

from pathlib import Path

DOCS = Path(__file__).resolve().parents[1] / "docs"


def test_sem_input_date_que_renderiza_mm_dd():
    html = (DOCS / "index.html").read_text(encoding="utf-8")
    assert 'type="date"' not in html
    assert 'placeholder="dd/mm/aaaa"' in html
    assert 'inputmode="numeric"' in html


def test_parse_dd_mm_aaaa_validado_para_iso():
    js = (DOCS / "app.js").read_text(encoding="utf-8")
    assert "function isoDeBr" in js
    assert "function mascaraDataBr" in js
    # data inválida (31/02) não inventa: dataValida barra e isoDeBr devolve ""
    assert "dataValida(Number(m[3])" in js
    # exportação continua em ISO por dentro, exibição em dd/mm/aaaa
    assert 'dataIso: isoDeBr(el("data").value)' in js
    assert 'el("data").value = dataBr(ata.dataIso)' in js


def test_cls_aud04_sem_skeleton_inicial_que_desloca_colunas():
    # Auditoria especializada 20/12/2026 (AUD-04): o cartão
    # "Carregando o livro de atas…" nascia no HTML e era removido pelo
    # JS após a pintura, deslocando as duas colunas (CLS local medido
    # 0,497 desktop / 0,216 mobile). Sem skeleton, CLS 0,000.
    html = (DOCS / "index.html").read_text(encoding="utf-8")
    js = (DOCS / "app.js").read_text(encoding="utf-8")
    assert 'data-estado="carregando"' not in html
    assert "Carregando o livro de atas" not in html
    assert 'data-estado=\\"carregando\\"' not in js
