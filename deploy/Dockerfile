# OMNIFORGE Cloud Studio & Agent Server (Multi-Stage Production Dockerfile)
FROM node:20-alpine AS web-builder
WORKDIR /web
COPY apps/web/package*.json ./
RUN npm install --no-audit --no-fund
COPY apps/web/ ./
RUN npm run build

FROM python:3.11-slim AS runtime

ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    OMNIFORGE_ENV=production \
    PYTHONPATH=/app/packages/agent-engine:/app/packages/ai-engine:/app/packages/core-engine:/app/packages/shared:/app/packages/connectors:/app/packages/plugins

RUN apt-get update && apt-get install -y --no-install-recommends \
    git \
    curl \
    ca-certificates \
    && rm -rf /var/lib/apt/lists/*

RUN useradd -m -u 1000 -s /bin/bash omniforge
WORKDIR /app

COPY packages/ packages/
COPY deploy/ deploy/
COPY --from=web-builder /web/dist apps/web/dist

RUN pip install --no-cache-dir --upgrade pip && \
    pip install --no-cache-dir fastapi uvicorn[standard] httpx pydantic cryptography psutil anyio

RUN mkdir -p /app/workspaces /home/omniforge/.omniforge && \
    chown -R omniforge:omniforge /app /home/omniforge/.omniforge

USER omniforge
ENV PORT=8484
EXPOSE 8484

HEALTHCHECK --interval=30s --timeout=5s --start-period=5s --retries=3 \
    CMD curl -fsS "http://127.0.0.1:${PORT}/health" || exit 1

CMD ["sh", "-c", "uvicorn deploy.server.main:app --host 0.0.0.0 --port ${PORT:-8484}"]
