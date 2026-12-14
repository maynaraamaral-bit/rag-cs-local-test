"""Leitor do KB do Customer Services (HTML do portal, ex.: data/kb/v4.39/HTML.html).

Específico do CS: sabe onde o conteúdo mora dentro deste HTML. Devolve fichas no formato
genérico de `ingest.model` (o mesmo que um leitor de Engineering vai devolver).

Onde está o conteúdo:
- <script>: dados JS `GLOSSARY` (termos), `SECTIONS` (tópicos com pares pergunta/resposta),
  `CATEGORIES` (categoria → tópicos), `GROUP_LABELS`. Avaliados com Node em sandbox (`vm`),
  porque as respostas são strings JS concatenadas com "+", não JSON.
- HTML estático: o Quick Decision Guide (`.qdg-panel`, 7 fluxos).
- Imagens: data URIs base64 dentro das respostas.
"""
from __future__ import annotations

import base64
import hashlib
import json
import re
import subprocess
from pathlib import Path

from bs4 import BeautifulSoup

from ingest.model import Asset, Chunk, html_to_text

SOURCE_NAME = "cs-kb"

# Avalia só o trecho de dados do <script> (de GLOSSARY até antes do primeiro acesso ao DOM),
# num contexto vazio do Node: sem require, sem process, sem rede.
_NODE_EVAL = r"""
const fs = require('fs'), vm = require('vm');
const html = fs.readFileSync(process.argv[1], 'utf8');
const js = html.slice(html.indexOf('<script>') + 8);
const start = js.indexOf('const GLOSSARY');
const end = js.indexOf("document.getElementById('today')");
if (start < 0 || end < 0 || end < start) { console.error('marcadores do script nao encontrados'); process.exit(2); }
const code = js.slice(start, end) +
  ';\n__out = JSON.stringify({GLOSSARY, SECTIONS, CATEGORIES, GROUP_LABELS});';
const ctx = {__out: null};
vm.runInNewContext(code, ctx, {timeout: 10000});
process.stdout.write(ctx.__out);
"""

_DATA_URI = re.compile(r"data:(image/(?:png|jpeg|webp|gif));base64,([A-Za-z0-9+/=]+)")
_EXT = {"image/png": "png", "image/jpeg": "jpg", "image/webp": "webp", "image/gif": "gif"}


_FILL = re.compile(r"<span class=['\"]fill['\"][^>]*>\s*\[?(.*?)\]?\s*</span>", re.S)


def _text(html: str) -> str:
    """Texto limpo, com os lembretes do CS (<span class='fill'>[...]</span>) marcados como lacuna,
    para a IA dizer que a informação falta em vez de repetir o lembrete como se fosse resposta."""
    return html_to_text(_FILL.sub(lambda m: f"[MISSING IN KB: {m.group(1)}]", html))


def _has_fill(html: str) -> bool:
    return _FILL.search(html) is not None


def _load_js_data(html_path: Path) -> dict:
    out = subprocess.run(
        ["node", "-e", _NODE_EVAL, str(html_path)],
        capture_output=True, check=True, timeout=60,
    )
    return json.loads(out.stdout.decode("utf-8"))


def _pull_images(html: str, assets: dict[str, Asset]) -> tuple[str, list[str]]:
    """Troca cada data URI por `asset:<sha256>` e devolve a lista de sha256 na ordem."""
    shas: list[str] = []

    def repl(m: re.Match) -> str:
        mime, b64 = m.group(1), m.group(2)
        raw = base64.b64decode(b64)
        sha = hashlib.sha256(raw).hexdigest()
        if sha not in assets:
            assets[sha] = Asset(sha256=sha, mime=mime, ext=_EXT[mime], data=raw)
        shas.append(sha)
        return f"asset:{sha}"

    return _DATA_URI.sub(repl, html), shas


def extract(html_path: Path) -> tuple[list[Chunk], dict[str, Asset]]:
    data = _load_js_data(html_path)
    assets: dict[str, Asset] = {}
    chunks: list[Chunk] = []

    topic_to_category = {
        t: c["label"] for c in data["CATEGORIES"] for t in c["topics"]
    }

    # 1) Pares pergunta/resposta dos tópicos.
    for s in data["SECTIONS"]:
        category = topic_to_category.get(s["title"]) or data["GROUP_LABELS"].get(s.get("group"), "")
        for question, answer_html in s["qa"]:
            html, shas = _pull_images(answer_html, assets)
            chunks.append(Chunk(
                kind="qa",
                topic_code=s.get("code"),
                topic_title=s["title"],
                topic_desc=s.get("desc"),
                category=category,
                question=html_to_text(question),
                content_html=html,
                content_text=_text(html),
                has_placeholder=_has_fill(answer_html),
                asset_shas=shas,
            ))

    # 2) Glossário: um termo por ficha.
    for term, definition in data["GLOSSARY"]:
        html, shas = _pull_images(definition, assets)
        chunks.append(Chunk(
            kind="glossary",
            topic_code=None,
            topic_title="Terminology",
            topic_desc="Key terms and acronyms used across CS.",
            category="Terminology",
            question=term,
            content_html=html,
            content_text=_text(html),
            has_placeholder=_has_fill(definition),
            asset_shas=shas,
        ))

    # 3) Quick Decision Guide: um fluxo por ficha (HTML estático, antes do <script>).
    raw = html_path.read_text(encoding="utf-8")
    soup = BeautifulSoup(raw[: raw.find("<script>")], "lxml")
    for panel in soup.select(".qdg-panel"):
        head = panel.select_one(".qdg-panel-head")
        title = head.select_one("h2").get_text(" ", strip=True)
        desc_el = head.select_one("p")
        body = str(panel)
        html, shas = _pull_images(body, assets)
        chunks.append(Chunk(
            kind="flow",
            topic_code=panel.get("id"),
            topic_title="Quick Decision Guide",
            topic_desc=desc_el.get_text(" ", strip=True) if desc_el else None,
            category="Quick Decision Guide",
            question=title,
            content_html=html,
            content_text=_text(html),
            has_placeholder=_has_fill(body),
            asset_shas=shas,
        ))

    return chunks, assets
