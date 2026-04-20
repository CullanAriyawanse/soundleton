# Development Setup

This guide walks you through getting Soundleton running locally from scratch.

## Prerequisites

- Docker Desktop (already installed)
- Python 3.11+ (for running scripts outside Docker)
- Visual Studio 2022 with .NET 8 workload (for the WPF desktop UI)
- Git

---

## Step 1: Download the CLAP Model Checkpoint

The CLAP model is ~400MB and is not committed to the repo (it lives in a Docker volume).

```bash
# Create a local directory to hold it
mkdir -p D:/soundleton-models

# Download the checkpoint from HuggingFace (paste the URL into your browser, or use curl)
# URL: https://huggingface.co/lukewys/laion_clap/resolve/main/music_speech_audioset_epoch_15_esc_89.98.pt
# Save it to: D:/soundleton-models/music_speech_audioset_epoch_15_esc_89.98.pt
```

Then copy the file into the Docker volume (docker compose prefixes the volume with the project name `infra_`):

```bash
# Copy the checkpoint into the volume using a temporary container
# Note: if using Git Bash, MSYS_NO_PATHCONV=1 prevents path mangling
MSYS_NO_PATHCONV=1 docker run --rm \
  -v D:/soundleton-models:/src \
  -v infra_clap_models:/dst \
  alpine cp /src/music_speech_audioset_epoch_15_esc_89.98.pt /dst/
```

---

## Step 2: Pull the Ollama LLM model

```bash
# Start the Ollama container
cd D:/soundleton
cd infra && docker compose up -d ollama

# Download the language model (llama3.2:3b is ~2GB)
docker exec infra-ollama-1 ollama pull llama3.2:3b
```

---

## Step 3: Start all services

```bash
cd D:/soundleton
cd infra && docker compose up
```

Verify services are running:
- Qdrant dashboard: http://localhost:6333/dashboard
- sample-api health: http://localhost:8000/health
- knowledge-api health: http://localhost:8001/health

---

## Step 4: Index your Ableton samples (first time only)

This takes 30–60 minutes for ~11,000 samples. The progress bar shows files/second.

```bash
# Dry run first — just counts files without generating embeddings
bash scripts/index_samples.sh --dry-run

# Full index run
bash scripts/index_samples.sh
```

After indexing, refresh the Qdrant dashboard at http://localhost:6333/dashboard.
You should see a `samples` collection with ~11,000 points.

---

## Step 5: Seed the knowledge base

```bash
# Start the knowledge-api if not already running
cd infra && docker compose up -d knowledge-api

# Seed ~30 Ableton effect knowledge documents
python scripts/seed_knowledge.py
```

---

## Step 6: Test the APIs with curl

```bash
# Test sample search (replace test_kick.wav with a real .wav file)
curl -F "file=@path/to/test_kick.wav" http://localhost:8000/search | python -m json.tool

# Test Q&A
curl -X POST http://localhost:8001/ask \
  -H "Content-Type: application/json" \
  -d '{"question": "How do I make a sample sound darker?"}' | python -m json.tool

# Test teaching
curl -X POST http://localhost:8001/teach \
  -H "Content-Type: application/json" \
  -d '{"statement": "Using EQ Eight with the highs at 0 significantly dampens the sound."}' | python -m json.tool
```

---

## Step 7: Open the Desktop UI

1. Open `services/desktop-ui/SoundletonApp.sln` in Visual Studio 2022
2. Press F5 to build and run
3. The app opens with three tabs: Sample Search, Q&A, Teach
4. Drag a `.wav` file onto the Sample Search tab

---

## Kubernetes (Phase 2 — learning milestone)

Install k3d (a lightweight Kubernetes cluster that runs inside Docker):

```bash
# Install k3d via winget
winget install k3d

# Create a cluster with Windows host paths mounted
k3d cluster create soundleton \
  --volume "D:/Ableton:/mnt/ableton@server:0" \
  --volume "C:/Users/Cullan/Documents/Ableton:/mnt/ableton-user@server:0" \
  --volume "D:/soundleton-models:/mnt/models@server:0" \
  --port "8080:80@loadbalancer"

# Deploy everything
kubectl apply -f infra/k8s/namespace.yaml
kubectl apply -f infra/k8s/qdrant/
kubectl apply -f infra/k8s/ollama/
kubectl apply -f infra/k8s/sample-api/
kubectl apply -f infra/k8s/knowledge-api/
kubectl apply -f infra/k8s/ingress.yaml

# Watch pods come up
kubectl get pods -n soundleton -w

# Run the indexer as a one-shot Kubernetes Job
kubectl apply -f infra/k8s/jobs/index-job.yaml
kubectl logs -f job/sample-indexer-initial -n soundleton
```

---

## Switching LLM providers

Change the `LLM_PROVIDER` environment variable in `infra/docker-compose.yml`:

```yaml
# Ollama (free, local):
LLM_PROVIDER: ollama

# OpenAI:
LLM_PROVIDER: openai
OPENAI_API_KEY: sk-...

# Anthropic:
LLM_PROVIDER: anthropic
ANTHROPIC_API_KEY: sk-ant-...
```

Then restart: `cd infra && docker compose up -d knowledge-api`

---

## Setting up CodeRabbit

1. Go to https://coderabbit.ai and sign in with GitHub
2. Grant CodeRabbit access to the `soundleton` repository
3. Open any Pull Request — CodeRabbit will automatically review it

The `.github/coderabbit.yaml` file configures CodeRabbit with educational feedback
tone and rules specific to this project's architecture.
