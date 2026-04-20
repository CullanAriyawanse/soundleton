# Ableton Factory Pack AIFF Codec Problem

## Summary

The sample-indexer can only index ~4,843 of the ~16,011 audio files found across the configured sample roots. The remaining ~11,168 files are in Ableton's proprietary compressed AIFF format and cannot be decoded by any standard tool.

## Root Cause

Ableton's Factory Pack samples use AIFF-C files with a proprietary codec tagged `able`. This is Ableton's own audio compression format. It is not a standard codec and is not supported by:

- **libsndfile** — `File contains data in an unimplemented format`
- **audioread / ffmpeg** — `unknown or unsupported codec tag: able`
- **librosa** — falls back to audioread, which also fails

Only Ableton Live itself can decode files with the `able` codec.

## How We Confirmed This

Tested ffmpeg directly inside the sample-indexer Docker container:

```bash
ffmpeg -i "/mnt/ableton/Factory Packs/Beat Tools/Samples/One-Shots/Bass/Synth Bass 5 Cooked.aif" /tmp/test.wav
```

Output:
```
[aiff @ ...] unknown or unsupported codec tag: able is not implemented.
[aiff @ ...] could not find COMM tag or invalid block_align value
Error opening input file: Invalid data found when processing input
```

## Current State

- **4,843 samples indexed** — standard WAV and uncompressed AIFF files from the Factory Packs and User Library
- **~11,168 skipped** — Ableton proprietary AIFF-C (`able` codec) files, all from Factory Packs
- The `samples` Qdrant collection is functional and search works against the 4,843 indexed samples

## Embedder Behaviour

`services/sample-indexer/src/sample_indexer/embedder.py` handles this gracefully:
- Attempts the full batch first
- On failure, retries files individually with an ffmpeg pre-decode fallback (`_decode_via_ffmpeg`)
- Files that fail both paths are printed as `[SKIP]` and skipped without crashing

## Potential Solutions (Not Yet Implemented)

1. **Export from Ableton** — drag Factory Pack samples into an Ableton project, bounce/export as standard WAV, save to User Library. Indexer will pick them up on next run. Labor intensive for thousands of files.

2. **Ableton CLI / Max for Live** — investigate whether Ableton exposes a batch export API via Max for Live or ALS scripting that could automate conversion.

3. **Third-party reverse engineering** — the `able` format may have been partially reverse-engineered. Worth checking whether any open-source tools have added support since this was written.

4. **Focus on User Library** — any samples the user adds to `C:/Users/Cullan/Documents/Ableton/User Library/Samples` in standard WAV/AIFF format will be indexed without issue. Encouraging a standard-format sample library avoids this problem entirely.
