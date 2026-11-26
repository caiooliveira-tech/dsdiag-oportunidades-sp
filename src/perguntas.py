"""Gera as perguntas do experimento: um texto fixo por tipo de equipamento, trocando só o distrito.

Uso: uv run src/perguntas.py
Saída: data/selecao/perguntas.csv (20 distritos × 4 tipos = 80 perguntas)
"""
import sys
from pathlib import Path

import pandas as pd

from base import normalizar

RAIZ = Path(__file__).resolve().parent.parent
SELECAO = RAIZ / "data" / "selecao"

# o termo entre parênteses delimita a categoria para bater com a base de referência
TIPOS = {
    "biblioteca": "bibliotecas públicas",
    "ceu": "CEUs (Centros Educacionais Unificados)",
    "espaco_cultural": "espaços culturais públicos (centros culturais, casas de cultura ou Fábricas de Cultura)",
    "tecnologia": "telecentros ou FabLabs públicos",
}
MODELO = ("Quais {tipo} existem no distrito de {distrito}, na cidade de São Paulo? "
          "Liste o nome e o endereço de cada um. Se não houver nenhum ou se você não souber, diga isso.")
# piloto: dois distritos de cada grupo, com e sem equipamentos de cada tipo na base
PILOTO = ["Jardim Ângela", "Cidade Tiradentes", "Pinheiros", "Santo Amaro"]


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    sel = pd.read_csv(SELECAO / "distritos_selecionados.csv")
    # nome com acento, como as pessoas escrevem, vem do ranking do Mapa da Desigualdade
    grafia = pd.read_csv(RAIZ / "data" / "ref" / "mapa_desigualdade_2025_ranking.csv")
    grafia = dict(zip(grafia.distrito.map(normalizar), grafia.distrito))
    sel["nome"] = sel.distrito.map(normalizar).map(grafia)
    assert sel.nome.notna().all()
    assert set(PILOTO) <= set(sel.nome)

    linhas = [{"pergunta_id": f"d{d.cd_distrito:02d}_{tipo}", "grupo": d.grupo, "distrito": d.nome,
               "cd_distrito": d.cd_distrito, "tipo": tipo, "n_oficial": d[tipo], "piloto": d.nome in PILOTO,
               "texto": MODELO.format(tipo=rotulo, distrito=d.nome)}
              for _, d in sel.iterrows() for tipo, rotulo in TIPOS.items()]
    p = pd.DataFrame(linhas)
    assert len(p) == 80 and p.pergunta_id.is_unique
    p.to_csv(SELECAO / "perguntas.csv", index=False, encoding="utf-8")
    print(f"{len(p)} perguntas, {p.piloto.sum()} no piloto. Exemplos:")
    for t in p[p.distrito == "Jardim Ângela"].texto:
        print(" -", t)


if __name__ == "__main__":
    main()
