"""Gera a planilha de apoio do estudo DMAIC (planilha/DMAIC-SLA-fiscal.xlsx).

Os indicadores, o Pareto e as cartas de controle são calculados por fórmulas
do Excel a partir da aba Base. Assim, a planilha recalcula se a base mudar.

Uso:
    python scripts/gerar_planilha.py
"""

from __future__ import annotations

import json
from pathlib import Path

import pandas as pd
from openpyxl import Workbook
from openpyxl.chart import BarChart, LineChart, Reference
from openpyxl.chart.shapes import GraphicalProperties
from openpyxl.comments import Comment
from openpyxl.drawing.line import LineProperties
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.formula import ArrayFormula

RAIZ = Path(__file__).resolve().parents[1]
ENTRADA = RAIZ / "dados" / "chamados_fiscais.csv"
SAIDA = RAIZ / "planilha" / "DMAIC-SLA-fiscal.xlsx"

FONTE = "Arial"
AZUL, PRETO, VERDE = "0000FF", "000000", "008000"
CABECALHO = PatternFill("solid", fgColor="1F2E45")
DESTAQUE = PatternFill("solid", fgColor="E3F6EF")
ALERTA = PatternFill("solid", fgColor="FBE8DF")
FINA = Side(style="thin", color="D6DFEA")
BORDA = Border(bottom=FINA)

CATEGORIAS = ["Devolução fiscal", "Integração fiscal", "Emissão de NF-e"]
MESES = ["2026-05", "2026-06", "2026-07", "2026-08", "2026-09", "2026-10"]


def fonte(cor: str = PRETO, negrito: bool = False, tamanho: float = 10) -> Font:
    return Font(name=FONTE, color=cor, bold=negrito, size=tamanho)


def titulo(ws, texto: str, subtitulo: str) -> None:
    ws["A1"] = texto
    ws["A1"].font = fonte(negrito=True, tamanho=14)
    ws["A2"] = subtitulo
    ws["A2"].font = fonte("4E6076", tamanho=10)


def cabecalho(ws, linha: int, rotulos: list[str], coluna_inicial: int = 1) -> None:
    for i, rotulo in enumerate(rotulos):
        c = ws.cell(row=linha, column=coluna_inicial + i, value=rotulo)
        c.font = Font(name=FONTE, color="FFFFFF", bold=True, size=10)
        c.fill = CABECALHO
        c.alignment = Alignment(vertical="center", wrap_text=True)


def larguras(ws, valores: dict[str, float]) -> None:
    for coluna, largura in valores.items():
        ws.column_dimensions[coluna].width = largura


def ajustar_grafico(grafico) -> None:
    grafico.roundedCorners = False
    if grafico.legend is not None:
        grafico.legend.overlay = False
        grafico.legend.position = "b"
    grafico.x_axis.delete = False
    grafico.y_axis.delete = False


def cor_serie(serie, cor: str, largura: int = 22000, tracejado: str | None = None) -> None:
    serie.graphicalProperties = GraphicalProperties(ln=LineProperties(solidFill=cor, w=largura, prstDash=tracejado))
    serie.smooth = False


