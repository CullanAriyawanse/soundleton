"""Qdrant storage layer — creates the samples collection and upserts embeddings."""

import uuid
from typing import Any

from qdrant_client import QdrantClient
from qdrant_client.models import (
    Distance,
    PointStruct,
    VectorParams,
)

EMBEDDING_DIM = 512


def get_client(host: str, port: int) -> QdrantClient:
    """Return a connected Qdrant client."""
    return QdrantClient(host=host, port=port)


def ensure_collection(client: QdrantClient, collection: str) -> None:
    """Create the samples collection if it does not already exist.

    Using cosine distance means similarity scores are between -1 and 1, where
    1.0 is a perfect match. Qdrant normalises vectors automatically when using
    cosine distance.
    """
    existing = {c.name for c in client.get_collections().collections}
    if collection not in existing:
        client.create_collection(
            collection_name=collection,
            vectors_config=VectorParams(size=EMBEDDING_DIM, distance=Distance.COSINE),
        )


def upsert_batch(
    client: QdrantClient,
    collection: str,
    paths: list[str],
    embeddings: Any,  # np.ndarray shape (N, 512)
    metadata: list[dict[str, str]],
) -> None:
    """Upsert a batch of (path, embedding, metadata) triples into Qdrant.

    Each point gets a deterministic UUID derived from its file path so that
    re-indexing the same file overwrites the old entry rather than creating a
    duplicate.

    Args:
        client: Connected Qdrant client.
        collection: Target collection name.
        paths: File paths corresponding to each row in *embeddings*.
        embeddings: 2-D float32 array of shape (len(paths), 512).
        metadata: List of dicts with keys: source, pack, category.
    """
    points = [
        PointStruct(
            id=str(uuid.uuid5(uuid.NAMESPACE_URL, path)),
            vector=embeddings[i].tolist(),
            payload={"path": path, **metadata[i]},
        )
        for i, path in enumerate(paths)
    ]
    client.upsert(collection_name=collection, points=points)
