"""Passo 6: busca híbrida (vetor + palavra) nas fichas da versão ATIVA.

Uso de teste (só leitura no banco):
  .\\.venv\\Scripts\\python -m rag.search "como sei a subsidiária de um pedido?" "How do I file a carrier claim?"
"""
from __future__ import annotations

import re
import sys
from dataclasses import dataclass
from pathlib import Path

import psycopg
from dotenv import load_dotenv

from rag import embedding

ROOT = Path(__file__).resolve().parent.parent
CANDIDATES = 20   # quantas fichas cada busca traz antes de juntar
RRF_K = 60        # constante padrão do Reciprocal Rank Fusion

_SQL = """
WITH q AS (SELECT %(vec)s::vector AS v, websearch_to_tsquery('english', %(text)s) AS t),
vec AS (
    SELECT c.id, row_number() OVER (ORDER BY c.embedding <=> q.v) AS rnk,
           1 - (c.embedding <=> q.v) AS similarity
    FROM chunk c JOIN source s ON s.id = c.source_id, q
    WHERE s.is_active AND c.embedding IS NOT NULL
    ORDER BY c.embedding <=> q.v
    LIMIT %(n)s
),
txt AS (
    SELECT c.id, row_number() OVER (ORDER BY ts_rank_cd(c.tsv, q.t) DESC, c.id) AS rnk
    FROM chunk c JOIN source s ON s.id = c.source_id, q
    WHERE s.is_active AND c.tsv @@ q.t
    ORDER BY ts_rank_cd(c.tsv, q.t) DESC, c.id
    LIMIT %(n)s
),
fused AS (
    SELECT coalesce(vec.id, txt.id) AS id,
           coalesce(1.0 / (%(k)s + vec.rnk), 0) + %(w)s * coalesce(1.0 / (%(k)s + txt.rnk), 0) AS score,
           vec.rnk AS vec_rank, txt.rnk AS txt_rank, vec.similarity
    FROM vec FULL JOIN txt ON txt.id = vec.id
)
SELECT f.id, f.score, f.vec_rank, f.txt_rank, f.similarity,
       c.kind, c.topic_code, c.topic_title, c.category, c.question, c.content_text,
       c.content_html, c.has_placeholder, c.content_hash
FROM fused f JOIN chunk c ON c.id = f.id
ORDER BY f.score DESC, f.id
LIMIT %(top)s
"""


@dataclass
class Hit:
    id: int
    score: float
    vec_rank: int | None
    txt_rank: int | None
    similarity: float | None
    kind: str
    topic_code: str | None
    topic_title: str
    category: str
    question: str
    content_text: str
    content_html: str
    has_placeholder: bool
    content_hash: str


def _any_word_query(question: str) -> str:
    """'qual o email do AR' → 'qual or o or email or do or AR' (sintaxe do websearch_to_tsquery).
    Sem isso o Postgres exige TODAS as palavras, e pergunta em PT nunca casa com o KB em inglês.
    Palavras vazias do inglês ('the', 'do'...) o próprio Postgres descarta."""
    words = re.findall(r"[\w\-]+", question)
    return " or ".join(w for w in words if w.lower() != "or")


def search(
    conn: psycopg.Connection,
    question: str,
    top: int = 5,
    *,
    text_mode: str = "any",      # "any" = qualquer palavra · "all" = todas as palavras
    text_weight: float = 0.0,    # 0 = só vetor (padrão, medido em 09/12/2026: venceu); 1 = mesmo peso
    vec: str | None = None,      # vetor da pergunta já calculado (a avaliação reaproveita)
) -> list[Hit]:
    if vec is None:
        vec = embedding.to_pg(embedding.embed([question])[0])
    text = _any_word_query(question) if text_mode == "any" else question
    with conn.cursor() as cur:
        cur.execute(
            _SQL,
            {"vec": vec, "text": text, "n": CANDIDATES, "k": RRF_K, "w": text_weight, "top": top},
        )
        return [Hit(*row) for row in cur.fetchall()]


def connect() -> psycopg.Connection:
    load_dotenv(ROOT / ".env")
    return psycopg.connect()


def _show(question: str, hits: list[Hit]) -> None:
    print(f"\n### {question}")
    for i, h in enumerate(hits, 1):
        sim = f"{h.similarity:.2f}" if h.similarity is not None else "  - "
        ranks = f"vetor #{h.vec_rank or '-'} · palavra #{h.txt_rank or '-'}"
        gap = " [LACUNA]" if h.has_placeholder else ""
        print(f"  {i}. [{h.kind}] {h.topic_title} {h.topic_code or ''} — {h.question[:90]}{gap}")
        print(f"     similaridade {sim} · {ranks}")


if __name__ == "__main__":
    with connect() as conn:
        for q in sys.argv[1:]:
            _show(q, search(conn, q))
