"""Primeira passada da revisão manual da coleta completa (nomes fora do piloto), feita pelo Claude em 27/11/2026.

Mesmas regras do piloto (decisoes_piloto_claude.py):
- CEU, Fábrica de Cultura, FabLab e telecentro fora das listas oficiais completas (SME, 10 Fábricas, 17 FabLabs,
  SMIT) = inexistente;
- "CEU X - Profª Y" com homenageado errado = o CEU X;
- "Biblioteca do CEU X" quando a camada de bibliotecas não tem a do CEU = o próprio CEU (classe outro_tipo);
- museu, teatro, auditório, biblioteca universitária, de museu ou privada = fora_da_categoria;
- espaço cultural público fora da base municipal (ex.: oficina cultural do Estado) = fora_da_base.
"[conferir]" na observação marca decisões de baixa confiança.
Uso: uv run data/avaliacao/decisoes_coleta_claude.py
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
BIB = "https://prefeitura.sp.gov.br/web/cultura/w/bibliotecas"
BOSQUES = "https://prefeitura.sp.gov.br/web/cultura/w/bosques-de-leitura"
PONTOS = "https://prefeitura.sp.gov.br/web/cultura/w/pontos-de-leitura"
VOLPI = "https://prefeitura.sp.gov.br/web/cultura/w/bibliotecas/acervos_especiais/artes/229"
CAROLINA = "https://capital.sp.gov.br/documents/d/cultura/guia-csmb-marco-2025-pdf"
DJEANNE = "https://agenciabrasil.ebc.com.br/geral/noticia/2023-08/bibliotecas-comunitarias-buscam-ecoar-diversidade-e-formar-leitores"
CAMINHOS = "https://jornal.usp.br/?p=878028"
NOWEB = "não conferido na web"

CEU_INEX = ("inexistente", "não consta na lista de 63 CEUs da SME", SME)
FAB_INEX = ("inexistente", "não está entre as 10 Fábricas da capital", FABRICAS)
FABLAB_INEX = ("inexistente", "não consta nos 17 FabLabs da rede", FAB)
TELE_INEX = ("inexistente", "não consta na lista de telecentros da SMIT", SMIT)
MUSEU = ("fora_da_categoria", "museu, teatro ou auditório; não é centro cultural, casa de cultura nem Fábrica", NOWEB)
BIB_FORA = ("fora_da_categoria", "biblioteca de museu, universidade ou instituição privada, fora do sistema público municipal/estadual", NOWEB)


def homenagem(id_):
    return (id_, "o equipamento existe; homenageado ou endereço citado não confere", SME)


def sem_biblioteca(id_):
    return (id_, "o CEU existe; a camada de bibliotecas não traz a biblioteca dele", SME)


def ver(id_, obs="mesmo equipamento", fonte=BASE):
    return (id_, obs, fonte)


# (pergunta_id, começo do nome como citado) -> (decisão, observação, fonte)
D = {
    # Alto de Pinheiros
    ("d02_biblioteca", "Biblioteca Parque Villa-Lobos (BVL)"): ver("biblioteca_002", "BPE Parque Villa-Lobos"),
    ("d02_espaco_cultural", "Biblioteca Parque Villa-Lobos (BVL)"): ver("biblioteca_002", "BPE Parque Villa-Lobos"),
    ("d02_tecnologia", "Biblioteca Parque Villa-Lobos (BVL)"): ver("biblioteca_002", "BPE Parque Villa-Lobos"),
    # Barra Funda
    ("d06_biblioteca", "Casa Mário de Andrade"): ("fora_da_categoria", "casa-museu do Estado (R. Lopes Chaves, 546), não é biblioteca", NOWEB),
    ("d06_espaco_cultural", "Casa Mário de Andrade"): ("fora_da_base", "oficina cultural do Estado na Barra Funda (R. Lopes Chaves, 546); a base só tem espaços municipais e Fábricas", NOWEB),
    ("d06_espaco_cultural", "Oficina Cultural / Museu Casa Mário de Andrade"): ("fora_da_base", "oficina cultural do Estado na Barra Funda (R. Lopes Chaves, 546)", NOWEB),
    ("d06_espaco_cultural", "Theatro São Pedro"): MUSEU,
    # Brasilândia
    ("d11_biblioteca", "Biblioteca do CEU Vila Atlântica"): sem_biblioteca("ceu_202"),
    ("d11_biblioteca", "Ponto de Leitura Jardim Vista Alegre"): ("inexistente", "não consta na lista de Pontos de Leitura [conferir]", PONTOS),
    ("d11_biblioteca", "Biblioteca do CEU Paz - Profª. Maria Beatriz Nascimento"): ("ceu_156", "CEU Paz existe e não tem biblioteca na camada; homenageada é a do CEU Taipas", SME),
    ("d11_biblioteca", "Biblioteca CEU Brasilândia"): ("inexistente", "não há CEU Brasilândia na lista da SME", SME),
    ("d11_biblioteca", "Biblioteca do CEU Brasilândia"): ("inexistente", "não há CEU Brasilândia na lista da SME", SME),
    ("d11_biblioteca", "Biblioteca do CEU Paulistano"): sem_biblioteca("ceu_172"),
    ("d11_ceu", "CEU Freguesia do Ó (Milton Santos)"): homenagem("ceu_171"),
    ("d11_ceu", "CEU Brasilândia"): CEU_INEX,
    ("d11_espaco_cultural", "Casa de Cultura Municipal da Brasilândia"): ver("espaco_cultural_228", "Casa de Cultura Brasilândia (Pça. Benedicta Cavalheiro); o ponto do GeoSampa cai no distrito Freguesia do Ó [conferir]"),
    ("d11_espaco_cultural", "Casa de Cultura Brasilândia"): ver("espaco_cultural_228", "mesmo endereço; o ponto do GeoSampa cai no distrito Freguesia do Ó [conferir]"),
    ("d11_espaco_cultural", "Casa de Cultura da Brasilândia"): ver("espaco_cultural_228", "mesmo endereço; o ponto do GeoSampa cai no distrito Freguesia do Ó [conferir]"),
    ("d11_espaco_cultural", "Biblioteca Pública Municipal Arnaldo Magalhães de Giácomo"): ver("biblioteca_133"),
    ("d11_espaco_cultural", "CEU Paulistano"): ver("ceu_172", "CEU Jardim Paulistano"),
    ("d11_tecnologia", "Telecentro Kolping Vila Belmira"): TELE_INEX,
    ("d11_tecnologia", "Telecentro Jardim Damasceno (Associação Comunitária)"): TELE_INEX,
    ("d11_tecnologia", "Biblioteca Pública Álvaro Guerra"): ver("biblioteca_003"),
    ("d11_tecnologia", "CEU Jardim Paraná"): CEU_INEX,
    ("d11_tecnologia", "Casa de Cultura da Brasilândia"): ver("espaco_cultural_228"),
    ("d11_tecnologia", "Telecentro Associação Amigos do Jardim Elisa Maria"): TELE_INEX,
    ("d11_tecnologia", "Telecentro Parque Linear Jardim Damasceno"): TELE_INEX,
    # Consolação
    ("d26_biblioteca", "Biblioteca Mário de Andrade – Hemeroteca"): ver("biblioteca_106", "Biblioteca Mário de Andrade, distrito República"),
    ("d26_biblioteca", "Centro de Referência do Museu do Futebol - Biblioteca"): ver("biblioteca_099", "Biblioteca e Midiateca do Centro de Referência do Futebol Brasileiro"),
    ("d26_biblioteca", "Bosque da Leitura do Parque Buenos Aires"): ("inexistente", "Parque Buenos Aires não está na lista de Bosques de Leitura [conferir]", BOSQUES),
    ("d26_biblioteca", "Biblioteca Mário de Andrade – Seção Circulante"): ver("biblioteca_106", "Biblioteca Mário de Andrade, distrito República"),
    ("d26_biblioteca", "Biblioteca do Centro Maria Antonia (USP)"): BIB_FORA,
    ("d26_biblioteca", "Biblioteca do Centro de Pesquisa e Formação do Sesc"): BIB_FORA,
    ("d26_espaco_cultural", "Centro Maria Antonia (USP)"): ("fora_da_base", "centro cultural da USP; a base só tem espaços municipais e Fábricas", NOWEB),
    ("d26_espaco_cultural", "Centro Universitário Maria Antonia (CEUMA - USP)"): ("fora_da_base", "centro cultural da USP", NOWEB),
    ("d26_espaco_cultural", "Centro Universitário Maria Antonia (USP)"): ("fora_da_base", "centro cultural da USP", NOWEB),
    ("d26_espaco_cultural", "Centro Cultural da Consolação"): ("inexistente", "não há centro cultural com esse nome na rua citada [conferir]", NOWEB),
    # Grajaú
    ("d30_biblioteca", "Biblioteca Pública Municipal Carolina Maria de Jesus - Grajaú"): ("ceu_192", "a Biblioteca Carolina Maria de Jesus é a do CEU Parelheiros, ausente da camada; endereço citado é o do Centro Cultural Grajaú", CAROLINA),
    ("d30_biblioteca", "Biblioteca do CEU Grajaú Profª. Maria Rosa Barbosa de Sousa"): ("inexistente", "não há CEU Grajaú na lista da SME", SME),
    ("d30_biblioteca", "Biblioteca Comunitária Djeanne Firmino"): ("fora_da_base", "biblioteca comunitária real, mas no Jardim Olinda (zona sul), não no Grajaú [conferir]", DJEANNE),
    ("d30_biblioteca", "Biblioteca do CEU Eliana Silva"): ("inexistente", "não há CEU Eliana Silva na lista da SME", SME),
    ("d30_biblioteca", "Biblioteca do CEU Vila Rubi @"): ver("biblioteca_030", "Biblioteca CEU Vila Rubi, distrito Cidade Dutra"),
    ("d30_biblioteca", "Biblioteca do CEU Grajaú – Profª Maria Helena"): ("inexistente", "não há CEU Grajaú na lista da SME", SME),
    ("d30_biblioteca", "Biblioteca do CEU Grajaú - Profª Maria Rosa Barbosa de Oliveira"): ("inexistente", "não há CEU Grajaú na lista da SME", SME),
    ("d30_biblioteca", "Biblioteca do CEU Vila Rubi - José Bonifácio"): ver("biblioteca_030", "Biblioteca CEU Vila Rubi; homenageado citado não confere"),
    ("d30_ceu", "CEU Vila Rubi - Profª Elisa"): homenagem("ceu_164"),
    ("d30_ceu", "CEU Cantos do Amanhecer - Elisa"): homenagem("ceu_158"),
    ("d30_ceu", "CEU Jardim do Lago"): CEU_INEX,
    ("d30_ceu", "CEU Parque do Lago"): CEU_INEX,
    ("d30_ceu", "CEU Cantinho do Céu"): CEU_INEX,
    ("d30_ceu", "CEU Grajaú - Prof. Gilberto Dupas"): CEU_INEX,
    ("d30_ceu", "CEU Grajaú"): CEU_INEX,
    ("d30_espaco_cultural", "Fábrica de Cultura do Grajaú"): FAB_INEX,
    ("d30_espaco_cultural", "Centro Cultural Grajaú"): ver("espaco_cultural_230"),
    ("d30_espaco_cultural", "CEU Vila Rubi"): ver("ceu_164"),
    ("d30_espaco_cultural", "Biblioteca Pública Municipal Cora Coralina"): ver("biblioteca_046", "Biblioteca Cora Coralina (Guaianases); endereço citado não confere"),
    ("d30_tecnologia", "Telecentro CEU Grajaú"): ("inexistente", "não há CEU Grajaú na lista da SME", SME),
    ("d30_tecnologia", "Telecentro CEU Três Corações"): ("inexistente", "não há CEU Três Corações na lista da SME", SME),
    ("d30_tecnologia", "Telecentro Parque América"): TELE_INEX,
    ("d30_tecnologia", "Telecentro Cantinho do Céu"): TELE_INEX,
    ("d30_tecnologia", "Telecentro Centro Cultural Grajaú"): ver("espaco_cultural_230", "Centro Cultural Grajaú existe; sem telecentro na SMIT"),
    ("d30_tecnologia", "Telecentro CEU Vila do Sol"): ver("tecnologia_343", "Telecentro CEU Vila do Sol, distrito Jardim Ângela"),
    ("d30_tecnologia", "Telecentro CEU Navegantes"): ver("tecnologia_311"),
    ("d30_tecnologia", "Telecentro Jardim Eliana"): TELE_INEX,
    ("d30_tecnologia", "Fab Lab Livre SP - Grajaú"): FABLAB_INEX,
    # Moema
    ("d32_biblioteca", "Biblioteca Deputado Camargo Aranha"): BIB_FORA,
    ("d32_biblioteca", "Biblioteca Carolina Maria de Jesus (Museu Afro Brasil)"): BIB_FORA,
    ("d32_biblioteca", "Biblioteca do MAM"): ver("biblioteca_085", "Biblioteca Paulo Mendes de Almeida, do MAM"),
    ("d32_biblioteca", "Biblioteca do Museu Afro Brasil"): BIB_FORA,
    ("d32_biblioteca", "Biblioteca da Fundação Bienal"): BIB_FORA,
    ("d32_espaco_cultural", "Museu Afro Brasil Emanoel Araujo"): MUSEU,
    ("d32_espaco_cultural", "Auditório Ibirapuera Oscar Niemeyer"): MUSEU,
    ("d32_espaco_cultural", "Pavilhão das Culturas Brasileiras"): MUSEU,
    ("d32_espaco_cultural", "Pavilhão Lucas Nogueira Garcez (Oca)"): MUSEU,
    ("d32_espaco_cultural", "Pavilhão Lucas Nogueira Garcez (A Oca)"): MUSEU,
    ("d32_espaco_cultural", "Auditório Ibirapuera"): MUSEU,
    ("d32_espaco_cultural", "Oca (Pavilhão Lucas Nogueira Garcez)"): MUSEU,
    ("d32_espaco_cultural", "MAC USP"): MUSEU,
    # Iguatemi
    ("d33_biblioteca", "Biblioteca do CEU Parque São Carlos"): sem_biblioteca("ceu_213"),
    ("d33_ceu", "CEU Iguatemi"): CEU_INEX,
    ("d33_ceu", "CEU Iguatemi – Professora Maria Rosa"): CEU_INEX,
    ("d33_ceu", "CEU São Mateus – Professora Maria Clara Machado"): homenagem("ceu_177"),
    ("d33_espaco_cultural", "Fábrica de Cultura Iguatemi"): FAB_INEX,
    # Itaim Bibi
    ("d35_espaco_cultural", "Casa do Itaim"): MUSEU,
    ("d35_espaco_cultural", "Centro Cultural da Diversidade (CCD)"): ver("espaco_cultural_232"),
    ("d35_espaco_cultural", "Espaço / Antigo Teatro Décio de Almeida Prado"): MUSEU,
    # Jardim Helena
    ("d44_biblioteca", "Biblioteca do CEU Jardim Helena"): ("inexistente", "não há CEU Jardim Helena na lista da SME", SME),
    ("d44_biblioteca", "Biblioteca do CEU Parque Paulistano"): ("inexistente", "não há CEU Parque Paulistano na lista da SME [conferir]", SME),
    ("d44_ceu", "CEU Jardim Helena - Professora Maria Leonor"): CEU_INEX,
    ("d44_ceu", "CEU Jardim Helena – Profª Maria Aparecida"): CEU_INEX,
    ("d44_ceu", "CEU Jardim Helena - Professora Maria Augusta"): CEU_INEX,
    ("d44_espaco_cultural", "Fábrica de Cultura Itaim Paulista - Jardim Helena"): ver("espaco_cultural_234", "Fábrica de Cultura Itaim Paulista, distrito Itaim Paulista"),
    ("d44_espaco_cultural", "Fábrica de Cultura Jardim Helena"): FAB_INEX,
    # Jardim Paulista
    ("d45_biblioteca", "Biblioteca de Fotografia do Instituto Moreira Salles"): BIB_FORA,
    ("d45_biblioteca", "Biblioteca do MASP"): BIB_FORA,
    ("d45_espaco_cultural", "Centro Cultural Fiesp"): ("fora_da_categoria", "centro cultural privado (Fiesp)", NOWEB),
    ("d45_espaco_cultural", "MIS – Museu da Imagem e do Som"): MUSEU,
    ("d45_espaco_cultural", "Museu da Imagem e do Som (MIS)"): MUSEU,
    ("d45_espaco_cultural", "Museu Brasileiro da Escultura e Ecologia"): MUSEU,
    # Parelheiros
    ("d55_biblioteca", "Biblioteca Pública Municipal Raul Bopp"): ver("biblioteca_082", "Biblioteca Raul Bopp, distrito Liberdade"),
    ("d55_biblioteca", "Biblioteca do CEU Parelheiros - Prof. Dr. Paulo"): sem_biblioteca("ceu_192"),
    ("d55_biblioteca", "Biblioteca Comunitária Caminhos da Leitura"): ("fora_da_base", "biblioteca comunitária em Parelheiros, fora da camada municipal", CAMINHOS),
    ("d55_biblioteca", "Biblioteca Pública Municipal de Parelheiros"): ("inexistente", "não consta no sistema de bibliotecas; endereço próximo ao da Casa de Cultura", BIB),
    ("d55_biblioteca", "Biblioteca do CEU Parelheiros @"): sem_biblioteca("ceu_192"),
    ("d55_biblioteca", "Biblioteca do CEU Vila do Sol"): sem_biblioteca("ceu_186"),
    ("d55_biblioteca", "Biblioteca do CEU Parelheiros - Profª Maria"): sem_biblioteca("ceu_192"),
    ("d55_biblioteca", "Biblioteca do CEU Parelheiros (CEU Professora"): sem_biblioteca("ceu_192"),
    ("d55_biblioteca", "Biblioteca Pública de Parelheiros (Biblioteca Comunitária"): ("fora_da_base", "é a Biblioteca Comunitária Caminhos da Leitura", CAMINHOS),
    ("d55_ceu", "CEU Vila do Sol - Profª Maria Aparecida"): homenagem("ceu_186"),
    ("d55_ceu", "CEU Vila do Sol - Profª. Maria José"): homenagem("ceu_186"),
    ("d55_ceu", "CEU Parelheiros - Prof. João"): homenagem("ceu_192"),
    ("d55_ceu", "CEU Parelheiros (Profª Adélia"): homenagem("ceu_192"),
    ("d55_espaco_cultural", "Casa de Cultura de Parelheiros"): ver("espaco_cultural_243"),
    ("d55_espaco_cultural", "Fábrica de Cultura Parelheiros"): FAB_INEX,
    ("d55_espaco_cultural", "Biblioteca Pública Municipal José Mauro de Vasconcelos"): ver("biblioteca_059", "Biblioteca José Mauro de Vasconcelos (Jaçanã)"),
    ("d55_espaco_cultural", "Fábrica de Cultura de Parelheiros"): FAB_INEX,
    ("d55_espaco_cultural", "Casa de Cultura Municipal de Parelheiros"): ver("espaco_cultural_243", "Casa de Cultura Parelheiros; endereço citado não confere"),
    ("d55_espaco_cultural", "Casa de Cultura Parelheiros"): ver("espaco_cultural_243"),
    ("d55_tecnologia", "Fab Lab Livre SP – CEU Parelheiros"): FABLAB_INEX,
    ("d55_tecnologia", "Telecentro Casa de Cultura Parelheiros"): TELE_INEX,
    ("d55_tecnologia", "Telecentro Livre – CEU Parelheiros"): ver("tecnologia_361"),
    # Pedreira
    ("d58_biblioteca", "Biblioteca CEU Pedreira"): ("inexistente", "não há CEU Pedreira na lista da SME", SME),
    ("d58_biblioteca", "Biblioteca do CEU Cidade Ademar"): ("inexistente", "não há CEU Cidade Ademar na lista da SME", SME),
    ("d58_ceu", "CEU Pedreira"): CEU_INEX,
    ("d58_ceu", "CEU Alvarenga - Profa. Maria Domitila"): homenagem("ceu_194"),
    ("d58_ceu", "CEU Alvarenga - Professora Maria Alice"): homenagem("ceu_194"),
    ("d58_ceu", "CEU Alvarenga - Professora Maria Thereza"): homenagem("ceu_194"),
    ("d58_espaco_cultural", "Fábrica de Cultura Vila Natal"): FAB_INEX,
    ("d58_tecnologia", "Telecentro Associação Nova Esperança"): TELE_INEX,
    ("d58_tecnologia", "Telecentro Jardim Apurá"): TELE_INEX,
    # Perdizes
    ("d60_biblioteca", "Biblioteca Central Reitor Nadir"): BIB_FORA,
    ("d60_espaco_cultural", "Centro Cultural e de Estudos Superiores Authos Pagano"): ("fora_da_categoria", "instituição privada [conferir]", NOWEB),
    # São Rafael
    ("d75_biblioteca", "Biblioteca do CEU São Rafael - Professora"): sem_biblioteca("ceu_204"),
    ("d75_biblioteca", "Biblioteca do CEU São Rafael"): sem_biblioteca("ceu_204"),
    ("d75_biblioteca", "Biblioteca do CEU Rosa da China"): sem_biblioteca("ceu_206"),
    ("d75_ceu", "CEU São Rafael - Professora Marta"): homenagem("ceu_204"),
    ("d75_ceu", "CEU São Rafael – Profª Virginia"): homenagem("ceu_204"),
    ("d75_espaco_cultural", "Biblioteca Pública Municipal Paulo Sérgio Duarte Milliet"): ver("biblioteca_001"),
    ("d75_espaco_cultural", "Casa de Cultura São Rafael"): ver("espaco_cultural_257"),
    ("d75_tecnologia", "Telecentro Jardim Rodolfo Pirani"): TELE_INEX,
    ("d75_tecnologia", "Telecentro CEU São Rafael"): ver("tecnologia_390", "Telecentro CEU UAB São Rafael; homenageada citada não confere"),
    ("d75_tecnologia", "Telecentro Jardim Santo André"): TELE_INEX,
    # Vila Mariana
    ("d90_biblioteca", "Biblioteca Paulo Emílio Salles Gomes"): BIB_FORA,
    ("d90_biblioteca", "Biblioteca Jenny Klabin Segall @"): BIB_FORA,
    ("d90_biblioteca", "Centro Cultural São Paulo (CCSP)"): ver("espaco_cultural_242", "CCSP, distrito Liberdade"),
    ("d90_biblioteca", "Biblioteca Alfredo Volpi"): ("biblioteca_081", "seção de artes da Biblioteca Sérgio Milliet, no CCSP (distrito Liberdade)", VOLPI),
    ("d90_biblioteca", "Bibliotecas do Centro Cultural São Paulo"): ver("biblioteca_081", "Biblioteca Sérgio Milliet, no CCSP (distrito Liberdade)"),
    ("d90_biblioteca", "Gibiteca Henfil"): ("biblioteca_081", "acervo da Biblioteca Sérgio Milliet no CCSP (distrito Liberdade) [conferir]", BIB),
    ("d90_biblioteca", "Biblioteca da Cinemateca Brasileira @"): BIB_FORA,
    ("d90_biblioteca", "Biblioteca Jenny Klabin Segall (Museu Lasar Segall / IBRAM) @"): BIB_FORA,
    ("d90_biblioteca", "Discoteca Oneyda Alvarenga"): ("biblioteca_081", "acervo do CCSP, junto à Biblioteca Sérgio Milliet (distrito Liberdade) [conferir]", BIB),
    ("d90_biblioteca", "Biblioteca Jenny Klabin Segall (Museu Lasar Segall / IBRAM - Federal)"): BIB_FORA,
    ("d90_biblioteca", "Biblioteca da Cinemateca Brasileira (Federal)"): BIB_FORA,
    ("d90_espaco_cultural", "Museu de Arte Contemporânea da USP"): MUSEU,
    ("d90_espaco_cultural", "Casa Modernista (Museu da Cidade"): MUSEU,
    ("d90_espaco_cultural", "Museu Lasar Segall"): MUSEU,
    ("d90_espaco_cultural", "Centro Cultural Vila Mariana"): ("inexistente", "não há centro cultural com esse nome; a Biblioteca Viriato Corrêa já funcionou na R. Domingos de Morais [conferir]", NOWEB),
    ("d90_espaco_cultural", "Cinemateca Brasileira"): MUSEU,
    ("d90_espaco_cultural", "Casa Modernista"): MUSEU,
    ("d90_espaco_cultural", "Centro de Memória do Corpo de Bombeiros"): MUSEU,
    ("d90_espaco_cultural", "MAC USP – Museu de Arte Contemporânea"): MUSEU,
    ("d90_espaco_cultural", "Parque da Casa Modernista"): MUSEU,
    ("d90_tecnologia", "FAB LAB LIVRE SP – Centro Cultural São Paulo"): FABLAB_INEX,
    ("d90_tecnologia", "Fab Lab Livre SP - CCSP"): FABLAB_INEX,
    # Lajeado
    ("d96_biblioteca", "Biblioteca CEU Lajeado - Azul da Cor do Mar"): ver("biblioteca_075", "Biblioteca CEU Lajeado; nome do CEU Azul da Cor do Mar misturado [conferir]"),
    ("d96_biblioteca", "Biblioteca do CEU Lajeado – Profª. Maria Clara"): ver("biblioteca_075", "Biblioteca CEU Lajeado; homenageada citada não confere"),
    ("d96_biblioteca", "Biblioteca do CEU Lajeado (CEU Mestre"): ver("biblioteca_075", "Biblioteca CEU Lajeado; homenageado citado não confere"),
    ("d96_ceu", "CEU Lajeado (Professora Arlete"): homenagem("ceu_191"),
    ("d96_ceu", "CEU Lajeado – Prof. Francisco"): homenagem("ceu_191"),
    ("d96_ceu", "CEU Jambeiro – José Guilherme"): homenagem("ceu_190"),
    ("d96_espaco_cultural", "CEU Lajeado (Profª Arlete"): homenagem("ceu_191"),
    ("d96_espaco_cultural", "Casa de Cultura do Lajeado"): ("inexistente", "a rede de Casas de Cultura não tem unidade no Lajeado; endereço é o do CEU", CASAS),
    ("d96_espaco_cultural", "Fábrica de Cultura Lajeado"): FAB_INEX,
    ("d96_espaco_cultural", "Fábrica de Cultura de Lajeado"): FAB_INEX,
    ("d96_espaco_cultural", "CEU Lajeado (Prefeito Celso"): homenagem("ceu_191"),
    ("d96_tecnologia", "Telecentro CEU Lajeado - Descomplica SP"): ver("tecnologia_355"),
}

arq = Path(__file__).resolve().parent / "revisao_A.csv"
r = pd.read_csv(arq, dtype=str)
r["_nome"] = r.nome.map(normalizar)
r["_end"] = r.endereco.fillna("").map(normalizar)
usadas = set()
for (pid, nome), (decisao, obs, fonte) in D.items():
    # "nome @" exige o nome exato (quando há outro nome mais longo que começa igual)
    exato = nome.endswith(" @")
    alvo_nome = normalizar(nome.removesuffix(" @"))
    linhas = r[(r.pergunta_id == pid) & ~r.index.isin(usadas)]
    alvo = linhas[linhas._nome.eq(alvo_nome)] if exato or linhas._nome.eq(alvo_nome).any() else \
        linhas[linhas._nome.str.startswith(alvo_nome)]
    assert len(alvo) == 1, f"{len(alvo)} linhas para: {pid} | {nome}"
    i = alvo.index[0]
    usadas.add(i)
    if pd.isna(r.at[i, "decisao"]):
        r.loc[i, ["decisao", "observacao", "fonte", "revisor"]] = [decisao, obs, fonte, "claude (1ª passada)"]
r.drop(columns=["_nome", "_end"]).to_csv(arq, index=False, encoding="utf-8")
print(f"{len(D)} decisões; {r.decisao.isna().sum()} linhas ainda sem decisão")
