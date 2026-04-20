"""CLAP embedder for the sample-api service.

This is the same logic as in sample-indexer/embedder.py but for single-file
queries rather than batch indexing. Kept as a separate file so each service
can be built and deployed independently.
"""

from pathlib import Path

import laion_clap
import numpy as np


class QueryEmbedder:
    """Embeds a single query audio file using CLAP.

    The model is loaded once when the FastAPI app starts (via lifespan) and
    reused for every request, avoiding the expensive checkpoint load on each call.
    """

    def __init__(self, model_path: str | Path) -> None:
        self._model = laion_clap.CLAP_Module(enable_fusion=False, amodel="HTSAT-base")
        self._model.load_ckpt(str(model_path))
        self._model.eval()

    def embed_file(self, path: str | Path) -> np.ndarray:
        """Return a 512-dimensional float32 embedding for the given audio file.

        Args:
            path: Path to the temporary query audio file.

        Returns:
            A 1-D float32 numpy array of length 512.
        """
        embeddings = self._model.get_audio_embedding_from_filelist(
            x=[str(path)], use_tensor=False
        )
        return embeddings[0].astype(np.float32)

    def embed_text(self, text: str) -> np.ndarray:
        """Return a 512-dimensional embedding for a text description.

        This enables text-to-audio search: 'punchy kick drum' will return
        samples that sound like a punchy kick drum, using CLAP's shared
        embedding space.

        Args:
            text: A natural language description of the desired sound.

        Returns:
            A 1-D float32 numpy array of length 512.
        """
        embeddings = self._model.get_text_embedding([text], use_tensor=False)
        return embeddings[0].astype(np.float32)