def main() -> None:
    base = pd.read_csv(ENTRADA)
    n = len(base)
    ultima = n + 1  # linha final da tabela na aba Base

    wb = Workbook()

    # ------------------------------------------------------------ Leia-me
    ws = wb.active
    ws.title = "Leia-me"
    titulo(ws, "DMAIC: atrasos de SLA nos incidentes fiscais do ERP", "Fabrício Futagawa · planilha de apoio ao notebook · dados fictícios")
    linhas = [
        ("Objetivo", "Reproduzir em Excel os cálculos centrais do estudo: linha de base, Pareto, estratificação, cartas p e I-MR e plano de controle."),
        ("Dados", "72 incidentes fiscais fictícios de mai a out/2026 (aba Base). Detalhes em dados/dicionario_de_dados.md."),
        ("Como usar", "Altere ou substitua a aba Base mantendo as colunas. As demais abas recalculam sozinhas."),
        ("Convenção de cores", "Azul: dados e constantes digitados. Preto: fórmulas. Verde: referências a outra aba."),
        ("Abas", "Base · Linha de base · Pareto · Estratificação · Carta p · Carta I-MR · Hipóteses · Plano de controle"),
        ("Limites", "Os testes de hipótese (Fisher, Mann-Whitney, Kruskal-Wallis, Spearman) foram feitos no notebook em Python. A aba Hipóteses registra os resultados."),
        ("Aviso", "Estudo demonstrativo. As fases Improve e Control trazem propostas: o piloto ainda não foi executado."),
    ]
    for i, (rotulo, texto) in enumerate(linhas, start=4):
        ws.cell(row=i, column=1, value=rotulo).font = fonte(negrito=True)
        c = ws.cell(row=i, column=2, value=texto)
        c.font = fonte()
        c.alignment = Alignment(wrap_text=True, vertical="top")
        ws.row_dimensions[i].height = 30
    exemplos = [("Exemplo de dado digitado", AZUL), ("Exemplo de fórmula", PRETO), ("Exemplo de referência a outra aba", VERDE)]
    for i, (texto, cor) in enumerate(exemplos, start=12):
        ws.cell(row=i, column=2, value=texto).font = fonte(cor)
    larguras(ws, {"A": 22, "B": 110})

    # ------------------------------------------------------------ Base
    ws = wb.create_sheet("Base")
    colunas = ["id", "fonte", "categoria", "prioridade", "nivel", "abertura_em", "resolucao_em", "mes_referencia",
               "prazo_sla_min", "tempo_restauracao_min", "tempo_triagem_min", "reaberto_7d", "dados_minimos",
               "reatribuicoes", "analista_n1"]
    calculadas = ["atrasado", "consumo_prazo", "pos_triagem_prazo", "incompleto"]
    cabecalho(ws, 1, colunas + calculadas)
    for r, linha in enumerate(base[colunas].itertuples(index=False), start=2):
        for c, valor in enumerate(linha, start=1):
            if colunas[c - 1] in ("abertura_em", "resolucao_em"):
                valor = pd.Timestamp(valor).to_pydatetime()
            celula = ws.cell(row=r, column=c, value=valor)
            celula.font = fonte(AZUL)
            if colunas[c - 1] in ("abertura_em", "resolucao_em"):
                celula.number_format = "dd/mm/yyyy hh:mm"
        # Colunas calculadas: I = prazo, J = restauração, K = triagem, M = dados mínimos
        ws.cell(row=r, column=16, value=f"=IF(J{r}>I{r},1,0)").font = fonte()
        c = ws.cell(row=r, column=17, value=f"=J{r}/I{r}")
        c.font, c.number_format = fonte(), "0.0%"
        c = ws.cell(row=r, column=18, value=f"=(J{r}-K{r})/I{r}")
        c.font, c.number_format = fonte(), "0.0%"
        ws.cell(row=r, column=19, value=f'=IF(M{r}="Incompleto",1,0)').font = fonte()
    ws.freeze_panes = "B2"
    ws.auto_filter.ref = f"A1:S{ultima}"
    larguras(ws, {get_column_letter(i): w for i, w in enumerate(
        [10, 11, 18, 10, 7, 17, 17, 13, 12, 14, 13, 11, 13, 12, 12, 10, 13, 15, 11], start=1)})
    ws["P1"].comment = Comment("1 quando a restauração passa do prazo. Restauração no limite conta como no prazo.", "Estudo DMAIC")

    rng = lambda col: f"Base!${col}$2:${col}${ultima}"  # noqa: E731

    # ------------------------------------------------------------ Linha de base
    ws = wb.create_sheet("Linha de base")
    titulo(ws, "Linha de base (Measure)", "Incidentes fiscais de mai a out/2026. Defeito = chamado restaurado depois do prazo.")
    cabecalho(ws, 4, ["Indicador", "Valor", "Como é calculado"])
    indicadores = [
        ("Chamados", f"=COUNTA({rng('A')})", "0", "Contagem de IDs na aba Base"),
        ("Atrasados (defeitos)", f"=SUM({rng('P')})", "0", "Soma da coluna atrasado"),
        ("Cumprimento do SLA", "=1-B6/B5", "0.0%", "1 − atrasados ÷ chamados"),
        ("DPMO", "=B6/B5*1000000", "#,##0", "Uma oportunidade de defeito por chamado"),
        ("Nível sigma (curto prazo)", "=NORMSINV(1-B6/B5)+B19", "0.00", "Z do rendimento + deslocamento de 1,5 (B19)"),
        ("Reabertura em 7 dias", f"=AVERAGE({rng('L')})", "0.0%", "Média da coluna reaberto_7d"),
        ("Reabertura entre atrasados", f"=AVERAGEIFS({rng('L')},{rng('P')},1)", "0.0%", "Média condicionada aos atrasados"),
        ("Reabertura entre no prazo", f"=AVERAGEIFS({rng('L')},{rng('P')},0)", "0.0%", "Média condicionada aos chamados no prazo"),
        ("Chamados com dados mínimos completos", f'=COUNTIFS({rng("M")},"Completo")/B5', "0.0%", "Completos ÷ chamados"),
        ("Triagem mediana: completos (min)", f'=MEDIAN(IF({rng("M")}="Completo",{rng("K")}))', "0.0", "Fórmula matricial"),
        ("Triagem mediana: incompletos (min)", f'=MEDIAN(IF({rng("M")}="Incompleto",{rng("K")}))', "0.0", "Fórmula matricial"),
        ("Atrasos que continuariam sem triagem", f"=SUMPRODUCT(({rng('J')}-{rng('K')}>{rng('I')})*1)", "0", "Atrasados cujo tempo após a triagem já passa do prazo"),
    ]
    for i, (rotulo, formula, formato, explicacao) in enumerate(indicadores, start=5):
        ws.cell(row=i, column=1, value=rotulo).font = fonte()
        c = ws.cell(row=i, column=2, value=formula)
        c.font, c.number_format = fonte(VERDE if "Base!" in formula else PRETO, negrito=True), formato
        ws.cell(row=i, column=3, value=explicacao).font = fonte("4E6076")
        for col in range(1, 4):
            ws.cell(row=i, column=col).border = BORDA
    for celula in ("B14", "B15"):
        formula = ws[celula].value
        ws[celula] = ArrayFormula(celula, formula)
        ws[celula].font = fonte(VERDE, negrito=True)
        ws[celula].number_format = "0.0"
    ws["B7"].fill = ALERTA
    ws["A19"] = "Deslocamento sigma (constante)"
    ws["A19"].font = fonte()
    ws["B19"] = 1.5
    ws["B19"].font = fonte(AZUL)
    ws["C19"] = "Convenção Six Sigma para nível de curto prazo"
    ws["C19"].font = fonte("4E6076")
    ws["A21"] = "Meta do projeto: SLA ≥ 90%"
    ws["A21"].font = fonte(negrito=True)
    ws["B21"] = 0.9
    ws["B21"].font, ws["B21"].number_format, ws["B21"].fill = fonte(AZUL, True), "0%", DESTAQUE
    ws["A22"] = "Distância até a meta (pontos percentuais)"
    ws["A22"].font = fonte()
    ws["B22"] = "=B21-B7"
    ws["B22"].font, ws["B22"].number_format = fonte(), "0.0%"
    larguras(ws, {"A": 40, "B": 14, "C": 58})

    # ------------------------------------------------------------ Pareto
    ws = wb.create_sheet("Pareto")
    titulo(ws, "Pareto dos atrasos por categoria (Analyze)", "Categorias em ordem decrescente de atrasos. Barras e linha usam o mesmo eixo (%).")
    cabecalho(ws, 4, ["Categoria", "Chamados", "Atrasados", "SLA", "Parcela dos atrasos", "Acumulado"])
    for i, categoria in enumerate(CATEGORIAS, start=5):
        ws.cell(row=i, column=1, value=categoria).font = fonte(AZUL)
        ws.cell(row=i, column=2, value=f"=COUNTIFS({rng('C')},A{i})").font = fonte(VERDE)
        ws.cell(row=i, column=3, value=f"=COUNTIFS({rng('C')},A{i},{rng('P')},1)").font = fonte(VERDE)
        c = ws.cell(row=i, column=4, value=f"=1-C{i}/B{i}")
        c.font, c.number_format = fonte(), "0.0%"
        c = ws.cell(row=i, column=5, value=f"=C{i}/SUM($C$5:$C$7)")
        c.font, c.number_format = fonte(), "0.0%"
        c = ws.cell(row=i, column=6, value=f"=SUM($E$5:E{i})")
        c.font, c.number_format = fonte(), "0.0%"
    ws["A8"], ws["B8"], ws["C8"] = "Total", "=SUM(B5:B7)", "=SUM(C5:C7)"
    for col in "ABC":
        ws[f"{col}8"].font = fonte(negrito=True)
    ws["A10"] = "A ordem das categorias foi definida pelo número de atrasos na linha de base. Se a base mudar, reordene as linhas."
    ws["A10"].font = fonte("4E6076", tamanho=9)
    barras = BarChart()
    barras.type = "col"
    barras.title = "Pareto dos atrasos por categoria"
    barras.add_data(Reference(ws, min_col=5, min_row=4, max_row=7), titles_from_data=True)
    barras.set_categories(Reference(ws, min_col=1, min_row=5, max_row=7))
    barras.series[0].graphicalProperties = GraphicalProperties(solidFill="C24F1D")
    barras.y_axis.scaling.min, barras.y_axis.scaling.max = 0, 1
    barras.y_axis.number_format = "0%"
    barras.y_axis.majorGridlines = None
    barras.gapWidth = 80
    linha = LineChart()
    linha.add_data(Reference(ws, min_col=6, min_row=4, max_row=7), titles_from_data=True)
    cor_serie(linha.series[0], "142138")
    linha.y_axis.axId = 100
    barras += linha
    ajustar_grafico(barras)
    barras.height, barras.width = 8, 16
    ws.add_chart(barras, "H4")
    larguras(ws, {"A": 20, "B": 11, "C": 11, "D": 9, "E": 18, "F": 12})

    # ------------------------------------------------------------ Estratificação
    ws = wb.create_sheet("Estratificação")
    titulo(ws, "Estratificação por completude da abertura (Analyze)", "Dados mínimos: chave da NF-e de origem, tipo de operação e mensagem de erro.")
    cabecalho(ws, 4, ["Categoria", "Chamados", "Incompletos", "% incompletos", "Atrasados completos", "Atrasados incompletos"])
    for i, categoria in enumerate(CATEGORIAS, start=5):
        ws.cell(row=i, column=1, value=categoria).font = fonte(AZUL)
        ws.cell(row=i, column=2, value=f"=COUNTIFS({rng('C')},A{i})").font = fonte(VERDE)
        ws.cell(row=i, column=3, value=f'=COUNTIFS({rng("C")},A{i},{rng("M")},"Incompleto")').font = fonte(VERDE)
        c = ws.cell(row=i, column=4, value=f"=C{i}/B{i}")
        c.font, c.number_format = fonte(), "0.0%"
        ws.cell(row=i, column=5, value=f'=COUNTIFS({rng("C")},A{i},{rng("M")},"Completo",{rng("P")},1)').font = fonte(VERDE)
        ws.cell(row=i, column=6, value=f'=COUNTIFS({rng("C")},A{i},{rng("M")},"Incompleto",{rng("P")},1)').font = fonte(VERDE)
    cabecalho(ws, 10, ["Completude", "Chamados", "Atrasados", "% atrasados"])
    for i, grupo in enumerate(["Completo", "Incompleto"], start=11):
        ws.cell(row=i, column=1, value=grupo).font = fonte(AZUL)
        ws.cell(row=i, column=2, value=f"=COUNTIFS({rng('M')},A{i})").font = fonte(VERDE)
        ws.cell(row=i, column=3, value=f"=COUNTIFS({rng('M')},A{i},{rng('P')},1)").font = fonte(VERDE)
        c = ws.cell(row=i, column=4, value=f"=C{i}/B{i}")
        c.font, c.number_format = fonte(negrito=True), "0.0%"
    ws["D12"].fill = ALERTA
    cabecalho(ws, 15, ["Reatribuições", "Chamados", "Atrasados", "% atrasados"])
    for i, r in enumerate(range(5), start=16):
        ws.cell(row=i, column=1, value=r).font = fonte(AZUL)
        ws.cell(row=i, column=2, value=f"=COUNTIFS({rng('N')},A{i})").font = fonte(VERDE)
        ws.cell(row=i, column=3, value=f"=COUNTIFS({rng('N')},A{i},{rng('P')},1)").font = fonte(VERDE)
        c = ws.cell(row=i, column=4, value=f"=IF(B{i}=0,0,C{i}/B{i})")
        c.font, c.number_format = fonte(), "0.0%"
    larguras(ws, {"A": 20, "B": 11, "C": 13, "D": 14, "E": 20, "F": 21})

    # ------------------------------------------------------------ Carta p
    ws = wb.create_sheet("Carta p")
    titulo(ws, "Carta p: proporção de atrasos por mês (Measure e Control)", "Limites de 3 sigma calculados a partir da linha de base.")
    cabecalho(ws, 4, ["Mês", "Chamados (n)", "Atrasados", "p", "LC", "LSC", "LIC", "Fora dos limites?"])
    for i, mes in enumerate(MESES, start=5):
        ws.cell(row=i, column=1, value=mes).font = fonte(AZUL)
        ws.cell(row=i, column=2, value=f"=COUNTIFS({rng('H')},A{i})").font = fonte(VERDE)
        ws.cell(row=i, column=3, value=f"=COUNTIFS({rng('H')},A{i},{rng('P')},1)").font = fonte(VERDE)
        formulas = {4: f"=C{i}/B{i}", 5: "=SUM($C$5:$C$10)/SUM($B$5:$B$10)",
                    6: f"=E{i}+3*SQRT(E{i}*(1-E{i})/B{i})", 7: f"=MAX(0,E{i}-3*SQRT(E{i}*(1-E{i})/B{i}))"}
        for col, formula in formulas.items():
            c = ws.cell(row=i, column=col, value=formula)
            c.font, c.number_format = fonte(), "0.0%"
        ws.cell(row=i, column=8, value=f'=IF(OR(D{i}>F{i},D{i}<G{i}),"Sim","Não")').font = fonte()
    ws["A12"] = "Meses fora dos limites"
    ws["A12"].font = fonte(negrito=True)
    ws["B12"] = '=COUNTIF(H5:H10,"Sim")'
    ws["B12"].font = fonte(negrito=True)
    grafico = LineChart()
    grafico.title = "Carta p: proporção de atrasos por mês"
    grafico.add_data(Reference(ws, min_col=4, max_col=7, min_row=4, max_row=10), titles_from_data=True)
    grafico.set_categories(Reference(ws, min_col=1, min_row=5, max_row=10))
    cor_serie(grafico.series[0], "C24F1D", 28000)
    grafico.series[0].marker.symbol = "circle"
    cor_serie(grafico.series[1], "4E6076", 15000)
    cor_serie(grafico.series[2], "7A5A99", 15000, "dash")
    cor_serie(grafico.series[3], "7A5A99", 15000, "dash")
    grafico.y_axis.number_format = "0%"
    grafico.y_axis.scaling.min, grafico.y_axis.scaling.max = 0, 0.7
    ajustar_grafico(grafico)
    grafico.height, grafico.width = 8, 16
    ws.add_chart(grafico, "J4")
    larguras(ws, {"A": 12, "B": 13, "C": 11, "D": 9, "E": 9, "F": 9, "G": 9, "H": 16})

    # ------------------------------------------------------------ Carta I-MR
    ws = wb.create_sheet("Carta I-MR")
    titulo(ws, "Carta I-MR: consumo do prazo por chamado (Measure e Control)", "Chamados na ordem de abertura (a aba Base já está ordenada).")
    ws["K4"], ws["L4"] = "Constante", "Valor"
    cabecalho(ws, 4, ["Constante", "Valor"], coluna_inicial=11)
    constantes = [("E2 (carta I, n = 2)", 2.66), ("D4 (carta MR, n = 2)", 3.267)]
    for i, (rotulo, valor) in enumerate(constantes, start=5):
        ws.cell(row=i, column=11, value=rotulo).font = fonte()
        ws.cell(row=i, column=12, value=valor).font = fonte(AZUL)
    ws["K7"] = "Fonte: tabelas de constantes de cartas de controle (Montgomery)."
    ws["K7"].font = fonte("4E6076", tamanho=9)
    resumo = [("X̄ (média)", "=AVERAGE(C5:C76)"), ("MR̄ (amplitude média)", "=AVERAGE(D6:D76)"),
              ("LSC carta I", "=L9+$L$5*L10"), ("LIC carta I", "=MAX(0,L9-$L$5*L10)"), ("LSC carta MR", "=$L$6*L10"),
              ("Pontos fora (carta I)", '=COUNTIF(H5:H76,"Sim")'), ("Amplitudes fora (MR)", '=COUNTIF(I5:I76,"Sim")')]
    for i, (rotulo, formula) in enumerate(resumo, start=9):
        ws.cell(row=i, column=11, value=rotulo).font = fonte(negrito=True)
        c = ws.cell(row=i, column=12, value=formula)
        c.font, c.number_format = fonte(negrito=True), ("0" if "COUNTIF" in formula else "0.0%")
    cabecalho(ws, 4, ["Ordem", "ID", "Consumo do prazo (I)", "Amplitude móvel (MR)", "X̄", "LSC", "LIC", "Fora (I)?", "Fora (MR)?"])
    for k in range(n):
        i, b = 5 + k, 2 + k
        ws.cell(row=i, column=1, value=k + 1).font = fonte()
        ws.cell(row=i, column=2, value=f"=Base!A{b}").font = fonte(VERDE)
        c = ws.cell(row=i, column=3, value=f"=Base!Q{b}")
        c.font, c.number_format = fonte(VERDE), "0.0%"
        if k > 0:
            c = ws.cell(row=i, column=4, value=f"=ABS(C{i}-C{i - 1})")
            c.font, c.number_format = fonte(), "0.0%"
        for col, ref in ((5, "$L$9"), (6, "$L$11"), (7, "$L$12")):
            c = ws.cell(row=i, column=col, value=f"={ref}")
            c.font, c.number_format = fonte(), "0.0%"
        ws.cell(row=i, column=8, value=f'=IF(OR(C{i}>F{i},C{i}<G{i}),"Sim","")').font = fonte()
        if k > 0:
            ws.cell(row=i, column=9, value=f'=IF(D{i}>$L$13,"Sim","")').font = fonte()
    ws.freeze_panes = "A5"
    grafico = LineChart()
    grafico.title = "Carta I: consumo do prazo por chamado"
    grafico.add_data(Reference(ws, min_col=3, min_row=4, max_row=4 + n), titles_from_data=True)
    grafico.add_data(Reference(ws, min_col=5, max_col=7, min_row=4, max_row=4 + n), titles_from_data=True)
    grafico.set_categories(Reference(ws, min_col=1, min_row=5, max_row=4 + n))
    cor_serie(grafico.series[0], "8A99AB", 15000)
    grafico.series[0].marker.symbol = "circle"
    grafico.series[0].marker.size = 4
    cor_serie(grafico.series[1], "4E6076", 15000)
    cor_serie(grafico.series[2], "7A5A99", 15000, "dash")
    cor_serie(grafico.series[3], "7A5A99", 15000, "dash")
    grafico.y_axis.number_format = "0%"
    grafico.x_axis.tickLblSkip = 10
    ajustar_grafico(grafico)
    grafico.height, grafico.width = 9, 22
    ws.add_chart(grafico, "K18")
    larguras(ws, {"A": 8, "B": 11, "C": 20, "D": 21, "E": 9, "F": 9, "G": 9, "H": 10, "I": 11, "J": 3, "K": 26, "L": 11})

    # ------------------------------------------------------------ Hipóteses
    ws = wb.create_sheet("Hipóteses")
    titulo(ws, "Teste das hipóteses (Analyze)", "Resultados calculados no notebook (Python, SciPy). Bonferroni: α = 0,05 ÷ 7 ≈ 0,007 por teste.")
    cabecalho(ws, 4, ["ID", "Hipótese", "Teste", "Evidência", "p", "Resultado"])
    resultados = json.loads((RAIZ / "analise" / "resultados.json").read_text(encoding="utf-8"))
    for i, h in enumerate(resultados["analyze"]["hipoteses"], start=5):
        valores = [h["id"], h["hipotese"], h["teste"], h["evidencia"], h["p_texto"], h["conclusao"]]
        for col, valor in enumerate(valores, start=1):
            c = ws.cell(row=i, column=col, value=valor)
            c.font = fonte(AZUL)
            c.alignment = Alignment(wrap_text=True, vertical="top")
            c.border = BORDA
        if h["conclusao"] == "Confirmada":
            ws.cell(row=i, column=6).fill = ALERTA
    ws["A13"] = "Fonte: analise/dmaic_sla_fiscal.ipynb, seção Analyze. Valores copiados de analise/resultados.json."
    ws["A13"].font = fonte("4E6076", tamanho=9)
    larguras(ws, {"A": 6, "B": 48, "C": 15, "D": 46, "E": 9, "F": 15})

    # ------------------------------------------------------------ Plano de controle
    ws = wb.create_sheet("Plano de controle")
    titulo(ws, "Plano de controle (Control)", "Proposta para o piloto (dez/2026 a fev/2027) e o acompanhamento (mar a mai/2027).")
    cabecalho(ws, 4, ["Indicador", "Tipo", "Linha de base", "Meta", "Frequência", "Responsável", "Reação se sair da meta"])
    plano = [
        ("Chamados fiscais com dados mínimos completos", "Entrada", "='Linha de base'!B13", 0.9, "Semanal", "Coordenação do service desk", "Abaixo de 90% por duas semanas: revisar o formulário e orientar os usuários"),
        ("Cumprimento do SLA fiscal", "Resultado", "='Linha de base'!B7", 0.9, "Mensal (carta p)", "Dono do processo de incidentes", "Mês acima do LSC: análise de causa em até 5 dias úteis"),
        ("Reabertura em 7 dias", "Equilíbrio", "='Linha de base'!B10", "='Linha de base'!B10", "Mensal", "Dono do processo de incidentes", "Acima da linha de base: verificar se a pressa piorou a solução"),
        ("Reatribuições por chamado fiscal (média)", "Processo", f"=AVERAGE({rng('N')})", 0.5, "Semanal", "Coordenação do service desk", "Analisar os chamados reatribuídos e ajustar a regra de roteamento"),
    ]
    for i, linha_plano in enumerate(plano, start=5):
        for col, valor in enumerate(linha_plano, start=1):
            c = ws.cell(row=i, column=col, value=valor)
            texto = isinstance(valor, str) and not valor.startswith("=")
            c.font = fonte(VERDE if isinstance(valor, str) and valor.startswith("=") else (AZUL if texto or isinstance(valor, float) else PRETO))
            c.alignment = Alignment(wrap_text=True, vertical="top")
            c.border = BORDA
            if col in (3, 4):
                c.number_format = "0.00" if i == 8 else "0.0%"
    ws["A10"] = "Metas em azul são decisões do projeto. A meta de reabertura é a própria linha de base (não piorar)."
    ws["A10"].font = fonte("4E6076", tamanho=9)
    larguras(ws, {"A": 38, "B": 12, "C": 13, "D": 10, "E": 16, "F": 26, "G": 52})

    for planilha in wb.worksheets:
        planilha.sheet_view.showGridLines = planilha.title in ("Base", "Carta I-MR")
    SAIDA.parent.mkdir(exist_ok=True)
    wb.save(SAIDA)
    print("gerado:", SAIDA.relative_to(RAIZ))


if __name__ == "__main__":
    main()
