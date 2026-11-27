"""Gera o diagrama de Ishikawa (6M) do estudo em SVG.

Cada causa traz o resultado da fase Analyze: confirmada pelos dados,
descartada pelos dados ou a validar (observação qualitativa, simulada).

Uso:
    python scripts/gerar_ishikawa.py
"""

from __future__ import annotations

import textwrap
from pathlib import Path
from xml.sax.saxutils import escape

RAIZ = Path(__file__).resolve().parents[1]
SAIDA = RAIZ / "imagens" / "ishikawa.svg"

TINTA, TEXTO_2, LINHA = "#142138", "#4e6076", "#516477"
CONFIRMADA, DESCARTADA, VALIDAR = "#c24f1d", "#8a99ab", "#4e6076"

LARGURA, ALTURA = 1400, 740
Y_ESPINHA = 360
X_INICIO, X_CABECA = 70, 1085
X_OSSOS = [430, 750, 1070]
INCLINACAO = 190
ALTURA_OSSO = 220

# (categoria, [(causa, status, evidência)])
SUPERIOR = [
    ("Método", [
        ("Reatribuições entre filas, sem regra de roteamento", "confirmada", "H2"),
        ("Triagem do N1 sem roteiro", "validar", ""),
        ("Categoria única mistura cenários de devolução", "validar", ""),
    ]),
    ("Mão de obra", [
        ("Diferença de desempenho entre analistas do N1", "descartada", "H7"),
        ("Pouco conhecimento fiscal no N1", "validar", ""),
    ]),
    ("Máquina (sistemas)", [
        ("Formulário do portal sem campos obrigatórios", "validar", ""),
        ("Instabilidade da SEFAZ", "validar", ""),
    ]),
]
INFERIOR = [
    ("Material (entrada)", [
        ("Chamado aberto sem chave da NF-e, tipo de operação ou erro", "confirmada", "H1, H3"),
    ]),
    ("Medição", [
        ("Relógio do SLA corre enquanto se espera o solicitante", "validar", ""),
        ("Categoria registrada de forma errada", "validar", ""),
    ]),
    ("Meio ambiente", [
        ("Abertura fora do horário comercial", "descartada", "H5"),
        ("Pico de apuração no início do mês", "descartada", "H6"),
    ]),
]


def marcador(x: float, y: float, status: str) -> str:
    if status == "confirmada":
        return f'<circle cx="{x:.1f}" cy="{y:.1f}" r="6.5" fill="{CONFIRMADA}"/>'
    if status == "descartada":
        return (f'<circle cx="{x:.1f}" cy="{y:.1f}" r="6" fill="#fff" stroke="{DESCARTADA}" stroke-width="2"/>'
                f'<path d="M{x - 4:.1f} {y + 4:.1f} L{x + 4:.1f} {y - 4:.1f}" stroke="{DESCARTADA}" stroke-width="2"/>')
    return f'<circle cx="{x:.1f}" cy="{y:.1f}" r="6" fill="#fff" stroke="{VALIDAR}" stroke-width="1.8" stroke-dasharray="2.6 2"/>'


def causa(px: float, py: float, texto: str, status: str, evidencia: str) -> str:
    cor = TINTA if status != "descartada" else TEXTO_2
    linhas = textwrap.wrap(texto, 31)
    if evidencia:
        linhas[-1] += f"  ({evidencia})"
    partes = [f'<path d="M{px - 30:.1f} {py:.1f} L{px:.1f} {py:.1f}" stroke="{LINHA}" stroke-width="1.5"/>',
              marcador(px - 40, py, status)]
    y0 = py - 8.5 * (len(linhas) - 1)
    texto_svg = [f'<text x="{px - 54:.1f}" y="{y0:.1f}" font-size="13" fill="{cor}" text-anchor="end" dominant-baseline="central">']
    for i, linha in enumerate(linhas):
        texto_svg.append(f'<tspan x="{px - 54:.1f}" dy="{0 if i == 0 else 17}">{escape(linha)}</tspan>')
    texto_svg.append("</text>")
    return "".join(partes + ["".join(texto_svg)])


