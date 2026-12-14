"""Vetores (embeddings) com o bge-m3: um único lugar para o modelo e para o texto que vira vetor.

Usado na carga (fichas) e, depois, na busca (perguntas). Os dois lados TÊM de usar o mesmo modelo
e a mesma normalização, senão as distâncias não fazem sentido.
"""
from __future__ import annotations

from functools import lru_cache

MODEL_NAME = "BAAI/bge-m3"   # 1024 dimensões, multilíngue (PT/EN), licença MIT
DIM = 1024
MAX_TOKENS = 1024            # a maior ficha tem ~700 tokens; limitar economiza memória


def chunk_embed_text(category: str, topic_title: str, question: str, content_text: str) -> str:
    """Texto que vira vetor: contexto do tópico + pergunta + resposta."""
    return f"{category} › {topic_title}\n{question}\n{content_text}"


@lru_cache(maxsize=1)
def model():
    # Import aqui dentro: quem só extrai o HTML não precisa do PyTorch instalado.
    from sentence_transformers import SentenceTransformer

    m = SentenceTransformer(MODEL_NAME, device="cpu")
    m.max_seq_length = MAX_TOKENS
    return m


def embed(texts: list[str], batch_size: int = 8, progress: bool = False) -> list[list[float]]:
    """Normalizados (comprimento 1): a distância de cosseno do pgvector fica correta e estável."""
    vecs = model().encode(
        texts, batch_size=batch_size, normalize_embeddings=True, show_progress_bar=progress
    )
    return [v.tolist() for v in vecs]


def to_pg(vec: list[float]) -> str:
    """Formato de texto que o pgvector entende: '[0.1,0.2,...]' (dispensa biblioteca extra)."""
    return "[" + ",".join(f"{x:.7f}" for x in vec) + "]"
