"""Tests for the CLAP embedder.

These tests mock the laion_clap module so they run without the model checkpoint
or GPU. The real embedder is validated by running the dry-run CLI command.
"""

from pathlib import Path
from unittest.mock import MagicMock, patch

import numpy as np
import pytest

from sample_indexer.embedder import ClapEmbedder


@pytest.fixture()
def mock_clap_module():
    """Patch laion_clap so tests don't require the actual model weights."""
    with patch("sample_indexer.embedder.laion_clap") as mock_clap:
        mock_model = MagicMock()
        mock_clap.CLAP_Module.return_value = mock_model
        # Simulate CLAP returning random 512-dim embeddings
        mock_model.get_audio_embedding_from_filelist.return_value = np.random.rand(
            2, 512
        ).astype(np.float32)
        yield mock_model


def test_embed_files_returns_correct_shape(mock_clap_module) -> None:
    embedder = ClapEmbedder("/fake/model.pt")
    result = embedder.embed_files(["/fake/a.wav", "/fake/b.wav"])
    assert result.shape == (2, 512)
    assert result.dtype == np.float32


def test_embed_files_batched_yields_all_files(mock_clap_module) -> None:
    # Return a fresh 1x512 array for each call
    mock_clap_module.get_audio_embedding_from_filelist.return_value = (
        np.random.rand(1, 512).astype(np.float32)
    )
    embedder = ClapEmbedder("/fake/model.pt")
    paths = [f"/fake/{i}.wav" for i in range(5)]
    batches = list(embedder.embed_files_batched(paths, batch_size=2))
    total_files = sum(len(b[0]) for b in batches)
    assert total_files == 5


def test_embed_files_batched_batch_size_respected(mock_clap_module) -> None:
    mock_clap_module.get_audio_embedding_from_filelist.return_value = (
        np.random.rand(3, 512).astype(np.float32)
    )
    embedder = ClapEmbedder("/fake/model.pt")
    paths = [f"/fake/{i}.wav" for i in range(7)]
    batches = list(embedder.embed_files_batched(paths, batch_size=3))
    # 7 files, batch_size=3 -> batches of [3, 3, 1]
    assert len(batches) == 3
