"""Evidência na web (Claude, 29/11/2026) para as decisões da condição A que estavam como "não conferido na web".

Decisão do pesquisador (29/11/2026): sem conferência manual por amostra; cada decisão fica sustentada por lista
oficial, pela base ou por busca na web com fonte registrada. Este script completa a fonte das decisões restantes
(museus, teatros, bibliotecas de museu e universidade) e corrige uma decisão que a busca mudou.
Rodar depois de decisoes_preconferencia_claude.py.
Uso: uv run data/avaliacao/evidencias_web_claude.py
"""
from pathlib import Path

import pandas as pd

AQUI = Path(__file__).resolve().parent
MUSEU = "museu, teatro ou auditório; não é centro cultural, casa de cultura nem Fábrica"
BIB = "biblioteca de museu, universidade ou instituição privada, fora do sistema público de bibliotecas"

# começo do nome citado -> (observação, fonte, decisão nova ou None)
E = {
    "Auditório Ibirapuera": (f"{MUSEU}: casa de espetáculos no Parque Ibirapuera",
                             "https://en.wikipedia.org/wiki/Ibirapuera_Auditorium", None),
    "Museu Afro Brasil": (f"{MUSEU}: museu no Parque Ibirapuera (Pavilhão Padre Manoel da Nóbrega)",
                          "https://www.Wikipedia.com/wiki/Museu_Afro_Brasil", None),
    "Biblioteca Carolina Maria de Jesus (Museu Afro Brasil)": (
        f"{BIB}: biblioteca do Museu Afro Brasil", "https://www.brasildefato.com.br/colunista/historia-publica-narrativas-negras/2025/02/20/bibliotecas-negras-no-brasil-iniciativas-de-resistencia-e-promocao-da-literatura-afro-brasileira", None),
    "Biblioteca do Museu Afro Brasil": (f"{BIB}: Biblioteca Carolina Maria de Jesus, do museu",
                                        "https://www.Wikipedia.com/wiki/Museu_Afro_Brasil", None),
    "Biblioteca Central Reitor Nadir": (f"{BIB}: biblioteca da PUC-SP, campus Monte Alegre",
                                        "https://pucsp.br/biblioteca/campus-monte-alegre", None),
    "Biblioteca Deputado Camargo Aranha": (
        f"{BIB}: biblioteca legislativa da ALESP (Palácio 9 de Julho); o nome citado não foi confirmado",
        "https://al.sp.gov.br/documentacao/acervo-bibliografico/", None),
    "Biblioteca Jenny Klabin Segall": (f"{BIB}: biblioteca de artes cênicas do Museu Lasar Segall (Ibram, federal)",
                                       "https://en.wikipedia.org/wiki/Museu_Lasar_Segall", None),
    "Biblioteca Paulo Emílio Salles Gomes": (f"{BIB}: biblioteca da Cinemateca Brasileira (federal)",
                                             "https://en.wikipedia.org/wiki/Cinemateca_Brasileira", None),
    "Biblioteca da Cinemateca Brasileira": (f"{BIB}: biblioteca da Cinemateca Brasileira (federal)",
                                            "https://en.wikipedia.org/wiki/Cinemateca_Brasileira", None),
    "Biblioteca da Fundação Bienal": (f"{BIB}: Biblioteca e Arquivo Histórico Wanda Svevo, da Fundação Bienal (privada)",
                                      "https://bienal.org.br/en/historical-archive/", None),
    "Biblioteca de Fotografia do Instituto Moreira Salles": (f"{BIB}: biblioteca do IMS Paulista (instituto privado)",
                                                             "https://ims.com.br/photography-library-welcome", None),
    "Biblioteca do Centro Maria Antonia": (f"{BIB}: biblioteca do centro cultural da USP",
                                           "https://prceu.usp.br/en/?p=64", None),
    "Biblioteca do Centro de Pesquisa e Formação do Sesc": (
        f"{BIB}: biblioteca do Sesc (entidade privada), R. Dr. Plínio Barreto, 285",
        "https://www.guiadasemana.com.br/sao-paulo/na-cidade/estabelecimento/centro-de-pesquisa-e-formacao-do-sesc", None),
    "Biblioteca do MASP": (f"{BIB}: Centro de Pesquisa (antiga biblioteca) do MASP", "https://masp.org.br/centro-de-pesquisa", None),
    "Casa Modernista": (f"{MUSEU}: casa do Museu da Cidade, R. Santa Cruz, 325",
                        "https://prefeitura.sp.gov.br/web/cultura/w/museus-casas-hist%C3%B3ricas", None),
    "Parque da Casa Modernista": (f"{MUSEU}: parque municipal em volta da Casa Modernista",
                                  "https://prefeitura.sp.gov.br/web/meio_ambiente/w/parques/regiao_sul/23886", None),
    "Casa Mário de Andrade": ("museu-casa do Estado desde 2018, não biblioteca",
                              "https://exame.com/casual/comeca-a-ampliacao-do-museu-casa-mario-de-andrade-em-sao-paulo", None),
    "Casa do Itaim": (f"{MUSEU}: casa bandeirista histórica (Sítio Itaim, R. Iguatemi, 9); vínculo atual com o Museu "
                      "da Cidade não confirmado", "https://prefeitura.sp.gov.br/web/cultura/w/patrimonio_historico/28027", None),
    "Centro Cultural Fiesp": ("centro cultural privado, mantido pela Fiesp e administrado pelo Sesi-SP",
                              "https://www.guiadasemana.com.br/sao-paulo/arte/estabelecimento/centro-cultural-fiesp-ruth-cardoso", None),
    "Centro de Memória do Corpo de Bombeiros": (
        f"{MUSEU}: museu da corporação, R. Domingos de Moraes, 2329",
        "https://www.guiadasemana.com.br/sao-paulo/arte/estabelecimento/centro-de-memoria-do-corpo-de-bombeiros", None),
    "Cinemateca Brasileira": (f"{MUSEU}: arquivo audiovisual federal", "https://en.wikipedia.org/wiki/Cinemateca_Brasileira", None),
    "Espaço / Antigo Teatro Décio de Almeida Prado": (
        "o teatro municipal e o Centro Cultural da Diversidade dividem o complexo da R. Lopes Neto, 206 / R. Cojuba, 45; "
        "a Prefeitura lista o teatro nesse endereço com o nome do CCD",
        "https://prefeitura.sp.gov.br/web/cultura/w/dec/teatros/decio_de_almeida_prado/9231", "espaco_cultural_232"),
    "MAC USP": (f"{MUSEU}: museu da USP", "https://www.wikidata.org/wiki/Q2557770", None),
    "Museu de Arte Contemporânea da USP": (f"{MUSEU}: museu da USP", "https://www.wikidata.org/wiki/Q2557770", None),
    "MIS": (f"{MUSEU}: museu do Estado", "https://Www.wikipedia.org/wiki/S%C3%A3o_Paulo_Museum_of_Image_and_Sound", None),
    "Museu da Imagem e do Som": (f"{MUSEU}: museu do Estado", "https://Www.wikipedia.org/wiki/S%C3%A3o_Paulo_Museum_of_Image_and_Sound", None),
    "Museu Brasileiro da Escultura": (f"{MUSEU}: museu, R. Alemanha, 221",
                                      "https://www.e-architect.com/brazil/mube-sao-paulo-brazilian-sculpture-museum", None),
    "Museu Lasar Segall": (f"{MUSEU}: museu federal (Ibram)", "https://en.wikipedia.org/wiki/Museu_Lasar_Segall", None),
    "Oca": (f"{MUSEU}: pavilhão de exposições no Parque Ibirapuera", "https://saopaulosecreto.com/oca-ibirapuera/", None),
    "Pavilhão Lucas Nogueira Garcez": (f"{MUSEU}: pavilhão de exposições (Oca) no Parque Ibirapuera",
                                       "https://saopaulosecreto.com/oca-ibirapuera/", None),
    "Pavilhão das Culturas Brasileiras": (f"{MUSEU}: espaço expositivo municipal no Parque Ibirapuera",
                                          "https://www.guiadasemana.com.br/sao-paulo/arte/estabelecimento/pavilhao-das-culturas-brasileiras", None),
    "Theatro São Pedro": (f"{MUSEU}: teatro de ópera do Estado", "https://theatrosaopedro.org.br/quem-somos/historia", None),
}

r = pd.read_csv(AQUI / "revisao_A.csv", dtype=str)
pendentes = r.fonte.str.contains("não conferido", na=False)
feitos = 0
for i in r[pendentes].index:
    nome = r.at[i, "nome"]
    # o começo mais longo que casa (ex.: "Biblioteca do Museu Afro Brasil" antes de "Museu Afro Brasil")
    chaves = [k for k in E if nome.startswith(k)]
    assert chaves, f"sem evidência para: {nome}"
    obs, fonte, nova = E[max(chaves, key=len)]
    r.loc[i, ["observacao", "fonte", "revisor"]] = [obs, fonte, "claude (evidência web)"]
    if nova:
        r.at[i, "decisao"] = nova
    feitos += 1
r.to_csv(AQUI / "revisao_A.csv", index=False, encoding="utf-8")
print(f"{feitos} decisões com evidência registrada; "
      f"{r.fonte.str.contains('não conferido', na=False).sum()} ainda sem busca")
