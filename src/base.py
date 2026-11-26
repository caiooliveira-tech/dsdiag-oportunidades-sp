"""Baixa camadas do GeoSampa e gera a base de referência de equipamentos por distrito.

Uso: uv run src/base.py [--baixar]   (--baixar força novo download das camadas)
Saídas: data/base/equipamentos.csv (um equipamento por linha)
        data/base/distritos.csv    (contagem por distrito e tipo)
"""
import datetime
import json
import sys
import unicodedata
import urllib.request
from pathlib import Path

import geopandas as gpd
import pandas as pd

WFS = ("https://wfs.geosampa.prefeitura.sp.gov.br/geoserver/geoportal/wfs?service=WFS&version=2.0.0"
       "&request=GetFeature&outputFormat=application/json&typeNames=geoportal:")
CAMADAS = ["equipamento_educacao_ceu", "equipamento_cultura_bibliotecas",
           "equipamento_cultura_espacos_culturais", "equipamento_cultura_outros", "distrito_municipal"]
RAIZ = Path(__file__).resolve().parent.parent
RAW, BASE = RAIZ / "data" / "raw", RAIZ / "data" / "base"
CRS = "EPSG:31983"  # SIRGAS 2000 / UTM 23S, sistema do GeoSampa
RAIO_CEU_M = 300  # unidades escolares do mesmo CEU ficam no mesmo terreno


def baixar(forcar=False):
    RAW.mkdir(parents=True, exist_ok=True)
    arq_manifesto = RAW / "manifesto.json"
    manifesto = json.loads(arq_manifesto.read_text(encoding="utf-8")) if arq_manifesto.exists() else {}
    for camada in CAMADAS:
        arq = RAW / f"{camada}.geojson"
        if arq.exists() and not forcar:
            continue
        print(f"baixando {camada}")
        urllib.request.urlretrieve(WFS + camada, arq)
        manifesto[camada] = {"url": WFS + camada, "baixado_em": datetime.date.today().isoformat()}
    arq_manifesto.write_text(json.dumps(manifesto, indent=2, ensure_ascii=False), encoding="utf-8")


def ler(camada):
    # GeoServer devolve coordenadas em UTM 23S mesmo em GeoJSON
    return gpd.read_file(RAW / f"{camada}.geojson").set_crs(CRS, allow_override=True)


def limpar(txt):
    return " ".join(str(txt).split()) if pd.notna(txt) else ""


def normalizar(txt):
    sem_acento = unicodedata.normalize("NFKD", limpar(txt)).encode("ascii", "ignore").decode()
    return " ".join("".join(c if c.isalnum() else " " for c in sem_acento.lower()).split())


def agrupar_ceus(unidades):
    """Junta as unidades escolares (CEI, EMEI, EMEF, CEMEI) em um registro por CEU."""
    zonas = gpd.GeoDataFrame(geometry=list(unidades.buffer(RAIO_CEU_M / 2).union_all().geoms), crs=CRS)
    u = gpd.sjoin(unidades, zonas, predicate="within").rename(columns={"index_right": "grupo"})
    u["sufixo"] = u.nm_equipamento.map(limpar).str.replace(r"^CEU (CEMEI|EMEI|EMEF|CEI) ", "", regex=True)
    # unidades com o mesmo sufixo são o mesmo CEU mesmo além do raio (CEU Cantos do Amanhecer: 568 m)
    u["grupo"] = u.groupby("sufixo").grupo.transform("min")
    u["ordem"] = u.nm_tipo_equipamento.map({"CEU CEI": 0, "CEU EMEI": 1, "CEMEI": 2, "CEU EMEF": 3})
    linhas = []
    for _, g in u.sort_values("ordem").groupby("grupo"):
        # shortcut: nome do CEU = sufixo mais frequente (empate: CEI > EMEI > CEMEI > EMEF);
        # a camada não traz o nome do CEU, conferir à mão na lista oficial da SME
        nome = g.sufixo.value_counts(sort=True).index[0]
        linhas.append({
            "nome": f"CEU {nome}",
            "aliases": " | ".join(dict.fromkeys(g.nm_equipamento.map(limpar))),
            "endereco": limpar(g.tx_endereco_equipamento.iloc[0]),
            "cep": limpar(g.cd_cep_equipamento.iloc[0]),
            "n_unidades": len(g),
            "geometry": g.geometry.union_all().centroid,
        })
    return gpd.GeoDataFrame(linhas, crs=CRS)


