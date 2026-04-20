# Soundleton Architecture

## System Diagram

```mermaid
graph TB
    subgraph UserLayer["User Layer"]
        USER["Ableton Producer\n(Windows 10)"]
        FILES["Audio Sample Files\nD:/Ableton Factory Packs\nC:/Users/Cullan/Documents/Ableton\n~11,000 files"]
    end

    subgraph UI["Desktop UI — C# WPF / .NET 8"]
        SSV["Sample Search Tab\ndrag-drop audio file"]
        KV["Q&A Tab\ntype question"]
        TV["Teach Tab\ntype statement"]
        SAC["SampleApiClient\nHTTP → :8000"]
        KAC["KnowledgeApiClient\nHTTP → :8001"]
    end

    subgraph APIs["Backend APIs — Python / FastAPI (Docker)"]
        SAPI["sample-api  :8000\nPOST /search\nGET /health"]
        KAPI["knowledge-api  :8001\nPOST /ask\nPOST /teach\nGET /health"]
    end

    subgraph MLModels["ML Models"]
        CLAP["CLAP  laion-clap\n512-dim audio embeddings\n~400 MB checkpoint"]
        BGE["BAAI/bge-small-en-v1.5\n384-dim text embeddings\nHuggingFace local"]
    end

    subgraph VectorDB["Qdrant Vector Database (Docker) — :6333 REST / :6334 gRPC"]
        QSAMPLES["Collection: samples\n512-dim · Cosine\n~11,000 vectors\npath, pack, category, source"]
        QKNOWLEDGE["Collection: knowledge\n384-dim · Cosine\n512-token chunks, 50-token overlap\ntext, source"]
    end

    subgraph LLMLayer["LLM Layer"]
        OLLAMA["Ollama  :11434\nllama3.2:3b\nlocal CPU (default)"]
        OPENAI["OpenAI API\noptional cloud"]
        ANTHROPIC["Anthropic API\noptional cloud"]
    end

    subgraph Batch["Batch Jobs (Docker, on-demand)"]
        INDEXER["sample-indexer\nscan → librosa resample\nCLAP embed batch=32\nupsert to Qdrant"]
        SEED["scripts/seed_knowledge.py\n~30 Ableton effect docs\nPOST /teach for each"]
    end

    subgraph FutureWork["Future Work"]
        SCRAPER["scraper — Playwright\nSplice.com online search\nnot yet implemented"]
    end

    %% User interactions
    USER -->|"drag audio file"| SSV
    USER -->|"type question"| KV
    USER -->|"type statement"| TV
    FILES -->|"volume mount"| INDEXER

    %% UI wiring
    SSV --> SAC
    KV --> KAC
    TV --> KAC
    SAC -->|"multipart/form-data"| SAPI
    KAC -->|"JSON"| KAPI

    %% sample-api flow
    SAPI -->|"embed query"| CLAP
    CLAP -->|"512-dim vector"| SAPI
    SAPI -->|"cosine search top_k=20 threshold=0.4"| QSAMPLES
    QSAMPLES -->|"ranked file paths + scores"| SAPI

    %% knowledge-api /ask flow
    KAPI -->|"embed question"| BGE
    BGE -->|"384-dim vector"| KAPI
    KAPI -->|"cosine search top_k=4"| QKNOWLEDGE
    QKNOWLEDGE -->|"context chunks + sources"| KAPI
    KAPI -->|"question + context prompt"| OLLAMA
    OLLAMA -->|"generated answer"| KAPI
    KAPI -.->|"optional"| OPENAI
    KAPI -.->|"optional"| ANTHROPIC

    %% knowledge-api /teach flow
    KAPI -->|"embed + chunk"| BGE
    KAPI -->|"upsert chunks"| QKNOWLEDGE

    %% Indexer flow
    INDEXER -->|"batch embed"| CLAP
    CLAP -->|"512-dim vectors"| INDEXER
    INDEXER -->|"upsert PointStructs via gRPC"| QSAMPLES

    %% Seed flow
    SEED -->|"POST /teach"| KAPI
```

## Key Data Flows

