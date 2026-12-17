"use strict";
/* Ata Fácil — demo no navegador.
   Mesma extração determinística do pacote Python, em JS puro: cabeçalhos,
   falantes, marcas de decisão/pendência e compromissos com responsável e
   prazo. Nenhuma API de rede é usada (a CSP ainda impõe connect-src
   'none') e nenhum texto do usuário entra como HTML — só value/textContent. */

const EXEMPLO = [
  "Título: Reunião de planejamento do trimestre",
  "Data: 10/12/2026",
  "Participantes: Ana Silva, Bruno Costa, Carla Mendes",
  "Pauta:",
  "- Orçamento do trimestre",
  "- Contratação de suporte",
  "- Calendário de entregas",
  "",
  "Ana Silva: Bom dia, pessoal. Vamos começar pelo orçamento.",
  "Bruno Costa: Revisei os números e ficou decidido que o orçamento de marketing será mantido no mesmo valor.",
  "Carla Mendes: Decidimos também adotar o relatório semanal às segundas.",
  "Ana Silva: Bruno vai consolidar a planilha de custos até 17/12/2026.",
  "Carla Mendes: Eu fico responsável por entrevistar os candidatos de suporte até sexta-feira.",
  "Bruno Costa: Ação: revisar o contrato do fornecedor — responsável: Ana Silva — prazo: 20 de dezembro",
  "Ana Silva: A data da festa de fim de ano ainda não foi decidida, ficou pendente.",
  "Carla Mendes: Estamos aguardando a resposta do jurídico sobre o novo contrato.",
  "Bruno Costa: @Carla Mendes enviar a ata anterior para o grupo até amanhã.",
  "Ana Silva: Foi aprovado o calendário de entregas de janeiro.",
].join("\n");

const ROTULOS = new Set(["titulo", "data", "participantes", "presentes", "pauta",
  "decisao", "decisoes", "acao", "acoes", "tarefa", "pendencia", "pendencias",
  "responsavel", "prazo", "nota", "observacao", "assunto", "tema", "resumo",
  "encaminhamento", "encaminhamentos"]);
const MARCAS_DECISAO = ["ficou decidido", "decidimos", "decisao:", "deliberado",
  "deliberamos", "foi aprovado", "foi aprovada", "ficou aprovado",
  "ficou aprovada", "aprovamos", "definido que", "ficou definido",
  "ficou definida", "acordado", "acordamos", "consenso", "vamos adotar",
  "adotaremos", "optamos por", "escolhemos", "ficou acordado", "decidido que"];
const MARCAS_PENDENCIA = ["pendente", "pendencia", "em aberto", "aguardando",
  "falta definir", "a definir", "a confirmar", "nao foi decidido",
  "nao ficou decidido", "ficou para depois", "precisamos decidir",
  "ainda nao sabemos", "ainda nao foi", "duvida:", "em analise", "sem definicao"];
const MESES = { janeiro: 0, fevereiro: 1, marco: 2, abril: 3, maio: 4, junho: 5,
  julho: 6, agosto: 7, setembro: 8, outubro: 9, novembro: 10, dezembro: 11 };
const DIAS = { segunda: 1, terca: 2, quarta: 3, quinta: 4, sexta: 5, sabado: 6, domingo: 0 };

const LIMITE_CARACTERES = 200000;
const LIMITE_LINHAS = 20000;
const LIMITE_PARTICIPANTES = 1000;
const ROTULOS_INFORMATIVOS = new Set(["nota", "observacao", "assunto", "tema", "resumo"]);
const ROTULOS_CONTEUDO = new Set(["decisao", "decisoes", "pendencia", "pendencias",
  "acao", "acoes", "tarefa", "encaminhamento", "encaminhamentos"]);
