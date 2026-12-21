# Produto: Ata Fácil, ata de reunião 100% local, sem nuvem



## Persona
Quem sente a dor que este projeto resolve, no contexto de uso real
descrito no README. Sem persona inventada além do uso documentado.

## Métrica de sucesso
A tarefa principal conclui sem erro e sem vazamento: suíte verde,
console limpo, demonstração abrindo e fluxo principal executável de
ponta a ponta por um usuário novo seguindo o "Como usar".

## Critérios de aceite
- Fluxo principal funciona como documentado, com estados de erro claros.
- Nenhum dado sai do dispositivo/serviço sem necessidade declarada
  (ver PRIVACY.md quando aplicável).
- Acessível por teclado, com foco visível e movimento reduzido.
- Regressão coberta por teste automatizado no CI.

## Produto, persona e métricas (ESP-01)

Jobs-to-be-done (JTBD): quando a reunião acaba e sobra só a transcrição, quero a ata com decisões, ações com responsável e prazo, pauta e pendências sem mandar a conversa para a nuvem, para ninguém sair sem saber o que ficou decidido.

Métrica North Star: atas geradas, revisadas e exportadas a partir de transcrição, por semana de uso. Definição registrada neste documento; a demo e o CLI rodam locais sem telemetria, então nenhum valor é afirmado sem o registro de quem usa.

Métrica de guarda: nenhum texto sai da máquina em nenhuma rota, e o que a regra não reconhece não é inventado, fica fora com aviso do que faltou.

## Árvore de oportunidade e solução (ESP-01, baseline A131)

Método de Teresa Torres (Product Talk): resultado mensurável no topo, oportunidades do cliente no meio, soluções comparadas embaixo e teste de suposição antes de construir a próxima evolução.

Resultado: aumentar as atas geradas, revisadas e exportadas, que é a North Star acima, sem enviar a reunião para servidor nenhum.

Oportunidades derivadas da dor documentada no README:

- A reunião acaba e ninguém sabe exatamente o que foi decidido, quem ficou de fazer o quê e até quando.
- Transformar o paredão da transcrição em ata continua manual, mesmo com a transcrição automática já existindo.
- O atalho comum é mandar a conversa interna, com nome de cliente, valor e estratégia, para um serviço de nuvem.
- Decisão dita de forma indireta escapa de qualquer extração, e ata inventada é pior que ata incompleta avisada.

Soluções comparadas:

| Solução | Como ataca a oportunidade | Custo e risco | Decisão |
|---|---|---|---|
| Extração determinística por regras auditáveis em pt-BR, local, com linha de origem de cada item e revisão editável | Ata sai na máquina, cada item conferível na transcrição, sem chave de API nem custo por uso | Regra não reconhece decisão indireta; limite declarado e aviso do que faltou | Adotada: resolve organização sem trocar por exposição, que é a dor inteira |
| Modelo de linguagem em nuvem resumindo a transcrição | Entende decisão indireta e escreve ata fluente | A reunião inteira sai da máquina, com custo por uso e item sem linha de origem conferível | Descartada: quebra a guarda de não sair da máquina, razão de existir do produto |
| Modelo de linguagem local no aparelho de quem usa | Entende mais que regra sem sair da máquina | Pede hardware e download grandes, resultado varia e a origem de cada item fica opaca | Adiada: só reconsiderar se o teste de suposição abaixo mostrar que a regra perde decisão demais |
| Ata manual por quem secretariou a reunião | Contexto humano completo | Depende de pessoa, demora e varia; é o estado atual que gera a dor | Descartada como rota única: a revisão humana continua no fluxo, sobre a ata gerada |

Teste de suposição da próxima evolução (mais casos no conjunto dourado a partir de transcrições reais anonimizadas, hoje no roadmap): hipótese declarada de que formatos de outros gravadores e ferramentas locais fazem a extração perder decisão e ação que o conjunto dourado atual não cobre. Método barato antes de construir: rodar o avaliador em transcrições anonimizadas de formatos novos e contar decisão e ação reconhecidas contra a leitura manual. Limiar declarado antes, como hipótese e não como fato: só ampliar regra para formato novo se ele perder pelo menos 1 decisão ou ação em cada ata avaliada desse formato. Perda menor que isso entra como caso de regressão, sem regra nova.

## Classificação de Kano das funcionalidades (ESP-01, baseline A158)

Método de Kano e outros (1984): cada funcionalidade é classificada pelo efeito assimétrico de presença e ausência sobre a satisfação. Origem desta classificação: hipótese registrada com evidência do uso documentado no README, sem amostra de usuários; por isso nenhum coeficiente de satisfação ou de insatisfação é afirmado. Quando houver amostra, aplica-se o par de perguntas funcional e disfuncional e registram-se os coeficientes.

| Funcionalidade | Situação | Classe | Justificativa |
|---|---|---|---|
| Nenhum texto sai da máquina, provado por teste e por CI | Existente | Obrigatória | É a promessa que autoriza colar conversa interna; quebrar isso reprova o produto inteiro |
| Decisões, ações com responsável e prazo, participantes, pauta e pendências extraídos | Existente | Obrigatória | É o objeto mínimo chamado ata; faltar um desses campos devolve o trabalho manual |
| Aviso do que faltou, sem inventar item não reconhecido | Existente | Obrigatória | Ata incompleta avisada é utilizável; ata completa inventada destrói a confiança |
| Linha de origem de cada item na transcrição | Existente | Atrativa | Quem usa espera a ata; conferir cada decisão na linha exata de onde saiu surpreende e acelera a revisão |
| Revisão editável de cada campo antes de exportar | Existente | Desempenho | Quanto mais fácil corrigir e completar, menos a regra imperfeita pesa |
| Exportação em Markdown, HTML, impressão em PDF e JSON no CLI | Existente | Desempenho | Cada destino a menos é retrabalho para quem arquiva e distribui a ata |
| Prazo relativo entendido a partir da data da reunião | Existente | Atrativa | Até sexta-feira virar data certa sem conta manual não é esperado de extrator por regra |
| Upload e arrastar arquivo de texto na demo | Candidata | Desempenho | Elimina o copiar e colar de transcrição longa; já está no roadmap |
| Rótulos visíveis nos campos editáveis de ação | Candidata | Obrigatória | Campo sem rótulo visível reprova uso por quem navega com tecnologia assistiva; já está no roadmap como correção |
| Transcrição de áudio dentro do produto | Candidata | Indiferente | O README declara que o núcleo é texto para ata e a transcrição local já existe fora; embutir não melhora a ata |
| Resumo criativo que reescreve a reunião com palavras novas | Candidata | Reversa | Reescrever decisão com palavra que ninguém disse fere a guarda de não inventar; fora sem justificativa registrada |

Regra de decisão: funcionalidade obrigatória incompleta reprova o lançamento, mesmo com atrativas prontas. Indiferente e reversa não entram sem justificativa registrada neste documento.
