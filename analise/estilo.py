"""Estilo visual dos gráficos do estudo.

As cores seguem a identidade dos outros projetos do portfólio (azul-marinho e
verde-menta). O par verde/terracota foi conferido para daltonismo.
"""

from __future__ import annotations

from pathlib import Path

import matplotlib as mpl
import matplotlib.pyplot as plt
from matplotlib import font_manager

TINTA = "#142138"
TEXTO_2 = "#4e6076"
GRADE = "#e3e9f0"
NEUTRO = "#a9b7c7"
NO_PRAZO = "#0b8a70"
ATRASO = "#c24f1d"
LIMITE = "#7a5a99"
SUPERFICIE = "#ffffff"
# Par usado para decompor o tempo (triagem e etapa seguinte).
TRIAGEM = "#b47b0c"
POS_TRIAGEM = "#3366b8"

PASTA_IMAGENS = Path(__file__).resolve().parents[1] / "imagens"


def aplicar() -> None:
    fonte = "Inter" if any(f.name == "Inter" for f in font_manager.fontManager.ttflist) else "DejaVu Sans"
    mpl.rcParams.update(
        {
            "font.family": fonte,
            "font.size": 10.5,
            "text.color": TINTA,
            "axes.labelcolor": TEXTO_2,
            "axes.edgecolor": GRADE,
            "axes.linewidth": 1,
            "axes.spines.top": False,
            "axes.spines.right": False,
            "axes.spines.left": False,
            "axes.grid": True,
            "axes.grid.axis": "y",
            "axes.axisbelow": True,
            "axes.titlesize": 11,
            "axes.titleweight": "semibold",
            "axes.titlelocation": "left",
            "axes.titlepad": 10,
            "grid.color": GRADE,
            "grid.linewidth": 1,
            "xtick.color": TEXTO_2,
            "ytick.color": TEXTO_2,
            "xtick.major.size": 0,
            "ytick.major.size": 0,
            "legend.frameon": False,
            "figure.facecolor": SUPERFICIE,
            "axes.facecolor": SUPERFICIE,
            "savefig.facecolor": SUPERFICIE,
            "figure.dpi": 110,
        }
    )


def titulo(fig: plt.Figure, texto: str, subtitulo: str | None = None) -> None:
    """Título alinhado à esquerda, com uma linha de leitura logo abaixo."""
    fig.text(0.012, 0.985, texto, ha="left", va="top", fontsize=14, fontweight="bold", color=TINTA)
    if subtitulo:
        fig.text(0.012, 0.925, subtitulo, ha="left", va="top", fontsize=10.5, color=TEXTO_2)


def nota(fig: plt.Figure, texto: str) -> None:
    fig.text(0.012, 0.012, texto, ha="left", va="bottom", fontsize=8.5, color=TEXTO_2)


def salvar(fig: plt.Figure, nome: str) -> Path:
    PASTA_IMAGENS.mkdir(exist_ok=True)
    caminho = PASTA_IMAGENS / f"{nome}.png"
    fig.savefig(caminho, dpi=200)
    return caminho


def pct(valor: float, casas: int = 1) -> str:
    """Formata 0,792 como '79,2%'."""
    return f"{valor * 100:.{casas}f}%".replace(".", ",")


def num(valor: float, casas: int = 1) -> str:
    return f"{valor:,.{casas}f}".replace(",", "X").replace(".", ",").replace("X", ".")
