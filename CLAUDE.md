# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Commands

### Python services (sample-indexer, sample-api, knowledge-api)

```bash
# Lint (all services)
ruff check services/sample-api/src
ruff format --check services/sample-api/src

# Tests
pytest services/sample-api/tests -v
pytest services/sample-indexer/tests -v
pytest services/knowledge-api/tests -v

# Run a single test
pytest services/sample-indexer/tests/test_scanner.py::test_scan_finds_wav_files -v
```

All Python services share the same Ruff config: line-length=88, target-version=py311, rules E/F/I/UP/B.

### C# desktop UI

```bash
dotnet build services/desktop-ui/SoundletonApp.sln --configuration Release
dotnet test services/desktop-ui/SoundletonApp.sln --no-build --configuration Release
```

### Docker / infrastructure

```bash
# Start core services (Qdrant, Ollama, sample-api, knowledge-api)
docker compose -f infra/docker-compose.yml up -d

# Rebuild a single service after code changes
docker compose -f infra/docker-compose.yml build sample-api
docker compose -f infra/docker-compose.yml up -d sample-api

# Sample indexer (batch job, runs once then exits)
docker compose -f infra/docker-compose.yml --profile indexer run --rm sample-indexer sample-indexer index --dry-run
docker compose -f infra/docker-compose.yml --profile indexer run --rm sample-indexer sample-indexer index
```

> **Important**: `docker compose run <service> <args>` replaces the entire CMD. Always pass the full console script name — e.g. `sample-indexer index`, not just `index`.

## Architecture

### Services overview

| Port | Service | Role |
|------|---------|------|
| 8000 | sample-api | Upload audio → get ranked similar samples |
| 8001 | knowledge-api | RAG Q&A (`/ask`) + knowledge injection (`/teach`) |
| 6333 | Qdrant | Vector DB with two collections: `samples` and `knowledge` |
| 11434 | Ollama | Local LLM (llama3.2:3b by default) |

### Sample search pipeline

```
User drops audio file (desktop-ui)
  → SampleApiClient.SearchAsync (multipart POST /search)
    → sample-api: QueryEmbedder.embed_file (CLAP → 512-dim vector)
      → Qdrant samples collection search
        → List<SampleResult> returned ranked by cosine similarity
```

### Knowledge RAG pipeline

```
User types question (desktop-ui)
  → KnowledgeApiClient.AskAsync (POST /ask)
    → knowledge-api: HuggingFace BAAI/bge-small-en-v1.5 embedding
      → Qdrant knowledge collection (top_k chunks)
        → LLM (Ollama/OpenAI/Anthropic) with context
          → answer + source chunks
```

### Sample indexer

The indexer is a one-shot Docker batch job (not a long-running service). It:
1. Scans four source roots: Ableton Factory Packs, User Library, OsTIrus renders, Osirus renders
2. Embeds each audio file with CLAP in batches of 32
3. Upserts to the Qdrant `samples` collection using `uuid5(path)` as a deterministic ID (re-indexing is idempotent)

Batch failure handling: if a batch fails, it retries files individually, then tries an ffmpeg pre-decode fallback. Files that fail both paths are printed as `[SKIP]` — this is how Ableton's proprietary `able`-codec AIFF files are handled (see `docs/ableton-aiff-codec-problem.md`).

### Desktop UI (C# WPF, MVVM)

`App.xaml.cs` wires DI: two typed `HttpClient` instances (ports 8000 and 8001) are injected into `SampleApiClient` and `KnowledgeApiClient`. ViewModels receive these clients. Code-behind files (`*.xaml.cs`) must contain only UI event wiring — no business logic.

### Key constraints

**Qdrant version pinning**: `qdrant-client` in sample-api is pinned to `<1.10.0` because the Qdrant server runs `v1.9.2`. Client 1.10+ removed the `search()` method and requires server ≥1.10.0. Do not upgrade either without upgrading both together.

**CLAP audio format**: All audio must be resampled to 48 kHz mono before being passed to CLAP. `shared/python/soundleton-core/src/soundleton_core/audio_utils.py` provides `load_audio_mono_48k()` and the `CLAP_SAMPLE_RATE = 48_000` constant.

**LLM provider**: Controlled by the `LLM_PROVIDER` env var in knowledge-api (`ollama` | `openai` | `anthropic`). Never hardcode provider names — always read from config.

**Secrets**: `HF_TOKEN` must live in a `.env` file in the repo root (gitignored). The compose file reads it as `${HF_TOKEN:-}`. Never hardcode tokens in `docker-compose.yml`.
