FROM python:3.11-slim

WORKDIR /app

# Install Playwright system dependencies
RUN apt-get update && apt-get install -y --no-install-recommends \
    wget \
    && rm -rf /var/lib/apt/lists/*

COPY services/scraper /app/services/scraper
RUN pip install --no-cache-dir /app/services/scraper

# Install Playwright browser binaries
RUN playwright install chromium --with-deps

CMD ["python", "-m", "scraper.splice"]