def simples(gdf, tipo):
    return gpd.GeoDataFrame({
        "nome": gdf.nm_equipamento.map(limpar),
        "aliases": "",
        "endereco": gdf.tx_endereco_equipamento.map(limpar),
        "cep": gdf.cd_cep_equipamento.map(limpar),
        "n_unidades": 1,
        "tipo": tipo,
        "geometry": gdf.geometry,
    }, crs=CRS)


def montar():
    ceus = agrupar_ceus(ler("equipamento_educacao_ceu")).assign(tipo="ceu")
    outros = ler("equipamento_cultura_outros")
    fabricas = outros[outros.nm_equipamento.str.contains("Fábrica de Cultura", case=False, na=False)]
    eq = pd.concat([
        ceus,
        simples(ler("equipamento_cultura_bibliotecas"), "biblioteca"),
        simples(ler("equipamento_cultura_espacos_culturais"), "espaco_cultural"),
        simples(fabricas, "espaco_cultural"),
    ], ignore_index=True)

    distritos = ler("distrito_municipal")[["cd_distrito_municipal", "nm_distrito_municipal", "nm_regiao_05", "geometry"]]
    # nearest em vez de within: ponto na divisa ou fora do polígono por erro de digitalização
    eq = gpd.sjoin_nearest(eq, distritos, how="left", distance_col="dist_distrito_m").drop(columns="index_right")
    eq = eq[~eq.index.duplicated()]  # empate de distância na divisa: fica o primeiro

    ll = eq.to_crs("EPSG:4326").geometry
    eq = eq.assign(nome_norm=eq.nome.map(normalizar), x=eq.geometry.x.round(1), y=eq.geometry.y.round(1),
                   lon=ll.x.round(6), lat=ll.y.round(6))
    eq = eq.rename(columns={"cd_distrito_municipal": "cd_distrito", "nm_distrito_municipal": "distrito",
                            "nm_regiao_05": "regiao"})
    eq = eq.sort_values(["tipo", "distrito", "nome"]).reset_index(drop=True)
    eq.insert(0, "id", eq.tipo + "_" + (eq.index + 1).astype(str).str.zfill(3))
    eq = pd.DataFrame(eq.drop(columns="geometry"))

    contagem = (eq.pivot_table(index="distrito", columns="tipo", values="id", aggfunc="count", fill_value=0)
                .reindex(distritos.nm_distrito_municipal.sort_values(), fill_value=0))
    contagem = distritos.set_index("nm_distrito_municipal")[["cd_distrito_municipal", "nm_regiao_05"]].join(contagem)
    contagem.index.name, contagem.columns = "distrito", ["cd_distrito", "regiao", *contagem.columns[2:]]
    return eq, contagem.sort_index(), len(distritos)


def checar(eq, contagem, n_distritos):
    assert normalizar(" Casa de Cultura  Municipal Brasilândia – Sônia\r") == "casa de cultura municipal brasilandia sonia"
    assert n_distritos == 96, n_distritos
    assert eq.distrito.notna().all(), "equipamento sem distrito"
    assert eq.id.is_unique
    longe = eq[eq.dist_distrito_m > 50]
    assert longe.empty, f"equipamentos a mais de 50 m de qualquer distrito:\n{longe[['id', 'nome', 'dist_distrito_m']]}"
    ceu = eq[eq.tipo == "ceu"]
    assert ceu.n_unidades.max() <= 4, f"grupo de CEU grande demais, raio pode ter juntado vizinhos:\n{ceu.nlargest(3, 'n_unidades')}"
    assert contagem[["biblioteca", "ceu", "espaco_cultural"]].sum().sum() == len(eq)


def main():
    baixar(forcar="--baixar" in sys.argv)
    eq, contagem, n_distritos = montar()
    checar(eq, contagem, n_distritos)
    BASE.mkdir(parents=True, exist_ok=True)
    eq.to_csv(BASE / "equipamentos.csv", index=False, encoding="utf-8")
    contagem.to_csv(BASE / "distritos.csv", encoding="utf-8")
    print(eq.tipo.value_counts().to_string())
    print(f"\ndistritos sem nenhum equipamento dos 3 tipos: {(contagem[['biblioteca', 'ceu', 'espaco_cultural']].sum(axis=1) == 0).sum()}")
    print(contagem.groupby("regiao")[["biblioteca", "ceu", "espaco_cultural"]].sum().to_string())


if __name__ == "__main__":
    main()
