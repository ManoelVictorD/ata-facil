"""Extração determinística de ata a partir de transcrição em pt-BR.

Sem modelo de linguagem, sem rede, sem nuvem: regras explícitas e
auditáveis sobre o texto. Cada item guarda a linha de origem para a
pessoa conferir na transcrição antes de exportar. O que a regra não
reconhece NÃO é inventado — fica fora e a revisão editável completa.
"""

from __future__ import annotations

import re
from datetime import date

from .modelos import Ata, ItemAcao, ItemExtraido
from .prazos import resolver_prazo, sem_acento
from .validacao import validar_transcricao

ROTULOS = {
    "titulo",
    "data",
    "participantes",
    "presentes",
    "pauta",
    "decisao",
    "decisoes",
    "acao",
    "acoes",
    "tarefa",
    "pendencia",
    "pendencias",
    "responsavel",
    "prazo",
    "nota",
    "observacao",
    "assunto",
    "tema",
    "resumo",
    "encaminhamento",
    "encaminhamentos",
}
_RE_FALANTE = re.compile(
    r"^(?:\[?\d{1,2}:\d{2}(?::\d{2})?\]?\s*)?"
    r"([A-ZÀ-Ú][\wÀ-ÿ'’-]+(?:\s+[A-ZÀ-Ú][\wÀ-ÿ'’-]+){0,2})"
    r"(?:\s*\(\d{1,2}:\d{2}(?::\d{2})?\))?\s*:\s*(.+)$"
)
_RE_CABECALHO = re.compile(r"^([A-Za-zÀ-ÿ ]{2,20})\s*:\s*(.*)$")
_RE_BULLET = re.compile(r"^\s*(?:[-*•]|\d{1,2}[.)])\s+(.+)$")
_RE_DATA_CAB = re.compile(r"(\d{1,2})/(\d{1,2})/(\d{4})")

_MARCAS_DECISAO = (
    "ficou decidido",
    "decidimos",
    "decisao:",
    "deliberado",
    "deliberamos",
    "foi aprovado",
    "foi aprovada",
    "ficou aprovado",
    "ficou aprovada",
    "aprovamos",
    "definido que",
    "ficou definido",
    "ficou definida",
    "acordado",
    "acordamos",
    "consenso",
    "vamos adotar",
    "adotaremos",
    "optamos por",
    "escolhemos",
    "ficou acordado",
    "decidido que",
)
_MARCAS_PENDENCIA = (
    "pendente",
    "pendencia",
    "em aberto",
    "aguardando",
    "falta definir",
    "a definir",
    "a confirmar",
    "nao foi decidido",
    "nao ficou decidido",
    "ficou para depois",
    "precisamos decidir",
    "ainda nao sabemos",
    "ainda nao foi",
    "duvida:",
    "em analise",
    "sem definicao",
)
_RE_ACAO_EXPLICITA = re.compile(
    r"^(?:a[cç][aã]o|tarefa|encaminhamento|to-?do)\s*[:\-]\s*(.+)$", re.IGNORECASE
)
_RE_RESP_SEGMENTO = re.compile(
    r"respons[aá]vel\s*[:\-]?\s*([A-ZÀ-Ú][\wÀ-ÿ'’-]+(?:\s+[A-ZÀ-Ú][\wÀ-ÿ'’-]+){0,2})",
    re.IGNORECASE,
)
_RE_PRAZO_SEGMENTO = re.compile(r"prazo\s*[:\-]\s*([^;|—–-]+)", re.IGNORECASE)
_RE_PRAZO_ATE = re.compile(
    r"\bat[eé]\s+(?:o\s+dia\s+|a\s+|o\s+)?"
    r"(\d{1,2}/\d{1,2}(?:/\d{2,4})?|\d{1,2}\s+de\s+[a-zç]+(?:\s+de\s+\d{4})?|"
    r"amanh[aã]|depois\s+de\s+amanh[aã]|hoje|"
    r"(?:segunda|ter[cç]a|quarta|quinta|sexta|s[aá]bado|domingo)(?:-feira)?|"
    r"o\s+fim\s+do\s+m[eê]s|fim\s+do\s+m[eê]s|a\s+pr[oó]xima\s+semana|"
    r"pr[oó]xima\s+semana|em\s+\d{1,3}\s+dias?)",
    re.IGNORECASE,
)
_RE_MENCAO = re.compile(r"^@([\wÀ-ÿ'’-]+)\s+(.+)$")
_VERBOS_COMPROMISSO = (
    r"(?:vai|vou|precisa|deve|ficou\s+de|fica\s+de|tem\s+que|ir[aá]|"
    r"fica\s+respons[aá]vel\s+por|fico\s+respons[aá]vel\s+por|ficou\s+respons[aá]vel\s+por|"
    r"se\s+comprometeu\s+a|comprometeu-se\s+a)"
)


