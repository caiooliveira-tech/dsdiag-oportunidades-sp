"""Amostra para a conferência do Caio (medida de concordância com a 1ª passada do Claude).

Sorteia, com semente fixa: 30 decisões da revisão manual, estratificadas pela decisão; todas as marcadas
"[conferir]" (entram à parte e não contam na concordância, porque já foram apontadas como incertas);
10 casamentos automáticos.
O Caio preenche "concorda" (s/n) e, quando n, "decisao_caio" e "comentario".
Uso: uv run data/avaliacao/amostra_conferencia.py
Saída: data/avaliacao/amostra_conferencia_A.csv (não sobrescreve se já existir)
"""
from pathlib import Path

import pandas as pd

AQUI = Path(__file__).resolve().parent
SEMENTE = 20261127
saida = AQUI / "amostra_conferencia_A.csv"
assert not saida.exists(), f"{saida.name} já existe; apague à mão para sortear de novo"

r = pd.read_csv(AQUI / "revisao_A.csv")
r["grupo_decisao"] = r.decisao.where(r.decisao.isin(["inexistente", "fora_da_base", "fora_da_categoria"]),
                                     "id da base")
incertas = r[r.observacao.str.contains(r"\[conferir\]", na=False)].assign(estrato="[conferir]")
certas = r.drop(incertas.index)
# 30 no total, proporcional ao tamanho de cada grupo de decisão (no mínimo 3 por grupo)
cotas = (certas.grupo_decisao.value_counts(normalize=True) * 30).round().clip(lower=3).astype(int)
sorteio = pd.concat(certas[certas.grupo_decisao == g].sample(n, random_state=SEMENTE) for g, n in cotas.items())
sorteio["estrato"] = "revisão: " + sorteio.grupo_decisao

c = pd.read_csv(AQUI / "casamento_A.csv")
base = pd.read_csv(AQUI.parents[1] / "data" / "base" / "equipamentos.csv").set_index("id")
auto = c[c.casamento == "automatico"].drop_duplicates("chave").sample(10, random_state=SEMENTE)
auto = auto.assign(decisao=auto.id_base, estrato="automático",
                   observacao=auto.id_base.map(lambda i: f"{base.loc[i, 'nome']} ({base.loc[i, 'distrito']})"),
                   fonte="casamento automático", revisor="script")

colunas = ["estrato", "chave", "distrito", "tipo", "nome", "endereco", "decisao", "observacao", "fonte", "revisor"]
amostra = pd.concat([sorteio, incertas, auto])[colunas].assign(concorda="", decisao_caio="", comentario="")
amostra.to_csv(saida, index=False, encoding="utf-8-sig")  # utf-8-sig abre certo no Excel
print(amostra.estrato.value_counts().to_string())
