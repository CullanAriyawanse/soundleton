"""CLI entry point for the sample indexer.

Usage:
    python -m sample_indexer index            # index all samples
    python -m sample_indexer index --dry-run  # count files without embedding
"""

import argparse
import sys
from pathlib import Path

from tqdm import tqdm

from .config import load_config
from .embedder import ClapEmbedder
from .scanner import SampleFile, scan_directory
from .store import ensure_collection, get_client, upsert_batch


def _collect_sources(config) -> list[tuple[str, str]]:
    """Return (path, source_label) pairs for all configured sample roots."""
    sources = [
        (config.ableton_factory_path, "factory"),
        (config.ableton_user_path, "user_library"),
    ]
    if config.plugin_ostirus_path:
        sources.append((config.plugin_ostirus_path, "plugin_ostirus"))
    if config.plugin_osirus_path:
        sources.append((config.plugin_osirus_path, "plugin_osirus"))
    return sources


def index_command(dry_run: bool = False) -> None:
    config = load_config()

    sources = _collect_sources(config)

    # --- Dry run: just count files ---
    if dry_run:
        total = 0
        for path, label in sources:
            root = Path(path)
            if not root.exists():
                print(f"[SKIP] {path!r} does not exist (volume not mounted?)")
                continue
            count = sum(1 for _ in scan_directory(root, label))
            print(f"[{label}] {path!r}: {count} audio files")
            total += count
        print(f"\nTotal: {total} audio files found")
        return

    # --- Full index run ---
    print("Connecting to Qdrant...")
    client = get_client(config.qdrant_host, config.qdrant_port)
    ensure_collection(client, config.qdrant_collection)
    print(f"Collection '{config.qdrant_collection}' ready.")

    print(f"Loading CLAP model from {config.clap_model_path!r} ...")
    embedder = ClapEmbedder(config.clap_model_path)
    print("CLAP model loaded.")

    # Collect all sample files first so we can show a progress bar
    all_samples: list[SampleFile] = []
    for root_path, label in sources:
        root = Path(root_path)
        if not root.exists():
            print(f"[SKIP] {root_path!r} does not exist (volume not mounted?)")
            continue
        for sample in scan_directory(root, label):
            all_samples.append(sample)

    print(f"Found {len(all_samples)} audio files. Starting embedding...")

    # Group into batches and embed
    paths = [str(s.path) for s in all_samples]
    meta = [
        {"source": s.source, "pack": s.pack, "category": s.category}
        for s in all_samples
    ]

    with tqdm(total=len(all_samples), unit="file", desc="Indexing") as progress:
        for batch_paths, batch_embeddings in embedder.embed_files_batched(
            paths, batch_size=config.embed_batch_size
        ):
            start = progress.n
            batch_meta = meta[start : start + len(batch_paths)]
            upsert_batch(
                client,
                config.qdrant_collection,
                batch_paths,
                batch_embeddings,
                batch_meta,
            )
            progress.update(len(batch_paths))

    print(f"\nDone. {len(all_samples)} samples indexed into '{config.qdrant_collection}'.")


def cli() -> None:
    parser = argparse.ArgumentParser(description="Soundleton sample indexer")
    subparsers = parser.add_subparsers(dest="command", required=True)

    index_parser = subparsers.add_parser("index", help="Index all audio samples")
    index_parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Count files without generating embeddings",
    )

    args = parser.parse_args()

    if args.command == "index":
        index_command(dry_run=args.dry_run)
    else:
        parser.print_help()
        sys.exit(1)


if __name__ == "__main__":
    cli()