def osso(x_base: float, categoria: str, causas: list[tuple[str, str, str]], para_cima: bool) -> str:
    sinal = -1 if para_cima else 1
    x_topo, y_topo = x_base - INCLINACAO, Y_ESPINHA + sinal * ALTURA_OSSO
    partes = [f'<path d="M{x_topo} {y_topo} L{x_base} {Y_ESPINHA}" stroke="{LINHA}" stroke-width="2.5"/>']
    y_rotulo = y_topo - 22 if para_cima else y_topo + 26
    partes.append(f'<rect x="{x_topo - 86}" y="{y_rotulo - 16}" width="172" height="32" rx="8" fill="#e6eef6" stroke="#b8c9d6"/>')
    partes.append(f'<text x="{x_topo}" y="{y_rotulo}" font-size="14.5" font-weight="700" fill="{TINTA}" text-anchor="middle" dominant-baseline="central">{escape(categoria)}</text>')
    posicoes = [0.22, 0.5, 0.78] if len(causas) == 3 else ([0.3, 0.68] if len(causas) == 2 else [0.5])
    for t, (texto, status, evidencia) in zip(posicoes, causas):
        px = x_topo + INCLINACAO * t
        py = y_topo - sinal * ALTURA_OSSO * t
        partes.append(causa(px, py, texto, status, evidencia))
    return "".join(partes)


def gerar() -> str:
    s = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{LARGURA}" height="{ALTURA}" viewBox="0 0 {LARGURA} {ALTURA}" role="img" '
        'aria-label="Diagrama de Ishikawa: causas dos atrasos de SLA nos incidentes fiscais">',
        "<title>Diagrama de Ishikawa: causas dos atrasos de SLA nos incidentes fiscais</title>",
        '<style>text{font-family:Inter,"Segoe UI",Arial,sans-serif}</style>',
        '<rect width="100%" height="100%" fill="#fff"/>',
        f'<text x="40" y="46" font-size="24" font-weight="700" fill="{TINTA}">Ishikawa: por que os incidentes fiscais atrasam?</text>',
        f'<text x="40" y="78" font-size="15" fill="{TEXTO_2}">Fabrício Futagawa · Projeto DMAIC · causas levantadas com a equipe e testadas na fase Analyze</text>',
        f'<path d="M{X_INICIO} {Y_ESPINHA} L{X_CABECA} {Y_ESPINHA}" stroke="{TINTA}" stroke-width="4"/>',
        f'<path d="M{X_CABECA - 14} {Y_ESPINHA - 10} L{X_CABECA + 4} {Y_ESPINHA} L{X_CABECA - 14} {Y_ESPINHA + 10}Z" fill="{TINTA}"/>',
        f'<rect x="{X_CABECA + 12}" y="{Y_ESPINHA - 62}" width="{LARGURA - X_CABECA - 40}" height="124" rx="14" fill="#fbe8df" stroke="{CONFIRMADA}" stroke-width="2"/>',
    ]
    efeito = ["Incidentes fiscais", "restaurados fora", "do prazo do SLA"]
    for i, linha in enumerate(efeito):
        s.append(f'<text x="{(X_CABECA + 12 + LARGURA - 28) / 2:.1f}" y="{Y_ESPINHA - 32 + 22 * i}" font-size="17" font-weight="700" fill="{TINTA}" text-anchor="middle" dominant-baseline="central">{linha}</text>')
    s.append(f'<text x="{(X_CABECA + 12 + LARGURA - 28) / 2:.1f}" y="{Y_ESPINHA + 40}" font-size="13.5" fill="{TEXTO_2}" text-anchor="middle" dominant-baseline="central">15 de 72 (20,8%), mai–out/2026</text>')

    for x, (categoria, causas) in zip(X_OSSOS, SUPERIOR):
        s.append(osso(x, categoria, causas, True))
    for x, (categoria, causas) in zip(X_OSSOS, INFERIOR):
        s.append(osso(x, categoria, causas, False))

    y_leg = ALTURA - 40
    itens = [("confirmada", "Confirmada pelos dados"), ("descartada", "Descartada pelos dados"),
             ("validar", "A validar (observação simulada, fora da base)")]
    x = 40
    for status, rotulo in itens:
        s.append(marcador(x + 6, y_leg, status))
        s.append(f'<text x="{x + 20}" y="{y_leg}" font-size="13.5" fill="{TINTA}" dominant-baseline="central">{escape(rotulo)}</text>')
        x += 40 + 7.3 * len(rotulo)
    s.append(f'<text x="{x + 10}" y="{y_leg}" font-size="13.5" fill="{TEXTO_2}" dominant-baseline="central">H1 a H7: hipóteses testadas no notebook</text>')
    s.append("</svg>")
    return "\n".join(s)


def main() -> None:
    SAIDA.write_text(gerar(), encoding="utf-8")
    print("gerado:", SAIDA.relative_to(RAIZ))


if __name__ == "__main__":
    main()
