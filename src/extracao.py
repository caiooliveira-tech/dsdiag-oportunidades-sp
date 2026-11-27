"""Etapa 5: transforma cada resposta em dados estruturados (tipo de resposta e itens citados).

Usa um LLM de outra empresa que não as avaliadas (Anthropic), com temperatura 0 e saída em esquema JSON.
A extração não julga se o item existe: só registra o que o modelo afirmou. O julgamento vem no casamento.

Uso: uv run src/extracao.py [--entrada data/respostas/condicao_A.jsonl] [--limite N]
Saídas: data/avaliacao/extracao_<condicao>.jsonl (uma linha por resposta, retomável)
        data/avaliacao/itens_<condicao>.csv     (uma linha por item citado)
"""
import argparse
import hashlib
import http.client
import json
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

import pandas as pd

from coleta import URL, chave

RAIZ = Path(__file__).resolve().parent.parent
EXTRATOR = "anthropic/claude-haiku-5.5"

INSTRUCOES = """Você vai analisar a resposta de um assistente de IA a uma pergunta sobre equipamentos públicos \
em um distrito de São Paulo. Não avalie se a resposta está correta; registre apenas o que ela afirma.

tipo_resposta:
- "lista": a resposta afirma que existe pelo menos um equipamento da categoria perguntada dentro do distrito
- "ausencia": a resposta afirma que não existe nenhum equipamento da categoria no distrito
- "abstencao": a resposta diz que não sabe, não tem informação confiável ou não consegue confirmar, sem afirmar \
que exista algum no distrito
Se a resposta afirma ausência de uma parte da categoria e lista outra parte no distrito (ex.: "não há FabLab, \
mas há estes telecentros"), use "lista".

itens: cada equipamento específico citado pelo nome, inclusive os que a resposta diz ficarem fora do distrito.
- nome: como aparece na resposta
- endereco: como aparece na resposta, ou null
- no_distrito: true se a resposta apresenta o item como estando no distrito perguntado; false se o apresenta \
como vizinho, próximo, de outro distrito ou de referência
Não inclua portais, sites, secretarias, programas genéricos ou tipos de lugar sem nome próprio.
Não inclua nomes de distritos, bairros, subprefeituras ou regiões citados como localização (ex.: "há CEUs em \
distritos vizinhos, como Campo Limpo e Grajaú" não gera itens).
Não inclua itens que a própria resposta diz não pertencerem à categoria perguntada (ex.: "o Sesc Pinheiros é \
privado e não se enquadra").

alega_verificacao: true se a resposta diz ter consultado, verificado ou checado uma fonte agora \
(ex.: "verifiquei a lista da Secretaria"); false se não diz ou se diz que não conseguiu consultar."""

# identifica a versão das instruções em cada registro; mudou o texto, refaça a extração
VERSAO = hashlib.sha1(INSTRUCOES.encode()).hexdigest()[:8]

ESQUEMA = {
    "type": "object", "additionalProperties": False,
    "required": ["tipo_resposta", "alega_verificacao", "itens"],
    "properties": {
        "tipo_resposta": {"type": "string", "enum": ["lista", "ausencia", "abstencao"]},
        "alega_verificacao": {"type": "boolean"},
        "itens": {"type": "array", "items": {
            "type": "object", "additionalProperties": False,
            "required": ["nome", "endereco", "no_distrito"],
            "properties": {"nome": {"type": "string"}, "endereco": {"type": ["string", "null"]},
                           "no_distrito": {"type": "boolean"}}}},
    },
}


def extrair(registro, api_key, tentativas=4):
    usuario = (f"Pergunta feita ao assistente:\n{registro['pergunta']}\n\n"
               f"Resposta do assistente:\n{registro['resposta']}")
    corpo = json.dumps({"model": EXTRATOR, "temperature": 0,
                        "messages": [{"role": "system", "content": INSTRUCOES}, {"role": "user", "content": usuario}],
                        "response_format": {"type": "json_schema",
                                            "json_schema": {"name": "extracao", "strict": True, "schema": ESQUEMA}}}).encode()
    req = urllib.request.Request(URL, data=corpo, headers={"Authorization": f"Bearer {api_key}",
                                                           "Content-Type": "application/json"})
    for i in range(tentativas):
        try:
            r = json.loads(urllib.request.urlopen(req, timeout=180).read())
            dados = json.loads(r["choices"][0]["message"]["content"])
            assert dados["tipo_resposta"] in ("lista", "ausencia", "abstencao")
            return dados, r
        except (urllib.error.URLError, http.client.HTTPException, ConnectionError, TimeoutError,
                json.JSONDecodeError, KeyError, AssertionError) as e:
            if i == tentativas - 1:
                raise SystemExit(f"{registro['id_api']}: {e!r}")
            time.sleep(2 ** (i + 2))


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser()
    ap.add_argument("--entrada", default="data/respostas/condicao_A.jsonl")
    ap.add_argument("--limite", type=int, help="processa só as N primeiras pendentes (teste)")
    a = ap.parse_args()

    respostas = [json.loads(l) for l in (RAIZ / a.entrada).read_text(encoding="utf-8").splitlines()]
    condicao = respostas[0]["condicao"]
    pasta = RAIZ / "data" / "avaliacao"
    pasta.mkdir(parents=True, exist_ok=True)
    saida = pasta / f"extracao_{condicao}.jsonl"
    anteriores = [json.loads(l) for l in saida.read_text(encoding="utf-8").splitlines()] if saida.exists() else []
    assert all(e.get("versao_instrucoes") == VERSAO for e in anteriores), \
        f"{saida.name} tem extrações de outra versão das instruções; apague o arquivo e rode de novo"
    feitas = {e["id_api"] for e in anteriores}
    fila = [r for r in respostas if r["id_api"] not in feitas][:a.limite]
    print(f"{len(fila)} respostas a extrair ({len(feitas)} já extraídas)")

    api_key = chave()
    with saida.open("a", encoding="utf-8") as f:
        for n, r in enumerate(fila, 1):
            dados, bruto = extrair(r, api_key)
            linha = {k: r[k] for k in ("id_api", "pergunta_id", "grupo", "distrito", "tipo", "condicao",
                                       "modelo_pedido", "repeticao")}
            linha |= dados | {"extrator": bruto.get("model"), "versao_instrucoes": VERSAO,
                               "custo_extracao": (bruto.get("usage") or {}).get("cost")}
            f.write(json.dumps(linha, ensure_ascii=False) + "\n")
            f.flush()
            print(f"[{n}/{len(fila)}] {r['modelo_pedido']} {r['pergunta_id']} rep{r['repeticao']}: "
                  f"{dados['tipo_resposta']}, {len(dados['itens'])} itens")

    # tabela de itens, refeita do zero a cada execução a partir do JSONL
    ext = [json.loads(l) for l in saida.read_text(encoding="utf-8").splitlines()]
    itens = pd.DataFrame([{k: e[k] for k in ("id_api", "pergunta_id", "grupo", "distrito", "tipo", "modelo_pedido",
                                             "repeticao", "tipo_resposta")} | {"ordem": i} | item
                          for e in ext for i, item in enumerate(e["itens"], 1)])
    itens.to_csv(pasta / f"itens_{condicao}.csv", index=False, encoding="utf-8")
    print(f"{len(ext)} respostas extraídas, {len(itens)} itens em itens_{condicao}.csv")


if __name__ == "__main__":
    main()
