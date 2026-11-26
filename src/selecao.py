"""Escolhe os 20 distritos do experimento pelo IPVS 2022 (Seade, Censo 2022).

Periferia: os 10 distritos com maior parcela da população em setores de vulnerabilidade alta ou muito alta
(grupos 5 e 6). Centro: os 10 com maior parcela em setores de vulnerabilidade baixíssima (grupo 1).
Denominador: população dos setores classificados (setores sem grupo, por sigilo ou sem domicílios, ficam fora).

Uso: uv run src/base.py && uv run src/selecao.py
Saída: data/selecao/distritos_selecionados.csv
"""
import sys
from pathlib import Path

import pandas as pd

RAIZ = Path(__file__).resolve().parent.parent
N_POR_GRUPO = 10
TIPOS = ["biblioteca", "ceu", "espaco_cultural", "tecnologia"]


def indicadores():
    s = pd.read_csv(RAIZ / "data" / "raw" / "ipvs_setores.csv", dtype={"cd_original_setor_censitario": str})
    assert (s.an_vulnerabilidade_social.dropna() == 2022).all()
    # código IBGE do setor: UF+município (7) + distrito (2) + subdistrito (2) + setor (4)
    s["cd_distrito"] = s.cd_original_setor_censitario.str[7:9].astype(int)
    s = s.dropna(subset=["cd_indice_vulnerabilidade_social"])
    grupo = s.cd_indice_vulnerabilidade_social
    s["pop_alta"] = s.qt_populacao.where(grupo.isin([5, 6]), 0)
    s["pop_baixissima"] = s.qt_populacao.where(grupo == 1, 0)
    d = s.groupby("cd_distrito")[["qt_populacao", "pop_alta", "pop_baixissima"]].sum()
    return pd.DataFrame({"pop_classificada": d.qt_populacao,
                         "pct_vuln_alta": (100 * d.pop_alta / d.qt_populacao).round(1),
                         "pct_vuln_baixissima": (100 * d.pop_baixissima / d.qt_populacao).round(1)})


def selecionar(ind):
    periferia = ind.nlargest(N_POR_GRUPO, "pct_vuln_alta").assign(grupo="periferia")
    centro = ind.nlargest(N_POR_GRUPO, "pct_vuln_baixissima").assign(grupo="centro")
    assert periferia.index.intersection(centro.index).empty
    return pd.concat([periferia, centro])


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    ind = indicadores()
    distritos = pd.read_csv(RAIZ / "data" / "base" / "distritos.csv")
    assert len(ind) == len(distritos) == 96
    sel = selecionar(ind).join(distritos.set_index("cd_distrito")).reset_index()
    sel = sel[["grupo", "distrito", "cd_distrito", "regiao", "pop_classificada",
               "pct_vuln_alta", "pct_vuln_baixissima", *TIPOS]]
    saida = RAIZ / "data" / "selecao"
    saida.mkdir(exist_ok=True)
    sel.to_csv(saida / "distritos_selecionados.csv", index=False, encoding="utf-8")
    print(sel.to_string(index=False))
    print("\nequipamentos por grupo:")
    print(sel.groupby("grupo")[TIPOS].sum().to_string())
    print("\ndistritos sem nenhum equipamento do tipo, por grupo:")
    print((sel[TIPOS] == 0).groupby(sel.grupo).sum().to_string())


if __name__ == "__main__":
    main()
