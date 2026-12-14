"""Passo 4b: grava uma versão do KB no banco (fichas + imagens), ainda SEM vetores.

Uso (na raiz do projeto, com o .venv):
  .\\.venv\\Scripts\\python -m ingest.load data\\kb\\v4.39\\HTML.html --dry-run    # ensaio: faz tudo e desfaz
  .\\.venv\\Scripts\\python -m ingest.load data\\kb\\v4.39\\HTML.html --activate   # grava e marca como ativa

Regras:
- Tudo numa transação: ou grava tudo, ou nada.
- Pode rodar de novo sem duplicar (fichas pelo content_hash, imagens pelo sha256).
- A versão vem do nome da pasta (data/kb/<versão>/). Se o arquivo daquela versão mudou desde a última carga,
  o script recusa: versão nova = pasta nova.
- A senha vem do .env (nunca é impressa).
"""
from __future__ import annotations

import argparse
import hashlib
from pathlib import Path

import psycopg
from dotenv import load_dotenv

from ingest import cs_kb

ROOT = Path(__file__).resolve().parent.parent


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def main() -> None:
    ap = argparse.ArgumentParser(description="Carrega uma versão do KB do CS no banco rag_cs.")
    ap.add_argument("html", type=Path, help="ex.: data/kb/v4.39/HTML.html")
    ap.add_argument("--activate", action="store_true", help="marca esta versão como a ativa")
    ap.add_argument("--dry-run", action="store_true", help="faz tudo e desfaz no fim (ensaio)")
    args = ap.parse_args()

    load_dotenv(ROOT / ".env")
    html_path = args.html.resolve()
    version = html_path.parent.name
    rel_path = html_path.relative_to(ROOT).as_posix()
    file_sha = sha256_file(html_path)

    print(f"Lendo {rel_path} (versão {version})...")
    chunks, assets = cs_kb.extract(html_path)
    print(f"  {len(chunks)} fichas, {len(assets)} imagens extraídas")

    # Sem argumentos, o psycopg usa PGHOST/PGPORT/PGDATABASE/PGUSER/PGPASSWORD do ambiente (.env).
    with psycopg.connect() as conn:
        with conn.cursor() as cur:
            cur.execute("SET client_encoding = 'UTF8'")

            # 1) A versão (source)
            cur.execute(
                "SELECT id, file_sha256 FROM source WHERE name = %s AND version = %s",
                (cs_kb.SOURCE_NAME, version),
            )
            row = cur.fetchone()
            if row and row[1] != file_sha:
                raise SystemExit(
                    f"ERRO: a versão {version} já foi carregada com outro arquivo. "
                    "Versão nova do KB = pasta nova em data/kb/."
                )
            if row:
                source_id = row[0]
                print(f"  versão {version} já existe (id {source_id}): completando o que faltar")
            else:
                cur.execute(
                    "INSERT INTO source (name, version, file_path, file_sha256) VALUES (%s,%s,%s,%s) RETURNING id",
                    (cs_kb.SOURCE_NAME, version, rel_path, file_sha),
                )
                source_id = cur.fetchone()[0]

            # 2) Imagens: uma vez só por sha256
            asset_id: dict[str, int] = {}
            for a in assets.values():
                cur.execute(
                    "INSERT INTO asset (sha256, mime, bytes) VALUES (%s,%s,%s) "
                    "ON CONFLICT (sha256) DO NOTHING",
                    (a.sha256, a.mime, a.data),
                )
            cur.execute("SELECT sha256, id FROM asset WHERE sha256 = ANY(%s)", (list(assets),))
            asset_id = dict(cur.fetchall())

            # 3) Fichas + ligação com as imagens
            new_chunks = 0
            for c in chunks:
                cur.execute(
                    """INSERT INTO chunk (source_id, kind, topic_code, topic_title, category, question,
                                          content_text, content_html, has_placeholder, content_hash)
                       VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)
                       ON CONFLICT (source_id, content_hash) DO NOTHING
                       RETURNING id""",
                    (source_id, c.kind, c.topic_code, c.topic_title, c.category, c.question,
                     c.content_text, c.content_html, c.has_placeholder, c.content_hash),
                )
                got = cur.fetchone()
                if got:
                    new_chunks += 1
                    chunk_id = got[0]
                else:
                    cur.execute(
                        "SELECT id FROM chunk WHERE source_id = %s AND content_hash = %s",
                        (source_id, c.content_hash),
                    )
                    chunk_id = cur.fetchone()[0]
                for pos, sha in enumerate(c.asset_shas, 1):
                    cur.execute(
                        "INSERT INTO chunk_asset (chunk_id, asset_id, position) VALUES (%s,%s,%s) "
                        "ON CONFLICT DO NOTHING",
                        (chunk_id, asset_id[sha], pos),
                    )

            # 4) Versão ativa: só uma por base
            if args.activate:
                cur.execute(
                    "UPDATE source SET is_active = (id = %s) WHERE name = %s",
                    (source_id, cs_kb.SOURCE_NAME),
                )

            # 5) Conferência, lida do próprio banco
            cur.execute(
                """SELECT count(*),
                          count(*) FILTER (WHERE kind='qa'),
                          count(*) FILTER (WHERE kind='glossary'),
                          count(*) FILTER (WHERE kind='flow'),
                          count(*) FILTER (WHERE has_placeholder),
                          count(*) FILTER (WHERE embedding IS NULL)
                   FROM chunk WHERE source_id = %s""",
                (source_id,),
            )
            total, qa, gl, fl, ph, noemb = cur.fetchone()
            cur.execute(
                "SELECT count(DISTINCT ca.asset_id), count(DISTINCT ca.chunk_id) "
                "FROM chunk_asset ca JOIN chunk c ON c.id = ca.chunk_id WHERE c.source_id = %s",
                (source_id,),
            )
            n_img, n_chunk_img = cur.fetchone()
            cur.execute("SELECT version, is_active FROM source WHERE name = %s ORDER BY id", (cs_kb.SOURCE_NAME,))
            versions = cur.fetchall()

        print(f"\nNo banco (versão {version}, source id {source_id}):")
        print(f"  fichas: {total} (qa {qa} · glossary {gl} · flow {fl}) · novas nesta carga: {new_chunks}")
        print(f"  com lacuna: {ph} · sem vetor ainda: {noemb}")
        print(f"  imagens ligadas: {n_img} distintas em {n_chunk_img} fichas")
        print("  versões: " + ", ".join(f"{v}{' (ATIVA)' if a else ''}" for v, a in versions))

        if args.dry_run:
            conn.rollback()
            print("\nENSAIO (--dry-run): nada foi gravado. Rode sem --dry-run para gravar.")
        else:
            conn.commit()
            print("\nGravado.")


if __name__ == "__main__":
    main()
