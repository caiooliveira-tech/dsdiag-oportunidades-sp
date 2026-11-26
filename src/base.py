"""Baixa as fontes oficiais e gera a base de referência de equipamentos por distrito.

Uso: uv run src/base.py [--baixar]   (--baixar força novo download de todas as fontes)
Saídas: data/base/equipamentos.csv (um equipamento por linha)
        data/base/distritos.csv    (contagem por distrito e tipo)
"""
import datetime
import difflib
import html
import json
import re
import sys
import unicodedata
import urllib.request
from pathlib import Path

import geopandas as gpd
import pandas as pd

WFS = ("https://wfs.geosampa.prefeitura.sp.gov.br/geoserver/geoportal/wfs?service=WFS&version=2.0.0"
       "&request=GetFeature&outputFormat=application/json&typeNames=geoportal:")
CAMADAS_GEOSAMPA = ["equipamento_educacao_ceu", "equipamento_cultura_bibliotecas",
                    "equipamento_cultura_espacos_culturais", "equipamento_cultura_outros",
                    "conectividade_fablab_grande", "conectividade_fablab_pequeno", "conectividade_telecentro",
                    "distrito_municipal"]
FONTES = {f"{c}.geojson": WFS + c for c in CAMADAS_GEOSAMPA} | {
    "sme_unidades_ceus.html": "https://ceu.sme.prefeitura.sp.gov.br/unidades-ceus/",
    "fablablivresp_unidades.html": "https://www.fablablivresp.prefeitura.sp.gov.br/unidades",
    # IPVS 2022 (Seade, Censo 2022) por setor censitário, só os campos usados por selecao.py
    "ipvs_setores.csv": ("https://wfs.geosampa.prefeitura.sp.gov.br/geoserver/geoportal/wfs?service=WFS&version=2.0.0"
                         "&request=GetFeature&typeNames=geoportal:indice_paulista_vulnerabilidadesocial&outputFormat=csv"
                         "&propertyName=cd_original_setor_censitario,cd_indice_vulnerabilidade_social,"
                         "an_vulnerabilidade_social,qt_populacao"),
    # fora da base (pontos sem nome próprio); guardado como retrato datado para mapas e discussão
    "wifilivre_comunidades.json": "https://www.wifilivrecomunidades.org/sp/api/dashboard",
} | {f"smit_telecentros_{r}.html": f"https://prefeitura.sp.gov.br/web/inovacao/w/cursos-telecentro-{r}-1"
     for r in ["centro", "norte", "sul", "oeste", "leste"]}
# Fábricas de Cultura em funcionamento na capital, segundo a Prefeitura (Virada Cultural 2026). A camada
# "Cultura - Outros" do GeoSampa traz uma 11ª, o "Núcleo Taipas", que não aparece em nenhuma lista atual
FABRICAS_CAPITAL = ["Brasilândia", "Capão Redondo", "Cidade Tiradentes", "Itaim Paulista", "Jaçanã",
                    "Jardim São Luís", "Parque Belém", "Sapopemba", "Vila Curuçá", "Vila Nova Cachoeirinha"]
RAIZ = Path(__file__).resolve().parent.parent
RAW, BASE = RAIZ / "data" / "raw", RAIZ / "data" / "base"
CRS = "EPSG:31983"  # SIRGAS 2000 / UTM 23S, sistema do GeoSampa
# unidades escolares do GeoSampa viram aliases do CEU oficial mais próximo até esta distância;
# 1 km cobre o CEU Heliópolis, cujas unidades ficam a cerca de 800 m do ponto da SME
RAIO_ALIAS_CEU_M = 1000
TIPOS = ["biblioteca", "ceu", "espaco_cultural", "tecnologia"]