def _sentencas(texto: str) -> list[str]:
    partes = re.split(r"(?<=[.!?;])\s+", texto.strip())
    return [p.strip(" ;") for p in partes if len(p.strip()) >= 8]


def _limpar(texto: str) -> str:
    texto = re.sub(r"\s+", " ", texto).strip(" .,;—–-")
    return texto[:1].upper() + texto[1:] if texto else texto


def _extrair_prazo(texto: str, referencia: date | None) -> tuple[str, str, str]:
    """Devolve (texto_sem_prazo, prazo_texto, prazo_iso)."""
    m = _RE_PRAZO_SEGMENTO.search(texto)
    if m:
        bruto = m.group(1).strip()
        _, iso = resolver_prazo(bruto, referencia)
        return _limpar(texto[: m.start()] + texto[m.end() :]), bruto, iso
    m = _RE_PRAZO_ATE.search(texto)
    if m:
        bruto = m.group(1).strip()
        _, iso = resolver_prazo(bruto, referencia)
        return _limpar(texto[: m.start()] + texto[m.end() :]), bruto, iso
    m = re.search(r"\bem\s+\d{1,3}\s+dias?\b", texto, re.IGNORECASE)
    if m:
        bruto = m.group(0).strip()
        _, iso = resolver_prazo(bruto, referencia)
        return _limpar(texto[: m.start()] + texto[m.end() :]), bruto, iso
    return texto, "", ""


def _extrair_responsavel(texto: str) -> tuple[str, str]:
    m = _RE_RESP_SEGMENTO.search(texto)
    if m:
        nome = m.group(1).strip(" .,;")
        resto = _limpar(texto[: m.start()] + texto[m.end() :])
        return resto, nome
    return texto, ""


def _montar_acao(
    bruto: str, linha: int, referencia: date | None, responsavel_hint: str = ""
) -> ItemAcao:
    texto, prazo_texto, prazo_iso = _extrair_prazo(bruto, referencia)
    texto, responsavel = _extrair_responsavel(texto)
    texto = re.sub(r"[\s;|—–-]+$", "", texto).strip(" ;|—–-")
    return ItemAcao(
        descricao=_limpar(texto),
        responsavel=responsavel or responsavel_hint,
        prazo_texto=prazo_texto,
        prazo_iso=prazo_iso,
        linha=linha,
    )


def _nomes_conhecidos(participantes: list[str]) -> list[str]:
    nomes: list[str] = []
    for pessoa in participantes:
        nomes.append(pessoa)
        primeiro = pessoa.split()[0] if pessoa.split() else ""
        if primeiro and primeiro not in nomes:
            nomes.append(primeiro)
    return sorted(nomes, key=len, reverse=True)


def _acao_por_compromisso(sentenca: str, participantes: list[str]) -> tuple[str, str] | None:
    """'Ana vai enviar o relatório' -> (responsável, descrição)."""
    for nome in _nomes_conhecidos(participantes):
        padrao = re.compile(rf"^{re.escape(nome)}\s+{_VERBOS_COMPROMISSO}\s+(.+)$", re.IGNORECASE)
        m = padrao.match(sentenca.strip())
        if m:
            return nome, m.group(1)
    # Nome capitalizado fora da lista, só com verbo forte de compromisso.
    m = re.match(
        r"^([A-ZÀ-Ú][\wÀ-ÿ'’-]+(?:\s+[A-ZÀ-Ú][\wÀ-ÿ'’-]+)?)\s+"
        r"(?:ficou\s+de|fica\s+respons[aá]vel\s+por|ficou\s+respons[aá]vel\s+por|"
        r"se\s+comprometeu\s+a)\s+(.+)$",
        sentenca.strip(),
    )
    if m and sem_acento(m.group(1)) not in ROTULOS:
        return m.group(1), m.group(2)
    return None


