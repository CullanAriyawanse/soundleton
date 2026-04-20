"""LLM provider configuration — switch between Ollama, OpenAI, and Anthropic.

The active provider is controlled by the LLM_PROVIDER environment variable:

    LLM_PROVIDER=ollama      (default) — free, runs locally via Ollama
    LLM_PROVIDER=openai      — requires OPENAI_API_KEY env var
    LLM_PROVIDER=anthropic   — requires ANTHROPIC_API_KEY env var

The embedding model used for the knowledge base is always local (HuggingFace
BAAI/bge-small-en-v1.5) regardless of the LLM provider, to keep search costs at zero.
"""

import os

from llama_index.core import Settings
from llama_index.embeddings.huggingface import HuggingFaceEmbedding


def _get_ollama_llm():
    from llama_index.llms.ollama import Ollama

    host = os.environ.get("OLLAMA_HOST", "localhost")
    port = os.environ.get("OLLAMA_PORT", "11434")
    model = os.environ.get("OLLAMA_MODEL", "llama3.2:3b")
    return Ollama(model=model, base_url=f"http://{host}:{port}", request_timeout=120.0)


def _get_openai_llm():
    from llama_index.llms.openai import OpenAI

    api_key = os.environ.get("OPENAI_API_KEY")
    if not api_key:
        raise EnvironmentError("OPENAI_API_KEY environment variable is required when LLM_PROVIDER=openai")
    model = os.environ.get("OPENAI_MODEL", "gpt-4o-mini")
    return OpenAI(model=model, api_key=api_key)


def _get_anthropic_llm():
    from llama_index.llms.anthropic import Anthropic

    api_key = os.environ.get("ANTHROPIC_API_KEY")
    if not api_key:
        raise EnvironmentError(
            "ANTHROPIC_API_KEY environment variable is required when LLM_PROVIDER=anthropic"
        )
    model = os.environ.get("ANTHROPIC_MODEL", "claude-haiku-4-5-20251001")
    return Anthropic(model=model, api_key=api_key)


def configure_llm_settings() -> None:
    """Apply the configured LLM and embedding model to LlamaIndex's global Settings.

    Call this once at startup. LlamaIndex will use these settings for all
    index queries and document insertions.
    """
    provider = os.environ.get("LLM_PROVIDER", "ollama").lower()

    if provider == "ollama":
        Settings.llm = _get_ollama_llm()
    elif provider == "openai":
        Settings.llm = _get_openai_llm()
    elif provider == "anthropic":
        Settings.llm = _get_anthropic_llm()
    else:
        raise ValueError(
            f"Unknown LLM_PROVIDER={provider!r}. Must be one of: ollama, openai, anthropic"
        )

    # Always use a local embedding model for the knowledge collection.
    # BAAI/bge-small-en-v1.5 is fast, small (133 MB), and accurate for semantic search.
    Settings.embed_model = HuggingFaceEmbedding(model_name="BAAI/bge-small-en-v1.5")

    print(f"LLM provider: {provider}")