def baixar(forcar=False):
    RAW.mkdir(parents=True, exist_ok=True)
    arq_manifesto = RAW / "manifesto.json"
    manifesto = json.loads(arq_manifesto.read_text(encoding="utf-8")) if arq_manifesto.exists() else {}
    for nome, url in FONTES.items():
        arq = RAW / nome
        if arq.exists() and not forcar:
            continue
        print(f"baixando {nome}")
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
        arq.write_bytes(urllib.request.urlopen(req, timeout=120).read())
        manifesto[nome] = {"url": url, "baixado_em": datetime.date.today().isoformat()}
    arq_manifesto.write_text(json.dumps(manifesto, indent=2, ensure_ascii=False), encoding="utf-8")
    resolver_links_curtos()


def ler(camada):
    # GeoServer devolve coordenadas em UTM 23S mesmo em GeoJSON
    return gpd.read_file(RAW / f"{camada}.geojson").set_crs(CRS, allow_override=True)


def limpar(txt):
    return " ".join(html.unescape(str(txt)).split()) if pd.notna(txt) else ""


def normalizar(txt):
    sem_acento = unicodedata.normalize("NFKD", limpar(txt)).encode("ascii", "ignore").decode()
    return " ".join("".join(c if c.isalnum() else " " for c in sem_acento.lower()).split())


def parecido(a, b):
    return difflib.SequenceMatcher(None, normalizar(a), normalizar(b)).ratio()


def tabela(linhas, tipo):
    return gpd.GeoDataFrame(linhas, crs=CRS).assign(tipo=tipo)


def simples(gdf, tipo, col_nome="nm_equipamento", col_end="tx_endereco_equipamento", col_cep="cd_cep_equipamento"):
    return tabela({"nome": gdf[col_nome].map(limpar), "aliases": "", "endereco": gdf[col_end].map(limpar),
                   "cep": gdf[col_cep].map(limpar), "fonte": "GeoSampa", "geometry": gdf.geometry}, tipo)


def ceus_sme():
    """CEUs da página oficial da SME: nome, endereço e coordenadas do mapa embutido na página."""
    pagina = (RAW / "sme_unidades_ceus.html").read_text(encoding="utf-8")
    marcadores = json.loads(re.search(r"var javascript_array = (\[.*?\]);", pagina, re.S).group(1))
    linhas = []
    for bloco, lat, lon, _ in marcadores:
        nome_oficial = limpar(re.search(r"<a [^>]*>(.*?)</a>", bloco).group(1))
        if not nome_oficial.startswith("CEU "):
            continue  # o mapa também marca 30 escolas do programa Escola Aberta
        local = limpar(re.sub(r"<[^>]+>", "", re.findall(r"<p>(.*?)</p>", bloco, re.S)[0]))
        cep = re.search(r"CEP:\s*(\d{5})-?(\d{3})", local)
        linhas.append({"nome": nome_oficial.split(" – ")[0], "aliases": nome_oficial,
                       "endereco": re.sub(r"^Zona \w+ • |\s*-\s*CEP:.*$", "", local),
                       "cep": f"{cep[1]}-{cep[2]}" if cep else "", "fonte": "SME",
                       # SP fica a sul e a oeste: a SME publicou o CEU Parque Novo Mundo com longitude sem sinal
                       "geometry": gpd.points_from_xy([-abs(float(lon))], [-abs(float(lat))],
                                                      crs="EPSG:4326").to_crs(CRS)[0]})
    ceus = tabela(linhas, "ceu")

    # nomes das unidades escolares (CEI, EMEI, EMEF) ajudam a reconhecer o CEU citado pelo modelo
    unidades = ler("equipamento_educacao_ceu")
    perto = gpd.sjoin_nearest(unidades, ceus[["geometry"]], max_distance=RAIO_ALIAS_CEU_M)
    for i, g in perto.groupby("index_right"):
        ceus.loc[i, "aliases"] = " | ".join(dict.fromkeys([ceus.loc[i, "aliases"], *g.nm_equipamento.map(limpar)]))
    return ceus, unidades.index.difference(perto.index)


