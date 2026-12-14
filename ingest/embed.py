"""Passo 5: calcula e grava o vetor de cada ficha da versão ATIVA que ainda não tem vetor.

Uso (na raiz do projeto):  .\\.venv\\Scripts\\python -m ingest.embed
Pode rodar de novo: só calcula o que falta (embedding IS NULL). Grava tudo numa transação.
"""
from __future__ import annotations

import time
from pathlib import Path

import psycopg
from dotenv import load_dotenv

from rag import embedding

ROOT = Path(__file__).resolve().parent.parent


def main() -> None:
    load_dotenv(ROOT / ".env")
    with psycopg.connect() as conn, conn.cursor() as cur:
        cur.execute(
            """SELECT c.id, c.category, c.topic_title, c.question, c.content_text
               FROM chunk c JOIN source s ON s.id = c.source_id
               WHERE s.is_active AND c.embedding IS NULL
               ORDER BY c.id"""
        )
        rows = cur.fetchall()
        if not rows:
            print("Nada a fazer: todas as fichas da versão ativa já têm vetor.")
            return

        print(f"{len(rows)} fichas sem vetor. Carregando o modelo {embedding.MODEL_NAME}...")
        t0 = time.time()
        embedding.model()
        print(f"  modelo carregado em {time.time() - t0:.0f}s. Calculando vetores...")

        t1 = time.time()
        texts = [embedding.chunk_embed_text(cat, title, q, txt) for _, cat, title, q, txt in rows]
        vecs = embedding.embed(texts, progress=True)
        print(f"  {len(vecs)} vetores em {time.time() - t1:.0f}s")

        for (chunk_id, *_), v in zip(rows, vecs, strict=True):
            assert len(v) == embedding.DIM
            cur.execute("UPDATE chunk SET embedding = %s::vector WHERE id = %s", (embedding.to_pg(v), chunk_id))

        cur.execute(
            """SELECT count(*), count(c.embedding)
               FROM chunk c JOIN source s ON s.id = c.source_id WHERE s.is_active"""
        )
        total, with_vec = cur.fetchone()
        conn.commit()
        print(f"\nVersão ativa: {with_vec} de {total} fichas com vetor. Gravado.")


if __name__ == "__main__":
    main()
