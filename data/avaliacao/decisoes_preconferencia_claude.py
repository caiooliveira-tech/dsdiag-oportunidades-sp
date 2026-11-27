"""Pré-conferência na web (Claude, 27/11/2026) das decisões mais frágeis da condição A, antes da conferência do
pesquisador: telecentros de associação marcados como inexistentes, "fora da base" sem busca e casos "[conferir]".

Sobrescreve decisão, observação e fonte das linhas listadas em revisao_A.csv e repete a alteração na amostra de
conferência (amostra_conferencia_A.csv), só nas linhas ainda não conferidas.
Rodar depois de decisoes_piloto_claude.py e decisoes_coleta_claude.py.
Uso: uv run data/avaliacao/decisoes_preconferencia_claude.py
"""
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "src"))
from base import normalizar  # noqa: E402

AQUI = Path(__file__).resolve().parent
SMIT = "https://prefeitura.sp.gov.br/web/inovacao/w/inclusao_digital/246630 (páginas regionais de 09/06/2025)"
T2012 = "https://drive.prefeitura.sp.gov.br/cidade/secretarias/upload/urbanismo/infocidade/htmls/6_telecentros_2012_528.html"
SEM = "busca na web sem resultado (27/11/2026)"
TELE = ("inexistente", "não consta na SMIT (2025) nem na lista de telecentros de 2012 (InfoCidade), por nome ou "
        "endereço; busca na web sem resultado", f"{SMIT}; {T2012}")

