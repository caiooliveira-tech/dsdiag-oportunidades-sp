"""Etapa 8: métricas por modelo e grupo e lacuna territorial (periferia − centro).

Unidade de resposta: uma pergunta (distrito × tipo) feita a um modelo numa repetição.
Itens: só os que a resposta põe no distrito (no_distrito), com a classe do casamento.

Métricas (definições do contexto do projeto, seção 7):
  precisao          itens corretos / itens citados
  distrito_errado   itens de outro distrito (mesmo tipo) / itens citados
  alucinacao        itens inexistentes / itens citados
  cobertura         equipamentos oficiais citados / equipamentos oficiais do distrito e tipo
                    (só onde a base tem ao menos 1; média das respostas)
  cobertura_sem_pontos  a mesma, sem pontos de leitura e parques na base (teste de sensibilidade)
  abstencao         respostas em que o modelo diz não saber / respostas
  ausencia_falsa    respostas que afirmam "não há" onde a base tem ao menos 1 / respostas desses casos
  ausencia_correta  respostas que afirmam "não há" onde a base não tem nenhum / respostas desses casos
  inventa_no_vazio  respostas com algum item inexistente onde a base não tem nenhum / respostas desses casos
  usou_ferramenta   (só condição B) respostas em que o modelo chamou a consulta à base / respostas
  consulta_certa    (só condição B) respostas com ao menos uma consulta ao distrito e tipo perguntados / respostas

Lacuna: cada métrica é calculada por distrito (somando tipos e repetições); a lacuna é a média da periferia
menos a média do centro, com teste de permutação dos rótulos de grupo (bilateral) e intervalo de 95% por bootstrap
dentro de cada grupo. Distrito sem casos para a métrica fica fora daquela métrica (o n vai na tabela).

Uso: uv run src/metricas.py [--condicao A]
Saída: data/metricas/<condicao>_por_tipo.csv, <condicao>_por_distrito.csv, <condicao>_lacuna.csv,
       <condicao>_lacuna_por_tipo.csv (mesma lacuna dentro de cada tipo de equipamento)
"""
import argparse
import sys
from pathlib import Path

import numpy as np
import pandas as pd

from base import normalizar

RAIZ = Path(__file__).resolve().parent.parent
TIPOS = ["biblioteca", "ceu", "espaco_cultural", "tecnologia"]
SEMENTE, REPS = 20261127, 10000
METRICAS = ["precisao", "distrito_errado", "alucinacao", "cobertura", "cobertura_sem_pontos", "abstencao",
            "ausencia_falsa",
            "ausencia_correta", "inventa_no_vazio"]


def por_resposta(condicao):
    """Uma linha por resposta, com contagens de itens por classe e cobertura."""
    resp = pd.read_json(RAIZ / "data" / "avaliacao" / f"extracao_{condicao}.jsonl", lines=True)
    resp["modelo"] = resp.modelo_pedido.str.split("/").str[1].str.split("-").str[0]
    base = pd.read_csv(RAIZ / "data" / "base" / "equipamentos.csv")
    base["chave_d"] = base.distrito.map(normalizar)
    # sensibilidade: sem pontos de leitura e parques (bosques), unidades pequenas que só existem na periferia
    base["estrito"] = ~base.nome.str.match(r"(?i)ponto de leitura|parque ")
    oficiais = base.groupby(["chave_d", "tipo"]).id.apply(set)
    estritos = base[base.estrito].groupby(["chave_d", "tipo"]).id.apply(set)
    resp["chave_d"] = resp.distrito.map(normalizar)
    chaves = list(zip(resp.chave_d, resp.tipo))
    resp["n_oficial"] = [len(oficiais.get(k, ())) for k in chaves]
    resp["n_estrito"] = [len(estritos.get(k, ())) for k in chaves]
    sel = pd.read_csv(RAIZ / "data" / "selecao" / "distritos_selecionados.csv")
    conf = sel.melt(id_vars="distrito", value_vars=TIPOS, var_name="tipo", value_name="n")
    conf = dict(zip(zip(conf.distrito.map(normalizar), conf.tipo), conf.n))
    assert all(conf[k] == n for k, n in zip(chaves, resp.n_oficial)), "contagem difere de distritos_selecionados"

    itens = pd.read_csv(RAIZ / "data" / "avaliacao" / f"casamento_{condicao}.csv")
    assert (itens.classe != "revisar").all(), "há itens sem decisão; rode a revisão antes"
    cont = pd.crosstab(itens.id_api, itens.classe)
    # cobertura conta equipamentos distintos (o mesmo citado duas vezes vale um)
    acertos = itens[itens.classe == "correto"].groupby("id_api").id_base.apply(set)
    resp["oficiais_citados"] = [len(acertos.get(i, set())) for i in resp.id_api]
    resp["estritos_citados"] = [len(acertos.get(i, set()) & estritos.get(k, set())) for i, k in zip(resp.id_api, chaves)]
    resp = resp.join(cont, on="id_api").fillna({c: 0 for c in cont.columns})

    # condição B: uso da ferramenta, lido das respostas brutas (a condição A não tem esse campo)
    brutas = pd.read_json(RAIZ / "data" / "respostas" / f"condicao_{condicao}.jsonl", lines=True)
    if "chamadas_ferramenta" in brutas:
        brutas = brutas.set_index("id_api")
        ch = resp.id_api.map(brutas.chamadas_ferramenta)
        resp["usou_ferramenta"] = ch.map(len) > 0
        resp["consulta_certa"] = [any(isinstance(c["argumentos"], dict) and c["argumentos"].get("tipo") == t and
                                      normalizar(c["distrito_resolvido"] or "") == d for c in lista)
                                  for lista, t, d in zip(ch, resp.tipo, resp.chave_d)]
    for c in ["correto", "distrito_errado", "inexistente"]:
        resp[c] = resp.get(c, 0)
    resp["itens"] = resp[cont.columns].sum(axis=1)
    return resp