def extrair_ata(
    transcricao: str,
    titulo: str = "",
    data_reuniao: date | None = None,
) -> Ata:
    texto = validar_transcricao(transcricao)
    ata = Ata(titulo=titulo.strip() or "Ata de reunião")
    if data_reuniao:
        ata.data_iso = data_reuniao.isoformat()
    referencia = data_reuniao

    linhas = texto.splitlines()
    # 1ª passada: cabeçalhos e falantes (participantes alimentam as ações).
    conteudo: list[tuple[int, str, str]] = []  # (linha, falante, texto)
    secao_pauta = False
    for numero, bruta in enumerate(linhas, start=1):
        linha = bruta.strip().lstrip("#").strip()
        if not linha:
            secao_pauta = False
            continue
        cab = _RE_CABECALHO.match(linha)
        rotulo = sem_acento(cab.group(1)).strip() if cab else ""
        if cab and rotulo in ROTULOS:
            valor = cab.group(2).strip()
            secao_pauta = rotulo == "pauta"
            if rotulo == "titulo" and valor and not titulo:
                ata.titulo = valor
            elif rotulo == "data" and valor:
                m = _RE_DATA_CAB.search(valor)
                if m and referencia is None:
                    try:
                        referencia = date(int(m.group(3)), int(m.group(2)), int(m.group(1)))
                        ata.data_iso = referencia.isoformat()
                    except ValueError:
                        pass
            elif rotulo in ("participantes", "presentes") and valor:
                for nome in re.split(r"[,;]|\s+e\s+", valor):
                    nome = nome.strip(" .")
                    if nome and nome not in ata.participantes:
                        ata.participantes.append(nome)
            elif rotulo == "pauta" and valor:
                for item in re.split(r"[;•]", valor):
                    item = item.strip(" .")
                    if item:
                        ata.pauta.append(ItemExtraido(_limpar(item), numero))
            elif (
                rotulo
                in (
                    "decisao",
                    "decisoes",
                    "pendencia",
                    "pendencias",
                    "acao",
                    "acoes",
                    "tarefa",
                    "encaminhamento",
                    "encaminhamentos",
                )
                and valor
            ):
                conteudo.append((numero, "", linha))
            continue
        if secao_pauta:
            bullet = _RE_BULLET.match(bruta)
            if bullet:
                ata.pauta.append(ItemExtraido(_limpar(bullet.group(1)), numero))
                continue
            secao_pauta = False
        falante = _RE_FALANTE.match(linha)
        if falante and sem_acento(falante.group(1)) not in ROTULOS:
            nome = falante.group(1).strip()
            if nome not in ata.participantes:
                ata.participantes.append(nome)
            conteudo.append((numero, nome, falante.group(2).strip()))
        else:
            conteudo.append((numero, "", linha.lstrip("-*• ").strip()))

    # 2ª passada: decisões, ações e pendências sentença a sentença.
    for numero, falante, corpo in conteudo:
        for sentenca in _sentencas(corpo):
            plano = sem_acento(sentenca)
            explicita = _RE_ACAO_EXPLICITA.match(sentenca)
            mencao = _RE_MENCAO.match(sentenca)
            if explicita:
                ata.acoes.append(_montar_acao(explicita.group(1), numero, referencia))
                continue
            mencionado = next(
                (
                    nome
                    for nome in _nomes_conhecidos(ata.participantes)
                    if sentenca.startswith("@" + nome + " ")
                ),
                None,
            )
            if mencionado:
                ata.acoes.append(
                    _montar_acao(sentenca[len(mencionado) + 2 :], numero, referencia, mencionado)
                )
                continue
            if mencao:
                ata.acoes.append(_montar_acao(mencao.group(2), numero, referencia, mencao.group(1)))
                continue
            if any(marca in plano for marca in _MARCAS_PENDENCIA):
                ata.pendencias.append(ItemExtraido(_limpar(sentenca), numero))
                continue
            eu = re.match(rf"^Eu\s+{_VERBOS_COMPROMISSO}\s+(.+)$", sentenca.strip(), re.IGNORECASE)
            if eu and falante:
                ata.acoes.append(_montar_acao(eu.group(1), numero, referencia, falante))
                continue
            compromisso = _acao_por_compromisso(sentenca, ata.participantes)
            if compromisso:
                responsavel, descricao = compromisso
                ata.acoes.append(_montar_acao(descricao, numero, referencia, responsavel))
                continue
            if any(marca in plano for marca in _MARCAS_DECISAO):
                ata.decisoes.append(ItemExtraido(_limpar(sentenca), numero))

    _deduplicar(ata)
    if not ata.participantes:
        ata.avisos.append("Nenhum participante identificado: confira e complete na revisão.")
    sem_resp = sum(1 for a in ata.acoes if not a.responsavel)
    sem_prazo = sum(1 for a in ata.acoes if not a.prazo_texto)
    if sem_resp:
        ata.avisos.append(f"{sem_resp} ação(ões) sem responsável identificado.")
    if sem_prazo:
        ata.avisos.append(f"{sem_prazo} ação(ões) sem prazo identificado.")
    if not ata.decisoes:
        ata.avisos.append("Nenhuma decisão reconhecida pelas regras: confira a transcrição.")
    return ata


def _deduplicar(ata: Ata) -> None:
    def unicos(itens, chave):
        vistos: set[str] = set()
        saida = []
        for item in itens:
            k = sem_acento(chave(item))
            if k not in vistos:
                vistos.add(k)
                saida.append(item)
        return saida

    ata.pauta = unicos(ata.pauta, lambda i: i.texto)
    ata.decisoes = unicos(ata.decisoes, lambda i: i.texto)
    ata.pendencias = unicos(ata.pendencias, lambda i: i.texto)
    ata.acoes = unicos(ata.acoes, lambda a: a.descricao + "|" + a.responsavel)
