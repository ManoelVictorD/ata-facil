# Changelog — Ata Fácil

Todas as mudanças relevantes deste projeto são registradas aqui.
Formato baseado em [Keep a Changelog](https://keepachangelog.com/pt-BR/1.1.0/),
versionamento [SemVer](https://semver.org/lang/pt-BR/).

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
