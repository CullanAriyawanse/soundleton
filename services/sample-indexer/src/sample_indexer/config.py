"""Configuration for the sample indexer, loaded from environment variables."""

import os
from dataclasses import dataclass, field


@dataclass
class IndexerConfig:
    """All runtime settings for the sample indexer.

    Values are read from environment variables so the same Docker image works
    in both Docker Compose (local dev) and Kubernetes without rebuilding.
    """

    # --- Ableton sample paths (mounted into the container as bind volumes) ---
    ableton_factory_path: str = field(
        default_factory=lambda: os.environ.get(
            "ABLETON_FACTORY_PATH", "/mnt/ableton/Factory Packs"
        )
    )
    ableton_user_path: str = field(
        default_factory=lambda: os.environ.get(
            "ABLETON_USER_PATH", "/mnt/ableton-user/User Library/Samples"
        )
    )

    # --- Plugin render paths (output of scripts/render_plugin_presets.py) ---
    plugin_ostirus_path: str = field(
        default_factory=lambda: os.environ.get("PLUGIN_OSTIRUS_PATH", "")
    )
    plugin_osirus_path: str = field(
        default_factory=lambda: os.environ.get("PLUGIN_OSIRUS_PATH", "")
    )

    # --- CLAP model ---
    clap_model_path: str = field(
        default_factory=lambda: os.environ.get(
            "CLAP_MODEL_PATH",
            "/models/music_speech_audioset_epoch_15_esc_89.98.pt",
        )
    )
    # Number of audio files to embed in a single CLAP forward pass.
    # 32 is a safe default for a machine with 8 GB RAM.
    embed_batch_size: int = field(
        default_factory=lambda: int(os.environ.get("EMBED_BATCH_SIZE", "32"))
    )

    # --- Qdrant ---
    qdrant_host: str = field(
        default_factory=lambda: os.environ.get("QDRANT_HOST", "localhost")
    )
    qdrant_port: int = field(
        default_factory=lambda: int(os.environ.get("QDRANT_PORT", "6333"))
    )
    qdrant_collection: str = field(
        default_factory=lambda: os.environ.get("QDRANT_COLLECTION", "samples")
    )
    # CLAP produces 512-dimensional embeddings
    embedding_dim: int = 512


def load_config() -> IndexerConfig:
    """Return an IndexerConfig populated from the current environment."""
    return IndexerConfig()
