"""Human-in-the-loop knowledge injection.

When a user teaches the system something — e.g., 'Using EQ Eight with highs
at 0 dampens the sound' — this module stores it in the Qdrant knowledge
collection so it is retrieved in future /ask queries.
"""

from datetime import UTC, datetime

from llama_index.core import Document, VectorStoreIndex
from llama_index.core.storage import StorageContext
from llama_index.vector_stores.qdrant import QdrantVectorStore
from qdrant_client import QdrantClient


def teach(
    statement: str,
    client: QdrantClient,
    collection: str,
) -> None:
    """Embed *statement* and insert it into the knowledge collection.

    The statement is wrapped in a LlamaIndex Document so it passes through the
    same chunking and embedding pipeline as the seeded knowledge, making it
    available immediately for future /ask queries.

    Args:
        statement: The natural language fact provided by the user.
        client: Connected Qdrant client.
        collection: Name of the knowledge collection in Qdrant.
    """
    vector_store = QdrantVectorStore(client=client, collection_name=collection)
    storage_context = StorageContext.from_defaults(vector_store=vector_store)

    doc = Document(
        text=statement,
        metadata={
            "source": "user",
            "taught_at": datetime.now(UTC).isoformat(),
        },
    )

    # VectorStoreIndex.from_documents embeds the document and upserts it.
    # Using storage_context=storage_context targets the existing Qdrant collection
    # rather than creating a new in-memory index.
    VectorStoreIndex.from_documents(
        [doc],
        storage_context=storage_context,
        show_progress=False,
    )
