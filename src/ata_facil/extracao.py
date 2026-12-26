"""Extração determinística de ata a partir de transcrição em pt-BR.

Sem modelo de linguagem, sem rede, sem nuvem: regras explícitas e
auditáveis sobre o texto. Cada item guarda a linha de origem para a
pessoa conferir na transcrição antes de exportar. O que a regra não
reconhece NÃO é inventado — fica fora e a revisão editável completa.
"""

from __future__ import annotations

import re
from datetime import date, datetime

from .modelos import Ata, ItemAcao, ItemExtraido
from .prazos import resolver_prazo, sem_acento
from .validacao import (
    LIMITE_PARTICIPANTES,
    EntradaInvalida,
    validar_titulo,
    validar_transcricao,
)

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
# O segmento de prazo aceita hífen interno (20-12-2026, sexta-feira):
# as formas conhecidas vêm primeiro; o genérico para no hífen separador.
_RE_PRAZO_SEGMENTO = re.compile(
    r"prazo\s*[:\-]\s*("
    r"\d{1,2}[-/]\d{1,2}(?:[-/](?:\d{4}|\d{2}))?|"
    r"\d{1,2}\s+de\s+[a-zç]+(?:\s+de\s+\d{4})?|"
    r"(?:segunda|ter[cç]a|quarta|quinta|sexta|s[aá]bado|domingo)(?:-feira)?|"
    r"depois\s+de\s+amanh[aã]|amanh[aã]|hoje|em\s+\d{1,3}\s+dias?|"
    r"o\s+fim\s+do\s+m[eê]s|fim\s+do\s+m[eê]s|a\s+pr[oó]xima\s+semana|"
    r"pr[oó]xima\s+semana|[^;|—–-]+)",
    re.IGNORECASE,
)
_RE_PRAZO_ATE = re.compile(
    r"\bat[eé]\s+(?:o\s+dia\s+|a\s+|o\s+)?"
    r"(\d{1,2}[-/]\d{1,2}(?:[-/](?:\d{4}|\d{2}))?|\d{1,2}\s+de\s+[a-zç]+(?:\s+de\s+\d{4})?|"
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

_RE_EU = re.compile(rf"^Eu\s+{_VERBOS_COMPROMISSO}\s+(.+)$", re.IGNORECASE)
_RE_VERBO_INICIO = re.compile(rf"^(?:{_VERBOS_COMPROMISSO})\s+(.+)$", re.IGNORECASE)
_RE_TOKEN = re.compile(r"\S+")
_RE_COMPROMISSO_GENERICO = re.compile(
    r"^([A-ZÀ-Ú][\wÀ-ÿ'’-]+(?:\s+[A-ZÀ-Ú][\wÀ-ÿ'’-]+)?)\s+"
    r"(?:ficou\s+de|fica\s+respons[aá]vel\s+por|ficou\s+respons[aá]vel\s+por|"
    r"se\s+comprometeu\s+a)\s+(.+)$"
)
# Rótulos informativos: o valor é conteúdo da reunião, não cabeçalho a
# descartar — decisão dita sob "Resumo:"/"Nota:" não pode sumir.
_ROTULOS_INFORMATIVOS = {"nota", "observacao", "assunto", "tema", "resumo"}
# Negação/pergunta ANTES da marca de decisão inverte o fato: "não foi
# aprovado" e "perguntou se foi aprovado" não são decisões. Negação
# depois da marca ("decidimos não adotar X") é decisão de verdade.
_RE_NEGACAO_ANTES = re.compile(r"\b(nao|nunca|jamais|perguntou|perguntaram|pergunta)\b")


def _decisao_negada_ou_perguntada(sentenca: str, plano: str) -> bool:
    if "?" in sentenca:
        return True
    posicoes = [plano.find(marca) for marca in _MARCAS_DECISAO if marca in plano]
    if not posicoes:
        return False
    prefixo = plano[: min(posicoes)].replace("nao so", "").replace("nao apenas", "")
    return bool(_RE_NEGACAO_ANTES.search(prefixo))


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
    texto = re.sub(r",?\s*(?:está|esta|ficou)\s+pendente\.?$", "", texto, flags=re.IGNORECASE)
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


def _nomes_por_chave(nomes: list[str]) -> dict[str, str]:
    """Índice nome-normalizado -> nome, para lookup O(1) por sentença.

    Compilar um regex por participante (e testar todos a cada sentença)
    era quadrático: reunião grande travava a extração dentro do limite
    declarado de 200 mil caracteres. Agora a sentença só confere os
    prefixos de 1–3 palavras contra este dicionário.
    """
    indice: dict[str, str] = {}
    for nome in nomes:  # ordenado do mais longo para o mais curto
        indice.setdefault(sem_acento(nome), nome)
    return indice


def _acao_por_compromisso(sentenca: str, nomes_por_chave: dict[str, str]) -> tuple[str, str] | None:
    """'Ana vai enviar o relatório' -> (responsável, descrição)."""
    texto = sentenca.strip()
    tokens = list(_RE_TOKEN.finditer(texto))
    for quantidade in (3, 2, 1):
        if len(tokens) <= quantidade:
            continue
        candidato = texto[: tokens[quantidade - 1].end()]
        nome = nomes_por_chave.get(sem_acento(candidato))
        if nome is None:
            continue
        resto = texto[tokens[quantidade - 1].end() :].lstrip()
        m = _RE_VERBO_INICIO.match(resto)
        if m:
            return nome, m.group(1)
    # Nome capitalizado fora da lista, só com verbo forte de compromisso.
    m = _RE_COMPROMISSO_GENERICO.match(texto)
    if m and sem_acento(m.group(1)) not in ROTULOS:
        return m.group(1), m.group(2)
    return None


def extrair_ata(
    transcricao: str,
    titulo: str = "",
    data_reuniao: date | None = None,
) -> Ata:
    texto = validar_transcricao(transcricao)
    titulo_limpo = validar_titulo(titulo)
    if isinstance(data_reuniao, datetime):
        data_reuniao = data_reuniao.date()
    if data_reuniao is not None and not isinstance(data_reuniao, date):
        raise EntradaInvalida("A data da reunião precisa ser uma data (AAAA-MM-DD).")
    ata = Ata(titulo=titulo_limpo or "Ata de reunião")
    if data_reuniao:
        ata.data_iso = data_reuniao.isoformat()
    referencia = data_reuniao
    vistos_participantes: set[str] = set()
    participantes_truncados = False

    def registrar_participante(nome: str) -> None:
        nonlocal participantes_truncados
        if nome in vistos_participantes:
            return
        if len(ata.participantes) >= LIMITE_PARTICIPANTES:
            participantes_truncados = True
            return
        vistos_participantes.add(nome)
        ata.participantes.append(nome)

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
            if rotulo == "titulo" and valor and not titulo_limpo:
                ata.titulo = validar_titulo(valor) or ata.titulo
            elif rotulo == "data" and valor:
                m = _RE_DATA_CAB.search(valor)
                if m and referencia is None:
                    try:
                        referencia = date(int(m.group(3)), int(m.group(2)), int(m.group(1)))
                        ata.data_iso = referencia.isoformat()
                    except ValueError:
                        # Data de cabeçalho impossível (ex.: 31/02): não
                        # inventa referência; a ata sai sem data_iso e a
                        # pessoa confere na transcrição original.
                        pass
            elif rotulo in ("participantes", "presentes") and valor:
                for nome in re.split(r"[,;]|\s+e\s+", valor):
                    nome = nome.strip(" .")
                    if nome:
                        registrar_participante(nome)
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
            elif rotulo in _ROTULOS_INFORMATIVOS and valor:
                conteudo.append((numero, "", valor))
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
            registrar_participante(nome)
            conteudo.append((numero, nome, falante.group(2).strip()))
        else:
            conteudo.append((numero, "", linha.lstrip("-*• ").strip()))

    # 2ª passada: decisões, ações e pendências sentença a sentença.
    # Nomes conhecidos e padrões de compromisso são montados UMA vez
    # (não por sentença) — ver _nomes_por_chave.
    nomes_conhecidos = _nomes_conhecidos(ata.participantes)
    nomes_por_chave = _nomes_por_chave(nomes_conhecidos)
    nomes_por_primeira: dict[str, list[str]] = {}
    for nome in nomes_conhecidos:
        nomes_por_primeira.setdefault(sem_acento(nome.split()[0]), []).append(nome)
    for numero, autor, corpo in conteudo:
        for sentenca in _sentencas(corpo):
            plano = sem_acento(sentenca)
            explicita = _RE_ACAO_EXPLICITA.match(sentenca)
            mencao = _RE_MENCAO.match(sentenca)
            if explicita:
                ata.acoes.append(_montar_acao(explicita.group(1), numero, referencia))
                continue
            nome_mencionado: str | None = None
            if sentenca.startswith("@"):
                resto = sentenca[1:]
                primeira = sem_acento(resto.split(maxsplit=1)[0]) if resto.split() else ""
                nome_mencionado = next(
                    (
                        nome
                        for nome in nomes_por_primeira.get(primeira, [])
                        if sentenca.startswith("@" + nome + " ")
                    ),
                    None,
                )
            if nome_mencionado:
                ata.acoes.append(
                    _montar_acao(
                        sentenca[len(nome_mencionado) + 2 :], numero, referencia, nome_mencionado
                    )
                )
                continue
            if mencao:
                ata.acoes.append(_montar_acao(mencao.group(2), numero, referencia, mencao.group(1)))
                continue
            # Compromisso antes de pendência: "Ana vai enviar até amanhã,
            # está pendente" é ação com responsável e prazo — registrar
            # só como pendência perdia os dois campos estruturados.
            eu = _RE_EU.match(sentenca.strip())
            if eu and autor:
                ata.acoes.append(_montar_acao(eu.group(1), numero, referencia, autor))
                continue
            compromisso = _acao_por_compromisso(sentenca, nomes_por_chave)
            if compromisso:
                responsavel, descricao = compromisso
                ata.acoes.append(_montar_acao(descricao, numero, referencia, responsavel))
                continue
            if any(marca in plano for marca in _MARCAS_PENDENCIA):
                ata.pendencias.append(ItemExtraido(_limpar(sentenca), numero))
                continue
            if any(marca in plano for marca in _MARCAS_DECISAO):
                if _decisao_negada_ou_perguntada(sentenca, plano):
                    # Negação/pergunta não é decisão: fica visível como
                    # pendência para a revisão, nunca invertida na ata.
                    ata.pendencias.append(ItemExtraido(_limpar(sentenca), numero))
                else:
                    ata.decisoes.append(ItemExtraido(_limpar(sentenca), numero))

    _deduplicar(ata)
    if participantes_truncados:
        ata.avisos.append(
            f"Participantes acima do limite de {LIMITE_PARTICIPANTES}: "
            "a lista foi truncada, confira na revisão."
        )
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
    ata.acoes = unicos(
        ata.acoes,
        lambda a: a.descricao + "|" + a.responsavel + "|" + (a.prazo_iso or a.prazo_texto),
    )
