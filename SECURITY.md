# Segurança — Ata Fácil

## Versões suportadas

| Versão | Suporte |
|---|---|
| 1.0.x (atual: 1.0.0) | Sim, correções de segurança |
| anteriores a 1.0.0 | Não |


## Relatar uma vulnerabilidade

Use o **relato privado de vulnerabilidades** do GitHub neste repositório
(aba *Security* → *Report a vulnerability*) ou escreva para
victorduarterabelo@gmail.com. Não abra issue pública com detalhe de
exploração antes da correção. Resposta inicial em até 7 dias.

## O que este projeto promete

- **Nada sai da máquina.** O núcleo Python não importa módulo de rede
  (socket, urllib, requests, httpx etc.) e a demo não usa API de rede
  (fetch, WebSocket, beacon) — provado por teste e por job de CI.
  A CSP da demo impõe `connect-src 'none'`.
- **Transcrição é dado, nunca código.** Limites de tamanho, binário
  recusado, HTML exportado escapado, nenhum `innerHTML` com texto do
  usuário na demo.
- **Sem segredos e sem dependências de runtime.** Só biblioteca padrão;
  dependências de desenvolvimento auditadas (pip-audit, Trivy, Socket
  Firewall, Dependabot) e Actions fixadas por SHA com `actions.lock`.

## O que ele não faz

Não transcreve áudio, não grava reunião, não sincroniza com nuvem,
não tem contas nem backend. Quem roda o CLI já tem acesso ao arquivo
que lê; o controle de acesso é do sistema de arquivos do operador.
