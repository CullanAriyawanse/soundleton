"""Tests for the sample directory scanner."""

import os
import tempfile
from pathlib import Path

import pytest

from sample_indexer.scanner import SampleFile, scan_directory


def _make_tree(tmp_path: Path, files: list[str]) -> None:
    """Create a directory tree of empty files under tmp_path."""
    for rel in files:
        full = tmp_path / rel
        full.parent.mkdir(parents=True, exist_ok=True)
        full.touch()


def test_scan_finds_wav_files(tmp_path: Path) -> None:
    _make_tree(tmp_path, [
        "Beat Tools/One-Shots/kick.wav",
        "Beat Tools/Loops/loop.aif",
        "Synth Essentials/Leads/lead.wav",
    ])
    results = list(scan_directory(tmp_path, "factory"))
    assert len(results) == 3
    paths = {r.path.name for r in results}
    assert paths == {"kick.wav", "loop.aif", "lead.wav"}


def test_scan_ignores_non_audio(tmp_path: Path) -> None:
    _make_tree(tmp_path, [
        "Pack/sample.wav",
        "Pack/readme.txt",
        "Pack/image.png",
    ])
    results = list(scan_directory(tmp_path, "factory"))
    assert len(results) == 1
    assert results[0].path.name == "sample.wav"


def test_scan_sets_source_label(tmp_path: Path) -> None:
    _make_tree(tmp_path, ["Pack/sample.wav"])
    results = list(scan_directory(tmp_path, "user_library"))
    assert results[0].source == "user_library"


def test_scan_extracts_pack_name(tmp_path: Path) -> None:
    _make_tree(tmp_path, ["Beat Tools/One-Shots/kick.wav"])
    results = list(scan_directory(tmp_path, "factory"))
    assert results[0].pack == "Beat Tools"


def test_scan_returns_empty_for_missing_directory() -> None:
    results = list(scan_directory("/nonexistent/path", "factory"))
    assert results == []


def test_scan_handles_mixed_case_extensions(tmp_path: Path) -> None:
    _make_tree(tmp_path, [
        "Pack/sample.WAV",
        "Pack/clip.AIF",
        "Pack/sound.Wav",
    ])
    results = list(scan_directory(tmp_path, "factory"))
    assert len(results) == 3
