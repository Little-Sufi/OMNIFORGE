# OMNIFORGE Server Deployment Container
# Multi-stage production build for VPS / Docker Host

FROM python:3.11-slim as base

ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    OMNIFORGE_ENV=production

# Install system dependencies
RUN apt-get update && apt-get install -y --no-install-recommends \
    git \
    curl \
    ca-certificates \
    && rm -rf /var/lib/apt/lists/*

# Create non-root unprivileged service user
RUN useradd -m -u 1000 -s /bin/bash omniforge

WORKDIR /app

# Copy and install python dependencies
COPY packages/ packages/
COPY requirements.txt* ./

RUN pip install --no-cache-dir --upgrade pip && \
    pip install --no-cache-dir pytest anyio psutil

# Fix permissions
RUN chown -R omniforge:omniforge /app

USER omniforge

EXPOSE 8484

HEALTHCHECK --interval=30s --timeout=5s --start-period=5s --retries=3 \
    CMD curl -f http://127.0.0.1:8484/health || exit 1

ENTRYPOINT ["python", "-m", "omniforge_engine.desktop.sidecar", "--headless", "--port", "8484"]
