"""Shared audio loading utilities used by both the indexer and sample-api."""

from pathlib import Path

import librosa
import numpy as np

# CLAP requires audio at 48 kHz mono
CLAP_SAMPLE_RATE = 48_000

# Supported audio file extensions
AUDIO_EXTENSIONS = frozenset({".wav", ".aif", ".aiff", ".mp3", ".flac", ".ogg"})


def load_audio_mono_48k(path: str | Path) -> np.ndarray:
    """Load an audio file and return a 48 kHz mono float32 waveform.

    CLAP expects 48 kHz mono input. This function handles any sample rate or
    channel count by resampling and downmixing automatically.

    Args:
        path: Absolute path to the audio file.

    Returns:
        A 1-D float32 numpy array at 48 kHz.

    Raises:
        FileNotFoundError: If the file does not exist.
        Exception: If librosa cannot decode the file.
    """
    path = Path(path)
    if not path.exists():
        raise FileNotFoundError(f"Audio file not found: {path}")

    # librosa.load returns (waveform, sample_rate).
    # sr=CLAP_SAMPLE_RATE triggers resampling to 48 kHz.
    # mono=True downmixes stereo / multi-channel to mono.
    waveform, _ = librosa.load(str(path), sr=CLAP_SAMPLE_RATE, mono=True)
    return waveform.astype(np.float32)


def is_audio_file(path: str | Path) -> bool:
    """Return True if the path has a recognised audio file extension."""
    return Path(path).suffix.lower() in AUDIO_EXTENSIONS