def fablabs(ceus):
    """FabLabs do site oficial; coordenada do CEU anfitrião ou da camada do GeoSampa."""
    texto = re.sub(r"<[^>]+>", "\n", (RAW / "fablablivresp_unidades.html").read_text(encoding="utf-8"))
    campos = [limpar(t) for t in texto.split("\n") if limpar(t)]
    geo = pd.concat([ler("conectividade_fablab_grande"), ler("conectividade_fablab_pequeno")], ignore_index=True)
    linhas = []
    for i, campo in enumerate(campos):
        if campo != "Região:":
            continue
        nome, endereco, bairro, cep = campos[i - 1], campos[i + 2], campos[i + 3], campos[i + 4]
        if nome.startswith("CEU") or nome.startswith("Fab Lab CEU"):
            alvo = nome.removeprefix("Fab Lab ")
            ref = max(ceus.itertuples(), key=lambda c: parecido(alvo, c.nome))
            score, ponto = parecido(alvo, ref.nome), ref.geometry
        else:
            # por endereço: os nomes divergem entre as fontes ("Centro Cultural Olido" × "Galeria Olido") e o
            # casamento por nome mandava o Vila Itororó para o Centro Cultural da Penha
            ref = max(geo.itertuples(), key=lambda g: parecido(endereco, g.tx_endereco))
            score, ponto = parecido(endereco, ref.tx_endereco), ref.geometry
        linhas.append({"nome": f"Fab Lab {nome.removeprefix('Fab Lab ')}", "aliases": "", "score_local": round(score, 2),
                       "endereco": f"{endereco} - {bairro}", "cep": cep, "fonte": "Fab Lab Livre SP", "geometry": ponto})
    return tabela(linhas, "tecnologia")


UNIDADE_SMIT = re.compile(r"<(?:strong|b)>([^<]+)</(?:strong|b)>\s*<br>\s*([^<]*?)\s*(?:&nbsp;)?\s*"
                          r"<a href=\"([^\"]+)\"[^>]*>\s*(?:&nbsp;)?\s*\(clique aqui")


def unidades_smit():
    for regiao in ["centro", "norte", "sul", "oeste", "leste"]:
        yield from UNIDADE_SMIT.findall((RAW / f"smit_telecentros_{regiao}.html").read_text(encoding="utf-8"))


def resolver_links_curtos():
    """Guarda o destino dos links curtos do Google Maps, para a base sair igual sem internet."""
    arq = RAW / "smit_links_curtos.json"
    cache = json.loads(arq.read_text(encoding="utf-8")) if arq.exists() else {}
    for _, _, link in unidades_smit():
        if "goo.gl" in link and link not in cache:
            cache[link] = urllib.request.urlopen(urllib.request.Request(link, headers={"User-Agent": "Mozilla/5.0"}),
                                                 timeout=60).url
    arq.write_text(json.dumps(cache, indent=2, ensure_ascii=False), encoding="utf-8")


def telecentros_smit():
    """Telecentros das páginas regionais da SMIT; coordenada do link do Google Maps de cada unidade."""
    curtos = json.loads((RAW / "smit_links_curtos.json").read_text(encoding="utf-8"))
    linhas = []
    for nome, endereco, link in unidades_smit():
        link = curtos.get(link, link)
        # !3d/!4d marcam o ponto do lugar; @lat,lon é o centro da tela e fica de reserva
        coord = re.findall(r"!3d(-?\d+\.\d+)!4d(-?\d+\.\d+)", link) or re.findall(r"@(-?\d+\.\d+),(-?\d+\.\d+)", link)
        lat, lon = map(float, coord[-1])
        # a mesma unidade aparece em duas páginas (Digilab Unibes) ou com dois nomes (CEU Arthur Alvim);
        # mesma coordenada com endereço diferente é outra unidade com link copiado (ACDEM)
        if any((lat, lon) == l["latlon"] and parecido(endereco, l["endereco"]) > 0.7 for l in linhas):
            continue
        cep = re.search(r"\d{5}-?\d{3}", endereco)
        linhas.append({"nome": f"Telecentro {limpar(nome)}", "aliases": limpar(nome), "endereco": limpar(endereco),
                       "cep": cep.group() if cep else "", "fonte": "SMIT", "latlon": (lat, lon),
                       "geometry": gpd.points_from_xy([lon], [lat], crs="EPSG:4326").to_crs(CRS)[0]})
    return tabela(linhas, "tecnologia").drop(columns="latlon")


