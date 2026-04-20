"""Tests for the knowledge API endpoints."""

from unittest.mock import MagicMock, patch

import pytest
from fastapi.testclient import TestClient


@pytest.fixture()
def mock_app():
    """TestClient with mocked LlamaIndex and Qdrant."""
    with (
        patch("knowledge_api.llm_config.HuggingFaceEmbedding"),
        patch("knowledge_api.llm_config.Settings"),
        patch("knowledge_api.rag.QdrantVectorStore"),
        patch("knowledge_api.rag.VectorStoreIndex") as mock_index_cls,
        patch("knowledge_api.main.QdrantClient"),
    ):
        # Mock the query engine
        mock_engine = MagicMock()
        mock_response = MagicMock()
        mock_response.__str__ = lambda self: "Use EQ Eight and reduce the high shelf by 6dB to dampen the sound."
        mock_response.source_nodes = [
            MagicMock(
                get_content=lambda: "EQ Eight: set high shelf to negative gain to reduce brightness.",
                metadata={"source": "seed"},
            )
        ]
        mock_engine.query.return_value = mock_response

        mock_index = MagicMock()
        mock_index.as_query_engine.return_value = mock_engine
        mock_index_cls.from_vector_store.return_value = mock_index

        from knowledge_api.main import app
        client = TestClient(app)
        yield client, mock_engine


def test_ask_returns_answer(mock_app) -> None:
    client, _ = mock_app
    response = client.post("/ask", json={"question": "How do I dampen a sample?"})
    assert response.status_code == 200
    data = response.json()
    assert "answer" in data
    assert len(data["answer"]) > 0


def test_ask_returns_sources(mock_app) -> None:
    client, _ = mock_app
    response = client.post("/ask", json={"question": "What is EQ Eight?"})
    data = response.json()
    assert "sources" in data
    assert isinstance(data["sources"], list)


def test_teach_stores_knowledge(mock_app) -> None:
    with patch("knowledge_api.router.teach") as mock_teach:
        client, _ = mock_app
        response = client.post(
            "/teach",
            json={"statement": "Using EQ Eight with highs at 0 significantly dampens the sound."},
        )
        assert response.status_code == 200
        assert response.json()["stored"] is True
        mock_teach.assert_called_once()


def test_health_endpoint(mock_app) -> None:
    client, _ = mock_app
    response = client.get("/health")
    assert response.status_code == 200
