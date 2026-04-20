FROM python:3.11-slim

WORKDIR /app

RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    && rm -rf /var/lib/apt/lists/*

COPY services/knowledge-api /app/services/knowledge-api
RUN pip install --no-cache-dir /app/services/knowledge-api

# LLM provider: ollama (default), openai, or anthropic
ENV LLM_PROVIDER=ollama
ENV OLLAMA_HOST=ollama
ENV OLLAMA_PORT=11434
ENV QDRANT_HOST=qdrant
ENV QDRANT_PORT=6333

EXPOSE 8001

CMD ["uvicorn", "knowledge_api.main:app", "--host", "0.0.0.0", "--port", "8001"]