function removerInvisiveis(texto) {
  // Controles C0/C1, BOM, zero-width e bidi (Trojan Source): fora na borda.
  return texto.replace(/[\u0000-\u0008\u000b\u000c\u000e-\u001f\u007f-\u009f\ufeff\u200b-\u200f\u202a-\u202e\u2060\u2066-\u2069]/g, "");
}
function semAcento(texto) {
  return texto.toLowerCase().normalize("NFD").replace(/[̀-ͯ]/g, "");
}
function limpar(texto) {
  const t = texto.replace(/\s+/g, " ").trim().replace(/^[ .,;—–-]+|[ .,;—–-]+$/g, "");
  return t ? t.charAt(0).toUpperCase() + t.slice(1) : t;
}
function isoDe(data) {
  const p = (n) => String(n).padStart(2, "0");
  return data.getFullYear() + "-" + p(data.getMonth() + 1) + "-" + p(data.getDate());
}
function dataValida(ano, mes, dia) {
  // O Date rola data inválida (31/02 vira 03/03): só aceita se voltar igual.
  if (ano < 1 || ano > 9999) return null;
  const d = new Date(ano, mes, dia);
  return (d.getFullYear() === ano && d.getMonth() === mes && d.getDate() === dia) ? d : null;
}
function resolverAbsoluta(dia, mes, anoBruto, referencia) {
  let ano = anoBruto ? Number(anoBruto) + (anoBruto.length === 2 ? 2000 : 0)
    : (referencia ? referencia.getFullYear() : null);
  if (ano === null) return "";
  let d = dataValida(ano, mes, dia);
  if (!anoBruto && referencia && d && d < referencia) d = dataValida(ano + 1, mes, dia);
  return d ? isoDe(d) : "";
}
function resolverPrazo(bruto, referencia) {
  const plano = semAcento(bruto);
  let m = bruto.match(/(\d{1,2})[-\/](\d{1,2})(?:[-\/](\d{4}|\d{2}))?(?![\/\d])/);
  if (m) return resolverAbsoluta(Number(m[1]), Number(m[2]) - 1, m[3], referencia);
  m = plano.match(/(\d{1,2})\s+de\s+([a-z]+)(?:\s+de\s+(\d{4}))?/);
  if (m && MESES[m[2]] !== undefined) {
    return resolverAbsoluta(Number(m[1]), MESES[m[2]], m[3], referencia);
  }
  if (!referencia) return "";
  const soma = (dias) => {
    const d = new Date(referencia.getFullYear(), referencia.getMonth(), referencia.getDate() + dias);
    return d.getFullYear() > 9999 ? "" : isoDe(d);
  };
  if (plano.includes("depois de amanha")) return soma(2);
  if (plano.includes("amanha")) return soma(1);
  if (plano.includes("hoje")) return soma(0);
  m = plano.match(/em\s+(\d{1,3})\s+dias?/);
  if (m) return soma(Number(m[1]));
  if (plano.includes("proxima semana") || plano.includes("semana que vem")) return soma(7);
  if (plano.includes("fim do mes") || plano.includes("final do mes")) {
    return isoDe(new Date(referencia.getFullYear(), referencia.getMonth() + 1, 0));
  }
  m = plano.match(/(segunda|terca|quarta|quinta|sexta|sabado|domingo)/);
  if (m) {
    let delta = (DIAS[m[1]] - referencia.getDay() + 7) % 7;
    if (delta === 0) delta = 7;
    return soma(delta);
  }
  return "";
}

