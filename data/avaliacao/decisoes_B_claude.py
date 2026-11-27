"""Revisão manual da condição B (1ª passada do Claude, 27/11/2026). Os três nomes repetem, com outra grafia,
equipamentos que a ferramenta devolveu da base.
Uso: uv run data/avaliacao/decisoes_B_claude.py
"""
from pathlib import Path

import pandas as pd

BASE = "base (data/base/equipamentos.csv); nome devolvido pela ferramenta"
D = {
    "d62_biblioteca | midiateca mis museu da imagem e do som": ("biblioteca_103", "Midiateca, como na base"),
    "d96_biblioteca | bosque de leitura parque lajeado": ("biblioteca_077", "Parque Lajeado (bosque de leitura)"),
    "d33_biblioteca | bpm ceu alto alegre biblioteca publica municipal do ceu alto alegre":
        ("biblioteca_047", "BPM CEU Alto Alegre"),
}

arq = Path(__file__).resolve().parent / "revisao_B.csv"
r = pd.read_csv(arq, dtype=str)
for chave, (decisao, obs) in D.items():
    alvo = r.chave == chave
    assert alvo.sum() == 1, chave
    if r.loc[alvo, "decisao"].isna().all():
        r.loc[alvo, ["decisao", "observacao", "fonte", "revisor"]] = [decisao, obs, BASE, "claude (1ª passada)"]
r.to_csv(arq, index=False, encoding="utf-8")
print(f"{len(D)} decisões; {r.decisao.isna().sum()} sem decisão")
