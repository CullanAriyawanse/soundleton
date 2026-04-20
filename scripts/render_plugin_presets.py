#!/usr/bin/env python3
"""render_plugin_presets.py — Render VST3 plugin presets to WAV files.

Cycles through every (bank, program) combination for a configured plugin,
renders a short audio clip for each, and saves the result as a WAV file.
Silent presets and exact audio duplicates are skipped automatically.
The output folder can then be pointed at by the sample-indexer to embed
and upsert the renders into Qdrant.

Supported plugins (configured in PLUGIN_CONFIGS below):
  - OsTIrus  (Access Virus TI emulation, 6912 factory presets across banks 0–53)
  - Osirus   (Access Virus classic emulation, 128 presets on bank 0)

Usage:
    # Render all OsTIrus presets (banks 0–53)
    python scripts/render_plugin_presets.py --plugin OsTIrus

    # Render only a specific bank group
    python scripts/render_plugin_presets.py --plugin OsTIrus --banks ti_rom

    # Render Osirus
    python scripts/render_plugin_presets.py --plugin Osirus

    # Dry run — count presets without rendering
    python scripts/render_plugin_presets.py --plugin OsTIrus --dry-run

Output layout:
    D:/soundleton-renders/<PluginName>/bank_<NNN>_pc_<NNN>.wav
    D:/soundleton-renders/<PluginName>/manifest.csv

Each WAV is stereo 44100 Hz 32-bit float, RENDER_SEC seconds long.
Duplicates are detected by MD5 hash of the audio data and skipped.
"""

import argparse
import csv
import hashlib
import time
from dataclasses import dataclass
from pathlib import Path

import mido
import numpy as np
import soundfile as sf
from pedalboard import load_plugin

# ---------------------------------------------------------------------------
# Render settings
# ---------------------------------------------------------------------------
SAMPLE_RATE   = 44100
RENDER_SEC    = 4          # seconds per preset — long enough to capture slow attacks
NOTE          = 60         # middle C
VELOCITY      = 100
RMS_THRESHOLD = 1e-5       # presets below this RMS are considered silent and skipped

# ---------------------------------------------------------------------------
# Plugin configurations
# ---------------------------------------------------------------------------
@dataclass
class BankRange:
    """A named group of MIDI banks to render."""
    name: str
    banks: list[int]   # MIDI bank select (CC32) values


@dataclass
class PluginConfig:
    """All render settings for one plugin."""
    name: str
    vst3_path: str
    bank_groups: dict[str, BankRange]   # key used with --banks flag
    default_groups: list[str]           # which groups to render by default
    notes: str = ""


PLUGIN_CONFIGS: dict[str, PluginConfig] = {
    "OsTIrus": PluginConfig(
        name="OsTIrus",
        vst3_path=(
            "D:/Program Files/Common Files/VST3"
            "/OsTIrus.vst3/Contents/x86_64-win/OsTIrus.vst3"
        ),
        bank_groups={
            # Banks 0–1: RAM A & B — user-writable, may contain user presets
            "ram": BankRange(
                name="RAM Banks A–B (Banks 0–1)",
                banks=list(range(0, 2)),
            ),
            # Banks 2–17: TI ROM A–P
            "ti_rom": BankRange(
                name="TI ROM (Banks 2–17)",
                banks=list(range(2, 18)),
            ),
            # Banks 18–45: additional factory ROM banks
            "factory_rom": BankRange(
                name="Factory ROM (Banks 18–45)",
                banks=list(range(18, 46)),
            ),
            # Banks 46–53: Snow ROM A–H
            "snow_rom": BankRange(
                name="Snow ROM (Banks 46–53)",
                banks=list(range(46, 54)),
            ),
        },
        default_groups=["ram", "ti_rom", "factory_rom", "snow_rom"],
        notes=(
            "All 54 banks (0–53) included. RAM banks contain user presets. "
            "Silent init patches and exact audio duplicates are skipped automatically."
        ),
    ),
    "Osirus": PluginConfig(
        name="Osirus",
        vst3_path=(
            "D:/Program Files/Common Files/VST3"
            "/Osirus.vst3/Contents/x86_64-win/Osirus.vst3"
        ),
        bank_groups={
            "default": BankRange(
                name="Default bank (Bank 0)",
                banks=[0],
            ),
        },
        default_groups=["default"],
        notes="Osirus responds to PC 0–127 on bank 0.",
    ),
}

OUTPUT_ROOT = Path("D:/soundleton-renders")


# ---------------------------------------------------------------------------
# Core render function
# ---------------------------------------------------------------------------

def render_preset(plugin, bank: int, pc: int) -> np.ndarray:
    """Render one preset and return the stereo audio array."""
    midi = [
        mido.Message("control_change", control=0,  value=0,    time=0),
        mido.Message("control_change", control=32, value=bank, time=0),
        mido.Message("program_change", program=pc,             time=0),
        mido.Message("note_on",  note=NOTE, velocity=VELOCITY, time=0),
        mido.Message("note_off", note=NOTE, velocity=0,
                     time=int(SAMPLE_RATE * RENDER_SEC * 0.9)),
    ]
    return plugin(midi, float(RENDER_SEC), SAMPLE_RATE)


def audio_hash(audio: np.ndarray) -> str:
    """Return an MD5 hex digest of the audio data for duplicate detection."""
    return hashlib.md5(audio.tobytes()).hexdigest()


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------

