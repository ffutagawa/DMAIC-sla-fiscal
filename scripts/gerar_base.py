"""Gera a base fictícia de chamados fiscais usada no estudo DMAIC.

A base tem duas origens, identificadas na coluna ``fonte``:

* ``painel``: os 36 chamados do módulo Fiscal do projeto Painel-incidentes-sla
  (agosto a outubro de 2026). Os campos originais não são alterados.
* ``ampliacao``: 36 chamados de maio a julho de 2026, gerados por este script
  para formar uma linha de base de seis meses.

Os campos ``dados_minimos``, ``reatribuicoes`` e ``analista_n1`` não existiam no
painel. ``dados_minimos`` e ``reatribuicoes`` são preenchidos pelo mesmo modelo
usado para gerar a ampliação. Nos chamados do painel, a escolha considera os
tempos já registrados, para que cada chamado continue coerente com o que o
painel mostra. ``analista_n1`` segue o rodízio da fila, na ordem de abertura.

Todos os dados são fictícios. A semente fixa torna a geração reprodutível.

Uso:
    python scripts/gerar_base.py
"""

from __future__ import annotations

import math
from pathlib import Path

import numpy as np
import pandas as pd

RAIZ = Path(__file__).resolve().parents[1]
ENTRADA = RAIZ / "dados" / "incidentes_painel.csv"
SAIDA = RAIZ / "dados" / "chamados_fiscais.csv"

SEMENTE = 2026
rng = np.random.default_rng(SEMENTE)

PRAZO_SLA = {"P1": 120, "P2": 240, "P3": 480, "P4": 960}
CATEGORIAS = ["Emissão de NF-e", "Integração fiscal", "Devolução fiscal"]
ANALISTAS = ["Analista A", "Analista B", "Analista C", "Analista D"]

# Probabilidade de o chamado ser aberto sem os dados mínimos
# (chave da NF-e de origem, tipo de operação e mensagem de erro).
P_INCOMPLETO = {"Emissão de NF-e": 0.15, "Integração fiscal": 0.25, "Devolução fiscal": 0.60}

# Distribuição do número de reatribuições conforme a completude da abertura.
P_REATRIB = {
    0: np.array([0.65, 0.27, 0.07, 0.01, 0.00]),
    1: np.array([0.15, 0.35, 0.32, 0.14, 0.04]),
}

# Tempo de triagem (min): lognormal com mediana que cresce com reatribuições e
# com a falta de dados mínimos.
TRIAGEM_BASE, TRIAGEM_R, TRIAGEM_INC, TRIAGEM_SIGMA = 13.0, 0.50, 0.75, 0.50
# Tempo após a triagem, como fração do prazo do SLA.
POS_BASE, POS_R, POS_INC, POS_SIGMA = 0.36, 0.20, 0.40, 0.35


def mediana_triagem(inc: int, r: int) -> float:
    return TRIAGEM_BASE * math.exp(TRIAGEM_R * r + TRIAGEM_INC * inc)


def mediana_pos(inc: int, r: int) -> float:
    return POS_BASE * math.exp(POS_R * r + POS_INC * inc)


def densidade_lognormal(x: float, mediana: float, sigma: float) -> float:
    z = (math.log(x) - math.log(mediana)) / sigma
    return math.exp(-0.5 * z * z) / (x * sigma * math.sqrt(2 * math.pi))


def compativel_com_nivel(r: int, nivel: str, prioridade: str) -> bool:
    """Regras de consistência entre o nível final e as reatribuições.

    O primeiro encaminhamento não conta como reatribuição. Um chamado resolvido
    no N1 não foi transferido. Um chamado resolvido no N3 passou pelo N2,
    exceto P1, que segue direto para o N3.
    """
    if nivel == "N1":
        return r == 0
    if nivel == "N3" and prioridade != "P1":
        return r >= 1
    return True


def nivel_para(categoria: str, prioridade: str, r: int) -> str:
    if prioridade == "P1":
        return "N3"
    if r >= 2:
        return "N3" if rng.random() < 0.7 else "N2"
    if r == 1:
        return "N3" if rng.random() < 0.2 else "N2"
    if categoria == "Emissão de NF-e":
        return "N1" if rng.random() < 0.8 else "N2"
    return "N1" if rng.random() < 0.15 else "N2"


def completar_chamado_do_painel(linha: pd.Series) -> tuple[int, int]:
    """Escolhe completude e reatribuições compatíveis com os tempos registrados."""
    triagem = max(float(linha.tempo_triagem_min), 1.0)
    pos = (linha.tempo_restauracao_min - linha.tempo_triagem_min) / linha.prazo_sla_min
    pos = max(float(pos), 0.01)
    opcoes, pesos = [], []
    for inc in (0, 1):
        p_inc = P_INCOMPLETO[linha.categoria] if inc else 1 - P_INCOMPLETO[linha.categoria]
        for r in range(5):
            if not compativel_com_nivel(r, linha.nivel, linha.prioridade):
                continue
            peso = (
                p_inc
                * P_REATRIB[inc][r]
                * densidade_lognormal(triagem, mediana_triagem(inc, r), TRIAGEM_SIGMA)
                * densidade_lognormal(pos, mediana_pos(inc, r), POS_SIGMA)
            )
            opcoes.append((inc, r))
            pesos.append(peso)
    pesos = np.array(pesos) / np.sum(pesos)
    return opcoes[rng.choice(len(opcoes), p=pesos)]


