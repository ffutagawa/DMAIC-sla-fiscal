# DMAIC: atrasos de SLA nos incidentes fiscais de um ERP

**Fabrício Futagawa · Lean Six Sigma Yellow Belt · Governança de TI e gestão de serviços**

O [Painel de Incidentes e SLA](https://github.com/ffutagawa/Painel-incidentes-sla) mostrou que o módulo Fiscal concentrou 8 dos 12 atrasos de agosto a outubro de 2026. Este projeto leva essa pergunta pelo ciclo **DMAIC** (Define, Measure, Analyze, Improve e Control): mede o processo, testa as causas com dados e propõe um piloto com plano de controle.

![Estratificação: sem dados mínimos na abertura, o atraso sobe de 2,5% para 43,8%](imagens/06-estratificacao-dados-minimos.png)

> **Dados fictícios.** A base reúne os 36 chamados fiscais do painel e 36 chamados gerados para ampliar a série. As fases Improve e Control trazem propostas e uma simulação. O piloto ainda não foi executado.

## O caso em cinco fases

| Fase | Pergunta | O que encontrei |
| --- | --- | --- |
| **Define** | Qual problema vale resolver? | O Fiscal tem 36 dos 90 incidentes do painel, mas 8 dos 12 atrasos. Meta: SLA de **79,2% para ≥ 90%** em um piloto de três meses, sem aumentar a reabertura. |
| **Measure** | Como o processo está hoje? | 72 incidentes de mai a out/2026, **79,2% no prazo** (2,3 sigma, 208.333 DPMO). As cartas p e I-MR mostram um processo **estável, mas incapaz**: o atraso vem de causas comuns. |
| **Analyze** | Por que atrasa? | A devolução fiscal soma 10 dos 15 atrasos. **14 dos 15 atrasos** foram de chamados abertos sem chave da NF-e, tipo de operação ou mensagem de erro. Sem esses dados, o atraso sobe de 2,5% para 43,8% (Fisher, p < 0,001). |
| **Improve** | O que mudar? | Formulário com campos obrigatórios, subcategorias de devolução, roteamento direto ao N2 Fiscal e roteiro de triagem com artigo KCS. Na simulação, com 90% dos chamados completos, o SLA esperado é **~93%**. |
| **Control** | Como manter o ganho? | Plano de controle com indicador de entrada (completude), cartas de controle, indicador de equilíbrio (reabertura) e critérios de encerramento. |

## Três achados que mudaram o rumo

1. **A triagem explica só parte do atraso.** O painel sugeria começar pela triagem. Mas, em 10 dos 15 atrasos, o tempo depois da triagem já estoura o prazo sozinho. Era preciso achar o que alonga as duas etapas.
2. **A causa está na entrada do processo.** Chamados sem dados mínimos têm triagem mediana de 69,5 minutos, contra 16 minutos dos completos, e também demoram mais no diagnóstico. A devolução atrasa mais porque 79% dela chega incompleta, não por ser uma categoria mais difícil.
3. **Não é a pessoa, é o processo.** O Analista A parecia mais lento, mas recebeu mais chamados incompletos no rodízio. Comparando chamados parecidos, a diferença entre analistas desaparece (efeito de mistura).

Das sete hipóteses testadas, três foram confirmadas (completude, reatribuições e tempo após a triagem) e quatro não se confirmaram (categoria entre os incompletos, horário de abertura, início do mês e analista). Os testes são não paramétricos e usam correção de Bonferroni.

## Como explorar

- **Site do caso.** Abra `index.html` ou use o endereço exibido em **Settings → Pages** após a publicação. O site conta o caso fase a fase, com os diagramas AS-IS e TO-BE.
- **[Relatório A3](documentos/A3-DMAIC-SLA-fiscal.pdf).** O projeto inteiro em uma página, no formato do Lean.
- **[Project Charter](documentos/Project-Charter-DMAIC-SLA-fiscal.pdf).** Problema, meta, escopo, SIPOC, equipe, cronograma e riscos.
- **[Notebook da análise](analise/dmaic_sla_fiscal.ipynb).** Todas as fases, com código, gráficos, testes de hipótese e a simulação de Monte Carlo.
- **[Planilha de apoio](planilha/DMAIC-SLA-fiscal.xlsx).** Linha de base, Pareto, estratificação, cartas p e I-MR e plano de controle, tudo com fórmulas do Excel.
- **Modelos BPMN 2.0.** [AS-IS](bpmn/01-triagem-incidente-fiscal-as-is.bpmn) e [TO-BE](bpmn/02-triagem-incidente-fiscal-to-be.bpmn) da triagem, importáveis no Bizagi Modeler. Também em SVG.
- **[Base de dados](dados/chamados_fiscais.csv)** e **[dicionário de dados](dados/dicionario_de_dados.md).**

## Estrutura

```
DMAIC-sla-fiscal/
├── index.html, assets/        ← site do caso (GitHub Pages)
├── analise/
│   ├── dmaic_sla_fiscal.ipynb ← análise completa, já executada
│   ├── estilo.py              ← cores e formatação dos gráficos
│   └── resultados.json        ← números-chave gerados pelo notebook
├── dados/                     ← base fiscal (72 chamados), base do painel e dicionário
├── imagens/                   ← gráficos e diagrama de Ishikawa
├── bpmn/                      ← AS-IS e TO-BE em BPMN 2.0 e SVG
├── documentos/                ← A3 e Project Charter em PDF (fontes em HTML)
├── planilha/                  ← planilha de apoio em Excel
└── scripts/                   ← geração da base, dos diagramas e da planilha
```

## Como reproduzir

```sh
pip install -r requirements.txt
python scripts/gerar_base.py        # base fiscal a partir do painel (semente fixa)
jupyter nbconvert --to notebook --execute --inplace analise/dmaic_sla_fiscal.ipynb
python scripts/gerar_bpmn.py        # BPMN AS-IS e TO-BE
python scripts/gerar_ishikawa.py    # diagrama de Ishikawa
python scripts/gerar_planilha.py    # planilha de apoio
```

O notebook grava as figuras em `imagens/` e os números-chave em `analise/resultados.json`. Os PDFs foram gerados a partir de `documentos/fonte/` com a impressão do navegador. A planilha sai do script sem valores calculados: o Excel recalcula ao abrir.

## Limitações

- Os dados são fictícios e foram criados para este estudo. Os campos `dados_minimos`, `reatribuicoes` e `analista_n1` não existiam no painel e foram acrescentados por um modelo descrito em `scripts/gerar_base.py`.
- Os porquês 3 a 5 e as causas "a validar" do Ishikawa vêm de observação e entrevistas simuladas. Em um projeto real, eles seriam validados no gemba.
- A simulação supõe que um chamado que passa a chegar completo se comporta como os completos de hoje. Ela estima o potencial da melhoria, mas não substitui o piloto.
- Com cerca de 12 chamados fiscais por mês, três meses de piloto dão poder limitado ao teste estatístico (~55%). Por isso o plano inclui mais três meses de acompanhamento.

## Feito com IA

Este projeto foi feito em conjunto com o **Claude**, assistente de IA da Anthropic. O Claude apoiou a geração da base fictícia, o código da análise, os gráficos, os diagramas BPMN e os documentos.

## Sobre mim

Analista de Sustentação de TI com atuação em ERP, incidentes, SLAs e GMUDs. Minha formação inclui ITIL® 4, COBIT® 2019, ISO/IEC 27001, Lean Six Sigma Yellow Belt e BPM/BPMN pela ABPMP Brasil.

Outros projetos: [Painel de Incidentes e SLA](https://github.com/ffutagawa/Painel-incidentes-sla) · [Portfólio de Governança de TI](https://github.com/ffutagawa/Portfolio-Governanca-TI) · [Projeto de Governança de TI](https://github.com/ffutagawa/Projeto-governanca-ti)
