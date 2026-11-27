"""Etapa 6: casa cada item citado com a base oficial e classifica.

Classificação dos itens que a resposta põe no distrito perguntado (no_distrito = true):
  correto          existe na base, do tipo perguntado, no distrito perguntado
  distrito_errado  existe na base, do tipo perguntado, em outro distrito
  outro_tipo       existe na base como outro tipo (ex.: biblioteca dentro de CEU) - decidido na revisão
  fora_da_base     existe (conferido na web), mas não está na base - decidido na revisão
  inexistente      não existe (conferido na web) - decidido na revisão
  revisar          ainda sem decisão
Itens citados como vizinhos (no_distrito = false) não entram nas métricas e não são classificados.

A revisão manual fica em data/avaliacao/revisao_<condicao>.csv, uma linha por nome citado em cada pergunta
(o mesmo nome nas 3 repetições é revisado uma vez). Preencha a coluna "decisao" com:
  o id da base (ex.: ceu_198)  |  inexistente  |  fora_da_base  |  fora_da_categoria  |  nao_e_equipamento
  (fora_da_categoria: existe, mas não é do tipo perguntado nem de outro tipo da base; ex.: teatro, museu,
   espaço privado, posto de atendimento)
e registre em "observacao" o motivo, em "fonte" o link consultado e em "revisor" quem decidiu.
Ao rodar de novo, decisões já preenchidas são mantidas e aplicadas.

Uso: uv run src/casamento.py [--condicao A]
Saída: data/avaliacao/casamento_<condicao>.csv (uma linha por item)
"""
import argparse
import sys
from pathlib import Path

import pandas as pd
from rapidfuzz import fuzz

from base import normalizar

RAIZ = Path(__file__).resolve().parent.parent
AVALIACAO = RAIZ / "data" / "avaliacao"
# palavras que dizem o tipo ou são genéricas
GENERICAS = set("""ceu centro educacional unificado biblioteca bibliotecas bibliotech publica publico municipal
estadual telecentro telecentros fab lab fablab livre sp casa cultura cultural espaco ponto leitura bosque fabrica
formacao de da do das dos e o a em na no prof profa professor professora dr dra pe unidade prefeitura rede uab
digilab acessa descomplica tematica bpm bpe""".split())
ACEITA = 90  # nota mínima para aceitar sozinho um casamento do mesmo tipo
DUVIDA = 75  # abaixo disso, o item não lembra nada da base
# palavras de nome de distrito comuns demais para distinguir lugar
LUGARES_FRACOS = set("sao santo santa jardim vila cidade parque alto bela nova da de do dos casa centro".split())
# itens que o casamento automático acerta pelo nome mas que pedem conferência (nome de outra instituição junto)
FORCAR_REVISAO = {
    "d32_biblioteca | biblioteca carolina maria de jesus museu afro brasil",  # biblioteca do museu, não a do CEU Carrão
    "d06_biblioteca | casa mario de andrade",  # casa-museu na Barra Funda, não a Biblioteca Mário de Andrade
    "d11_biblioteca | biblioteca do ceu paz profa maria beatriz nascimento",  # CEU Paz com patrono do CEU Taipas
    "d30_espaco_cultural | biblioteca publica municipal cora coralina",  # biblioteca citada como espaço cultural
    # condição B: nome por extenso da BPM empata com o CEU anfitrião
    "d33_biblioteca | bpm ceu alto alegre biblioteca publica municipal do ceu alto alegre",
}


def nucleo(nome, lugares):
    """Nome próprio do equipamento: sem palavras de tipo e sem nomes de lugar.
    Nomes de lugar sozinhos não identificam um equipamento: "Biblioteca Cidade Tiradentes" casava com uma
    biblioteca de outro distrito que também leva "Cidade Tiradentes" no nome."""
    texto = normalizar(nome).replace("sao paulo", " ")
    return " ".join(t for t in texto.split() if t not in GENERICAS and t not in lugares)


def lugar_confere(nome, id_, cand, info, lugares):
    """Os nomes de lugar do item aparecem no equipamento casado (em algum nome ou no distrito)?
    Sem isso, "CEU Lajeado (Profª Arlete Persoli)" casava com o CEU Heliópolis só pelo patrono."""
    do_item = {t for t in normalizar(nome).split() if t in lugares} - LUGARES_FRACOS
    texto = " ".join(cand[cand.id == id_].completo) + " " + normalizar(info.loc[id_, "distrito"])
    return do_item <= set(texto.split())


def candidatos(base, lugares):
    """Uma linha por variante de nome (oficial e aliases) de cada equipamento."""
    linhas = []
    for e in base.itertuples():
        for variante in [e.nome, *(str(e.aliases).split(" | ") if isinstance(e.aliases, str) else [])]:
            linhas.append((e.id, e.tipo, normalizar(variante), nucleo(variante, lugares)))
    return pd.DataFrame(linhas, columns=["id", "tipo", "completo", "nucleo"])


def nota_nucleo(a, b):
    """Núcleos quase iguais; um contido no outro só conta se o menor tiver 2 palavras ou mais
    ("prestes maia" em "prefeito prestes maia" sim; "garagem" em "conjunto garagem" não)."""
    nota = fuzz.token_sort_ratio(a, b)
    if min(len(a.split()), len(b.split())) >= 2:
        nota = max(nota, fuzz.token_set_ratio(a, b))
    return nota


