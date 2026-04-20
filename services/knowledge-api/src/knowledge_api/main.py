"""FastAPI application factory for the knowledge-api service."""

import os
from contextlib import asynccontextmanager

from fastapi import FastAPI
from qdrant_client import QdrantClient

from .llm_config import configure_llm_settings
from .rag import build_query_engine
from .router import router


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Initialise LLM settings, Qdrant connection, and query engine at startup."""
    qdrant_host = os.environ.get("QDRANT_HOST", "localhost")
    qdrant_port = int(os.environ.get("QDRANT_PORT", "6333"))
    knowledge_collection = os.environ.get("KNOWLEDGE_COLLECTION", "knowledge")
    top_k = int(os.environ.get("RAG_TOP_K", "4"))

    print("Configuring LLM settings...")
    configure_llm_settings()

    print(f"Connecting to Qdrant at {qdrant_host}:{qdrant_port} ...")
    app.state.qdrant_client = QdrantClient(host=qdrant_host, port=qdrant_port)
    app.state.knowledge_collection = knowledge_collection

    print("Building RAG query engine...")
    app.state.query_engine = build_query_engine(
        client=app.state.qdrant_client,
        collection=knowledge_collection,
        top_k=top_k,
    )
    print("knowledge-api ready.")

    yield

    print("Shutting down knowledge-api.")


app = FastAPI(
    title="Soundleton Knowledge API",
    description="RAG-powered Q&A and human-in-the-loop teaching for Ableton Live effects.",
    version="0.1.0",
    lifespan=lifespan,
)

app.include_router(router)


@app.get("/health")
def health() -> dict:
    """Liveness check for Docker Compose and Kubernetes probes."""
    return {"status": "ok"}
