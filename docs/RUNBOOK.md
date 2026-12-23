# Runbook de operação: Ata Fácil

Procedimento de operação derivado do README, dos workflows em
`.github/workflows/` e de `docs/ROLLBACK.md` e `docs/SLO.md` deste
repositório. Sem endpoint, contato ou etapa inventados: o que não
existe aqui não está neste roteiro.

## Escopo

Ata de reunião 100% local, sem nuvem: o núcleo Python não importa módulo de rede e a demo roda inteira no navegador, com CSP `connect-src 'none'`. Não há servidor deste projeto para operar.

## Subida local

- Terminal (Python 3.12+): `pip install .` ou `uv sync --extra dev`;
  testes com `uv run pytest` e lint com `uv run ruff check src tests`.
- Demo: os arquivos estáticos vivem em `docs/` (`index.html`,
  `styles.css`, `app.js`); sirva essa pasta com qualquer servidor
  estático local para conferir antes de publicar.

## Publicação

- Push na `main` dispara `.github/workflows/pages.yml`, que publica a
  pasta `docs` no GitHub Pages em
  https://manoelvictord.github.io/ata-facil/ .
- Release sai por tag, pelo workflow `release.yml`.

## Saúde e verificação

- `uptime.yml` roda de hora em hora e confere a demo publicada.
- Verificação local: `uv run pytest`, ruff limpo e demo abrindo com
  console limpo; a CSP da página deve continuar impondo
  `connect-src 'none'`, pois nada pode sair do navegador do usuário.

## Incidente

- Demo quebrada após push: confira `pages.yml` na aba Actions; como a extração é local, incidente nunca envolve dado de reunião em servidor, porque esse servidor não existe.
- Registre o que foi observado, o commit em produção e o horário
  antes de corrigir; correção entra pelo fluxo normal, com CI verde,
  nunca por edição direta no artefato publicado.
- Vulnerabilidade ou segredo exposto nunca vai para issue pública:
  siga o canal privado de `SECURITY.md` e o roteiro de
  `INCIDENT-RESPONSE.md` quando ele existir na raiz.

## Rollback

- Identifique a última release ou tag boa em GitHub Releases.
- Restaure o artefato dela (no Pages, redeploy do commit da tag; em
  serviço ou binário, a imagem ou o instalador da release), sem tocar
  dado do usuário, conforme `docs/ROLLBACK.md`.
- Verifique depois da restauração: página ou serviço abrindo, console
  limpo e suíte verde no commit restaurado.
- Registre causa e correção no `CHANGELOG.md` antes de nova release.

## Contatos e papéis

- Mantenedor: conta `ManoelVictorD` no GitHub, dona deste repositório.
- Dúvida de uso e bug: templates de issue do repositório, sem dado
  pessoal nem segredo, conforme `SUPPORT.md`.
- Segurança: somente o relato privado descrito em `SECURITY.md`.
- Não há plantão, telefone nem e-mail de suporte publicados neste
  repositório; não prometa prazo de resposta que não esteja em
  `SUPPORT.md` ou `docs/SLO.md`.
