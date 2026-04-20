"""CLAP audio embedding wrapper for batch processing of sample files.

CLAP (Contrastive Language-Audio Pretraining) produces 512-dimensional vectors
for audio clips. These vectors can be compared with cosine similarity, so two
samples that sound alike will have vectors that point in the same direction.

The model also accepts text input, which means in the future you could type
"punchy kick drum" and find samples that match that description — all with the
same model.

Reference: https://github.com/LAION-AI/CLAP
"""

import os
import subprocess
import tempfile
from collections.abc import Generator
from pathlib import Path

import numpy as np

# laion_clap is the pip package name for LAION's CLAP implementation
import laion_clap


def _decode_via_ffmpeg(path: str) -> str | None:
    """Decode any audio file to a temp 48 kHz mono WAV using ffmpeg.

    Returns the temp file path on success, or None if ffmpeg fails.
    The caller is responsible for deleting the temp file.
    """
    tmp = tempfile.NamedTemporaryFile(suffix=".wav", delete=False)
    tmp.close()
    try:
        result = subprocess.run(
            ["ffmpeg", "-y", "-i", path, "-ar", "48000", "-ac", "1", tmp.name],
            capture_output=True,
            timeout=30,
        )
        if result.returncode == 0:
            return tmp.name
    except Exception:
        pass
    os.unlink(tmp.name)
    return None


class ClapEmbedder:
    """Wraps the CLAP model to produce audio embeddings in batches.

    Loading the model is expensive (several seconds + ~1 GB RAM), so create
    one instance and reuse it for the entire indexing run.
    """

    def __init__(self, model_path: str | Path) -> None:
        """Load the CLAP checkpoint from disk.

        Args:
            model_path: Path to the .pt checkpoint file.
                        Download from:
                        https://huggingface.co/lukewys/laion_clap/blob/main/
                        music_speech_audioset_epoch_15_esc_89.98.pt
        """
        self._model = laion_clap.CLAP_Module(enable_fusion=False, amodel="HTSAT-base")
        self._model.load_ckpt(str(model_path))
        self._model.eval()

    def embed_files(
        self, file_paths: list[str | Path]
    ) -> np.ndarray:
        """Produce a 2-D embedding matrix for a list of audio files.

        Each file is loaded, resampled to 48 kHz mono internally by CLAP, and
        encoded into a 512-dimensional vector.

        Args:
            file_paths: Paths to audio files. Must be non-empty.

        Returns:
            A float32 numpy array of shape (len(file_paths), 512).
        """
        str_paths = [str(p) for p in file_paths]
        embeddings = self._model.get_audio_embedding_from_filelist(
            x=str_paths, use_tensor=False
        )
        return embeddings.astype(np.float32)

    def _embed_single(self, path: str) -> np.ndarray | None:
        """Embed one file, falling back to ffmpeg decoding if librosa fails."""
        try:
            emb = self._model.get_audio_embedding_from_filelist(
                x=[path], use_tensor=False
            )
            return emb[0].astype(np.float32)
        except Exception:
            pass

        tmp_path = _decode_via_ffmpeg(path)
        if tmp_path is None:
            return None
        try:
            emb = self._model.get_audio_embedding_from_filelist(
                x=[tmp_path], use_tensor=False
            )
            return emb[0].astype(np.float32)
        except Exception:
            return None
        finally:
            os.unlink(tmp_path)

    def embed_files_batched(
        self, file_paths: list[str | Path], batch_size: int = 32
    ) -> Generator[tuple[list[str], np.ndarray], None, None]:
        """Yield (paths, embeddings) tuples in chunks of *batch_size*.

        Attempts the full batch first. If any file in the batch causes a
        failure, falls back to embedding files one-by-one so that bad files
        are skipped without losing the rest of the batch. Files that fail
        even after ffmpeg decoding are printed and skipped.

        Args:
            file_paths: All paths to embed.
            batch_size: Number of files per CLAP forward pass.

        Yields:
            (batch_paths, batch_embeddings) where batch_embeddings has shape
            (len(batch_paths), 512).
        """
        str_paths = [str(p) for p in file_paths]
        for i in range(0, len(str_paths), batch_size):
            batch = str_paths[i : i + batch_size]
            try:
                embeddings = self._model.get_audio_embedding_from_filelist(
                    x=batch, use_tensor=False
                )
                yield batch, embeddings.astype(np.float32)
            except Exception:
                # One file in the batch broke — retry individually
                valid_paths: list[str] = []
                valid_embeddings: list[np.ndarray] = []
                for path in batch:
                    emb = self._embed_single(path)
                    if emb is not None:
                        valid_paths.append(path)
                        valid_embeddings.append(emb)
                    else:
                        print(f"[SKIP] Unreadable file: {path}")
                if valid_paths:
                    yield valid_paths, np.stack(valid_embeddings)