def montar():
    ceus, unidades_sem_ceu = ceus_sme()
    outros = ler("equipamento_cultura_outros")
    nomes_fabricas = [f"Fábrica de Cultura {n}" for n in FABRICAS_CAPITAL]
    fabricas = outros[outros.nm_equipamento.map(limpar).isin(nomes_fabricas)]
    fab = fablabs(ceus)
    eq = pd.concat([
        ceus,
        simples(ler("equipamento_cultura_bibliotecas"), "biblioteca"),
        simples(ler("equipamento_cultura_espacos_culturais"), "espaco_cultural"),
        simples(fabricas, "espaco_cultural"),
        fab.drop(columns="score_local"),
        telecentros_smit(),
    ], ignore_index=True)
    assert len(fabricas) == len(FABRICAS_CAPITAL), sorted(set(nomes_fabricas) - set(fabricas.nm_equipamento.map(limpar)))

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
    return eq, contagem.sort_index(), len(distritos), fab, len(unidades_sem_ceu)


def checar(eq, contagem, n_distritos, fab):
    assert normalizar(" Casa de Cultura  Municipal Brasilândia – Sônia\r") == "casa de cultura municipal brasilandia sonia"
    assert n_distritos == 96, n_distritos
    assert (eq.tipo == "ceu").sum() == 63, "a página da SME listava 63 CEUs em 26/11/2026"
    assert len(fab) == 17, "o site da rede listava 17 FabLabs em 26/11/2026"
    assert (eq.fonte == "SMIT").sum() == 137, "as páginas da SMIT listavam 139 entradas, 2 repetidas, em 26/11/2026"
    assert (eq.tipo == "espaco_cultural").sum() == 48, "38 espaços municipais + 10 Fábricas de Cultura"
    ruins = fab[fab.score_local < 0.85]
    assert ruins.empty, f"FabLab sem correspondência confiável para a coordenada:\n{ruins[['nome', 'score_local']]}"
    assert eq.distrito.notna().all(), "equipamento sem distrito"
    assert eq.id.is_unique
    longe = eq[eq.dist_distrito_m > 150]  # CEU Campo Limpo: ponto da SME 74 m além da divisa com Taboão
    assert longe.empty, f"equipamentos a mais de 150 m de qualquer distrito:\n{longe[['id', 'nome', 'dist_distrito_m']]}"
    assert contagem[TIPOS].sum().sum() == len(eq)


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    baixar(forcar="--baixar" in sys.argv)
    eq, contagem, n_distritos, fab, n_sem_ceu = montar()
    checar(eq, contagem, n_distritos, fab)
    BASE.mkdir(parents=True, exist_ok=True)
    eq.to_csv(BASE / "equipamentos.csv", index=False, encoding="utf-8")
    contagem.to_csv(BASE / "distritos.csv", encoding="utf-8")
    print(eq.groupby(["tipo", "fonte"]).size().to_string())
    print(f"\nunidades escolares do GeoSampa sem CEU oficial a até {RAIO_ALIAS_CEU_M} m: {n_sem_ceu}")
    print("FabLabs e a referência usada para a coordenada (similaridade de nome ou endereço):")
    print(fab[["nome", "score_local"]].to_string(index=False))
    print(f"\ndistritos sem nenhum equipamento: {(contagem[TIPOS].sum(axis=1) == 0).sum()}")
    print(contagem.groupby("regiao")[TIPOS].sum().to_string())


if __name__ == "__main__":
    main()
