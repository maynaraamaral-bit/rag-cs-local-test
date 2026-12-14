"""Mede a BUSCA contra a régua (eval/questions_<versão>.jsonl), comparando variantes. Só leitura no banco.

Uso (na raiz do projeto):  .\\.venv\\Scripts\\python -m rag.eval_retrieval eval\\questions_v4.39.jsonl

Métricas (por variante):
- acerto@5: a régua tem a ficha certa entre as 5 primeiras? (é o que o Claude vai ler: a métrica principal)
- acerto@1: a ficha certa veio em 1º?
- MRR: média de 1/posição da 1ª ficha certa (1 = sempre em 1º; 0,5 = em média em 2º; 0 = fora das 5)
- perguntas "gap": a ficha com a lacuna veio entre as 5? (é o que permite ao Claude dizer "falta no KB")
- perguntas "out_of_scope": similaridade da 1ª ficha (para calibrar depois um corte de "não sei")
Grava o relatório em eval/results/<data-hora>_retrieval.md
"""
from __future__ import annotations

import json
import statistics as st
import sys
import time
from collections import defaultdict
from datetime import datetime
from pathlib import Path

from rag import embedding
from rag.search import ROOT, connect, search

VARIANTS = {
    "só vetor (atual)": dict(text_mode="any", text_weight=0.0),
    "híbrida · todas as palavras": dict(text_mode="all", text_weight=1.0),
    "híbrida · qualquer palavra": dict(text_mode="any", text_weight=1.0),
    "híbrida · qualquer palavra · peso 0,5": dict(text_mode="any", text_weight=0.5),
    "híbrida · qualquer palavra · peso 0,3": dict(text_mode="any", text_weight=0.3),
}
TOP = 5


def first_hit_rank(hits, expected: set[str]) -> int | None:
    for i, h in enumerate(hits, 1):
        if h.content_hash in expected:
            return i
    return None


def pct(n: int, d: int) -> str:
    return f"{100 * n / d:.0f}% ({n}/{d})" if d else "—"


def main(path: Path) -> None:
    qs = [json.loads(l) for l in path.read_text(encoding="utf-8").splitlines() if l.strip()]
    print(f"{len(qs)} perguntas. Calculando os vetores das perguntas...")
    t0 = time.time()
    vecs = embedding.embed([q["question"] for q in qs])
    print(f"  pronto em {time.time() - t0:.0f}s. Rodando {len(VARIANTS)} variantes...")

    results: dict[str, list[dict]] = {}
    with connect() as conn:
        for name, params in VARIANTS.items():
            rows = []
            for q, v in zip(qs, vecs, strict=True):
                hits = search(conn, q["question"], TOP, vec=embedding.to_pg(v), **params)
                rows.append({"q": q, "rank": first_hit_rank(hits, set(q.get("expected") or [])),
                             "top1_sim": hits[0].similarity if hits else None,
                             "top": [f"{h.topic_code or h.kind} · {h.question[:70]}" for h in hits]})
            results[name] = rows

    out: list[str] = [f"# Avaliação da busca · {path.name} · {datetime.now():%d/%m/%Y %H:%M}", ""]
    out += ["| Variante | acerto@5 | acerto@1 | MRR | gap@5 |", "|---|---|---|---|---|"]
    summary = {}
    for name, rows in results.items():
        yes = [r for r in rows if r["q"]["answerable"] == "yes"]
        gap = [r for r in rows if r["q"]["answerable"] == "gap"]
        h5 = sum(r["rank"] is not None for r in yes)
        h1 = sum(r["rank"] == 1 for r in yes)
        mrr = sum(1 / r["rank"] for r in yes if r["rank"]) / len(yes) if yes else 0
        g5 = sum(r["rank"] is not None for r in gap)
        summary[name] = (h5, mrr)
        out.append(f"| {name} | {pct(h5, len(yes))} | {pct(h1, len(yes))} | {mrr:.2f} | {pct(g5, len(gap))} |")

    best = max(summary, key=lambda n: summary[n])
    out += ["", f"**Melhor (acerto@5, depois MRR): {best}**", ""]

    # Quebra por idioma e estilo, para todas as variantes
    for dim in ("lang", "style"):
        keys = sorted({r["q"][dim] for r in results[best] if r["q"]["answerable"] == "yes"})
        out += [f"## acerto@5 por {'idioma' if dim == 'lang' else 'estilo'}", "",
                "| Variante | " + " | ".join(keys) + " |", "|---|" + "---|" * len(keys)]
        for name, rows in results.items():
            cells = []
            for k in keys:
                sub = [r for r in rows if r["q"]["answerable"] == "yes" and r["q"][dim] == k]
                cells.append(pct(sum(r["rank"] is not None for r in sub), len(sub)))
            out.append(f"| {name} | " + " | ".join(cells) + " |")
        out.append("")

    # Similaridade da 1ª ficha: perguntas respondíveis × fora do escopo
    rows = results[best]
    sims = defaultdict(list)
    for r in rows:
        if r["top1_sim"] is not None:
            sims[r["q"]["answerable"]].append(r["top1_sim"])
    out += ["## Similaridade da 1ª ficha (variante melhor)", "",
            "Se as perguntas fora do escopo tiverem similaridade bem menor, dá para criar um corte de \"não sei\".", "",
            "| Tipo | n | mín | mediana | máx |", "|---|---|---|---|---|"]
    for k, v in sims.items():
        out.append(f"| {k} | {len(v)} | {min(v):.2f} | {st.median(v):.2f} | {max(v):.2f} |")

    # Erros da variante melhor
    out += ["", f"## Perguntas em que a ficha certa NÃO veio entre as 5 ({best})", ""]
    for r in rows:
        if r["q"]["answerable"] in ("yes", "gap") and r["rank"] is None:
            q = r["q"]
            out.append(f"- **{q['id']}** [{q['lang']} · {q['style']} · {q['answerable']}] {q['question']}")
            out.append(f"  - esperado: {q.get('expected_note', '')}")
            out.append(f"  - veio: " + " | ".join(r["top"][:3]))

    dest = ROOT / "eval" / "results"
    dest.mkdir(parents=True, exist_ok=True)
    f = dest / f"{datetime.now():%Y%m%d_%H%M}_retrieval.md"
    f.write_text("\n".join(out) + "\n", encoding="utf-8")
    print("\n".join(out[:2 + 2 + len(VARIANTS) + 3]))
    print(f"\nRelatório completo: {f}")


if __name__ == "__main__":
    main(Path(sys.argv[1]))
