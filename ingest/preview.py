"""Passo 4a: extrai as fichas de uma versão do KB e gera uma prévia, SEM tocar no banco.

Uso (na raiz do projeto):  python -m ingest.preview data/kb/v4.39/HTML.html
Saída em data/kb/v4.39/extract/:
  chunks.jsonl  uma ficha por linha (sem os bytes das imagens)
  chunks_text.jsonl  versão leve, só texto (para o agent kb-auditor)
  assets/       as imagens extraídas, nomeadas pelo sha256
  preview.html  página para conferir cada ficha com os prints
"""
from __future__ import annotations

import html as h
import json
import sys
from collections import Counter
from dataclasses import asdict
from pathlib import Path

from ingest import cs_kb


def main(html_path: Path) -> None:
    chunks, assets = cs_kb.extract(html_path)
    out = html_path.parent / "extract"
    (out / "assets").mkdir(parents=True, exist_ok=True)

    for a in assets.values():
        (out / "assets" / f"{a.sha256}.{a.ext}").write_bytes(a.data)

    with (out / "chunks.jsonl").open("w", encoding="utf-8") as f:
        for c in chunks:
            row = asdict(c) | {"content_hash": c.content_hash, "embed_text": c.embed_text()}
            f.write(json.dumps(row, ensure_ascii=False) + "\n")

    # Versão leve (sem HTML): é a que o agent kb-auditor lê.
    keep = ("kind", "topic_code", "topic_title", "category", "question", "content_text", "has_placeholder")
    with (out / "chunks_text.jsonl").open("w", encoding="utf-8") as f:
        for c in chunks:
            row = {k: getattr(c, k) for k in keep} | {"content_hash": c.content_hash}
            f.write(json.dumps(row, ensure_ascii=False) + "\n")

    ext = {a.sha256: a.ext for a in assets.values()}
    cards = []
    for i, c in enumerate(chunks, 1):
        imgs = "".join(
            f'<img src="assets/{s}.{ext[s]}" loading="lazy">' for s in c.asset_shas
        )
        flag = '<span class="ph">[Insert…] incompleto</span>' if c.has_placeholder else ""
        cards.append(
            f'<div class="card k-{c.kind}"><div class="meta">#{i} · {c.kind} · '
            f'{h.escape(c.category)} › {h.escape(c.topic_title)} {h.escape(c.topic_code or "")} {flag}</div>'
            f'<h3>{h.escape(c.question)}</h3><pre>{h.escape(c.content_text)}</pre>{imgs}</div>'
        )
    kinds = Counter(c.kind for c in chunks)
    page = f"""<!DOCTYPE html><html lang="pt-BR"><head><meta charset="utf-8">
<title>Prévia das fichas · {h.escape(str(html_path.parent.name))}</title><style>
body{{font-family:Segoe UI,Arial,sans-serif;background:#F6F8FA;color:#343434;margin:0;padding:24px 40px}}
h1{{color:#064D52}} .card{{background:#fff;border:1px solid #E4E9ED;border-left:4px solid #13828A;
border-radius:10px;padding:14px 18px;margin:12px 0}} .k-glossary{{border-left-color:#44B7BE}}
.k-flow{{border-left-color:#FE6337}} .meta{{font-size:12px;color:#6B7280}} h3{{margin:6px 0;color:#064D52;font-size:15px}}
pre{{white-space:pre-wrap;font-family:inherit;font-size:13px;line-height:1.5;margin:0}}
img{{max-width:420px;max-height:260px;margin:8px 8px 0 0;border:1px solid #E4E9ED;border-radius:6px}}
.ph{{background:#FFF1EC;color:#FE6337;font-weight:700;padding:1px 6px;border-radius:4px}}
</style></head><body><h1>Prévia das fichas · {h.escape(html_path.parent.name)}</h1>
<p>{len(chunks)} fichas ({', '.join(f'{k}: {v}' for k, v in kinds.items())}) ·
{sum(c.has_placeholder for c in chunks)} incompletas · {len(assets)} imagens distintas ·
{sum(1 for c in chunks if c.asset_shas)} fichas com imagem</p>{''.join(cards)}</body></html>"""
    (out / "preview.html").write_text(page, encoding="utf-8")

    sizes = sorted(len(c.embed_text()) for c in chunks)
    print(f"fichas: {len(chunks)} {dict(kinds)}")
    print(f"incompletas [Insert…]: {sum(c.has_placeholder for c in chunks)}")
    print(f"imagens distintas: {len(assets)} · fichas com imagem: {sum(1 for c in chunks if c.asset_shas)}")
    print(f"tamanho do texto (caracteres): min {sizes[0]} · mediana {sizes[len(sizes)//2]} · max {sizes[-1]}")
    dup = [k for k, v in Counter(c.content_hash for c in chunks).items() if v > 1]
    print(f"fichas duplicadas (mesmo hash): {len(dup)}")
    print(f"saída: {out}")


if __name__ == "__main__":
    main(Path(sys.argv[1]))