function extrairPrazo(texto, referencia) {
  let m = texto.match(/prazo\s*[:\-]\s*(\d{1,2}[-\/]\d{1,2}(?:[-\/](?:\d{4}|\d{2}))?|\d{1,2}\s+de\s+[a-zç]+(?:\s+de\s+\d{4})?|(?:segunda|ter[cç]a|quarta|quinta|sexta|s[aá]bado|domingo)(?:-feira)?|depois\s+de\s+amanh[aã]|amanh[aã]|hoje|em\s+\d{1,3}\s+dias?|o\s+fim\s+do\s+m[eê]s|fim\s+do\s+m[eê]s|a\s+pr[oó]xima\s+semana|pr[oó]xima\s+semana|[^;|—–-]+)/i);
  if (m) return [limpar(texto.replace(m[0], "")), m[1].trim(), resolverPrazo(m[1], referencia)];
  m = texto.match(/\bat[eé]\s+(?:o\s+dia\s+|a\s+|o\s+)?(\d{1,2}[-\/]\d{1,2}(?:[-\/](?:\d{4}|\d{2}))?|\d{1,2}\s+de\s+[a-zç]+(?:\s+de\s+\d{4})?|amanh[aã]|depois\s+de\s+amanh[aã]|hoje|(?:segunda|ter[cç]a|quarta|quinta|sexta|s[aá]bado|domingo)(?:-feira)?|o\s+fim\s+do\s+m[eê]s|fim\s+do\s+m[eê]s|a\s+pr[oó]xima\s+semana|pr[oó]xima\s+semana|em\s+\d{1,3}\s+dias?)/i);
  if (m) return [limpar(texto.replace(m[0], "")), m[1].trim(), resolverPrazo(m[1], referencia)];
  m = texto.match(/\bem\s+\d{1,3}\s+dias?\b/i);
  if (m) return [limpar(texto.replace(m[0], "")), m[0].trim(), resolverPrazo(m[0], referencia)];
  return [texto, "", ""];
}
function montarAcao(bruto, referencia, responsavelHint) {
  let [texto, prazoTexto, prazoIso] = extrairPrazo(bruto, referencia);
  let responsavel = responsavelHint || "";
  const m = texto.match(/respons[aá]vel\s*[:\-]?\s*([A-ZÀ-Ú][\wÀ-ÿ'’-]+(?:\s+[A-ZÀ-Ú][\wÀ-ÿ'’-]+){0,2})/i);
  if (m) { responsavel = m[1].trim(); texto = limpar(texto.replace(m[0], "")); }
  texto = texto.replace(/,?\s*(?:está|esta|ficou)\s+pendente\.?$/i, "");
  return { descricao: limpar(texto), responsavel, prazo: prazoIso || prazoTexto };
}