def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Render VST3 plugin presets to WAV files for CLAP indexing."
    )
    parser.add_argument(
        "--plugin",
        required=True,
        choices=list(PLUGIN_CONFIGS.keys()),
        help="Which plugin to render.",
    )
    parser.add_argument(
        "--banks",
        default=None,
        help=(
            "Which bank group(s) to render, comma-separated "
            "(e.g. 'ti_rom,snow_rom'). Defaults to all groups for the plugin."
        ),
    )
    parser.add_argument(
        "--output-dir",
        default=None,
        help=(
            "Output directory for WAV files. "
            "Defaults to D:/soundleton-renders/<PluginName>/."
        ),
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Count presets to render without loading the plugin or writing files.",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    config = PLUGIN_CONFIGS[args.plugin]

    # Resolve which bank groups to render
    if args.banks:
        group_keys = [k.strip() for k in args.banks.split(",")]
        for k in group_keys:
            if k not in config.bank_groups:
                print(f"ERROR: unknown bank group '{k}'. "
                      f"Valid options: {list(config.bank_groups.keys())}")
                return
    else:
        group_keys = config.default_groups

    selected_groups = [config.bank_groups[k] for k in group_keys]
    all_combos = [
        (bank, pc)
        for group in selected_groups
        for bank in group.banks
        for pc in range(128)
    ]

    output_dir = Path(args.output_dir) if args.output_dir else OUTPUT_ROOT / config.name
    manifest_path = output_dir / "manifest.csv"

    print(f"Plugin     : {config.name}")
    print(f"VST3 path  : {config.vst3_path}")
    print(f"Bank groups: {', '.join(g.name for g in selected_groups)}")
    print(f"Total slots: {len(all_combos)} (bank × program combinations)")
    print(f"Output dir : {output_dir}")
    if config.notes:
        print(f"Notes      : {config.notes}")
    print()

    if args.dry_run:
        print("Dry run — exiting without rendering.")
        return

    # Load plugin
    print(f"Loading {config.name} (this may take ~60 seconds)...")
    t0 = time.time()
    plugin = load_plugin(config.vst3_path)
    print(f"Loaded in {time.time() - t0:.1f}s — {len(plugin.parameters)} parameters\n")

    output_dir.mkdir(parents=True, exist_ok=True)

    rendered  = 0
    silent    = 0
    duplicate = 0
    errors    = 0
    seen_hashes: dict[str, str] = {}   # hash → first wav_path that produced it

    # Load existing hashes from a previous run so resume doesn't re-index duplicates
    existing_hashes: set[str] = set()
    if manifest_path.exists():
        with open(manifest_path, newline="") as f:
            for row in csv.DictReader(f):
                if row.get("md5") and row["md5"] not in ("", "N/A"):
                    existing_hashes.add(row["md5"])
        print(f"Resuming — loaded {len(existing_hashes)} hashes from existing manifest.\n")

    seen_hashes_all = dict.fromkeys(existing_hashes, "previous_run")

    # Open manifest in append mode so resume works correctly
    manifest_mode = "a" if manifest_path.exists() else "w"
    with open(manifest_path, manifest_mode, newline="") as csvfile:
        writer = csv.writer(csvfile)
        if manifest_mode == "w":
            writer.writerow(["bank", "pc", "rms", "md5", "status", "wav_path"])

        for i, (bank, pc) in enumerate(all_combos, 1):
            filename = f"bank_{bank:03d}_pc_{pc:03d}.wav"
            wav_path = output_dir / filename

            # Skip if already rendered in a previous run
            if wav_path.exists():
                rendered += 1
                continue

            try:
                audio = render_preset(plugin, bank, pc)
                rms   = float(np.sqrt(np.mean(audio ** 2)))
                h     = audio_hash(audio)

                if rms < RMS_THRESHOLD:
                    silent += 1
                    writer.writerow([bank, pc, f"{rms:.8f}", h, "SILENT_SKIPPED", ""])
                    status = "silent"

                elif h in seen_hashes_all:
                    duplicate += 1
                    first = seen_hashes_all[h]
                    writer.writerow([bank, pc, f"{rms:.8f}", h, "DUPLICATE_SKIPPED", first])
                    status = f"dup of {first}"

                else:
                    # New unique preset — save it
                    sf.write(str(wav_path), audio.T, SAMPLE_RATE, subtype="FLOAT")
                    seen_hashes_all[h] = str(wav_path)
                    rendered += 1
                    writer.writerow([bank, pc, f"{rms:.8f}", h, "OK", str(wav_path)])
                    status = "ok"

            except Exception as e:
                errors += 1
                writer.writerow([bank, pc, "N/A", "N/A", "ERROR", str(e)])
                status = f"ERROR: {e}"

            if i % 50 == 0 or i <= 5:
                pct = 100 * i / len(all_combos)
                print(
                    f"  [{i:>5}/{len(all_combos)}  {pct:5.1f}%]  "
                    f"bank={bank:>2} pc={pc:>3}  "
                    f"rendered={rendered} silent={silent} dup={duplicate}  "
                    f"last={status}"
                )

    print(f"\nDone.")
    print(f"  Rendered  : {rendered} WAV files -> {output_dir}")
    print(f"  Silent    : {silent} presets skipped (below RMS threshold)")
    print(f"  Duplicates: {duplicate} presets skipped (identical audio hash)")
    print(f"  Errors    : {errors}")
    print(f"  Manifest  : {manifest_path}")
    print()
    print("Next step: add the output directory to the sample-indexer config")
    print(f"  Set PLUGIN_RENDERS_PATH={output_dir} and re-run the indexer.")


if __name__ == "__main__":
    main()
