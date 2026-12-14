"""Passo 8: o "G" do RAG — quem escreve a resposta.

Hoje: Llama 3.1 8B rodando no Ollama desta máquina (servidor local, porta 11434). Nada sai do computador.
Fica isolado aqui de propósito: trocar o modelo (outro do Ollama, Claude, algo da IBM) = mexer só neste arquivo
ou no .env, nunca no resto do RAG.

Configuração (opcional, no .env ou no PowerShell antes do comando):
  LLM_PROVIDER=ollama          (padrão)  ou  claude
  OLLAMA_URL=http://localhost:11434
  OLLAMA_MODEL=llama3.1:8b
  CLAUDE_MODEL=claude-sonnet-5-5   (só com LLM_PROVIDER=claude; pedido do chefe em 14/12/2026)

Com "claude", as 5 fichas e a pergunta SAEM da máquina para a API da Anthropic (é o único caso em que isso acontece).
Precisa do pacote `anthropic` no .venv e de uma credencial (`ant auth login` ou ANTHROPIC_API_KEY).
"""
from __future__ import annotations

import json
import os
import urllib.request
from collections.abc import Iterator

DEFAULT_URL = "http://localhost:11434"
DEFAULT_MODEL = "llama3.1:8b"
DEFAULT_CLAUDE_MODEL = "claude-sonnet-5-5"

OPTIONS = {
    "temperature": 0.1,   # baixo = responde sempre parecido e não "inventa" floreio
    "num_ctx": 8192,      # tamanho da memória de trabalho (tokens): cabe a pergunta + 5 fichas com folga
}


def provider() -> str:
    return os.getenv("LLM_PROVIDER", "ollama").strip().lower()


def model_name() -> str:
    if provider() == "claude":
        return os.getenv("CLAUDE_MODEL", DEFAULT_CLAUDE_MODEL)
    return os.getenv("OLLAMA_MODEL", DEFAULT_MODEL)


def chat_stream(system: str, user: str) -> Iterator[str]:
    """Devolve a resposta aos pedaços, conforme o modelo escreve. Quem responde depende de LLM_PROVIDER."""
    if provider() == "claude":
        yield from _claude_stream(system, user)
    else:
        yield from _ollama_stream(system, user)


def _claude_stream(system: str, user: str) -> Iterator[str]:
    """Claude pela API da Anthropic (SDK oficial). Mesmo prompt do Llama, para a comparação ser justa."""
    try:
        import anthropic
    except ImportError as e:
        raise RuntimeError(
            "Falta o pacote 'anthropic' no .venv: .\\.venv\\Scripts\\python -m pip install anthropic"
        ) from e

    client = anthropic.Anthropic()  # credencial: ANTHROPIC_API_KEY ou o login do `ant auth login`
    try:
        with client.beta.messages.stream(
            model=model_name(),
            max_tokens=16000,
            system=system,
            messages=[{"role": "user", "content": user}],
            output_config={"effort": "low"},  # pergunta e resposta curtas: "low" basta e responde mais rápido
            # se o filtro de segurança recusar por engano, a própria API refaz com outro modelo
            betas=["server-side-fallback-2026-07-01"],
            fallbacks="default",
        ) as stream:
            yield from stream.text_stream
            final = stream.get_final_message()
    except anthropic.AuthenticationError as e:
        raise RuntimeError("Claude: credencial inválida ou ausente (ant auth login ou ANTHROPIC_API_KEY).") from e
    except anthropic.APIConnectionError as e:
        raise RuntimeError(f"Claude: sem conexão com a API da Anthropic ({e}).") from e
    except anthropic.APIStatusError as e:
        raise RuntimeError(f"Claude: erro {e.status_code} da API ({e.message}).") from e
    if final.stop_reason == "refusal":
        yield "\n\n[O modelo recusou responder esta pergunta.]"
    elif final.stop_reason == "max_tokens":
        yield "\n\n[Resposta cortada: passou do limite de tamanho.]"


def _ollama_stream(system: str, user: str) -> Iterator[str]:
    """Manda a conversa ao Ollama e devolve a resposta aos pedaços, conforme o modelo escreve."""
    url = os.getenv("OLLAMA_URL", DEFAULT_URL).rstrip("/") + "/api/chat"
    body = {
        "model": model_name(),
        "messages": [{"role": "system", "content": system}, {"role": "user", "content": user}],
        "stream": True,
        "options": OPTIONS,
    }
    req = urllib.request.Request(
        url, data=json.dumps(body).encode("utf-8"), headers={"Content-Type": "application/json"}
    )
    try:
        resp = urllib.request.urlopen(req, timeout=300)
    except OSError as e:
        raise RuntimeError(
            f"Não consegui falar com o Ollama em {url}. Ele está aberto (ícone da lhama perto do relógio)? ({e})"
        ) from e
    with resp:
        for line in resp:  # o Ollama manda uma linha JSON por pedaço de texto
            if not line.strip():
                continue
            part = json.loads(line)
            if "error" in part:
                raise RuntimeError(f"Ollama: {part['error']}")
            piece = part.get("message", {}).get("content", "")
            if piece:
                yield piece
            if part.get("done"):
                return