D = {  # (pergunta_id, nome exato da planilha) -> (decisão, observação, fonte)
    ("d43_tecnologia", "Telecentro Sociedade Santos Mártires"): (
        "inexistente", "a Sociedade Santos Mártires existe (Jardim Ângela), mas não há telecentro dela na SMIT nem na "
        "lista de 2012; a R. José Manoel Camisa Nova teve um telecentro em 2012, no distrito Jardim São Luís",
        f"https://fundobrasil.org.br/projeto/sociedade-santos-martires; {T2012}"),
    ("d43_tecnologia", "Telecentro Menino Jesus (Associação Beneficente)"): (
        "inexistente", TELE[1] + "; a R. José Manoel Camisa Nova teve um telecentro em 2012, no distrito Jardim São Luís",
        TELE[2]),
    ("d30_tecnologia", "Telecentro Jardim Eliana (Associação Amigos de Bairro do Jd. Eliana)"): TELE,
    ("d30_tecnologia", "Telecentro Parque América (Associação Parque América)"): TELE,
    ("d30_tecnologia", "Telecentro Cantinho do Céu (Associação Beneficente Cantinho do Céu / Instituto)"): (
        "inexistente", TELE[1] + "; em 2012 o telecentro do bairro Cantinho do Céu era o do CEU Navegantes", TELE[2]),
    ("d75_tecnologia", "Telecentro Jardim Santo André"): TELE,
    ("d11_tecnologia", "Telecentro Jardim Damasceno (Associação Comunitária)"): (
        "inexistente", TELE[1] + "; em 2012 havia o Acessa Vale Verde no bairro Jardim Damasceno, com outro nome e "
        "endereço (R. Jaciara, 5)", TELE[2]),
    ("d58_tecnologia", "Telecentro Jardim Apurá"): TELE,
    ("d75_tecnologia", "Telecentro Jardim Rodolfo Pirani"): TELE,
    ("d11_tecnologia", "Telecentro Kolping Vila Belmira"): (
        "inexistente", TELE[1] + "; houve um telecentro Kolping em 2012, mas no distrito Lajeado (R. Antonio Tadeu, 59) "
        "[conferir]", TELE[2]),
    ("d58_tecnologia", "Telecentro Associação Nova Esperança"): TELE,
    ("d11_tecnologia", "Telecentro Parque Linear Jardim Damasceno"): TELE,
    ("d11_tecnologia", "Telecentro Associação Amigos do Jardim Elisa Maria"): TELE,
    ("d55_tecnologia", "Telecentro Casa de Cultura Parelheiros"): TELE,
    ("d25_tecnologia", "TELECENTRO CASA DE CULTURA CIDADE TIRADENTES"): (
        "inexistente", "não consta na SMIT nem na lista de 2012; R. Ítalo Belardi sem resultado na web; o telecentro "
        "do território fica no Centro de Formação Cultural Cidade Tiradentes", f"{SMIT}; {T2012}"),
    # fora da base sem busca
    ("d26_espaco_cultural", "Centro Maria Antonia (USP)"): (
        "fora_da_base", "Centro Universitário Maria Antonia, centro cultural da USP (R. Maria Antônia, 258 e 294, Vila "
        "Buarque); a base só tem espaços municipais e Fábricas", "https://prceu.usp.br/en/?p=64"),
    ("d26_espaco_cultural", "Centro Universitário Maria Antonia (USP)"): (
        "fora_da_base", "centro cultural da USP (R. Maria Antônia, 294)", "https://prceu.usp.br/en/?p=64"),
    ("d26_espaco_cultural", "Centro Universitário Maria Antonia (CEUMA - USP)"): (
        "fora_da_base", "centro cultural da USP (R. Maria Antônia, 294)", "https://prceu.usp.br/en/?p=64"),
    ("d06_espaco_cultural", "Casa Mário de Andrade"): (
        "fora_da_categoria", "museu-casa do Estado desde 2018 (antes oficina cultural); museu, como MIS e MAC",
        "https://exame.com/casual/comeca-a-ampliacao-do-museu-casa-mario-de-andrade-em-sao-paulo"),
    ("d06_espaco_cultural", "Oficina Cultural / Museu Casa Mário de Andrade"): (
        "fora_da_categoria", "museu-casa do Estado desde 2018 (antes oficina cultural); museu, como MIS e MAC",
        "https://exame.com/casual/comeca-a-ampliacao-do-museu-casa-mario-de-andrade-em-sao-paulo"),
    # [conferir] resolvidos pela busca
    ("d62_espaco_cultural", "Centro Cultural Casa do Butantã"): (
        "fora_da_categoria", "casa histórica do Museu da Cidade no Butantã (Casa do Bandeirante, Pça. Monteiro "
        "Lobato), não centro cultural; endereço citado não confere", "https://www.wikipedia.com/wiki/Butant%C3%A3%27s_House"),
    ("d71_espaco_cultural", "Centro Cultural e de Estudos Superiores Aúthos Pagano"): (
        "fora_da_categoria", "instituição cultural privada fundada em 1982, no Alto da Lapa (R. Tomé de Souza, 997)",
        "https://en.wikipedia.org/wiki/Centro_Cultural_e_de_Estudos_Superiores_A%C3%BAthos_Pagano"),
    ("d60_espaco_cultural", "Centro Cultural e de Estudos Superiores Authos Pagano - CCESAP"): (
        "fora_da_categoria", "instituição cultural privada fundada em 1982, no Alto da Lapa (R. Tomé de Souza, 997)",
        "https://en.wikipedia.org/wiki/Centro_Cultural_e_de_Estudos_Superiores_A%C3%BAthos_Pagano"),
    ("d90_biblioteca", "Gibiteca Henfil"): (
        "biblioteca_081", "gibiteca municipal no CCSP (R. Vergueiro, 1000), junto à Biblioteca Sérgio Milliet; "
        "distrito Liberdade", "https://prefeitura.sp.gov.br/web/cultura/w/bibliotecas/acervos_especiais/gibiteca_quadrinhos/232"),
    ("d90_biblioteca", "Discoteca Oneyda Alvarenga"): (
        "biblioteca_081", "acervo musical municipal no CCSP desde 1987; distrito Liberdade",
        "https://portal.sescsp.org.br/online/artigo/compartilhar/13117_DISCOTECA+ONEYDA+ALVARENGA"),
    ("d44_biblioteca", "Biblioteca do CEU Parque Paulistano"): (
        "inexistente", "não há CEU Parque Paulistano na lista da SME; R. Encanta Moça sem resultado na web",
        "https://ceu.sme.prefeitura.sp.gov.br/unidades-ceus/"),
    ("d11_espaco_cultural", "Casa de Cultura da Brasilândia"): (
        "espaco_cultural_228", "a lista de telecentros de 2012 da Prefeitura põe a Pça. Benedita Cavalheiro no distrito "
        "Freguesia do Ó, como o GeoSampa", T2012),
    ("d11_espaco_cultural", "Casa de Cultura Municipal da Brasilândia"): (
        "espaco_cultural_228", "a lista de telecentros de 2012 da Prefeitura põe a Pça. Benedita Cavalheiro no distrito "
        "Freguesia do Ó, como o GeoSampa", T2012),
    ("d11_espaco_cultural", "Casa de Cultura Brasilândia"): (
        "espaco_cultural_228", "a lista de telecentros de 2012 da Prefeitura põe a Pça. Benedita Cavalheiro no distrito "
        "Freguesia do Ó, como o GeoSampa", T2012),
    # registro corrigido: estes já tinham sido buscados
    ("d26_espaco_cultural", "Centro Cultural da Consolação"): (
        "inexistente", "não há centro cultural com esse nome na R. da Consolação", SEM),
    ("d90_espaco_cultural", "Centro Cultural Vila Mariana"): (
        "inexistente", "não há centro cultural com esse nome; a Biblioteca Viriato Corrêa já funcionou na R. Domingos "
        "de Morais", SEM),
    ("d26_biblioteca", "Bosque da Leitura do Parque Buenos Aires"): (
        "inexistente", "Parque Buenos Aires não está na lista de Bosques de Leitura",
        "https://prefeitura.sp.gov.br/web/cultura/w/bosques-de-leitura; " + SEM),
    ("d11_biblioteca", "Ponto de Leitura Jardim Vista Alegre"): (
        "inexistente", "não consta na lista de Pontos de Leitura",
        "https://prefeitura.sp.gov.br/web/cultura/w/pontos-de-leitura; " + SEM),
}

r = pd.read_csv(AQUI / "revisao_A.csv", dtype=str)
amostra_arq = AQUI / "amostra_conferencia_A.csv"
amostra = pd.read_csv(amostra_arq, dtype=str, keep_default_na=False)
mudou = 0
for (pid, nome), (decisao, obs, fonte) in D.items():
    chave = f"{pid} | {normalizar(nome)}"
    alvo = r.chave == chave
    assert alvo.sum() == 1, f"{alvo.sum()} linhas para {chave}"
    mudou += r.loc[alvo, "decisao"].iloc[0] != decisao
    r.loc[alvo, ["decisao", "observacao", "fonte", "revisor"]] = [decisao, obs, fonte, "claude (pré-conferência web)"]
    na_amostra = (amostra.chave == chave) & (amostra.concorda == "")
    amostra.loc[na_amostra, ["decisao", "observacao", "fonte", "revisor"]] = [decisao, obs, fonte,
                                                                              "claude (pré-conferência web)"]
r.to_csv(AQUI / "revisao_A.csv", index=False, encoding="utf-8")
amostra.to_csv(amostra_arq, index=False, encoding="utf-8-sig")
print(f"{len(D)} linhas revistas, {mudou} com decisão diferente; "
      f"{amostra.revisor.eq('claude (pré-conferência web)').sum()} delas na amostra")
