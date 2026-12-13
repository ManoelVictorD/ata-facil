# Arquitetura — Ata Fácil

```
transcrição (texto colado)
        │
        ▼
validacao.py ── limites, binário recusado, controles removidos
        │
        ▼
extracao.py ─── 1ª passada: cabeçalhos + falantes (participantes, pauta)
        │       2ª passada: decisões, ações, pendências (linha de origem)
        ├── prazos.py ── prazo absoluto/relativo → ISO, sem inventar
        ▼
modelos.Ata ──── revisão humana editável (demo) / conferência (CLI)
        │
        ▼
render.py ────── Markdown · HTML autossuficiente escapado (imprimir = PDF)
```

- **Zero rede por construção:** nenhum módulo importa rede; a demo
  impõe `connect-src 'none'` na CSP. Teste e CI provam os dois.
- **Determinístico:** mesma transcrição + mesma data ⇒ mesma ata.
  O conjunto dourado (`examples/avaliacao.json`) trava regressões.
- **Demo espelha o núcleo:** `docs/app.js` reimplementa as mesmas
  regras em JS puro para a revisão editável no navegador.
