# SLO e recuperação — Ata Fácil — ata de reunião 100% local, sem nuvem

- **Objetivo:** demonstração/serviço disponível e íntegro; orçamento
  de erro mensal de 1% das verificações de uptime (quando há uptime).
- **Detecção:** workflow de uptime/console do CI; falha abre alerta e
  só fecha com recuperação verificada, nunca por silêncio.
- **Recuperação:** rollback pela release anterior (docs/ROLLBACK.md);
  dado local do usuário não é tocado pela recuperação.
- **Revisão:** SLO e orçamento revistos a cada rotação de especialistas.

## Quando chamar uma pessoa (ESP-20, 2026-12-26)

A extração da ata roda no aparelho de quem usa, então o único alerta que
chama pessoa é a demonstração pública fora do ar na sonda horária: quem
chega para testar não consegue, e a ação é republicar a página. Erro de
extração em uma transcrição específica não chama ninguém, porque nenhum
dado sai do aparelho e a correção é de regra, com caso novo na avaliação
determinística, não de plantão. Transcrição recusada por limite ou por
conteúdo binário é resposta esperada do produto, registrada como aviso
para a pessoa, nunca como incidente.
