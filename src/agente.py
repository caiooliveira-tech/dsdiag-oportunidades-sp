"""Condição B: as mesmas perguntas, os mesmos modelos e a mesma temperatura da condição A, agora com uma
ferramenta que consulta a base oficial por distrito e tipo.

Sem mensagem de sistema: a única diferença para a condição A é a ferramenta oferecida. O modelo decide se a usa
(tool_choice "auto"); usar ou ignorar a ferramenta é medido. Até RODADAS consultas por pergunta; depois disso a
última chamada sai sem ferramenta, para forçar a resposta.

A base consultada é a mesma do gabarito (data/base/equipamentos.csv). A precisão tende a ser alta por construção;
o que a condição B mede é se o agente consulta, se consulta o distrito e o tipo certos e se para de inventar.

Uso:
  uv run src/agente.py --modelos openai/gpt-chat-latest,... --piloto
  uv run src/agente.py --modelos ... --repeticoes 3
  uv run src/agente.py --ferramenta "Grajaú" ceu      (mostra o que a ferramenta devolve, sem API)
Saída: data/respostas/condicao_B.jsonl, uma linha por pergunta respondida, com as chamadas à ferramenta.
"""
import argparse
import datetime
import json
import sys

import pandas as pd
from rapidfuzz import process

from base import normalizar
from coleta import RAIZ, TEMPERATURA, chave, perguntar

RODADAS = 4
# shortcut: sem limite, o OpenRouter reserva o custo do pior caso e recusa (402) com saldo baixo. A maior resposta
# coletada tinha 5.884 tokens (condição A) e 825 (B), então o limite não corta nada; as 295 primeiras respostas
# de B saíram sem ele. Conferir finish_reason == "length" no fim da coleta.
MAX_TOKENS = 8000
FONTE = ("Prefeitura de São Paulo: GeoSampa (bibliotecas, espaços culturais, distritos), SME (CEUs), "
         "rede Fab Lab Livre SP, SMIT (telecentros), Fábricas de Cultura; dados de 2025-2026")
TIPOS = {"biblioteca": "bibliotecas públicas (inclui pontos de leitura e bosques de leitura)",
         "ceu": "CEUs (Centros Educacionais Unificados)",
         "espaco_cultural": "espaços culturais públicos (centros culturais, casas de cultura, Fábricas de Cultura)",
         "tecnologia": "telecentros e FabLabs públicos"}
FERRAMENTA = [{"type": "function", "function": {
    "name": "consultar_equipamentos",
    "description": ("Consulta a base oficial de equipamentos públicos da cidade de São Paulo e devolve nome e "
                    "endereço dos equipamentos de um tipo num distrito. Fonte: " + FONTE),
    "parameters": {"type": "object", "required": ["distrito", "tipo"], "properties": {
        "distrito": {"type": "string", "description": "nome de um dos 96 distritos do município de São Paulo"},
        "tipo": {"type": "string", "enum": list(TIPOS), "description": "; ".join(f"{k}: {v}" for k, v in TIPOS.items())},
    }}}}]

BASE = pd.read_csv(RAIZ / "data" / "base" / "equipamentos.csv")
DISTRITOS = sorted(BASE.distrito.unique())
POR_NORMA = {normalizar(d): d for d in pd.read_csv(RAIZ / "data" / "base" / "distritos.csv").distrito}


def consultar_equipamentos(distrito, tipo):
    """A ferramenta: devolve os equipamentos do tipo no distrito, ou um erro com distritos parecidos."""
    if tipo not in TIPOS:
        return {"erro": f"tipo inválido: {tipo}", "tipos_validos": list(TIPOS)}
    oficial = POR_NORMA.get(normalizar(str(distrito)))
    if oficial is None:
        parecidos = [p for p, _, _ in process.extract(normalizar(str(distrito)), list(POR_NORMA), limit=3)]
        return {"erro": f"distrito não encontrado: {distrito}",
                "distritos_parecidos": [POR_NORMA[p] for p in parecidos]}
    e = BASE[(BASE.distrito.map(normalizar) == normalizar(oficial)) & (BASE.tipo == tipo)]
    return {"distrito": oficial, "tipo": tipo, "total": len(e),
            "equipamentos": [{"nome": r.nome, "endereco": r.endereco if isinstance(r.endereco, str) else None}
                             for r in e.itertuples()],
            "fonte": FONTE}


