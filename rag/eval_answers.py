"""Roda a régua inteira pelo RAG completo (busca + modelo) e grava as respostas para o juiz (agent rag-judge).
Só leitura no banco.

Uso (na raiz do projeto):  .\\.venv\\Scripts\\python -m rag.eval_answers eval\\questions_v4.39.jsonl
Grava eval/results/<data-hora>_answers_<modelo>.jsonl (uma linha por pergunta) e imprime o andamento.
"""
from __future__ import annotations

import json
import re
import sys
import time
from datetime import datetime
from pathlib import Path

from rag import llm
from rag.answer import SYSTEM, TOP, build_prompt
from rag.search import ROOT, connect, search


def main(path: Path) -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    qs = [json.loads(l) for l in path.read_text(encoding="utf-8").splitlines() if l.strip()]
    model = llm.model_name()
    dest = ROOT / "eval" / "results"
    dest.mkdir(parents=True, exist_ok=True)
    out = dest / f"{datetime.now():%Y%m%d_%H%M}_answers_{re.sub(r'[^\w.-]', '-', model)}.jsonl"
    print(f"{len(qs)} perguntas · modelo {model} · saída {out}")

    with connect() as conn, out.open("w", encoding="utf-8") as f:
        for n, q in enumerate(qs, 1):
            t0 = time.perf_counter()
            hits = search(conn, q["question"], top=TOP)
            t_search = time.perf_counter() - t0
            answer = "".join(llm.chat_stream(SYSTEM, build_prompt(q["question"], hits)))
            total = time.perf_counter() - t0
            expected = set(q.get("expected") or [])
            row = {
                "id": q["id"], "lang": q["lang"], "style": q["style"], "answerable": q["answerable"],
                "question": q["question"], "expected_note": q.get("expected_note", ""),
                "retrieval_hit": any(h.content_hash in expected for h in hits) if expected else None,
                "chunks": [
                    {"n": i, "code": h.topic_code, "title": h.topic_title, "question": h.question,
                     "text": h.content_text, "has_gap": h.has_placeholder,
                     "expected": h.content_hash in expected}
                    for i, h in enumerate(hits, 1)
                ],
                "answer": answer, "model": model,
                "seconds": {"search": round(t_search, 1), "total": round(total, 1)},
            }
            f.write(json.dumps(row, ensure_ascii=False) + "\n")
            f.flush()
            print(f"[{n:2}/{len(qs)}] {q['id']} {q['answerable']:12} {total:5.1f}s  {answer[:70]!r}")
    print(f"\nPronto: {out}")


if __name__ == "__main__":
    main(Path(sys.argv[1]))
