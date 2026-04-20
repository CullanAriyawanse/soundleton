"""FastAPI router for /ask and /teach endpoints."""

from fastapi import APIRouter, HTTPException

from .learner import teach
from .schemas import AskRequest, AskResponse, TeachRequest, TeachResponse
from .rag import ask

router = APIRouter()


def _get_query_engine():
    from .main import app
    return app.state.query_engine


def _get_qdrant():
    from .main import app
    return app.state.qdrant_client


def _get_collection():
    from .main import app
    return app.state.knowledge_collection


@router.post("/ask", response_model=AskResponse)
def ask_question(request: AskRequest) -> AskResponse:
    """Ask a question about Ableton effects and receive a RAG-grounded answer.

    The system retrieves relevant knowledge chunks from the database, then uses
    the configured LLM (Ollama / OpenAI / Anthropic) to generate an answer.

    Example question: "I want to dampen the sound of this sample, what effects should I use?"
    """
    query_engine = _get_query_engine()
    try:
        return ask(request.question, query_engine)
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc


@router.post("/teach", response_model=TeachResponse)
def teach_knowledge(request: TeachRequest) -> TeachResponse:
    """Inject a new knowledge statement into the system.

    The statement is embedded and stored in Qdrant immediately. It will be
    retrieved in future /ask queries as relevant context.

    Example statement: "Using EQ Eight and setting highs and mediums to 0 will
    significantly dampen the sound of a sample."
    """
    qdrant = _get_qdrant()
    collection = _get_collection()
    try:
        teach(request.statement, qdrant, collection)
        return TeachResponse(stored=True, message="Knowledge stored successfully.")
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc
