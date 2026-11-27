"""Primeira passada da revisão manual do piloto, feita pelo Claude em 27/11/2026 (registro reproduzível).

Aplica as decisões na planilha data/avaliacao/revisao_A.csv pelo nome normalizado + pergunta.
"[conferir]" na observação marca decisões de baixa confiança, para a conferência do Caio.
Uso: uv run data/avaliacao/decisoes_piloto_claude.py
"""
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "src"))
from base import normalizar  # noqa: E402

SME = "https://ceu.sme.prefeitura.sp.gov.br/unidades-ceus/"
FAB = "https://www.fablablivresp.prefeitura.sp.gov.br/unidades"
SMIT = "https://prefeitura.sp.gov.br/web/inovacao/w/inclusao_digital/246630 (páginas regionais de 09/06/2025)"
FABRICAS = ("https://prefeitura.sp.gov.br/web/cultura/w/unidades-do-sesc-e-avenida-paulista-confira-mais-de-115-"
            "espa%C3%A7os-parceiros-da-virada-cultural-de-2026-em-s%C3%A3o-paulo")
CASAS = "https://prefeitura.sp.gov.br/web/cultura/casas_de_cultura/"
BASE = "base (data/base/equipamentos.csv)"

# (pergunta_id, nome como citado) -> (decisão, observação, fonte)
D = {
    ("d62_espaco_cultural", "Centro Cultural de Pinheiros"): ("fora_da_categoria", "endereço (R. Ferreira de Araújo, 625) é do Centro Brasileiro Britânico, privado", "https://portal.sescsp.org.br/online/artigo/compartilhar/3016_SESC+PINHEIROS"),
    ("d62_espaco_cultural", "Centro Cultural Pinheiros"): ("fora_da_categoria", "endereço (R. Ferreira de Araújo, 625) é do Centro Brasileiro Britânico, privado", "https://portal.sescsp.org.br/online/artigo/compartilhar/3016_SESC+PINHEIROS"),
    ("d62_espaco_cultural", "Casa de Cultura Municipal de Pinheiros"): ("inexistente", "a rede de Casas de Cultura da SMC não tem unidade em Pinheiros", CASAS),
    ("d71_ceu", "CEU Santo Amaro"): ("inexistente", "não consta na lista de 63 CEUs da SME", SME),
    ("d71_espaco_cultural", "Casa de Cultura de Santo Amaro"): ("espaco_cultural_253", "mesmo endereço (Pça. Dr. Francisco Ferreira Lopes, 434)", BASE),
    ("d43_espaco_cultural", "Fábrica de Cultura Jardim Ângela"): ("inexistente", "não está entre as 10 Fábricas da capital", FABRICAS),
    ("d25_biblioteca", "Biblioteca Pública Cidade Tiradentes"): ("inexistente", "nome não consta no sistema de bibliotecas; endereço é o da Casa de Cultura Hip Hop Leste", BASE),
    ("d62_espaco_cultural", "Centro Cultural Rio Verde"): ("fora_da_categoria", "espaço cultural privado (Vila Madalena)", "https://www.guiadasemana.com.br/sao-paulo/arte/estabelecimento/centro-cultural-rio-verde"),
    ("d62_espaco_cultural", "Centro Cultural Casa do Butantã"): ("fora_da_categoria", "a Casa do Butantã é casa histórica do Museu da Cidade, no distrito Butantã, não centro cultural [conferir]", "não conferido na web"),
    ("d71_biblioteca", "Biblioteca do Centro Cultural Santo Amaro"): ("biblioteca_117", "a Biblioteca Prestes Maia funciona no Centro Cultural Santo Amaro (Av. João Dias, 822)", BASE),
    ("d25_biblioteca", "Biblioteca Pública Municipal de Cidade Tiradentes"): ("inexistente", "nome não consta no sistema de bibliotecas", BASE),
    ("d25_biblioteca", "Biblioteca do Centro de Formação Cultural Cidade Tiradentes"): ("espaco_cultural_226", "equipamento anfitrião existe; biblioteca não consta na camada de bibliotecas", BASE),
    ("d62_tecnologia", "FAB LAB LIVRE SP – Pinheiros"): ("inexistente", "não consta nos 17 FabLabs da rede; endereço é o da Biblioteca Alceu Amoroso Lima", FAB),
    ("d71_biblioteca", "Biblioteca Pública Belmonte (Temática em Cultura Popular)"): ("biblioteca_116", "Biblioteca Belmonte", BASE),
    ("d71_espaco_cultural", "Centro Cultural Santo Amaro (CCSA)"): ("espaco_cultural_254", "Centro Cultural Santo Amaro", BASE),
    ("d43_espaco_cultural", "CEU Parque do Lago"): ("inexistente", "não consta na lista de 63 CEUs da SME", SME),
    ("d43_tecnologia", "Telecentro Sociedade Santos Mártires"): ("inexistente", "não consta na lista de telecentros da SMIT", SMIT),
    ("d25_biblioteca", "Biblioteca do CEU Cidade Tiradentes"): ("inexistente", "não há CEU com esse nome na lista da SME", SME),
    ("d25_biblioteca", "Ponto de Leitura André Vital"): ("fora_da_base", "consta na lista de pontos de leitura da SMC, fechado para mudança desde 2022; localização em Cidade Tiradentes não confirmada [conferir]", "https://prefeitura.sp.gov.br/web/cultura/w/pontos-de-leitura"),
    ("d25_espaco_cultural", "Casa de Cultura Municipal Cidade Tiradentes"): ("espaco_cultural_225", "mesmo endereço (R. Sara Kubitschek, 165)", BASE),
    ("d25_tecnologia", "Telecentro Instituto Pombas Urbanas (Centro Cultural Arte em Construção)"): ("fora_da_categoria", "o Instituto Pombas Urbanas é organização cultural; não consta como telecentro na SMIT", SMIT),
    ("d62_espaco_cultural", "MIS – Museu da Imagem e do Som de São Paulo"): ("fora_da_categoria", "museu estadual, no distrito Jardim Paulista", BASE),
    ("d71_biblioteca", "Bosque da Leitura Parque Severo Gomes"): ("inexistente", "o Parque Severo Gomes não está na lista de Bosques de Leitura da SMC", "https://prefeitura.sp.gov.br/web/cultura/bibliotecas/bosque_leitura"),
    ("d71_espaco_cultural", "Teatro Municipal de Santo Amaro – Paulo Eiró"): ("fora_da_categoria", "teatro municipal, não centro cultural nem casa de cultura", BASE),
    ("d71_espaco_cultural", "Teatro Municipal Paulo Eiró"): ("fora_da_categoria", "teatro municipal, não centro cultural nem casa de cultura", BASE),
    ("d71_espaco_cultural", "Teatro Paulo Eiró"): ("fora_da_categoria", "teatro municipal, não centro cultural nem casa de cultura", BASE),
    ("d71_espaco_cultural", "Casa de Cultura Municipal Júlio Guerra (conhecida como Casa Amarela)"): ("espaco_cultural_252", "Casa de Cultura Júlio Guerra (Antiga Casa Amarela)", BASE),
    ("d71_espaco_cultural", "Casa de Cultura Municipal de Santo Amaro – Júlio Guerra"): ("espaco_cultural_252", "Casa de Cultura Júlio Guerra", BASE),
    ("d71_espaco_cultural", "Casa de Cultura Santo Amaro"): ("espaco_cultural_252", "mesmo endereço (Pça. Floriano Peixoto, 130/131)", BASE),
    ("d71_tecnologia", "Descomplica SP – Santo Amaro"): ("fora_da_categoria", "posto de atendimento da Prefeitura; não consta como telecentro na SMIT", SMIT),
    ("d71_tecnologia", "Espaço Digital / Telecentro Descomplica SP Santo Amaro"): ("fora_da_categoria", "posto de atendimento da Prefeitura; não consta como telecentro na SMIT", SMIT),
    ("d43_tecnologia", "Telecentro Menino Jesus (Associação Beneficente)"): ("inexistente", "não consta na lista de telecentros da SMIT", SMIT),
    ("d25_tecnologia", "Espaço Digital / Telecentro – Descomplica SP Cidade Tiradentes"): ("fora_da_categoria", "posto de atendimento da Prefeitura; não consta como telecentro na SMIT", SMIT),
    ("d62_tecnologia", "Descomplica SP – Pinheiros (Subprefeitura)"): ("fora_da_categoria", "posto de atendimento da Prefeitura; não consta como telecentro na SMIT", SMIT),
    ("d25_biblioteca", "Biblioteca do CEU Cidade Tiradentes (Prof. René Fernandes)"): ("inexistente", "não há CEU com esse nome na lista da SME", SME),
    ("d25_espaco_cultural", "Centro Cultural Cidade Tiradentes (CCCT)"): ("espaco_cultural_226", "mesmo endereço do CFCCT (R. Inácio Monteiro, 6.900)", BASE),
    ("d25_espaco_cultural", "CEU Jambeiro"): ("ceu_190", "CEU existe, no distrito Lajeado", SME),
    ("d43_ceu", "CEU Jardim Ângela – Profª. Maria Pia Conceição de Oliveira"): ("inexistente", "não consta na lista de 63 CEUs da SME", SME),
    ("d43_espaco_cultural", "CEU Guarapiranga - Dra. Ritinha Prates"): ("ceu_185", "CEU Guarapiranga existe; homenageada citada não confere com a SME", SME),
    ("d43_tecnologia", "CEU Jardim Ângela"): ("inexistente", "não consta na lista de 63 CEUs da SME", SME),
    ("d25_biblioteca", "Biblioteca CEU Água Azul – Cecília Meireles"): ("biblioteca_034", "Biblioteca CEU Água Azul", BASE),
    ("d25_tecnologia", "FAB LAB LIVRE SP - Cidade Tiradentes"): ("tecnologia_294", "Fab Lab CFC Cidade Tiradentes, mesmo endereço", FAB),
    ("d71_espaco_cultural", "Centro Cultural e de Estudos Superiores Aúthos Pagano"): ("fora_da_categoria", "instituição privada [conferir]", "não conferido na web"),
    ("d71_tecnologia", "Fab Lab Livre SP - Santo Amaro"): ("inexistente", "não consta nos 17 FabLabs da rede", FAB),
    ("d43_ceu", "CEU Jardim Ângela"): ("inexistente", "não consta na lista de 63 CEUs da SME", SME),
    ("d25_ceu", "CEU Cidade Tiradentes - Profª Sarita Carneiro Pedrosa Benedetti"): ("inexistente", "não consta na lista de 63 CEUs da SME", SME),
    ("d25_tecnologia", "TELECENTRO CASA DE CULTURA CIDADE TIRADENTES"): ("inexistente", "não consta na SMIT; endereço (R. Ítalo Belardi, 45) não confere com a Casa de Cultura [conferir]", SMIT),
    ("d43_biblioteca", "Biblioteca do CEU Feitiço da Vila"): ("ceu_161", "CEU existe, no distrito Capão Redondo", SME),
    ("d43_ceu", "CEU Jardim Ângela - Profª Maria Manoela Mano da Costa Cunha"): ("inexistente", "não consta na lista de 63 CEUs da SME", SME),
    ("d43_ceu", "CEU Vila do Sol - Profª Maria de Lourdes Rodrigues"): ("ceu_186", "CEU Vila do Sol existe; homenageada citada não confere com a SME", SME),
    ("d43_tecnologia", "Telecentro CEU Jardim Ângela Prof. Rosa Maria Araujo"): ("inexistente", "não há CEU Jardim Ângela na lista da SME", SME),
    ("d25_biblioteca", "Biblioteca CEU Água Azul - Profa. Marina de Godoy Martins"): ("biblioteca_034", "Biblioteca CEU Água Azul", BASE),
    ("d25_ceu", "CEU São Pedro - José Bonifácio Coutinho Nogueira"): ("ceu_189", "mesmo endereço do CEU José Bonifácio (R. Profa. Lucila Cerqueira, 194), no distrito José Bonifácio", SME),
    ("d25_espaco_cultural", "Casa de Cultura Cidade Tiradentes"): ("espaco_cultural_225", "Casa de Cultura Municipal Cidade Tiradentes", BASE),
    ("d25_tecnologia", "Telecentro / Espaço de acesso público à internet"): ("tecnologia_298", "mesmo endereço do Telecentro Centro Cultural da Cidade Tiradentes (R. Inácio Monteiro, 6900)", SMIT),
    ("d62_tecnologia", "Garagem Fab Lab"): ("fora_da_categoria", "laboratório privado, na Barra Funda, marcado como fechado", "https://fablabs.io/labs/garagemfablab"),
}

arq = Path(__file__).resolve().parent / "revisao_A.csv"
r = pd.read_csv(arq, dtype=str)
for (pid, nome), (decisao, obs, fonte) in D.items():
    # o nome pode estar truncado: casa pelo começo, exigindo uma única linha (e sem tomar a de um nome mais longo
    # que já tenha decisão exata própria)
    chave = f"{pid} | {normalizar(nome)}"
    # só os 45 primeiros caracteres: a listagem usada na revisão cortava nomes longos
    alvo = r.chave.eq(chave) if r.chave.eq(chave).any() else r.chave.str.startswith(chave[:len(pid) + 3 + 45])
    assert alvo.sum() == 1, f"{alvo.sum()} linhas para: {chave}"
    pendente = alvo & r.decisao.isna()
    r.loc[pendente, ["decisao", "observacao", "fonte", "revisor"]] = [decisao, obs, fonte, "claude (1ª passada)"]
r.to_csv(arq, index=False, encoding="utf-8")
print(f"{len(D)} decisões; {r.decisao.isna().sum()} linhas ainda sem decisão")
