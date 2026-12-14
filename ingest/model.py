"""Formato genérico das fichas (trechos) e imagens: igual para qualquer fonte (CS, Engineering...)."""
from __future__ import annotations

import hashlib
import re
from dataclasses import dataclass, field

from bs4 import BeautifulSoup, NavigableString, Tag


@dataclass
class Asset:
    sha256: str
    mime: str
    ext: str
    data: bytes = field(repr=False)


@dataclass
class Chunk:
    kind: str                    # 'qa' | 'glossary' | 'flow'
    topic_code: str | None
    topic_title: str
    topic_desc: str | None
    category: str
    question: str
    content_html: str            # original, com `asset:<sha>` no lugar das imagens
    content_text: str            # limpo: vai para o vetor e para o Claude
    has_placeholder: bool
    asset_shas: list[str]

    @property
    def content_hash(self) -> str:
        key = "\x1f".join([self.kind, self.topic_code or "", self.topic_title, self.question, self.content_html])
        return hashlib.sha256(key.encode("utf-8")).hexdigest()

    def embed_text(self) -> str:
        """Texto que vira vetor: contexto do tópico + pergunta + resposta."""
        from rag.embedding import chunk_embed_text  # mesma fórmula da carga dos vetores

        return chunk_embed_text(self.category, self.topic_title, self.question, self.content_text)


_BLOCK = {"p", "div", "br", "h1", "h2", "h3", "h4", "h5", "li", "tr", "table", "ul", "ol", "section"}


def html_to_text(html: str) -> str:
    """HTML → texto legível: tabelas viram linhas 'a | b', listas viram '- item',
    links mostram o endereço (e-mail/URL) quando ele não está no texto, imagens viram [imagem]."""
    if "<" not in html:
        return re.sub(r"\s+", " ", html).strip()
    soup = BeautifulSoup(html, "lxml")
    for s in soup(["script", "style"]):
        s.decompose()
    for img in soup.find_all("img"):
        img.replace_with(" [imagem] ")
    for a in soup.find_all("a"):
        href = (a.get("href") or "").strip()
        text = a.get_text(" ", strip=True)
        target = href.removeprefix("mailto:")
        # telefone: o número já está visível no texto, não repetir
        if href and not href.startswith(("#", "javascript:", "tel:")) and target not in text:
            a.replace_with(f"{text} ({target})")
    # spans lado a lado ("JEM UK" + "jemsystems.co.uk") não podem grudar
    for sp in soup.find_all("span"):
        sp.insert_before(" ")
        sp.insert_after(" ")
    for tr in soup.find_all("tr"):
        cells = [c.get_text(" ", strip=True) for c in tr.find_all(["td", "th"])]
        tr.replace_with("\n" + " | ".join(cells) + "\n")
    for li in soup.find_all("li"):
        li.insert(0, NavigableString("\n- "))
    lines: list[str] = []
    buf: list[str] = []
    for el in soup.descendants:
        if isinstance(el, NavigableString):
            buf.append(str(el))
        elif isinstance(el, Tag) and el.name in _BLOCK:
            buf.append("\n")
    text = "".join(buf)
    for line in text.split("\n"):
        line = re.sub(r"[ \t ]+", " ", line).strip()
        if line:
            lines.append(line)
    return "\n".join(lines)
