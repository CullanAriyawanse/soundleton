#!/usr/bin/env bash
# index_samples.sh — Run the sample indexer using Docker Compose.
#
# Usage:
#   bash scripts/index_samples.sh            # Full index run
#   bash scripts/index_samples.sh --dry-run  # Count files without embedding

set -euo pipefail

DRY_RUN=""
if [[ "${1:-}" == "--dry-run" ]]; then
  DRY_RUN="--dry-run"
  echo "Dry run mode: counting files only, no embeddings will be generated."
fi

echo "Starting sample indexer via Docker Compose..."
echo "This will take 30–60 minutes for ~11,000 samples on the first run."
echo ""

cd "$(dirname "$0")/.."

docker compose \
  --file infra/docker-compose.yml \
  --profile indexer \
  run --rm \
  sample-indexer \
  python -m sample_indexer index $DRY_RUN

echo ""
echo "Done. Open http://localhost:6333/dashboard to inspect the indexed samples."