def gerar_ampliacao(painel_fiscal: pd.DataFrame) -> pd.DataFrame:
    """Gera 12 chamados fiscais por mês de maio a julho de 2026."""
    prioridades = painel_fiscal.prioridade.value_counts(normalize=True).sort_index()
    horas = painel_fiscal.abertura_em.dt.hour.to_numpy()
    registros = []
    for mes in (5, 6, 7):
        categorias = np.repeat(CATEGORIAS, 4)
        rng.shuffle(categorias)
        for categoria in categorias:
            prioridade = rng.choice(prioridades.index.to_numpy(), p=prioridades.to_numpy())
            prazo = PRAZO_SLA[prioridade]
            inc = int(rng.random() < P_INCOMPLETO[categoria])
            r = int(rng.choice(5, p=P_REATRIB[inc]))
            triagem = max(2, round(rng.lognormal(math.log(mediana_triagem(inc, r)), TRIAGEM_SIGMA)))
            pos = rng.lognormal(math.log(mediana_pos(inc, r)), POS_SIGMA)
            restauracao = triagem + max(10, round(pos * prazo))
            # Abertura em um dia do mês que permita resolver no mesmo mês.
            while True:
                dia = int(rng.integers(1, 29))
                abertura = pd.Timestamp(2026, mes, dia, int(rng.choice(horas)), int(rng.choice(range(0, 60, 5))))
                resolucao = abertura + pd.Timedelta(minutes=restauracao)
                if resolucao.month == mes:
                    break
            atrasado = restauracao > prazo
            reaberto = int(rng.random() < 0.05 + 0.20 * atrasado + 0.08 * inc)
            registros.append(
                {
                    "modulo": "Fiscal",
                    "categoria": categoria,
                    "prioridade": prioridade,
                    "nivel": nivel_para(categoria, prioridade, r),
                    "abertura_em": abertura,
                    "resolucao_em": resolucao,
                    "prazo_sla_min": prazo,
                    "tempo_restauracao_min": restauracao,
                    "tempo_triagem_min": triagem,
                    "reaberto_7d": reaberto,
                    "dados_minimos": "Incompleto" if inc else "Completo",
                    "reatribuicoes": r,
                    "fonte": "ampliacao",
                }
            )
    ampliacao = pd.DataFrame(registros).sort_values("abertura_em").reset_index(drop=True)
    ampliacao.insert(0, "id", [f"INC-H{i:03d}" for i in range(1, len(ampliacao) + 1)])
    return ampliacao


def main() -> None:
    painel = pd.read_csv(ENTRADA, encoding="utf-8-sig", parse_dates=["abertura_em", "resolucao_em"])
    fiscal = painel[painel.modulo == "Fiscal"].copy()

    ampliacao = gerar_ampliacao(fiscal)

    complementos = [completar_chamado_do_painel(linha) for linha in fiscal.itertuples()]
    fiscal["dados_minimos"] = ["Incompleto" if inc else "Completo" for inc, _ in complementos]
    fiscal["reatribuicoes"] = [r for _, r in complementos]
    fiscal["fonte"] = "painel"

    base = pd.concat([ampliacao, fiscal], ignore_index=True)
    base = base.sort_values("abertura_em").reset_index(drop=True)
    # A fila do N1 distribui os chamados por rodízio, na ordem de abertura.
    base["analista_n1"] = [ANALISTAS[i % len(ANALISTAS)] for i in range(len(base))]
    base["mes_referencia"] = base.resolucao_em.dt.strftime("%Y-%m")
    base["status_sla"] = np.where(base.tempo_restauracao_min > base.prazo_sla_min, "Atrasado", "No prazo")

    colunas = [
        "id", "fonte", "modulo", "categoria", "prioridade", "nivel", "abertura_em", "resolucao_em",
        "mes_referencia", "prazo_sla_min", "tempo_restauracao_min", "tempo_triagem_min", "status_sla",
        "reaberto_7d", "dados_minimos", "reatribuicoes", "analista_n1",
    ]
    base = base[colunas]
    for coluna in ("abertura_em", "resolucao_em"):
        base[coluna] = base[coluna].dt.strftime("%Y-%m-%dT%H:%M")

    # Os chamados vindos do painel precisam continuar idênticos ao original.
    originais = painel[painel.modulo == "Fiscal"].set_index("id")
    copia = base[base.fonte == "painel"].set_index("id")
    for coluna in originais.columns:
        valores_originais = originais[coluna].astype(str)
        if coluna in ("abertura_em", "resolucao_em"):
            valores_originais = originais[coluna].dt.strftime("%Y-%m-%dT%H:%M")
        assert (copia.loc[originais.index, coluna].astype(str) == valores_originais).all(), coluna

    base.to_csv(SAIDA, index=False, encoding="utf-8")
    print(f"{len(base)} chamados gravados em {SAIDA.relative_to(RAIZ)}")


if __name__ == "__main__":
    main()
