"""Tests for the sample search endpoint."""

from unittest.mock import MagicMock, patch

import numpy as np
import pytest
from fastapi.testclient import TestClient
from qdrant_client.models import ScoredPoint


@pytest.fixture()
def mock_app():
    """Create a TestClient with mocked CLAP and Qdrant dependencies."""
    with (
        patch("sample_api.embedder.laion_clap") as mock_clap,
        patch("sample_api.main.QdrantClient") as mock_qdrant_cls,
    ):
        # CLAP returns a fake 512-dim embedding
        mock_model = MagicMock()
        mock_clap.CLAP_Module.return_value = mock_model
        mock_model.get_audio_embedding_from_filelist.return_value = np.random.rand(
            1, 512
        ).astype(np.float32)

        # Qdrant returns two fake hits
        mock_client = MagicMock()
        mock_qdrant_cls.return_value = mock_client
        mock_client.search.return_value = [
            ScoredPoint(
                id="abc",
                version=0,
                score=0.92,
                payload={
                    "path": "/mnt/ableton/Factory Packs/Beat Tools/kick.wav",
                    "pack": "Beat Tools",
                    "category": "One-Shots",
                    "source": "factory",
                },
                vector=None,
            ),
            ScoredPoint(
                id="def",
                version=0,
                score=0.81,
                payload={
                    "path": "/mnt/ableton-user/User Library/Samples/kick2.wav",
                    "pack": "User Library",
                    "category": "",
                    "source": "user_library",
                },
                vector=None,
            ),
        ]

        from sample_api.main import app
        client = TestClient(app)
        yield client


def test_search_returns_results(mock_app, tmp_path) -> None:
    fake_audio = tmp_path / "test.wav"
    fake_audio.write_bytes(b"RIFF" + b"\x00" * 100)  # minimal fake WAV header

    with open(fake_audio, "rb") as f:
        response = mock_app.post("/search", files={"file": ("test.wav", f, "audio/wav")})

    assert response.status_code == 200
    data = response.json()
    assert len(data["results"]) == 2
    assert data["results"][0]["score"] == 0.92
    assert data["results"][0]["pack"] == "Beat Tools"


def test_health_endpoint(mock_app) -> None:
    response = mock_app.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}
