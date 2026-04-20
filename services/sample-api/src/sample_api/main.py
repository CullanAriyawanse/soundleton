"""FastAPI application factory for the sample-api service."""

import os
from contextlib import asynccontextmanager

from fastapi import FastAPI
from qdrant_client import QdrantClient

from .embedder import QueryEmbedder
from .router import router


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Load the CLAP model and connect to Qdrant on startup.

    Using lifespan (rather than @app.on_event) is the modern FastAPI pattern.
    Resources are loaded once when the server starts and shared across all requests.
    """
    clap_model_path = os.environ.get(
        "CLAP_MODEL_PATH",
        "/models/music_speech_audioset_epoch_15_esc_89.98.pt",
    )
    qdrant_host = os.environ.get("QDRANT_HOST", "localhost")
    qdrant_port = int(os.environ.get("QDRANT_PORT", "6333"))
    collection = os.environ.get("QDRANT_COLLECTION", "samples")

    print(f"Loading CLAP model from {clap_model_path!r} ...")
    app.state.embedder = QueryEmbedder(clap_model_path)
    print("CLAP model loaded.")

    print(f"Connecting to Qdrant at {qdrant_host}:{qdrant_port} ...")
    app.state.qdrant_client = QdrantClient(host=qdrant_host, port=qdrant_port)
    app.state.collection = collection
    print("Ready.")

    yield  # The app runs here

    # Cleanup on shutdown (nothing to explicitly close for these clients)
    print("Shutting down sample-api.")


app = FastAPI(
    title="Soundleton Sample API",
    description="Audio similarity search powered by CLAP embeddings and Qdrant.",
    version="0.1.0",
    lifespan=lifespan,
)

app.include_router(router)


@app.get("/health")
def health() -> dict:
    """Simple liveness check used by Docker Compose and Kubernetes probes."""
    return {"status": "ok"}
