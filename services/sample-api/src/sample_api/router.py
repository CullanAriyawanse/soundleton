"""FastAPI router for the /search endpoint."""

import tempfile
import time
from pathlib import Path

from fastapi import APIRouter, Depends, HTTPException, UploadFile
from qdrant_client import QdrantClient

from .schemas import SearchResponse
from .search import search_similar

router = APIRouter()


def _get_embedder():
    """Dependency injector — returns the app-level QueryEmbedder instance.

    The real embedder is stored on app.state and injected at request time.
    This indirection makes the endpoint easy to test by swapping the dependency.
    """
    # Resolved at request time via app.state — see main.py
    from .main import app
    return app.state.embedder


def _get_qdrant():
    """Dependency injector — returns the app-level Qdrant client."""
    from .main import app
    return app.state.qdrant_client


def _get_collection():
    """Dependency injector — returns the configured collection name."""
    from .main import app
    return app.state.collection


@router.post("/search", response_model=SearchResponse)
async def search_samples(
    file: UploadFile,
    top_k: int = 20,
    score_threshold: float = 0.4,
    embedder=Depends(_get_embedder),
    qdrant: QdrantClient = Depends(_get_qdrant),
    collection: str = Depends(_get_collection),
) -> SearchResponse:
    """Upload an audio clip and receive a ranked list of similar samples.

    The uploaded file is saved to a temporary location, embedded via CLAP,
    and then queried against the Qdrant samples collection.

    - **file**: The query audio file (WAV, AIF, MP3, etc.)
    - **top_k**: Maximum number of results to return (default 20)
    - **score_threshold**: Minimum similarity score 0.0–1.0 (default 0.4)
    """
    if not file.filename:
        raise HTTPException(status_code=400, detail="No filename provided")

    # Write the upload to a temp file so CLAP can read it from disk
    suffix = Path(file.filename).suffix or ".wav"
    with tempfile.NamedTemporaryFile(suffix=suffix, delete=False) as tmp:
        tmp.write(await file.read())
        tmp_path = tmp.name

    start = time.perf_counter()
    try:
        results = search_similar(
            query_path=tmp_path,
            embedder=embedder,
            client=qdrant,
            collection=collection,
            top_k=top_k,
            score_threshold=score_threshold,
        )
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc
    finally:
        Path(tmp_path).unlink(missing_ok=True)

    elapsed_ms = (time.perf_counter() - start) * 1000
    return SearchResponse(results=results, query_duration_ms=round(elapsed_ms, 2))
