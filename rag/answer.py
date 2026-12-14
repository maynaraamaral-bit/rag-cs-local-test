"""Passo 8: pergunta → busca as 5 fichas → o modelo responde só com base nelas, citando as fichas.

Uso (só leitura no banco; o modelo roda no Ollama local):
  .\\.venv\\Scripts\\python -m rag.answer "mandaram item errado pro cliente, o que faço?"
  .\\.venv\\Scripts\\python -m rag.answer "How do I file a carrier claim?" "qual o email do AR?"
"""
from __future__ import annotations

import re
import sys
import time
from collections.abc import Iterator

from rag import llm
from rag.search import Hit, connect, search

TOP = 5

# Instruções fixas para o modelo. Em inglês porque o Llama 8B segue melhor instruções em inglês.
# Prompt v3 (11/12/2026): o idioma da resposta é decidido pelo CÓDIGO (detect_lang) e dito no fim da mensagem;
# na v2 o modelo deduzia e errou 13 de 25 perguntas em inglês.
SYSTEM = """You are the internal knowledge-base assistant of the JEM Customer Services team.
You answer ONLY from the knowledge-base excerpts given in the user message. Rules:
1. LANGUAGE: write the whole answer in the language ordered on the last line of the user message.
2. NEVER translate names of systems, records, fields, tabs, buttons, statuses or codes: write them exactly as in the
   excerpts (e.g. NetSuite, Sales Order, Item Fulfillment, Credit Memo, Invoice, RMA, Cash Refund, Claim tab,
   Issue Customer Refund, Pending Receipt), also inside a Portuguese answer.
3. READ ALL the excerpts before answering. The answer is often spread over several excerpts: combine every relevant
   fact, and when you give a procedure, include it to the last step.
4. Use only facts written in the excerpts. Never invent steps, e-mails, names, places, deadlines or policies.
   If no excerpt describes what was asked, do not build a procedure from related excerpts: say it was not found.
5. Cite the excerpts you used with their number in square brackets, like [1] or [2][4].
6. MISSING INFORMATION: follow the "MISSING INFORMATION" note in the user message when there is one.
7. If the excerpts do not cover the question, say you did not find it in the knowledge base and stop.
   Do not complete with general knowledge and do not attribute to the knowledge base anything it does not say.
8. Be practical and short: steps as a numbered list when there is a procedure."""

_MISSING = re.compile(r"\[MISSING IN KB:\s*([^\]]*)\]")

# Detecção de idioma sem pacote extra: conta palavras comuns de cada língua (aguenta erro de digitação).
_PT_WORDS = set(
    "o a os as um uma de do da dos das em no na nos nas para pra pro por com sem que quem qual quais quando como onde "
    "porque por que é e eu ele ela você vc cliente pedido não nao sim já ja mas se isso esse essa este esta tem ter "
    "faço fazer posso pode preciso devo quanto qnto tempo meu minha ao aos foi está esta são sao".split()
)
_EN_WORDS = set(
    "the a an of to in on for with without what who which when how where why is are was do does did can could should "
    "i you he she it we they my your customer order not no yes and or but if this that have has need wants want "
    "get got from at by be been there their wats whats hasnt dont cant".split()
)

LANG_ORDER = {
    "pt": "Escreva a resposta inteira em português do Brasil (mantenha os nomes de sistema em inglês).",
    "en": "Write the whole answer in English.",
}

# Frase pronta para a lacuna, no idioma da resposta (modelo pequeno segue melhor um modelo de frase).
GAP_SENTENCE = {
    "pt": "A base de conhecimento cita isso, mas ainda não foi preenchido: {items}. Confirme com seu supervisor.",
    "en": "The knowledge base mentions this, but it has not been filled in yet: {items}. Please confirm with your supervisor.",
}


def detect_lang(text: str) -> str:
    words = re.findall(r"[a-zà-ú']+", text.lower())
    pt = sum(w in _PT_WORDS for w in words) + 2 * len(re.findall(r"[ãõçáéíóúâêô]", text.lower()))
    en = sum(w in _EN_WORDS for w in words)
    return "pt" if pt > en else "en"


def build_prompt(question: str, hits: list[Hit], lang: str | None = None) -> str:
    lang = lang or detect_lang(question)
    blocks, gaps = [], []
    for i, h in enumerate(hits, 1):
        head = f"[{i}] {h.topic_title}" + (f" ({h.topic_code})" if h.topic_code else "")
        missing = list(dict.fromkeys(m.strip() for m in _MISSING.findall(h.content_text)))
        # Prompt v4: o aviso de lacuna só vale para a 1ª ficha (a mais parecida com a pergunta). Na v3 ia para
        # qualquer ficha e o 8B anunciava lacuna em perguntas de outro assunto; nas perguntas de lacuna da régua a
        # ficha com a lacuna veio sempre em 1º. O marcador [MISSING IN KB] continua no texto das outras fichas.
        if missing and i == 1:
            gaps.append(f"[{i}]: {'; '.join(missing)}")
        blocks.append(f"{head}\nQ: {h.question}\nA: {h.content_text}")
    parts = ["KNOWLEDGE-BASE EXCERPTS:", "\n\n".join(blocks)]
    if gaps:
        parts.append(
            "MISSING INFORMATION: the knowledge base marks these items as NOT FILLED IN YET:\n- "
            + "\n- ".join(gaps)
            + "\nIf the question asks for one of these items (or depends on it), do NOT say \"not found\". "
            "Start the answer with this sentence, filling in the item: \""
            + GAP_SENTENCE[lang]
            + "\" Then give the related facts the excerpts do have. Never guess the missing value. "
            "If the question is about something else, ignore this note."
        )
    parts += [f"QUESTION: {question}", LANG_ORDER[lang]]
    return "\n\n".join(parts)


def answer(conn, question: str, top: int = TOP) -> tuple[list[Hit], Iterator[str]]:
    """Devolve as fichas usadas e a resposta em pedaços (para mostrar enquanto o modelo escreve)."""
    hits = search(conn, question, top=top)
    return hits, llm.chat_stream(SYSTEM, build_prompt(question, hits))


def _run(conn, question: str) -> None:
    print(f"\n### {question}\n")
    t0 = time.perf_counter()
    hits, stream = answer(conn, question)
    t_search = time.perf_counter() - t0
    first = None
    for piece in stream:
        if first is None:
            first = time.perf_counter() - t0
        print(piece, end="", flush=True)
    total = time.perf_counter() - t0
    print("\n\nFichas enviadas ao modelo:")
    for i, h in enumerate(hits, 1):
        gap = " [LACUNA]" if h.has_placeholder else ""
        sim = f"{h.similarity:.2f}" if h.similarity is not None else "-"
        print(f"  [{i}] {h.topic_title} {h.topic_code or ''} — {h.question[:80]}{gap} (similaridade {sim})")
    print(
        f"\nTempo: busca {t_search:.1f}s · primeira palavra {first or 0:.1f}s · total {total:.1f}s "
        f"· modelo {llm.model_name()}"
    )


if __name__ == "__main__":
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    sys.stdout.reconfigure(encoding="utf-8")
    with connect() as conn:
        for q in sys.argv[1:]:
            _run(conn, q)
