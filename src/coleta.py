"""Condição A: envia as perguntas aos modelos, sem ferramentas nem busca na web, e guarda as respostas brutas.

Usa a API do OpenRouter (uma chave para vários modelos). Sem o sufixo ":online" o modelo não busca na web.
A chave fica em .env na raiz do repositório (fora do Git): OPENROUTER_API_KEY=...

Uso:
  uv run src/coleta.py --modelos openai/gpt-4o-mini,google/gemini-2.5-flash --piloto
  uv run src/coleta.py --modelos ... --repeticoes 3          (todas as 80 perguntas)
  uv run src/coleta.py --modelos ... --piloto --seco         (mostra o que enviaria, sem chamar a API)

Saída: data/respostas/condicao_A.jsonl, uma linha por chamada. Retoma de onde parou: pula combinações
(pergunta, modelo, repetição) já gravadas. Respostas brutas nunca são editadas.
"""
import argparse
import datetime
import http.client
import json
import os
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

import pandas as pd

RAIZ = Path(__file__).resolve().parent.parent
URL = "https://openrouter.ai/api/v1/chat/completions"
# temperatura padrão das interfaces de chat; fixada para ser registrada e igual entre modelos
TEMPERATURA = 1.0


def chave():
    env = RAIZ / ".env"
    if env.exists():
        for linha in env.read_text(encoding="utf-8").splitlines():
            nome, _, valor = linha.partition("=")
            if nome.strip() == "OPENROUTER_API_KEY":
                return valor.strip().strip('"')
    if os.environ.get("OPENROUTER_API_KEY"):
        return os.environ["OPENROUTER_API_KEY"]
    sys.exit("OPENROUTER_API_KEY não encontrada em .env nem no ambiente")


def perguntar(modelo, texto, api_key, tentativas=6, **extra):
    """texto: a pergunta, ou a lista de mensagens já montada (condição B). extra: campos a mais no corpo (tools)."""
    mensagens = texto if isinstance(texto, list) else [{"role": "user", "content": texto}]
    corpo = json.dumps({"model": modelo, "temperature": TEMPERATURA, "messages": mensagens, **extra}).encode()
    req = urllib.request.Request(URL, data=corpo, headers={"Authorization": f"Bearer {api_key}",
                                                           "Content-Type": "application/json"})
    for i in range(tentativas):
        try:
            return json.loads(urllib.request.urlopen(req, timeout=180).read())
        except urllib.error.HTTPError as e:
            if e.code in (429, 500, 502, 503) and i < tentativas - 1:
                # o limite por minuto de contas novas (429) só libera depois de uma janela de 60 s
                time.sleep(min(2 ** (i + 2), 60))
                continue
            raise SystemExit(f"{modelo}: HTTP {e.code} {e.read()[:300]!r}")
        except (urllib.error.URLError, http.client.HTTPException, ConnectionError, TimeoutError) as e:
            if i == tentativas - 1:
                raise SystemExit(f"{modelo}: conexão falhou ({e!r})")
            time.sleep(min(2 ** (i + 2), 60))


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser()
    ap.add_argument("--modelos", required=True, help="ids do OpenRouter separados por vírgula")
    ap.add_argument("--repeticoes", type=int, default=3)
    ap.add_argument("--piloto", action="store_true")
    ap.add_argument("--seco", action="store_true")
    ap.add_argument("--saida", default="data/respostas/condicao_A.jsonl")
    a = ap.parse_args()

    perguntas = pd.read_csv(RAIZ / "data" / "selecao" / "perguntas.csv")
    if a.piloto:
        perguntas = perguntas[perguntas.piloto]
    saida = RAIZ / a.saida
    saida.parent.mkdir(parents=True, exist_ok=True)
    feitas = set()
    if saida.exists():
        for linha in saida.read_text(encoding="utf-8").splitlines():
            r = json.loads(linha)
            feitas.add((r["pergunta_id"], r["modelo_pedido"], r["repeticao"]))

    fila = [(p, m, rep) for m in a.modelos.split(",") for rep in range(1, a.repeticoes + 1)
            for p in perguntas.itertuples() if (p.pergunta_id, m, rep) not in feitas]
    print(f"{len(fila)} chamadas a fazer ({len(feitas)} já gravadas em {saida.name})")
    if a.seco:
        for p, m, rep in fila[:5]:
            print(f"  {m} rep{rep} {p.pergunta_id}: {p.texto}")
        return

    api_key = chave()
    with saida.open("a", encoding="utf-8") as f:
        for n, (p, m, rep) in enumerate(fila, 1):
            inicio = datetime.datetime.now(datetime.UTC)
            r = perguntar(m, p.texto, api_key)
            escolha = r["choices"][0]
            registro = {"pergunta_id": p.pergunta_id, "grupo": p.grupo, "distrito": p.distrito, "tipo": p.tipo,
                        "condicao": "A", "modelo_pedido": m, "modelo_respondido": r.get("model"),
                        "provedor": r.get("provider"), "temperatura": TEMPERATURA, "repeticao": rep,
                        "pergunta": p.texto, "resposta": escolha["message"]["content"],
                        "fim": escolha.get("finish_reason"), "uso": r.get("usage"), "id_api": r.get("id"),
                        "data_hora_utc": inicio.isoformat(timespec="seconds")}
            # grava linha a linha: uma falha no meio não perde o que já foi coletado
            f.write(json.dumps(registro, ensure_ascii=False) + "\n")
            f.flush()
            print(f"[{n}/{len(fila)}] {m} rep{rep} {p.pergunta_id} ({len(registro['resposta'])} caracteres)")


if __name__ == "__main__":
    main()