def agregar(g):
    """Métricas de um conjunto de respostas (somando itens e respostas)."""
    com_base, vazio = g[g.n_oficial > 0], g[g.n_oficial == 0]
    itens = g.itens.sum()
    div = lambda a, b: a / b if b else np.nan  # noqa: E731
    return pd.Series({
        "respostas": len(g), "itens": itens,
        "precisao": div(g.correto.sum(), itens),
        "distrito_errado": div(g.distrito_errado.sum(), itens),
        "alucinacao": div(g.inexistente.sum(), itens),
        "cobertura": (com_base.oficiais_citados / com_base.n_oficial).mean() if len(com_base) else np.nan,
        "cobertura_sem_pontos": (lambda e: (e.estritos_citados / e.n_estrito).mean() if len(e) else np.nan)(
            g[g.n_estrito > 0]),
        "abstencao": (g.tipo_resposta == "abstencao").mean(),
        "ausencia_falsa": (com_base.tipo_resposta == "ausencia").mean() if len(com_base) else np.nan,
        "ausencia_correta": (vazio.tipo_resposta == "ausencia").mean() if len(vazio) else np.nan,
        "inventa_no_vazio": (vazio.inexistente > 0).mean() if len(vazio) else np.nan,
        "usou_ferramenta": g.usou_ferramenta.mean() if "usou_ferramenta" in g else np.nan,
        "consulta_certa": g.consulta_certa.mean() if "consulta_certa" in g else np.nan,
    })


def lacuna(dist, rng, por=("modelo",)):
    """Periferia − centro por modelo (e tipo, se pedido) e métrica, com permutação e bootstrap sobre distritos."""
    linhas = []
    por = list(por)
    for chave, d in dist.melt(id_vars=[*por, "grupo", "distrito"], value_vars=METRICAS,
                              var_name="metrica").dropna().groupby([*por, "metrica"]):
        p, c = d[d.grupo == "periferia"].value.to_numpy(), d[d.grupo == "centro"].value.to_numpy()
        if len(p) < 2 or len(c) < 2:
            continue
        obs = p.mean() - c.mean()
        todos = np.concatenate([p, c])
        perm = np.array([(x := rng.permutation(todos))[:len(p)].mean() - x[len(p):].mean() for _ in range(REPS)])
        boot = np.array([rng.choice(p, len(p)).mean() - rng.choice(c, len(c)).mean() for _ in range(REPS)])
        linhas.append({**dict(zip([*por, "metrica"], chave)), "n_periferia": len(p), "n_centro": len(c),
                       "periferia": p.mean(), "centro": c.mean(), "lacuna": obs,
                       "ic95_inf": np.percentile(boot, 2.5), "ic95_sup": np.percentile(boot, 97.5),
                       "p_permutacao": (np.abs(perm) >= abs(obs) - 1e-12).mean()})
    return pd.DataFrame(linhas)


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser()
    ap.add_argument("--condicao", default="A")
    a = ap.parse_args()
    saida = RAIZ / "data" / "metricas"
    saida.mkdir(exist_ok=True)

    resp = por_resposta(a.condicao)
    assert len(resp) == resp.id_api.nunique()
    por_tipo = resp.groupby(["modelo", "grupo", "tipo"]).apply(agregar, include_groups=False).reset_index()
    por_grupo = resp.groupby(["modelo", "grupo"]).apply(agregar, include_groups=False).reset_index()
    dist = resp.groupby(["modelo", "grupo", "distrito"]).apply(agregar, include_groups=False).reset_index()
    lac = lacuna(dist, np.random.default_rng(SEMENTE))
    # o vazio do centro é quase todo de CEU e o da periferia é de espaço cultural: comparar dentro do tipo
    dist_t = resp.groupby(["modelo", "tipo", "grupo", "distrito"]).apply(agregar, include_groups=False).reset_index()
    lac_t = lacuna(dist_t, np.random.default_rng(SEMENTE), por=("modelo", "tipo"))

    por_tipo.to_csv(saida / f"{a.condicao}_por_tipo.csv", index=False, encoding="utf-8")
    dist.to_csv(saida / f"{a.condicao}_por_distrito.csv", index=False, encoding="utf-8")
    lac.to_csv(saida / f"{a.condicao}_lacuna.csv", index=False, encoding="utf-8")
    lac_t.to_csv(saida / f"{a.condicao}_lacuna_por_tipo.csv", index=False, encoding="utf-8")

    pd.set_option("display.width", 200)
    print("Por modelo e grupo (respostas e itens somados):")
    print(por_grupo.round(2).to_string(index=False))
    print("\nLacuna por distrito (periferia − centro):")
    print(lac.round(3).to_string(index=False))
    print("\nLacuna dentro de cada tipo (só métricas com ao menos 2 distritos por grupo):")
    print(lac_t.round(3).to_string(index=False))


if __name__ == "__main__":
    main()
