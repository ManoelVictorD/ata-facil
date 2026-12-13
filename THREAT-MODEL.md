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

## Cobertura por catálogo de ameaças (A57–A64) — 13/12/2026

Fechamento da auditoria integral: cobertura declarada **por catálogo e por
superfície**, nunca absoluta. Catálogos: OWASP Top10 2025/ASVS 5/API 2023/
LLM+Agentic 2026/MCP, MITRE ATT&CK/ATLAS, CWE Top25 2025, NIST CSF2/SSDF/
AI RMF, CIS v8.1, CISA KEV, STRIDE/LINDDUN, SLSA v1.2, LGPD/ANPD.
Superfície deste repo: web.
Nível ASVS (A58): L1 aplicável (estático/sem login). Achado mapeia ASVS+OWASP+CWE.
Evidência automatizada presente: Gitleaks+TruffleHog `--results=verified,unknown` (action injeta `--fail`; repetir a flag quebra o CLI — provado em log 13/12); ZAP baseline agendado; fuzz em CI; uptime horário Pages (A28); console silencioso A39 em CI.
KEV∩inventário (A60): catálogo CISA KEV 2026.12.11 (11/12/2026) × alertas
Dependabot abertos = **0 matches** em 13/12/2026 (alertas abertos: 0).
SLSA (A61): sem release pública binária: N/A registrado (A61); SBOM em CI cobre o inventário. LLM/agente (A59): sem LLM/agente/MCP neste repo: linhas 14–17/36–37 N/A por superfície (A59).
Humano (A63): callback em número conhecido + dupla aprovação para mudança
sensível; voz/vídeo/rosto não autenticam. Resposta (A64): plano em
`INCIDENT-RESPONSE.md`; tabletop simulado registrado em 13/12/2026,
próximo trimestral até 2027-03-13; restore drill onde houver dados
persistentes (ver exceções/gatilhos neste documento, se houver).
Toda vulnerabilidade, ainda que improvável, entra na matriz ou é N/A por
superfície inexistente — probabilidade baixa nunca exclui ameaça.

| # | Ameaça (catálogo) | Aplicação | Prevenção/detecção/teste/evidência ou motivo do N/A |
|---|---|---|---|
| 1 | Broken Access Control/IDOR/BOLA | N/A | superfície inexistente neste repo (auth/backend) — nunca por improbabilidade |
| 2 | Misconfiguration/headers/CSP | aplicável | controles da baseline + evidência em CI (ver acima) |
| 3 | Supply chain/pacote malicioso | aplicável | controles da baseline + evidência em CI (ver acima) |
| 4 | Injection | N/A | superfície inexistente neste repo (backend/ia/mcp) — nunca por improbabilidade |
| 5 | XSS | aplicável | controles da baseline + evidência em CI (ver acima) |
| 6 | SSRF | N/A | superfície inexistente neste repo (backend/mcp) — nunca por improbabilidade |
| 7 | Auth quebrada/credential stuffing | N/A | superfície inexistente neste repo (auth) — nunca por improbabilidade |
| 8 | Phishing/deepfake IA (humano) | aplicável | controles da baseline + evidência em CI (ver acima) |
| 9 | Segredo vazado | aplicável | controles da baseline + evidência em CI (ver acima) |
| 10 | Crypto fraca/JWT | N/A | superfície inexistente neste repo (auth/backend) — nunca por improbabilidade |
| 11 | Desserialização/upload/path traversal | N/A | superfície inexistente neste repo (backend/desktop/mcp) — nunca por improbabilidade |
| 12 | XXE/zip-slip | N/A | superfície inexistente neste repo (backend/desktop) — nunca por improbabilidade |
| 13 | Rate limit/custo/DoS | N/A | superfície inexistente neste repo (backend/ia/mcp) — nunca por improbabilidade |
| 14 | Prompt injection | N/A | superfície inexistente neste repo (ia/mcp) — nunca por improbabilidade |
| 15 | Excessive agency/tool misuse MCP | N/A | superfície inexistente neste repo (ia/mcp) — nunca por improbabilidade |
| 16 | Tool poisoning/memória/RAG | N/A | superfície inexistente neste repo (ia/mcp) — nunca por improbabilidade |
| 17 | Vazamento prompt/PII em LLM | N/A | superfície inexistente neste repo (ia/mcp) — nunca por improbabilidade |
| 18 | Modelo ML malicioso/pickle | N/A | superfície inexistente neste repo (ia/ml) — nunca por improbabilidade |
| 19 | CI/CD poisoning/PPE | aplicável | controles da baseline + evidência em CI (ver acima) |
| 20 | Conta bot/GitHub roubada | aplicável | controles da baseline + evidência em CI (ver acima) |
| 21 | KEV sem patch | aplicável | controles da baseline + evidência em CI (ver acima) |
| 22 | Container/K8s privilegiado | N/A | superfície inexistente neste repo (docker/k8s) — nunca por improbabilidade |
| 23 | Cloud IAM/rede exposta | N/A | superfície inexistente neste repo (cloud/k8s) — nunca por improbabilidade |
| 24 | IoT credencial/OTA/debug | N/A | superfície inexistente neste repo (iot) — nunca por improbabilidade |
| 25 | Mobile storage/pinning | N/A | superfície inexistente neste repo (mobile) — nunca por improbabilidade |
| 26 | Desktop auto-update/segredo binário | N/A | superfície inexistente neste repo (desktop) — nunca por improbabilidade |
| 27 | Insider/offboarding | aplicável | controles da baseline + evidência em CI (ver acima) |
| 28 | Físico: tela/dispositivo | aplicável | controles da baseline + evidência em CI (ver acima) |
| 29 | Privacidade/LGPD/RIPD | N/A | superfície inexistente neste repo (auth/backend/dados) — nunca por improbabilidade |
| 30 | Webhook replay/pagamento | N/A | superfície inexistente neste repo (pagamento) — nunca por improbabilidade |
| 31 | Race/TOCTOU | N/A | superfície inexistente neste repo (auth/backend) — nunca por improbabilidade |
| 32 | DNS takeover/email spoof | aplicável | controles da baseline + evidência em CI (ver acima) |
| 33 | Localhost/dev server exposto | aplicável | controles da baseline + evidência em CI (ver acima) |
| 34 | Extensão editor/navegador maliciosa | aplicável | controles da baseline + evidência em CI (ver acima) |
| 35 | Malware que chama LLM/agente atacante | aplicável | controles da baseline + evidência em CI (ver acima) |
| 36 | Data poisoning/backdoor | N/A | superfície inexistente neste repo (ia/ml) — nunca por improbabilidade |
| 37 | Roubo de modelo/inferência | N/A | superfície inexistente neste repo (ia) — nunca por improbabilidade |
| 38 | Backup/ransomware/restore | N/A | superfície inexistente neste repo (backend/dados) — nunca por improbabilidade |
| 39 | Log forjado/ausente | N/A | superfície inexistente neste repo (auth/backend) — nunca por improbabilidade |
| 40 | Licença/acessibilidade/performance | aplicável | controles da baseline + evidência em CI (ver acima) |
