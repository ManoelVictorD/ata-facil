# Changelog — Ata Fácil

Todas as mudanças relevantes deste projeto são registradas aqui.
Formato baseado em [Keep a Changelog](https://keepachangelog.com/pt-BR/1.1.0/),
versionamento [SemVer](https://semver.org/lang/pt-BR/).

## [Não publicado]

### Corrigido (auditoria 13/12/2026)

- Desempenho: extração linear no nº de participantes (índice por nome,
  sem compilar regex por sentença) no Python e na demo; teto de 1.000
  participantes e teste de desempenho.
- Trava de CI de script inline que nunca disparava (`grep -E -P`
  conflitante) corrigida, com auto-teste da trava.
- Injeção de Markdown fora da tabela: todos os campos escapados e
  achatados, no Python e na demo.
- Negação/pergunta não viram mais "decisão" (viram pendência visível);
  caso novo no conjunto dourado (5/5, agora embutido no pacote —
  `ata-facil avaliar` funciona instalado).
- Demo não inventa mais data inválida (31/02, mês 13) nem diverge do
  Python em rótulos informativos, dedup com prazo e prazo com hífen.
- CLI lê arquivo/stdin com teto; `avaliar` valida o schema do JSON e
  recusa com erro genérico, sem traceback.
- Prazos: overflow de ano 9999 e ano de 3 dígitos não inventam data.
- Validação remove controles C1, bidi e zero-width; título e data da
  reunião validados na borda.
- CI: Semgrep, pre-commit e fuzz dedicado; CodeQL também no JS da
  demo; Dependabot com cooldown; instalações pinadas (pipx/versão
  exata, Socket sobre lockfile com hashes); permissões mínimas.

## [1.0.0] — 2026-12-13

### Adicionado

- Extração determinística e 100% local de ata a partir de transcrição
  colada em pt-BR: participantes, pauta, decisões, itens de ação com
  responsável e prazo, e pendências — cada item com a linha de origem.
- Resolução de prazos absolutos e relativos à data da reunião
  (amanhã, sexta-feira, em N dias, próxima semana, fim do mês).
- CLI `ata-facil gerar` (Markdown/HTML/JSON) e `ata-facil avaliar`
  (conjunto dourado em `examples/avaliacao.json`).
- Demo no GitHub Pages com revisão editável antes de exportar
  (Markdown, HTML, impressão/PDF e cópia), CSP `connect-src 'none'`.
- Zero dependências de runtime e zero import de rede no núcleo,
  provado por teste automatizado e por job de CI.
