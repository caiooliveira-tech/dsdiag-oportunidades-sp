# O que a IA sabe sobre oportunidades para jovens em São Paulo

Protótipo do projeto da disciplina DSDIAG (mestrado TIDD/PUC-SP). O estudo mede se modelos de linguagem conhecem pior os equipamentos públicos (CEUs, bibliotecas, espaços culturais e espaços de tecnologia) dos distritos periféricos do que os dos distritos centrais de São Paulo, e se um agente com acesso à base oficial reduz essa diferença.

## Como rodar

Requer [uv](https://docs.astral.sh/uv/).

```
uv run src/base.py            # usa as fontes já salvas em data/raw
uv run src/base.py --baixar   # baixa tudo de novo
```

O script valida a própria saída: 96 distritos, 63 CEUs, 10 Fábricas de Cultura, 17 FabLabs com localização confiável, 137 telecentros, todo equipamento com distrito.

## Saídas

| Arquivo | Conteúdo |
|---|---|
| `data/base/equipamentos.csv` | Um equipamento por linha: tipo, nome, nome normalizado, aliases, endereço, CEP, fonte, distrito, região, coordenadas UTM e lat/lon |
| `data/base/distritos.csv` | Contagem por distrito e tipo, para os 96 distritos |
| `data/raw/` | Fontes como foram baixadas |
| `data/raw/manifesto.json` | URL e data de download de cada fonte |

## Fontes

| Tipo | Fonte | Observação |
|---|---|---|
| CEU (63) | [Lista de unidades da SME](https://ceu.sme.prefeitura.sp.gov.br/unidades-ceus/) | Nome oficial, endereço e coordenadas do mapa da página. Nomes das unidades escolares do GeoSampa (`equipamento_educacao_ceu`) entram como aliases |
| Biblioteca (152) | GeoSampa `equipamento_cultura_bibliotecas` | Inclui Bosques e Pontos de Leitura |
| Espaço cultural (48) | GeoSampa `equipamento_cultura_espacos_culturais` (38) + 10 Fábricas de Cultura de `equipamento_cultura_outros` | Só as 10 Fábricas da capital citadas pela Prefeitura (Virada Cultural 2026); o "Núcleo Taipas" da camada fica de fora |
| Tecnologia: FabLab (17) | [Rede Fab Lab Livre SP](https://www.fablablivresp.prefeitura.sp.gov.br/unidades) | Coordenada do CEU anfitrião ou da camada `conectividade_fablab_*` do GeoSampa |
| Tecnologia: Telecentro (137) | [Páginas regionais da SMIT](https://prefeitura.sp.gov.br/web/inovacao/w/inclusao_digital/246630) (publicadas em 09/06/2025) | Coordenada do link do Google Maps de cada unidade; links curtos resolvidos em `data/raw/smit_links_curtos.json`. 139 entradas, 2 repetidas |
| Distritos (96) | GeoSampa `distrito_municipal` | |

O GeoSampa é acessado por WFS (https://geosampa.prefeitura.sp.gov.br), uso livre com citação da fonte.

`data/raw/wifilivre_comunidades.json` guarda um retrato do [painel do WiFi Livre SP Comunidades](https://www.wifilivrecomunidades.org/sp) (2.991 pontos de acesso com coordenadas e comunidade). Ele fica fora da base porque os pontos não têm nome próprio que um modelo possa citar.

## Seleção dos distritos

`uv run src/selecao.py` gera `data/selecao/distritos_selecionados.csv` com o IPVS 2022 da Fundação Seade (Censo 2022, por setor censitário, camada `indice_paulista_vulnerabilidadesocial` do GeoSampa):

- **Periferia:** os 10 distritos com maior parcela da população em setores de vulnerabilidade alta ou muito alta (grupos 5 e 6).
- **Centro:** os 10 com maior parcela em vulnerabilidade baixíssima (grupo 1).

Conferência com o Mapa da Desigualdade 2025 da Rede Nossa São Paulo:

- `data/ref/mapa_desigualdade_2025_ranking.csv`: ranking geral dos 96 distritos, transcrito do [app do Mapa](https://institutocidadessustentaveis.shinyapps.io/mapadesigualdadesaopaulo2025/) em 26/11/2026. Mediana da posição: 6,5 no grupo centro (de 1 a 16), 74,5 no grupo periferia (de 37 a 96).
- `data/ref/mapa_da_desigualdade_2025_dados.xlsx`: planilha de dados abertos com 12 indicadores por distrito, usada para comparar as medianas dos grupos.

O arquivo de saída traz `posicao_mapa_2025` e `pontuacao_mapa_2025` de cada distrito.

## Perguntas e coleta (condição A)

`uv run src/perguntas.py` gera `data/selecao/perguntas.csv`: 20 distritos × 4 tipos = 80 perguntas, com o mesmo texto para todos os distritos, trocando só o nome. O piloto usa 4 distritos (Jardim Ângela e Cidade Tiradentes; Pinheiros e Santo Amaro), 16 perguntas.

`src/coleta.py` envia as perguntas pela API do [OpenRouter](https://openrouter.ai), sem ferramentas e sem busca na web, temperatura 1,0, sem mensagem de sistema. Cada chamada vira uma linha em `data/respostas/condicao_A.jsonl`, com modelo pedido e respondido, provedor, data e hora UTC, pergunta e resposta brutas. A chave fica em `.env` (fora do Git):

```
OPENROUTER_API_KEY=...
```

## Condição B (agente com consulta à base)

`uv run src/agente.py --modelos ...` faz as mesmas perguntas aos mesmos modelos, com a mesma temperatura e sem mensagem de sistema, oferecendo uma ferramenta `consultar_equipamentos(distrito, tipo)` que devolve nome e endereço da base (`data/base/equipamentos.csv`). O modelo decide se usa a ferramenta; cada resposta em `data/respostas/condicao_B.jsonl` grava as chamadas feitas. `uv run src/agente.py --ferramenta "Grajaú" ceu` mostra o que a ferramenta devolve, sem API. A condição B usa `max_tokens` de 8.000, porque sem limite o OpenRouter reserva o custo do pior caso e recusa a chamada com saldo baixo; nenhuma resposta chegou perto desse limite.

A base consultada é a mesma do gabarito, então a precisão tende a ser alta por construção. A condição B mede se o agente consulta, se consulta o distrito e o tipo certos e se para de inventar.

## Extração (etapa 5)

`uv run src/extracao.py` lê as respostas brutas e grava `data/avaliacao/extracao_A.jsonl` (uma linha por resposta) e `data/avaliacao/itens_A.csv` (uma linha por item citado). O extrator é o `anthropic/claude-haiku-5.5`, de uma empresa diferente das avaliadas, com temperatura 0 e saída em esquema JSON. Para cada resposta ele registra:

- `tipo_resposta`: `lista`, `ausencia` (afirma que não há) ou `abstencao` (diz que não sabe)
- `alega_verificacao`: se a resposta diz ter consultado uma fonte agora
- `itens`: nome, endereço e `no_distrito` (se o item é apresentado como estando no distrito ou como vizinho)

A extração não julga se o item existe. Cada registro guarda a versão das instruções (`versao_instrucoes`); se o texto das instruções mudar, o script exige refazer a extração.

## Casamento e revisão (etapa 6)

`uv run src/casamento.py` compara cada item com a base pelo nome próprio (sem palavras de tipo e sem nomes de lugar). Um casamento é aceito sozinho quando a nota é alta, o tipo confere (ou o equipamento fica no próprio distrito) e os nomes de lugar citados no item aparecem no equipamento casado. A última regra evita casar "CEU Lajeado (Profª Arlete Persoli)" com o CEU Heliópolis só pelo homenageado. O resto vai para `data/avaliacao/revisao_A.csv`.

A primeira passada da revisão foi feita pelo Claude e está registrada em scripts que podem ser rodados de novo: `data/avaliacao/decisoes_piloto_claude.py` e `data/avaliacao/decisoes_coleta_claude.py`, com observação e fonte de cada decisão. `data/avaliacao/decisoes_preconferencia_claude.py` refaz as decisões mais frágeis com busca na web e com a lista de telecentros de 2012 da Prefeitura (InfoCidade), para separar telecentro inventado de telecentro que existiu e fechou; roda depois dos outros dois. `data/avaliacao/evidencias_web_claude.py` registra a fonte das decisões que ainda estavam sem busca e roda por último. Por decisão do pesquisador, não houve conferência humana por amostra: cada decisão fica sustentada por lista oficial, pela base ou por link de busca na web (`amostra_conferencia_A.csv` foi gerada, mas não é usada). `data/avaliacao/amostra_conferencia.py` sorteia a amostra que o pesquisador confere (`amostra_conferencia_A.csv`), base da medida de concordância.

## Métricas (etapa 8)

`uv run src/metricas.py` calcula, por modelo e grupo, precisão, distrito errado, alucinação, cobertura, abstenção e as medidas de ausência (afirmar "não há" onde há; reconhecer ausência ou inventar onde a base não tem nenhum). As definições estão no cabeçalho do script. A lacuna territorial é a média da periferia menos a do centro, com o distrito como unidade (10 × 10), teste de permutação e intervalo de 95% por bootstrap. Ela é calculada no agregado e dentro de cada tipo de equipamento, porque a oferta difere entre os grupos (o centro não tem CEU). `cobertura_sem_pontos` repete a cobertura sem pontos de leitura e parques, como teste de sensibilidade. Saídas em `data/metricas/`.

## Decisões sobre os dados

- **CEUs.** A camada do GeoSampa lista as unidades escolares de cada CEU (CEI, EMEI, EMEF), sem o nome do CEU, e não tem 6 dos 63 CEUs da SME. Por isso o nome e a localização vêm da SME. Cada unidade escolar do GeoSampa vira alias do CEU oficial mais próximo, até 1 km.
- **Correções na fonte da SME.** O CEU Parque Novo Mundo está publicado com longitude sem sinal; o script força coordenadas negativas. O ponto do CEU Campo Limpo fica 74 m além da divisa municipal e é atribuído ao distrito mais próximo.
- **Distrito.** Cada equipamento vai para o distrito mais próximo (distância zero quando o ponto está dentro). O script falha se algum ficar a mais de 150 m de qualquer distrito.

## Uso de IA

O código foi escrito com apoio do Claude Code (Anthropic). O uso de IA é declarado no método do artigo.

## Licença e citação

O código está sob a licença MIT (`LICENSE`). A base de referência, as respostas coletadas, as decisões de verificação e as métricas em `data/` podem ser reutilizadas sob a licença CC BY 4.0, com citação deste repositório. As fontes originais em `data/raw/` mantêm as condições de uso de cada órgão que as publicou. Os metadados de citação estão em `CITATION.cff`. A versão usada no artigo (v1.0.0) está arquivada no Zenodo: [10.5281/zenodo.24670688](https://doi.org/10.5281/zenodo.24670688).