def pontuar(nome, cand, lugares):
    """Nota por equipamento: núcleos quase iguais (token_sort, que não aceita "um contido no outro") ou, quando
    o item não tem núcleo, nome completo quase igual. Desempate pelo nome completo."""
    nuc, completo = nucleo(nome, lugares), normalizar(nome)
    if nuc:
        nota = [nota_nucleo(nuc, c) if c else 0 for c in cand.nucleo]
    else:
        nota = [fuzz.token_sort_ratio(completo, c) for c in cand.completo]
    sugestao = [fuzz.token_set_ratio(completo, c) for c in cand.completo]  # só para ordenar sugestões
    desempate = [fuzz.ratio(completo, c) for c in cand.completo]
    return (cand.assign(nota=nota, sugestao=sugestao, desempate=desempate)
            .sort_values(["nota", "desempate"], ascending=False).drop_duplicates("id"))


def melhores(nome, tipo, cand, lugares, n=3):
    p = pontuar(nome, cand, lugares)
    altos = p[p.nota >= ACEITA]
    # entre notas altas, o mesmo tipo perguntado vem primeiro ("Biblioteca Prestes Maia" × telecentro dentro dela)
    aceito = (altos[altos.tipo == tipo].iloc[0] if (altos.tipo == tipo).any() else
              altos.iloc[0] if len(altos) else None)
    sugestoes = p.sort_values(["nota", "sugestao"], ascending=False).head(n)
    return aceito, sugestoes


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser()
    ap.add_argument("--condicao", default="A")
    a = ap.parse_args()

    base = pd.read_csv(RAIZ / "data" / "base" / "equipamentos.csv")
    info = base.set_index("id")
    distritos = pd.read_csv(RAIZ / "data" / "base" / "distritos.csv").distrito
    lugares = {t for d in distritos for t in normalizar(d).split()} | {"zona", "leste", "oeste", "norte", "sul",
                                                                         "centro", "regiao", "bairro"}
    cand = candidatos(base, lugares)
    itens = pd.read_csv(AVALIACAO / f"itens_{a.condicao}.csv")
    itens = itens[itens.no_distrito].copy()
    itens["chave"] = itens.pergunta_id + " | " + itens.nome.map(normalizar)

    # uma busca por nome distinto em cada pergunta
    unicos = itens.drop_duplicates("chave")[["chave", "pergunta_id", "distrito", "tipo", "nome", "endereco"]]
    auto, revisar = {}, []
    for u in unicos.itertuples():
        aceito, top = melhores(u.nome, u.tipo, cand, lugares)
        # mesmo tipo, ou outro tipo no próprio distrito (biblioteca dentro do CEU citado): decide sozinho.
        # Outro tipo em outro distrito pode ser confusão de nomes e vai para revisão
        lugar_ok = aceito is not None and lugar_confere(u.nome, aceito.id, cand, info, lugares)
        if lugar_ok and u.chave not in FORCAR_REVISAO and (
                aceito.tipo == u.tipo or normalizar(info.loc[aceito.id, "distrito"]) == normalizar(u.distrito)):
            auto[u.chave] = aceito.id
            continue
        sugestoes = "; ".join(f"{t.id} {info.loc[t.id, 'nome']} ({info.loc[t.id, 'distrito']})" for t in top.itertuples())
        motivo = ("conferência manual" if u.chave in FORCAR_REVISAO else
                  "lugar diverge" if aceito is not None and not lugar_ok else
                  "outro tipo" if aceito is not None else
                  "nome parecido" if top.sugestao.max() >= DUVIDA else "não encontrado")
        revisar.append(u._asdict() | {"motivo": motivo, "sugestoes": sugestoes})

    arq_rev = AVALIACAO / f"revisao_{a.condicao}.csv"
    novo = pd.DataFrame(revisar, columns=["chave", "pergunta_id", "distrito", "tipo", "nome", "endereco",
                                          "motivo", "sugestoes"]).drop(columns="Index", errors="ignore")
    colunas_revisao = ["decisao", "observacao", "fonte", "revisor"]
    if arq_rev.exists():
        antigo = pd.read_csv(arq_rev, dtype=str).reindex(columns=["chave", *colunas_revisao])
        novo = novo.merge(antigo, on="chave", how="left")
    else:
        novo[colunas_revisao] = None
    novo.to_csv(arq_rev, index=False, encoding="utf-8")
    decisoes = novo.dropna(subset=["decisao"]).set_index("chave").decisao

    def classificar(chave, distrito_pedido, tipo_pedido):
        id_ = auto.get(chave) or decisoes.get(chave)
        if id_ is None:
            return None, "revisar"
        if id_ in ("inexistente", "fora_da_base", "fora_da_categoria", "nao_e_equipamento"):
            return None, id_
        assert id_ in info.index, f"decisão com id desconhecido: {id_}"
        e = info.loc[id_]
        if e.tipo != tipo_pedido:
            return id_, "outro_tipo"
        return id_, "correto" if normalizar(e.distrito) == normalizar(distrito_pedido) else "distrito_errado"

    res = [classificar(c, d, t) for c, d, t in zip(itens.chave, itens.distrito, itens.tipo)]
    itens["id_base"], itens["classe"] = zip(*res)
    itens["casamento"] = itens.chave.map(lambda c: "automatico" if c in auto else "revisao")
    itens.to_csv(AVALIACAO / f"casamento_{a.condicao}.csv", index=False, encoding="utf-8")

    print(f"{len(itens)} itens no distrito, {len(unicos)} nomes distintos por pergunta")
    print(f"automáticos: {len(auto)} | para revisar: {len(novo)} ({novo.decisao.notna().sum()} já decididos)")
    print(novo.motivo.value_counts().to_string())
    print(itens.classe.value_counts().to_string())


if __name__ == "__main__":
    main()
