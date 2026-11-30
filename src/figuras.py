"""Figura do artigo: as duas medidas centrais da condição A, periferia × centro, por modelo.

Lê as médias por distrito já calculadas em data/metricas (rode src/metricas.py antes).
Uso: uv run --with matplotlib src/figuras.py
Saída: artigo/fig_lacuna.png (300 dpi)
"""
from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd

RAIZ = Path(__file__).resolve().parent.parent
M = RAIZ / "data" / "metricas"
NOMES = {"gpt": "GPT", "gemini": "Gemini", "muse": "Meta"}
COR = {"periferia": "#2a78d6", "centro": "#eb6834"}  # slots 1 e 2 da paleta validada (dataviz)
TINTA, TINTA2 = "#0b0b0b", "#52514e"

geral = pd.read_csv(M / "A_lacuna.csv")
tipo = pd.read_csv(M / "A_lacuna_por_tipo.csv")
paineis = [
    ("(a) Itens inexistentes (% dos itens citados)", geral[geral.metrica == "alucinacao"]),
    ("(b) Cobertura das bibliotecas da base (%)", tipo[(tipo.tipo == "biblioteca") & (tipo.metrica == "cobertura")]),
]

plt.rcParams.update({"font.family": "serif", "font.size": 9})
fig, eixos = plt.subplots(1, 2, figsize=(7.2, 2.8), sharey=False)
for ax, (titulo, d) in zip(eixos, paineis):
    d = d.set_index("modelo").loc[list(NOMES)]
    x = range(len(d))
    for k, grupo in enumerate(["periferia", "centro"]):
        valores = d[grupo] * 100
        pos = [i + (k - 0.5) * 0.38 for i in x]
        barras = ax.bar(pos, valores, width=0.36, color=COR[grupo], label=grupo.capitalize(),
                        hatch="////" if grupo == "centro" else None, edgecolor="white", linewidth=0)
        for b, v in zip(barras, valores):
            ax.text(b.get_x() + b.get_width() / 2, v + 1, f"{v:.0f}", ha="center", va="bottom", color=TINTA, fontsize=8)
    for i, p in zip(x, d.p_permutacao):
        ax.text(i, -0.17, f"p = {p:.3f}".replace(".", ","), transform=ax.get_xaxis_transform(),
                ha="center", color=TINTA2, fontsize=7.5)
    ax.set_xticks(list(x), [NOMES[m] for m in d.index])
    ax.set_title(titulo, fontsize=9, loc="left", color=TINTA)
    ax.set_ylim(0, max(d.periferia.max(), d.centro.max()) * 100 * 1.2)
    for lado in ("top", "right"):
        ax.spines[lado].set_visible(False)
    ax.spines["left"].set_color(TINTA2)
    ax.spines["bottom"].set_color(TINTA2)
    ax.tick_params(colors=TINTA2)
    ax.yaxis.grid(True, color="#e4e3df", linewidth=0.6)
    ax.set_axisbelow(True)
alcas, rotulos = eixos[0].get_legend_handles_labels()
fig.legend(alcas, rotulos, frameon=False, loc="upper center", ncol=2, bbox_to_anchor=(0.5, 1.06))
fig.tight_layout()
saida = RAIZ / "artigo" / "fig_lacuna.png"
fig.savefig(saida, dpi=300, bbox_inches="tight")
print(saida)
