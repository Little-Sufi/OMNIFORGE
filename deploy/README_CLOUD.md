# OMNIFORGE Cloud & Self-Hosted Deployment Guide

## What GitHub Cloud Provides Free vs. Where Live Servers Run
- **GitHub Releases + Actions + Container Registry (`ghcr.io`) (Free):**
  - Hosts your compiled **Windows `.exe` / `.msi` installers** and **Linux `.AppImage` / `.deb` packages**.
  - Automatically builds and hosts the production **Docker image** (`ghcr.io/<owner>/omniforge:latest`) containing both the FastAPI/Uvicorn backend and the React Studio web UI.
- **24/7 Public Web Server Hosting (Free Tier Cloud PaaS):**
  - GitHub itself does not host always-on 24/7 Python/Docker backend servers. To expose OMNIFORGE publicly so anyone can open it in any browser, deploy the exact Docker image (`deploy/Dockerfile`) to any free container host:
    1. **Hugging Face Spaces (Docker Space, Free 2 vCPU / 16 GB RAM):** Create a Docker Space, point to `deploy/Dockerfile` with `PORT=7860`, and get an instant HTTPS URL.
    2. **Render (`render.yaml`):** Connect this repository in Render Blueprints and deploy on the Free Web Service tier with automatic TLS.
    3. **Fly.io (`fly.toml`):** Run `fly launch` / `fly deploy`.
    4. **Self-Hosted Docker / VPS:**
       ```bash
       docker compose -f deploy/docker-compose.yml up -d --build
       ```
       Or run directly from GitHub Container Registry:
       ```bash
       docker run -d -p 8484:8484 -e OMNIFORGE_AUTH_TOKEN="your-secret-token" ghcr.io/little-sufi/omniforge:latest
       ```
