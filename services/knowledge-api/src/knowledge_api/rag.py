"""RAG query engine — retrieves relevant knowledge chunks and generates an answer.

The pipeline:
  1. Embed the user's question using the local HuggingFace embedding model
  2. Retrieve the top-k most relevant chunks from Qdrant ("knowledge" collection)
  3. Pass the question + retrieved chunks to the LLM (Ollama / OpenAI / Anthropic)
  4. Return the generated answer plus the source chunks

LlamaIndex handles steps 1–3 through its VectorStoreIndex + query engine abstraction.
"""

from llama_index.core import PromptTemplate, VectorStoreIndex
from llama_index.core.storage import StorageContext
from llama_index.vector_stores.qdrant import QdrantVectorStore
from qdrant_client import QdrantClient

from .schemas import AskResponse, SourceChunk

# System prompt that keeps the LLM focused on Ableton production advice
_SYSTEM_PROMPT = PromptTemplate(
    "You are a helpful music production assistant specialised in Ableton Live 12.\n"
    "Answer the user's question using ONLY the context provided below.\n"
    "If the context does not contain enough information to answer, say so clearly.\n"
    "Give practical, step-by-step advice where possible.\n\n"
    "Context:\n"
    "---------------------\n"
    "{context_str}\n"
    "---------------------\n\n"
    "Question: {query_str}\n"
    "Answer:"
)


def build_query_engine(client: QdrantClient, collection: str, top_k: int = 4):
    """Construct a LlamaIndex query engine backed by Qdrant.

    This is called once at startup and stored on app.state so the index
    is not rebuilt on every request.

    Args:
        client: Connected Qdrant client.
        collection: Name of the knowledge collection.
        top_k: Number of chunks to retrieve per query.

    Returns:
        A LlamaIndex RetrieverQueryEngine ready to answer questions.
    """
    vector_store = QdrantVectorStore(client=client, collection_name=collection)
    storage_context = StorageContext.from_defaults(vector_store=vector_store)
    index = VectorStoreIndex.from_vector_store(
        vector_store=vector_store,
        storage_context=storage_context,
    )
    query_engine = index.as_query_engine(
        similarity_top_k=top_k,
        text_qa_template=_SYSTEM_PROMPT,
    )
    return query_engine


def ask(question: str, query_engine) -> AskResponse:
    """Answer a question using the RAG pipeline.

    Args:
        question: The user's natural language question.
        query_engine: A LlamaIndex query engine built by build_query_engine().

    Returns:
        An AskResponse with the generated answer and the retrieved source chunks.
    """
    response = query_engine.query(question)

    sources = [
        SourceChunk(
            text=node.get_content(),
            source=node.metadata.get("source", "seed"),
        )
        for node in response.source_nodes
    ]

    return AskResponse(answer=str(response), sources=sources)