function extrair(textoBruto, referencia) {
  const ata = { titulo: "", dataIso: referencia ? isoDe(referencia) : "",
    participantes: [], pauta: [], decisoes: [], acoes: [], pendencias: [] };
  const conteudo = [];
  const vistosParticipantes = new Set();
  const registrarParticipante = (nome) => {
    if (vistosParticipantes.has(nome) || ata.participantes.length >= LIMITE_PARTICIPANTES) return;
    vistosParticipantes.add(nome);
    ata.participantes.push(nome);
  };
  let secaoPauta = false;
  for (const bruta of removerInvisiveis(textoBruto).split(/\r?\n/)) {
    const linha = bruta.trim().replace(/^#+\s*/, "");
    if (!linha) { secaoPauta = false; continue; }
    const cab = linha.match(/^([A-Za-zÀ-ÿ ]{2,20})\s*:\s*(.*)$/);
    const rotulo = cab ? semAcento(cab[1]).trim() : "";
    if (cab && ROTULOS.has(rotulo)) {
      const valor = cab[2].trim();
      secaoPauta = rotulo === "pauta";
      if (rotulo === "titulo" && valor) ata.titulo = valor.slice(0, 200);
      else if (rotulo === "data" && valor && !referencia) {
        const m = valor.match(/(\d{1,2})\/(\d{1,2})\/(\d{4})/);
        const d = m ? dataValida(Number(m[3]), Number(m[2]) - 1, Number(m[1])) : null;
        if (d) { referencia = d; ata.dataIso = isoDe(d); }
      } else if ((rotulo === "participantes" || rotulo === "presentes") && valor) {
        for (const nome of valor.split(/[,;]|\s+e\s+/)) {
          const n = nome.trim().replace(/\.$/, "");
          if (n) registrarParticipante(n);
        }
      } else if (rotulo === "pauta" && valor) {
        for (const item of valor.split(/[;•]/)) if (item.trim()) ata.pauta.push(limpar(item));
      } else if (ROTULOS_CONTEUDO.has(rotulo) && valor) conteudo.push(["", linha]);
      else if (ROTULOS_INFORMATIVOS.has(rotulo) && valor) conteudo.push(["", valor]);
      continue;
    }
    if (secaoPauta) {
      const bullet = bruta.match(/^\s*(?:[-*•]|\d{1,2}[.)])\s+(.+)$/);
      if (bullet) { ata.pauta.push(limpar(bullet[1])); continue; }
      secaoPauta = false;
    }
    const falante = linha.match(/^(?:\[?\d{1,2}:\d{2}(?::\d{2})?\]?\s*)?([A-ZÀ-Ú][\wÀ-ÿ'’-]+(?:\s+[A-ZÀ-Ú][\wÀ-ÿ'’-]+){0,2})(?:\s*\(\d{1,2}:\d{2}(?::\d{2})?\))?\s*:\s*(.+)$/);
    if (falante && !ROTULOS.has(semAcento(falante[1]))) {
      registrarParticipante(falante[1]);
      conteudo.push([falante[1], falante[2].trim()]);
    } else {
      conteudo.push(["", linha.replace(/^[-*•]\s*/, "")]);
    }
  }
  const nomes = [];
  for (const pessoa of ata.participantes) {
    nomes.push(pessoa);
    const primeiro = pessoa.split(" ")[0];
    if (primeiro && !nomes.includes(primeiro)) nomes.push(primeiro);
  }
  nomes.sort((a, b) => b.length - a.length);
  const verbos = "(?:vai|vou|precisa|deve|ficou\\s+de|fica\\s+de|tem\\s+que|ir[aá]|fica\\s+respons[aá]vel\\s+por|fico\\s+respons[aá]vel\\s+por|ficou\\s+respons[aá]vel\\s+por|se\\s+comprometeu\\s+a|comprometeu-se\\s+a)";
  // Índice nome-normalizado -> nome, lookup O(1) por sentença: compilar
  // um RegExp por participante a cada sentença era quadrático e
  // congelava a aba em reunião grande.
  const nomesPorChave = new Map();
  const nomesPorPrimeira = new Map();
  for (const nome of nomes) {
    if (!nomesPorChave.has(semAcento(nome))) nomesPorChave.set(semAcento(nome), nome);
    const primeira = semAcento(nome.split(" ")[0]);
    if (!nomesPorPrimeira.has(primeira)) nomesPorPrimeira.set(primeira, []);
    nomesPorPrimeira.get(primeira).push(nome);
  }
  const reVerboInicio = new RegExp("^(?:" + verbos + ")\\s+(.+)$", "i");
  const reEu = new RegExp("^Eu\\s+" + verbos + "\\s+(.+)$", "i");
  const decisaoNegadaOuPerguntada = (sentenca, plano) => {
    if (sentenca.includes("?")) return true;
    const posicoes = MARCAS_DECISAO.map((marca) => plano.indexOf(marca)).filter((i) => i >= 0);
    if (!posicoes.length) return false;
    const prefixo = plano.slice(0, Math.min(...posicoes)).replace("nao so", "").replace("nao apenas", "");
    return /\b(nao|nunca|jamais|perguntou|perguntaram|pergunta)\b/.test(prefixo);
  };
  for (const [falante, corpo] of conteudo) {
    const sentencas = corpo.split(/(?<=[.!?;])\s+/).map((s) => s.trim()).filter((s) => s.length >= 8);
    for (const sentenca of sentencas) {
      const plano = semAcento(sentenca);
      let m = sentenca.match(/^(?:a[cç][aã]o|tarefa|encaminhamento|to-?do)\s*[:\-]\s*(.+)$/i);
      if (m) { ata.acoes.push(montarAcao(m[1], referencia, "")); continue; }
      const candidatos = sentenca.startsWith("@")
        ? (nomesPorPrimeira.get(semAcento(sentenca.slice(1).split(/\s+/)[0])) || []) : [];
      const mencionado = candidatos.find((nome) => sentenca.startsWith("@" + nome + " "));
      if (mencionado) {
        ata.acoes.push(montarAcao(sentenca.slice(mencionado.length + 2), referencia, mencionado));
        continue;
      }
      m = sentenca.match(/^@([\wÀ-ÿ'’-]+)\s+(.+)$/);
      if (m) { ata.acoes.push(montarAcao(m[2], referencia, m[1])); continue; }
      // Compromisso antes de pendência (espelho do Python): ação com
      // "está pendente" na frase não perde responsável/prazo.
      const eu = sentenca.match(reEu);
      if (eu && falante) { ata.acoes.push(montarAcao(eu[1], referencia, falante)); continue; }
      let compromisso = null;
      const tokens = [...sentenca.trim().matchAll(/\S+/g)];
      for (const quantidade of [3, 2, 1]) {
        if (tokens.length <= quantidade) continue;
        const fim = tokens[quantidade - 1].index + tokens[quantidade - 1][0].length;
        const nome = nomesPorChave.get(semAcento(sentenca.trim().slice(0, fim)));
        if (!nome) continue;
        const achado = sentenca.trim().slice(fim).trimStart().match(reVerboInicio);
        if (achado) { compromisso = [nome, achado[1]]; break; }
      }
      if (!compromisso) {
        const achado = sentenca.match(/^([A-ZÀ-Ú][\wÀ-ÿ'’-]+(?:\s+[A-ZÀ-Ú][\wÀ-ÿ'’-]+)?)\s+(?:ficou\s+de|fica\s+respons[aá]vel\s+por|ficou\s+respons[aá]vel\s+por|se\s+comprometeu\s+a)\s+(.+)$/);
        if (achado && !ROTULOS.has(semAcento(achado[1]))) compromisso = [achado[1], achado[2]];
      }
      if (compromisso) { ata.acoes.push(montarAcao(compromisso[1], referencia, compromisso[0])); continue; }
      if (MARCAS_PENDENCIA.some((marca) => plano.includes(marca))) {
        ata.pendencias.push(limpar(sentenca)); continue;
      }
      if (MARCAS_DECISAO.some((marca) => plano.includes(marca))) {
        if (decisaoNegadaOuPerguntada(sentenca, plano)) ata.pendencias.push(limpar(sentenca));
        else ata.decisoes.push(limpar(sentenca));
      }
    }
  }
  const unicos = (lista, chave) => {
    const vistos = new Set(); const saida = [];
    for (const item of lista) {
      const k = semAcento(chave(item));
      if (!vistos.has(k)) { vistos.add(k); saida.push(item); }
    }
    return saida;
  };
  ata.pauta = unicos(ata.pauta, (i) => i);
  ata.decisoes = unicos(ata.decisoes, (i) => i);
  ata.pendencias = unicos(ata.pendencias, (i) => i);
  ata.acoes = unicos(ata.acoes, (a) => a.descricao + "|" + a.responsavel + "|" + a.prazo);
  return ata;
}

function el(id) { return document.getElementById(id); }
function linhasDe(id) {
  return el(id).value.split(/\r?\n/).map((s) => s.trim()).filter(Boolean);
}
function linhaAcao(acao) {
  const div = document.createElement("div");
  div.className = "acao-linha";
  const campos = [["descricao", "Descrição da ação"], ["responsavel", "Responsável"], ["prazo", "Prazo (AAAA-MM-DD ou texto)"]];
  for (const [campo, rotulo] of campos) {
    const input = document.createElement("input");
    input.type = "text"; input.value = acao[campo] || "";
    input.placeholder = rotulo; input.setAttribute("aria-label", rotulo);
    input.dataset.campo = campo;
    div.appendChild(input);
  }
  const remover = document.createElement("button");
  remover.type = "button"; remover.className = "secundario"; remover.textContent = "Remover";
  remover.addEventListener("click", () => div.remove());
  div.appendChild(remover);
  return div;
}
function lerAcoes() {
  return [...el("acoes-lista").children].map((div) => {
    const acao = { descricao: "", responsavel: "", prazo: "" };
    for (const input of div.querySelectorAll("input")) acao[input.dataset.campo] = input.value.trim();
    return acao;
  }).filter((a) => a.descricao);
}

function isoDeBr(texto) {
  // Campo de data em pt-BR (dd/mm/aaaa): o <input type="date"> renderiza
  // mm/dd/yyyy conforme o locale do navegador — inglês em produto pt-BR
  // (erro nomeado na auditoria de design de 16/12/2026). Texto mascarado
  // garante dd/mm/aaaa em qualquer navegador; inválida vira "" (não inventa).
  const m = String(texto).trim().match(/^(\d{2})\/(\d{2})\/(\d{4})$/);
  if (!m) return "";
  const d = dataValida(Number(m[3]), Number(m[2]) - 1, Number(m[1]));
  return d ? isoDe(d) : "";
}
function mascaraDataBr(evento) {
  const digitos = evento.target.value.replace(/\D/g, "").slice(0, 8);
  evento.target.value = [digitos.slice(0, 2), digitos.slice(2, 4), digitos.slice(4)]
    .filter(Boolean).join("/");
  evento.target.removeAttribute("aria-invalid");
}
function dataBr(iso) {
  const m = String(iso).match(/^(\d{4})-(\d{2})-(\d{2})$/);
  return m ? m[3] + "/" + m[2] + "/" + m[1] : iso;
}
function ataEditada() {
  return {
    titulo: el("titulo").value.trim() || "Ata de reunião",
    dataIso: isoDeBr(el("data").value),
    participantes: linhasDe("participantes"),
    pauta: linhasDe("pauta"),
    decisoes: linhasDe("decisoes"),
    acoes: lerAcoes(),
    pendencias: linhasDe("pendencias"),
  };
}
function escaparMd(texto) {
  // Uma linha só e controle escapado: sem imagem/link/HTML forjado no .md.
  return String(texto).replace(/\s*\n\s*/g, " ")
    .replace(/([\\`*_{}[\]()#+\-.!|<>~])/g, "\\$1");
}
function paraMarkdown(ata) {
  const lista = (itens, vazio) => itens.length ? itens.map((i) => "- " + escaparMd(i)) : ["- " + vazio];
  const linhas = ["# " + escaparMd(ata.titulo), ""];
  if (ata.dataIso) linhas.push("**Data:** " + escaparMd(dataBr(ata.dataIso)), "");
  linhas.push("## Participantes", "", ...lista(ata.participantes, "(não identificados)"), "");
  linhas.push("## Pauta", "", ...lista(ata.pauta, "(sem pauta registrada)"), "");
  linhas.push("## Decisões", "", ...lista(ata.decisoes, "(nenhuma decisão registrada)"), "");
  linhas.push("## Itens de ação", "");
  if (ata.acoes.length) {
    linhas.push("| Ação | Responsável | Prazo |", "| --- | --- | --- |");
    for (const a of ata.acoes) {
      linhas.push("| " + escaparMd(a.descricao) + " | " +
        escaparMd(a.responsavel || "a definir") + " | " +
        escaparMd(dataBr(a.prazo || "a definir")) + " |");
    }
  } else linhas.push("- (nenhum item de ação registrado)");
  linhas.push("", "## Pendências", "", ...lista(ata.pendencias, "(nenhuma pendência registrada)"), "");
  linhas.push("---", "", "_Ata gerada localmente pelo Ata Fácil a partir da transcrição, com revisão humana antes da exportação. Nenhum dado saiu da máquina._", "");
  return linhas.join("\n");
}
function escapar(texto) {
  return texto.replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;").replace(/'/g, "&#39;");
}
function paraHtml(ata) {
  const lista = (itens, vazio) => "<ul>" + (itens.length
    ? itens.map((i) => "<li>" + escapar(i) + "</li>").join("")
    : "<li>" + escapar(vazio) + "</li>") + "</ul>";
  const acoes = ata.acoes.length
    ? "<table><thead><tr><th>Ação</th><th>Responsável</th><th>Prazo</th></tr></thead><tbody>" +
      ata.acoes.map((a) => "<tr><td>" + escapar(a.descricao) + "</td><td>" +
        escapar(a.responsavel || "a definir") + "</td><td>" +
        escapar(dataBr(a.prazo || "a definir")) + "</td></tr>").join("") + "</tbody></table>"
    : "<p>(nenhum item de ação registrado)</p>";
  return "<!DOCTYPE html>\n<html lang=\"pt-BR\">\n<head>\n<meta charset=\"utf-8\">\n<title>" +
    escapar(ata.titulo) + "</title>\n" +
    "<meta http-equiv=\"Content-Security-Policy\" content=\"default-src 'none'; style-src 'unsafe-inline'\">\n" +
    "<style>body{font-family:Georgia,serif;color:#2e1b12;background:#f3e9d7;max-width:820px;margin:2rem auto;padding:0 1.2rem;line-height:1.55}" +
    "h1{color:#6b1229;border-bottom:3px solid #6b1229}h2{color:#6b1229}" +
    "table{border-collapse:collapse;width:100%;background:#fffaf0}th,td{border:1px solid #cbb894;padding:.5rem .7rem;text-align:left}" +
    "th{background:#6b1229;color:#f3e9d7}@media print{body{background:#fff}}</style>\n</head>\n<body>\n<h1>" +
    escapar(ata.titulo) + "</h1>\n" +
    (ata.dataIso ? "<p><strong>Data:</strong> " + escapar(dataBr(ata.dataIso)) + "</p>\n" : "") +
    "<h2>Participantes</h2>" + lista(ata.participantes, "(não identificados)") +
    "<h2>Pauta</h2>" + lista(ata.pauta, "(sem pauta registrada)") +
    "<h2>Decisões</h2>" + lista(ata.decisoes, "(nenhuma decisão registrada)") +
    "<h2>Itens de ação</h2>" + acoes +
    "<h2>Pendências</h2>" + lista(ata.pendencias, "(nenhuma pendência registrada)") +
    "<p><em>Ata gerada localmente pelo Ata Fácil. Para PDF: imprimir (Ctrl+P) e salvar como PDF.</em></p>\n</body>\n</html>\n";
}
function baixar(nome, conteudo, tipo) {
  const blob = new Blob([conteudo], { type: tipo });
  const url = URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url; a.download = nome;
  document.body.appendChild(a); a.click(); a.remove();
  URL.revokeObjectURL(url);
}
function gerar() {
  const texto = el("transcricao").value;
  if (!texto.trim()) {
    el("nota-entrada").textContent = "Cole a transcrição antes de gerar a ata.";
    return;
  }
  if (texto.length > LIMITE_CARACTERES || texto.split(/\r?\n/).length > LIMITE_LINHAS) {
    el("nota-entrada").textContent = "Transcrição acima do limite de " +
      LIMITE_CARACTERES + " caracteres / " + LIMITE_LINHAS + " linhas. Divida em partes menores.";
    return;
  }
  if (texto.includes("\u0000")) {
    el("nota-entrada").textContent = "A transcrição contém bytes nulos (arquivo binário?).";
    return;
  }
  let referencia = null;
  if (el("data").value.trim()) {
    const iso = isoDeBr(el("data").value);
    if (iso) {
      const [ano, mes, dia] = iso.split("-").map(Number);
      referencia = dataValida(ano, mes - 1, dia);
    } else {
      el("data").setAttribute("aria-invalid", "true");
      el("nota-entrada").textContent = "Data da reunião inválida: use dd/mm/aaaa (ex.: 16/12/2026).";
      return;
    }
  }
  const ata = extrair(texto, referencia);
  if (ata.titulo && !el("titulo").value.trim()) el("titulo").value = ata.titulo;
  if (ata.dataIso && !el("data").value) el("data").value = dataBr(ata.dataIso);
  el("participantes").value = ata.participantes.join("\n");
  el("pauta").value = ata.pauta.join("\n");
  el("decisoes").value = ata.decisoes.join("\n");
  el("pendencias").value = ata.pendencias.join("\n");
  const lista = el("acoes-lista");
  lista.replaceChildren();
  for (const acao of ata.acoes) lista.appendChild(linhaAcao(acao));
  const avisos = [];
  if (!ata.participantes.length) avisos.push("nenhum participante identificado");
  const semResp = ata.acoes.filter((a) => !a.responsavel).length;
  const semPrazo = ata.acoes.filter((a) => !a.prazo).length;
  if (semResp) avisos.push(semResp + " ação(ões) sem responsável");
  if (semPrazo) avisos.push(semPrazo + " ação(ões) sem prazo");
  if (!ata.decisoes.length) avisos.push("nenhuma decisão reconhecida pelas regras");
  el("avisos").textContent = avisos.length
    ? "Confira na revisão: " + avisos.join("; ") + "."
    : "Ata gerada. Revise cada item antes de exportar.";
  el("nota-entrada").textContent = "Extração local concluída: " + ata.decisoes.length +
    " decisão(ões), " + ata.acoes.length + " ação(ões), " + ata.pendencias.length + " pendência(s).";
}
function montarPrevia(ata) {
  const previa = el("previa");
  previa.replaceChildren();
  const titulo = document.createElement("h1"); titulo.textContent = ata.titulo;
  previa.appendChild(titulo);
  if (ata.dataIso) {
    const p = document.createElement("p");
    p.textContent = "Data: " + dataBr(ata.dataIso);
    previa.appendChild(p);
  }
  const secao = (nome, itens, vazio) => {
    const h = document.createElement("h2"); h.textContent = nome; previa.appendChild(h);
    const ul = document.createElement("ul");
    for (const item of (itens.length ? itens : [vazio])) {
      const li = document.createElement("li"); li.textContent = item; ul.appendChild(li);
    }
    previa.appendChild(ul);
  };
  secao("Participantes", ata.participantes, "(não identificados)");
  secao("Pauta", ata.pauta, "(sem pauta registrada)");
  secao("Decisões", ata.decisoes, "(nenhuma decisão registrada)");
  const h = document.createElement("h2"); h.textContent = "Itens de ação"; previa.appendChild(h);
  if (ata.acoes.length) {
    const tabela = document.createElement("table");
    const cab = document.createElement("tr");
    for (const nome of ["Ação", "Responsável", "Prazo"]) {
      const th = document.createElement("th"); th.textContent = nome; cab.appendChild(th);
    }
    tabela.appendChild(cab);
    for (const a of ata.acoes) {
      const tr = document.createElement("tr");
      for (const valor of [a.descricao, a.responsavel || "a definir", dataBr(a.prazo || "a definir")]) {
        const td = document.createElement("td"); td.textContent = valor; tr.appendChild(td);
      }
      tabela.appendChild(tr);
    }
    previa.appendChild(tabela);
  } else {
    const p = document.createElement("p"); p.textContent = "(nenhum item de ação registrado)";
    previa.appendChild(p);
  }
  secao("Pendências", ata.pendencias, "(nenhuma pendência registrada)");
}

el("data").addEventListener("input", mascaraDataBr);
el("botao-gerar").addEventListener("click", gerar);
el("botao-exemplo").addEventListener("click", () => {
  el("transcricao").value = EXEMPLO;
  el("titulo").value = "";
  el("data").value = "";
  gerar();
  el("nota-entrada").textContent += " (Exemplo fictício, só para demonstração.)";
});
el("botao-nova-acao").addEventListener("click", () => {
  el("acoes-lista").appendChild(linhaAcao({ descricao: "", responsavel: "", prazo: "" }));
});
el("botao-md").addEventListener("click", () => {
  baixar("ata.md", paraMarkdown(ataEditada()), "text/markdown;charset=utf-8");
  el("nota-exportar").textContent = "Markdown baixado.";
});
el("botao-html").addEventListener("click", () => {
  baixar("ata.html", paraHtml(ataEditada()), "text/html;charset=utf-8");
  el("nota-exportar").textContent = "HTML baixado (abra e imprima para PDF).";
});
el("botao-imprimir").addEventListener("click", () => {
  montarPrevia(ataEditada());
  window.print();
});
el("botao-copiar").addEventListener("click", async () => {
  try {
    await navigator.clipboard.writeText(paraMarkdown(ataEditada()));
    el("nota-exportar").textContent = "Markdown copiado.";
  } catch {
    el("nota-exportar").textContent = "Não foi possível copiar automaticamente: baixe o Markdown.";
  }
});
document.querySelector?.("[data-estado=\"carregando\"]")?.remove();
