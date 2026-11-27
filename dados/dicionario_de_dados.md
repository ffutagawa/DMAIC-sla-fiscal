# Dicionário de dados

## `chamados_fiscais.csv`

Cada linha é um incidente resolvido do módulo Fiscal do ERP, de maio a outubro de 2026. São 72 chamados, 12 por mês. **Todos os dados são fictícios.**

| Coluna | Tipo | Descrição |
| --- | --- | --- |
| `id` | texto | Identificador do chamado. `INC-0001` a `INC-0090` vêm do painel. `INC-H001` a `INC-H036` foram gerados para ampliar a série. |
| `fonte` | texto | `painel` para os 36 chamados de agosto a outubro copiados do [Painel de Incidentes e SLA](https://github.com/ffutagawa/Painel-incidentes-sla). `ampliacao` para os 36 chamados de maio a julho gerados por `scripts/gerar_base.py`. |
| `modulo` | texto | Sempre `Fiscal`. |
| `categoria` | texto | `Emissão de NF-e`, `Integração fiscal` ou `Devolução fiscal`. |
| `prioridade` | texto | P1 a P4, pela matriz de impacto e urgência. |
| `nivel` | texto | Nível que resolveu o chamado: N1 (service desk), N2 (sustentação fiscal) ou N3 (especialista ERP). |
| `abertura_em` | data e hora | Registro do chamado. |
| `resolucao_em` | data e hora | Restauração do serviço. Coincide com a resolução. |
| `mes_referencia` | texto | Mês da resolução (`AAAA-MM`). |
| `prazo_sla_min` | inteiro | Meta fictícia por prioridade: P1 120, P2 240, P3 480 e P4 960 minutos. |
| `tempo_restauracao_min` | inteiro | Minutos corridos entre a abertura e a restauração, sem pausas. |
| `tempo_triagem_min` | inteiro | Minutos entre a abertura e o encaminhamento ao grupo que resolveu. |
| `status_sla` | texto | `No prazo` quando a restauração é menor ou igual ao prazo. `Atrasado` quando passa do prazo. |
| `reaberto_7d` | 0 ou 1 | 1 quando o chamado foi reaberto em até sete dias. |
| `dados_minimos` | texto | `Completo` quando a abertura trouxe a chave da NF-e de origem, o tipo de operação e a mensagem de erro. `Incompleto` quando faltou pelo menos um desses itens. |
| `reatribuicoes` | inteiro | Transferências entre grupos de atendimento depois do primeiro encaminhamento, incluindo devoluções por fila errada. |
| `analista_n1` | texto | Analista do service desk que recebeu o chamado. A fila distribui por rodízio, na ordem de abertura. |

### Como os campos novos foram preenchidos

Os campos `dados_minimos`, `reatribuicoes` e `analista_n1` não existiam no painel.

- Na ampliação (maio a julho), o script sorteia a completude da abertura por categoria e, a partir dela, as reatribuições e os tempos.
- Nos 36 chamados do painel, os tempos já existiam. O script escolhe a completude e as reatribuições mais compatíveis com esses tempos, usando o mesmo modelo. Os campos originais do painel não mudam, e o script verifica isso antes de gravar.
- `analista_n1` segue o rodízio da fila nos 72 chamados.

Esse modelo existe para criar um caso de estudo coerente. Ele não substitui dados de uma ferramenta ITSM real.

## `incidentes_painel.csv`

Cópia sem alterações da base do [Painel de Incidentes e SLA](https://github.com/ffutagawa/Painel-incidentes-sla): 90 incidentes de quatro módulos, de agosto a outubro de 2026. É usada na fase Define para comparar os módulos e justificar o escopo.
