# Modelo de ameaças — Ata Fácil

## Ativos

1. **A transcrição da reunião** — pode conter nome de cliente, valor,
   estratégia e dado pessoal. É o ativo principal: não pode vazar.
2. **A integridade da ata** — decisão ou responsável adulterado vira
   compromisso errado.
3. **O repositório e a demo publicada** — cadeia de suprimentos.

## Fronteiras de confiança

- A transcrição colada é **entrada não confiável** (pode vir de qualquer
  ferramenta, inclusive com payload embutido por terceiro).
- Não há backend, conta, banco nem chamada externa: a fronteira é a
  própria máquina do usuário (CLI) ou a aba do navegador (demo).

## Prova de que nada sai da máquina

| Camada | Evidência verificável |
| --- | --- |
| Núcleo Python | Nenhum import de `socket`/`urllib`/`http.client`/`requests`/`httpx`/`aiohttp` em `src/` — teste `test_nucleo_sem_import_de_rede` e grep no job de CI |
| Demo | Nenhum `fetch`/`XMLHttpRequest`/`WebSocket`/`EventSource`/`sendBeacon` em `docs/app.js` — teste + CI; CSP `connect-src 'none'` impede a chamada mesmo se o código mudar |
| Dependências | Runtime com zero dependências; dev auditado (pip-audit, Trivy, Socket Firewall) |
| Exportação | Download local via Blob / arquivo local; impressão pelo navegador |

## Ameaças e mitigações (OWASP Top 10:2025, recorte aplicável)

| Ameaça | Mitigação |
| --- | --- |
| XSS via transcrição (payload colado executa na demo ou no HTML exportado) | Demo só usa `value`/`textContent`, nunca `innerHTML` com dado do usuário; HTML exportado com `html.escape` em todo campo e CSP `default-src 'none'`; fuzz + variantes de payload em teste |
| DoS por entrada gigante ou reunião enorme | Limites de 200.000 caracteres, 20.000 linhas e 1.000 participantes; leitura de arquivo/stdin com teto (recusa sem carregar tudo na memória); extração linear no nº de participantes (índice por nome, sem regex por sentença — teste de desempenho com teto); binário (byte nulo) recusado; controles C0/C1, bidi e zero-width removidos |
| Injeção em Markdown (quebrar estrutura, forjar link/imagem tracker na ata exportada) | TODOS os campos do Markdown escapados e achatados para uma linha (título, participantes, pauta, decisões, pendências e tabela), no Python e na demo; payload de teste cobre imagem externa, `javascript:` e HTML cru |
| Ata inventada ou invertida (extração alucina decisão/responsável) | Regras determinísticas sem modelo de linguagem; guarda de negação/pergunta ("não foi aprovado", "perguntou se foi aprovado" viram pendência, nunca decisão); compromisso com "está pendente" continua ação com responsável/prazo; item guarda a linha de origem; revisão humana obrigatória no fluxo; avisos do que faltou; conjunto dourado no CI |
| Segredo vazado no repositório | Gitleaks histórico completo + trava de configuração, TruffleHog verificado, secret scanning + push protection, pre-commit |
| Cadeia de suprimentos | `uv.lock`, pip-audit, Trivy, Socket Firewall sobre o lockfile congelado com hashes, Dependabot com cooldown de 7 dias, Actions por SHA (inclusive setup-trivy) + `actions.lock`, ferramentas de CI por versão exata via pipx, zizmor, Scorecard, Dependency Review, Semgrep e CodeQL (Python + JS da demo), pre-commit e fuzz dedicado em CI |
| Site publicado vulnerável | ZAP DAST semanal, `security.txt`, console silencioso verificado, frame-buster (Pages não permite header), CSP sem `frame-ancestors` em meta |
| Clickjacking da demo | Frame-buster em JS (compensação documentada: GitHub Pages não permite `X-Frame-Options` por header) |

## Fora de escopo / não aplicável

- Container: não há imagem Docker (CLI + site estático).
- Modelo de ML: nenhum peso é carregado; não há transcrição de áudio
  nem modelo de linguagem — a extração é por regras locais.
- Autenticação/autorização: não há contas nem backend.
- PWA/service worker: não é PWA; nada é cacheado além do navegador.
- Domínio próprio: demo no `github.io` padrão.

## Resposta a incidente

1. Confirmar e reproduzir localmente; 2. corrigir na mesma passada e
re-verificar (testes + CI); 3. se houve segredo exposto, rotacionar a
credencial antes de qualquer outra ação; 4. registrar o ocorrido e a
correção neste documento e no `CHANGELOG.md` quando relevante.
Relato privado: ver `SECURITY.md`.

- **Canary token (A49) PLANTADA 13/12/2026:** https://canarytokens.com/traffic/027caxcgiz9wo792umqxm775p/contact.php — alerta para o e-mail de monitoramento do mantenedor se acessada. Tipo URL (nunca credencial); nunca acessada por nós.
