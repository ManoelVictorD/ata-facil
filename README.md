# Ata Fácil — ata de reunião 100% local, sem nuvem

> Cole a transcrição da reunião. Receba a ata organizada — decisões,
> itens de ação com responsável e prazo, participantes, pauta e
> pendências — **sem enviar nada para servidor nenhum**.

**Demo ao vivo:** https://manoelvictord.github.io/ata-facil/
(roda inteira no seu navegador; a CSP da página impõe `connect-src 'none'`)

## Captura de tela

![Captura de tela da interface do projeto](tests/visual/baseline-desktop.png)

## A dor

Reunião acaba, ninguém sabe exatamente o que foi decidido, quem ficou de
fazer o quê e até quando. A transcrição automática existe (da chamada,
do gravador, da ferramenta local), mas transformar aquele paredão de
texto em ata continua manual — ou vai para um serviço de nuvem que lê
conversa interna da empresa, com nome de cliente, valor e estratégia.
Para quem trata LGPD a sério, mandar a reunião inteira para fora só para
resumir é trocar um problema de organização por um problema de exposição.

O Ata Fácil resolve o meio do caminho: o texto entra, a ata sai, e o
dado **não sai da máquina** — nem no CLI, nem na demo. Não é promessa de
marketing: o núcleo Python não importa nenhum módulo de rede e a demo
não usa nenhuma API de rede; os dois fatos são provados por teste
automatizado e por job de CI a cada push.

## Como usar

### No navegador (sem instalar nada)

1. Abra a demo, cole a transcrição (ou clique em **Carregar exemplo
   fictício** para ver o formato).
2. Clique em **Gerar ata** e revise cada campo — tudo é editável.
3. Exporte em **Markdown**, **HTML**, **impressão/PDF** ou copie o Markdown.

### No terminal (Python 3.12+)

```bash
pip install .            # ou: uv sync --extra dev
ata-facil gerar examples/transcricao-exemplo.txt --data 2026-12-10 -o ata.md
ata-facil gerar reuniao.txt --formato html -o ata.html   # abrir e imprimir = PDF
cat reuniao.txt | ata-facil gerar --formato json
ata-facil avaliar        # conjunto dourado embutido: 5/5 casos
```

## O que a extração reconhece

Extração **determinística por regras auditáveis** em pt-BR — sem modelo
de linguagem, sem chave de API, sem custo por uso. Cada item guarda a
linha da transcrição de onde saiu, para conferir antes de exportar.

| Elemento | Como é reconhecido |
| --- | --- |
| Participantes | Cabeçalho `Participantes:`/`Presentes:` e falantes no formato `Nome:` (com ou sem timestamp `[00:12]`) |
| Pauta | Cabeçalho `Pauta:` com itens separados por `;` ou lista com marcadores logo abaixo |
| Decisões | Marcas como “ficou decidido”, “decidimos”, “foi aprovado”, “ficou definido”, “acordamos”, “vamos adotar” |
| Itens de ação | `Ação: … — responsável: … — prazo: …`, `@Nome …`, “Nome vai/precisa/deve/ficou de …”, “Eu fico responsável por …” (do falante) |
| Prazo | `até 17/12/2026`, `até 20 de dezembro`, `até amanhã`, `até sexta-feira`, `em 3 dias`, `próxima semana`, `fim do mês` — relativos à data da reunião |
| Pendências | “pendente”, “em aberto”, “aguardando”, “a definir”, “ainda não foi decidido” |

## Limites honestos

- **Não transcreve áudio.** O núcleo é texto → ata. Se você já tem o
  áudio transcrito por uma ferramenta local da sua escolha, cole o
  texto resultante aqui — o Ata Fácil não grava, não ouve e não promete
  transcrição.
- **Regra não é leitura de mente.** Decisão dita de forma indireta
  (“acho que o caminho é esse mesmo…”) pode não ser reconhecida. Por
  isso a revisão editável é parte do fluxo, não enfeite: confira,
  complete e só então exporte. O que a regra não reconhece **não é
  inventado** — fica fora e o aviso aponta o que faltou (ação sem
  responsável, sem prazo, nenhuma decisão reconhecida).
- **Prazo relativo precisa da data da reunião** (`--data` ou cabeçalho
  `Data:`). Sem ela, o prazo fica como texto original, sem data inventada.
- Limites de entrada: 200.000 caracteres / 20.000 linhas / 1.000
  participantes por transcrição (leitura com teto: arquivo gigante é
  recusado sem ocupar a memória).

## Privacidade e segurança

- Zero dependências de runtime (só biblioteca padrão do Python).
- Zero import de rede no núcleo e zero API de rede na demo — testes
  `test_nucleo_sem_import_de_rede` e `test_demo_sem_api_de_rede_e_csp_fechada`
  + job de CI “Console silencioso e zero rede (A39)”.
- Transcrição é dado não confiável: limites de tamanho, binário recusado,
  caracteres de controle removidos, HTML exportado sempre escapado
  (XSS da transcrição não executa), fuzz com 500 entradas no CI.
- Modelo de ameaças completo em [THREAT-MODEL.md](THREAT-MODEL.md);
  relato de vulnerabilidade em [SECURITY.md](SECURITY.md).

## Estrutura

```
src/ata_facil/   extracao.py (regras) · prazos.py · render.py (MD/HTML)
                 validacao.py · avaliacao.py + avaliacao.json (conjunto
                 dourado embutido) · cli.py
docs/            demo do GitHub Pages (mesma extração em JS puro)
examples/        transcrição de exemplo (fictícia) + avaliacao.json
tests/           extração, prazos, render/CLI, fuzz e prova de zero rede
```

## Testes

```bash
uv sync --extra dev
uv run pytest
uv run ruff check src tests && uv run ruff format --check src tests
```

- **Canary token (A49):** tripwire de detecção — https://canarytokens.com/traffic/027caxcgiz9wo792umqxm775p/contact.php — se alguém acessar essa URL, um alerta vai para o e-mail de monitoramento do mantenedor. Tipo URL, nunca credencial; a URL nunca é acessada por nós.

## Próximos passos / Roadmap

- Upload/arrastar arquivo `.txt`/`.md` na demo (hoje é colar o texto).
- Rótulos visíveis nos campos editáveis de ação na demo (hoje o rótulo
  fica no placeholder/`aria-label`).
- Mais casos no conjunto dourado a partir de transcrições reais
  anonimizadas (formatos de outros gravadores e ferramentas locais).
- Leitura real de console da demo no CI (hoje a trava A39 é por grep
  com auto-teste; a meta é navegador headless gratuito).

## Licença

MIT — ver [LICENSE](LICENSE). Feito por Manoel Victor Duarte.
IA Aplicada · Dados · Cloud · LGPD · Cybersecurity


Matriz de camadas de testes (baseline A65): [docs/MATRIZ-TESTES.md](docs/MATRIZ-TESTES.md).
