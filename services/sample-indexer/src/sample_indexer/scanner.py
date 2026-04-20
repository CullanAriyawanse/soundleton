"""Filesystem scanner that discovers audio sample files under Ableton directories."""

from collections.abc import Generator
from dataclasses import dataclass
from pathlib import Path

from soundleton_core.audio_utils import AUDIO_EXTENSIONS


@dataclass
class SampleFile:
    """Represents a single discovered sample file and its metadata."""

    path: Path
    # Which root directory this file came from (factory, user_library, etc.)
    source: str
    # The top-level pack / folder name directly under the root path
    pack: str
    # Relative path from the pack root (used as a human-readable category)
    category: str


def scan_directory(root: str | Path, source_label: str) -> Generator[SampleFile, None, None]:
    """Yield SampleFile objects for every audio file found under *root*.

    The scan is recursive and case-insensitive on file extensions, so both
    '.WAV' and '.wav' are matched. Directory names are preserved as-is, which
    handles the OsTIrus / OSirus capitalisation inconsistency in Ableton's user
    library automatically.

    Args:
        root: The top-level directory to walk (e.g. '/mnt/ableton/Factory Packs').
        source_label: A short string identifying the origin of these samples
                      (e.g. 'factory', 'user_library').

    Yields:
        SampleFile instances for each discovered audio file.
    """
    root = Path(root)
    if not root.exists():
        # Non-fatal — the directory may not be mounted (e.g. running locally
        # without the plugin library volume).
        return

    for file_path in root.rglob("*"):
        if not file_path.is_file():
            continue
        if file_path.suffix.lower() not in AUDIO_EXTENSIONS:
            continue

        # Derive the pack name from the first directory component under root
        try:
            relative = file_path.relative_to(root)
        except ValueError:
            continue

        parts = relative.parts
        pack = parts[0] if len(parts) > 1 else root.name
        # category is the path from the pack root down to (not including) the file
        category = str(Path(*parts[1:-1])) if len(parts) > 2 else ""

        yield SampleFile(
            path=file_path,
            source=source_label,
            pack=pack,
            category=category,
        )


def count_samples(root: str | Path) -> int:
    """Return the number of audio files under *root* without loading them."""
    return sum(1 for _ in scan_directory(root, source_label=""))
