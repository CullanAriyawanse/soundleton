FROM python:3.11-slim

WORKDIR /app

RUN apt-get update && apt-get install -y --no-install-recommends \
    libsndfile1 \
    ffmpeg \
    && rm -rf /var/lib/apt/lists/*

COPY shared/python/soundleton-core /app/shared/python/soundleton-core
RUN pip install --no-cache-dir /app/shared/python/soundleton-core

COPY services/sample-api /app/services/sample-api
RUN pip install --no-cache-dir /app/services/sample-api

ENV CLAP_MODEL_PATH=/models/music_speech_audioset_epoch_15_esc_89.98.pt
ENV QDRANT_HOST=qdrant
ENV QDRANT_PORT=6333

EXPOSE 8000

CMD ["uvicorn", "sample_api.main:app", "--host", "0.0.0.0", "--port", "8000"]
