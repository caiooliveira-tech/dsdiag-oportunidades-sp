# O que a IA sabe sobre oportunidades para jovens em São Paulo

Protótipo do projeto da disciplina DSDIAG (mestrado TIDD/PUC-SP). O estudo mede se modelos de linguagem conhecem pior os equipamentos públicos (CEUs, bibliotecas e espaços culturais) dos distritos periféricos do que os dos distritos centrais de São Paulo, e se um agente com acesso à base oficial reduz essa diferença.

## Como rodar

Requer [uv](https://docs.astral.sh/uv/).

```
uv run src/base.py            # usa as camadas já em data/raw
uv run src/base.py --baixar   # baixa de novo do GeoSampa
```

O script valida a própria saída: 96 distritos, todo equipamento com distrito, nenhum grupo de CEU com mais de 4 unidades.

## Saídas

| Arquivo | Conteúdo |
|---|---|
| `data/base/equipamentos.csv` | Um equipamento por linha: tipo, nome, nome normalizado, aliases, endereço, distrito, região, coordenadas UTM e lat/lon |
| `data/base/distritos.csv` | Contagem por distrito e tipo, para os 96 distritos |
| `data/raw/*.geojson` | Camadas como vieram do WFS do GeoSampa |
| `data/raw/manifesto.json` | URL e data de download de cada camada |

## Fontes

Camadas do [GeoSampa](https://geosampa.prefeitura.sp.gov.br) (Prefeitura de São Paulo), via WFS, uso livre com citação da fonte:

| Camada WFS | Uso |
|---|---|
| `equipamento_educacao_ceu` | CEUs |
| `equipamento_cultura_bibliotecas` | Bibliotecas |
| `equipamento_cultura_espacos_culturais` | Espaços culturais municipais |
| `equipamento_cultura_outros` | Só as Fábricas de Cultura, somadas aos espaços culturais |
| `distrito_municipal` | Limites dos 96 distritos |

## Decisões sobre os dados

- **CEUs.** A camada lista as unidades escolares de cada CEU (CEI, EMEI, EMEF, CEMEI), sem o nome do CEU. O script agrupa unidades a até 300 m umas das outras, ou que tenham o mesmo nome, e usa o nome mais frequente entre elas. Esse nome pode divergir do nome oficial (ex.: as unidades da Rua Olga Fadel Abarca saem como "CEU DIRCE MIGLIACCIO"). Os nomes de todas as unidades ficam na coluna `aliases` para o casamento com as respostas dos modelos. **Pendente:** conferir os 59 nomes contra a lista oficial da Secretaria Municipal de Educação.
- **Bibliotecas.** A camada inclui bibliotecas públicas, Bosques de Leitura e Pontos de Leitura. Todos entram na base.
- **Espaços culturais.** A camada de espaços culturais traz só equipamentos municipais. As Fábricas de Cultura (estaduais) estão em "Cultura - Outros" e foram somadas. Oficinas Culturais não aparecem em nenhuma das duas camadas.
- **Distrito.** Cada equipamento é atribuído ao distrito mais próximo (distância zero quando o ponto está dentro). O script falha se algum ficar a mais de 50 m de qualquer distrito.

## Uso de IA

O código foi escrito com apoio do Claude Code (Anthropic). O uso de IA é declarado no método do artigo.
