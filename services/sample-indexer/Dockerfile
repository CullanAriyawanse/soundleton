FROM python:3.11-slim

WORKDIR /app

# Install system dependencies needed by librosa / soundfile
RUN apt-get update && apt-get install -y --no-install-recommends \
    libsndfile1 \
    ffmpeg \
    && rm -rf /var/lib/apt/lists/*

# Copy shared core first so it can be installed as a local dependency
COPY shared/python/soundleton-core /app/shared/python/soundleton-core

# Install shared core
RUN pip install --no-cache-dir /app/shared/python/soundleton-core

# Copy and install the service
COPY services/sample-indexer /app/services/sample-indexer
RUN pip install --no-cache-dir /app/services/sample-indexer

# The CLAP model checkpoint is expected at /models/clap.pt
# Mount a volume containing the downloaded checkpoint at /models/
ENV CLAP_MODEL_PATH=/models/music_speech_audioset_epoch_15_esc_89.98.pt

CMD ["sample-indexer", "index"]
