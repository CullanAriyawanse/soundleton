"""Core search logic: embed a query file and retrieve nearest neighbours from Qdrant."""

import os
from pathlib import Path

import numpy as np
from qdrant_client import QdrantClient

from .embedder import QueryEmbedder
from .schemas import SampleResult


def search_similar(
    query_path: str | Path,
    embedder: QueryEmbedder,
    client: QdrantClient,
    collection: str,
    top_k: int = 20,
    score_threshold: float = 0.4,
) -> list[SampleResult]:
    """Find the top-k most similar samples to the query audio file.

    Args:
        query_path: Temporary path of the uploaded query audio file.
        embedder: A loaded QueryEmbedder instance.
        client: Connected Qdrant client.
        collection: Name of the Qdrant collection to search.
        top_k: Maximum number of results to return.
        score_threshold: Minimum cosine similarity score. Results below this
                         threshold are excluded (range: 0.0 – 1.0).

    Returns:
        A list of SampleResult objects sorted by score descending.
    """
    query_vector: np.ndarray = embedder.embed_file(query_path)

    hits = client.search(
        collection_name=collection,
        query_vector=query_vector.tolist(),
        limit=top_k,
        score_threshold=score_threshold,
        with_payload=True,
    )

    return [
        SampleResult(
            path=hit.payload.get("path", ""),
            score=round(hit.score, 4),
            pack=hit.payload.get("pack", ""),
            category=hit.payload.get("category", ""),
            source=hit.payload.get("source", ""),
        )
        for hit in hits
    ]