| Flow | Path |
|---|---|
| **Sample Search** | Drag audio → WPF → `POST /search` → CLAP embed → Qdrant cosine search → ranked file paths |
| **Ask Q&A** | Type question → WPF → `POST /ask` → BGE embed → Qdrant RAG top-4 → Ollama LLM → answer + sources |
| **Teach** | Type statement → WPF → `POST /teach` → BGE embed → chunked upsert → Qdrant knowledge |
| **Sample Indexing** | Audio files → sample-indexer → CLAP batch embed → Qdrant samples (one-time setup) |

## Port Map

| Service | Port | Protocol |
|---|---|---|
| sample-api | 8000 | HTTP |
| knowledge-api | 8001 | HTTP |
| Qdrant REST + Dashboard | 6333 | HTTP |
| Qdrant gRPC | 6334 | gRPC |
| Ollama | 11434 | HTTP |

## Overview

## Services

### sample-indexer (Python, batch job)

Scans the Ableton sample library and builds the vector index.

- Walks `D:/Ableton/Factory Packs/` and `C:/Users/Cullan/Documents/Ableton/User Library/Samples/`
- Loads each audio file with librosa (resampled to 48kHz mono)
- Generates a 512-dimensional CLAP embedding per file
- Upserts embeddings + metadata (path, pack, category, source) into Qdrant "samples" collection
- Runs once at setup, then on demand when new samples are added

### sample-api (Python, FastAPI)

Answers the question: "What samples sound like this audio clip?"

- Accepts multipart audio file upload at `POST /search`
- Embeds the query file with CLAP (same model as the indexer)
- Queries Qdrant "samples" for the top-N nearest neighbours by cosine similarity
- Returns a ranked JSON list of matching sample paths with similarity scores

### knowledge-api (Python, FastAPI)

Two capabilities:

**`POST /ask`** — RAG-powered Q&A about Ableton effects
- Embeds the question with BAAI/bge-small-en-v1.5 (local HuggingFace model)
- Retrieves the top-4 most relevant knowledge chunks from Qdrant "knowledge" collection
- Passes the question + retrieved context to the LLM (Ollama/OpenAI/Anthropic)
- Returns the generated answer plus the source chunks

**`POST /teach`** — Human-in-the-loop knowledge injection
- Accepts a natural language statement
- Embeds it and upserts it into the Qdrant "knowledge" collection
- Immediately available for future /ask queries

### scraper (Python, Playwright) — stub

Placeholder for future Splice.com online sample search. Currently raises
`NotImplementedError` on all methods. Will use Playwright headless Chrome.

### desktop-ui (C#, WPF)

Windows desktop application with three tabs:

- **Sample Search** — drag-drop audio file, see ranked similar samples
- **Q&A** — type a question, receive a RAG-grounded answer
- **Teach** — type a fact, inject it into the knowledge base

Uses MVVM pattern (CommunityToolkit.Mvvm). ViewModels contain all business logic;
Views contain only UI event wiring and XAML bindings.

## Data stores

### Qdrant collections

| Collection | Vector type | Embedding model | Dimension |
|---|---|---|---|
| `samples` | Audio embeddings | CLAP (laion-clap) | 512 |
| `knowledge` | Text embeddings | BAAI/bge-small-en-v1.5 | 384 |

Both use cosine distance similarity.

## Technology decisions

| Decision | Choice | Why |
|---|---|---|
| Audio embedding model | CLAP (laion-clap) | Supports audio-to-audio AND text-to-audio similarity in one model |
| Vector database | Qdrant | Production-ready, easy Docker deployment, good Python SDK |
| RAG framework | LlamaIndex | Purpose-built for RAG; VectorStoreIndex integrates directly with Qdrant |
| LLM | Ollama (local, default) | Free, private, runs on CPU; swappable to OpenAI/Anthropic via env var |
| Backend API | FastAPI | Async, fast, automatic OpenAPI docs, excellent Pydantic integration |
| Desktop UI | C# WPF | Native Windows, handles drag-drop cleanly, MVVM is a great learning pattern |
| Container orchestration | Docker Compose (dev) / k3d (learning) | Compose is simple for daily use; k3d gives real Kubernetes experience |
| Web scraping | Playwright | Async, handles JavaScript-heavy SPAs like Splice |
| Python linting | ruff | Fast (replaces black + flake8 + isort), single tool |
| Code review | CodeRabbit | AI-powered, educational feedback for junior engineers |