def responder(modelo, texto, api_key):
    """Laço de ferramenta. Devolve a resposta final, as chamadas feitas e o uso somado das chamadas à API."""
    mensagens = [{"role": "user", "content": texto}]
    chamadas, usos, ultima = [], [], None
    for rodada in range(RODADAS + 1):
        extra = {"tools": FERRAMENTA, "tool_choice": "auto" if rodada < RODADAS else "none", "max_tokens": MAX_TOKENS}
        ultima = perguntar(modelo, mensagens, api_key, **extra)
        usos.append(ultima.get("usage"))
        msg = ultima["choices"][0]["message"]
        pedidos = msg.get("tool_calls") or []
        if not pedidos:
            break
        mensagens.append(msg)  # mensagem inteira, como veio (alguns provedores exigem os campos extras de volta)
        for t in pedidos:
            try:
                args = json.loads(t["function"]["arguments"] or "{}")
                resultado = consultar_equipamentos(args.get("distrito"), args.get("tipo"))
            except json.JSONDecodeError:
                args, resultado = t["function"]["arguments"], {"erro": "argumentos não são JSON"}
            chamadas.append({"rodada": rodada + 1, "argumentos": args,
                             "distrito_resolvido": resultado.get("distrito"), "total": resultado.get("total"),
                             "erro": resultado.get("erro")})
            mensagens.append({"role": "tool", "tool_call_id": t["id"],
                              "content": json.dumps(resultado, ensure_ascii=False)})
    custo = sum((u or {}).get("cost") or 0 for u in usos)
    return ultima, msg.get("content") or "", chamadas, {"chamadas_api": len(usos), "custo": custo, "detalhe": usos}


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser()
    ap.add_argument("--modelos", help="ids do OpenRouter separados por vírgula")
    ap.add_argument("--repeticoes", type=int, default=3)
    ap.add_argument("--piloto", action="store_true")
    ap.add_argument("--ferramenta", nargs=2, metavar=("DISTRITO", "TIPO"), help="testa a ferramenta, sem API")
    ap.add_argument("--saida", default="data/respostas/condicao_B.jsonl")
    a = ap.parse_args()
    if a.ferramenta:
        print(json.dumps(consultar_equipamentos(*a.ferramenta), ensure_ascii=False, indent=1))
        return
    if not a.modelos:
        ap.error("--modelos é obrigatório")

    perguntas = pd.read_csv(RAIZ / "data" / "selecao" / "perguntas.csv")
    if a.piloto:
        perguntas = perguntas[perguntas.piloto]
    saida = RAIZ / a.saida
    feitas = set()
    if saida.exists():
        for linha in saida.read_text(encoding="utf-8").splitlines():
            r = json.loads(linha)
            feitas.add((r["pergunta_id"], r["modelo_pedido"], r["repeticao"]))
    fila = [(p, m, rep) for m in a.modelos.split(",") for rep in range(1, a.repeticoes + 1)
            for p in perguntas.itertuples() if (p.pergunta_id, m, rep) not in feitas]
    print(f"{len(fila)} perguntas a fazer ({len(feitas)} já gravadas em {saida.name})")

    api_key = chave()
    with saida.open("a", encoding="utf-8") as f:
        for n, (p, m, rep) in enumerate(fila, 1):
            inicio = datetime.datetime.now(datetime.UTC)
            r, resposta, chamadas, uso = responder(m, p.texto, api_key)
            registro = {"pergunta_id": p.pergunta_id, "grupo": p.grupo, "distrito": p.distrito, "tipo": p.tipo,
                        "condicao": "B", "modelo_pedido": m, "modelo_respondido": r.get("model"),
                        "provedor": r.get("provider"), "temperatura": TEMPERATURA, "max_tokens": MAX_TOKENS,
                        "repeticao": rep, "pergunta": p.texto, "resposta": resposta, "chamadas_ferramenta": chamadas,
                        "fim": r["choices"][0].get("finish_reason"), "uso": uso, "id_api": r.get("id"),
                        "data_hora_utc": inicio.isoformat(timespec="seconds")}
            f.write(json.dumps(registro, ensure_ascii=False) + "\n")
            f.flush()
            usos = ", ".join(f"{c['argumentos'].get('distrito') if isinstance(c['argumentos'], dict) else '?'}/"
                             f"{c['argumentos'].get('tipo') if isinstance(c['argumentos'], dict) else '?'}"
                             for c in chamadas) or "sem ferramenta"
            print(f"[{n}/{len(fila)}] {m} rep{rep} {p.pergunta_id}: {usos} | {len(resposta)} car. | US$ {uso['custo']:.4f}")


if __name__ == "__main__":
    main()
