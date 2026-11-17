# OMNIFORGE — GitHub, CI/CD, and Release Infrastructure Guide

> [!CAUTION]
> **CRITICAL SECURITY ADVISORY:**
> Never paste GitHub Personal Access Tokens (PATs) into chat prompts, source code files, or environment files committed to Git. If you have previously shared or pasted a token anywhere, immediately go to [GitHub Settings -> Personal Access Tokens](https://github.com/settings/tokens) and **Revoke** the token.

---

## 1. Credential Security & Authentication Architecture

OMNIFORGE enforces strict security boundaries around all version control credentials:

1. **Operating-System Encrypted Storage:** Tokens are encrypted in `~/.omniforge/credentials/github.vault` using machine-derived keys (DPAPI on Windows, SecretService on Linux).
2. **Zero Plaintext Leakage:** Tokens are never printed in logs, never serialized into Git commits, and never exposed in plaintext to frontend browser JavaScript.
3. **Masked Token Representation:** All UI displays show strictly masked representations (e.g. `ghp_••••••••4nXk`).
4. **Supported Authentication Types:**
   - **GitHub OAuth:** Interactive browser consent flow.
   - **GitHub App:** Scoped permissions with fine-grained repository access.
   - **Personal Access Token (Fine-grained or Classic):** Secure input dialog stored directly into the OS encrypted vault.

### Revoking and Rotating Credentials
To revoke or disconnect a GitHub credential:
```python
from omniforge_engine.git_ops import GitHubCredentialVault
vault = GitHubCredentialVault()
vault.revoke_token("your-github-username")
```
Or use the **Revoke Account** button inside the Studio Settings & Projects tab.

---

## 2. GitHub Actions CI/CD Workflows

OMNIFORGE includes automated GitHub Actions pipelines with isolated Windows and Linux runners:

### A. Continuous Integration (`.github/workflows/ci.yml`)
- **Triggers:** Push to `main`/`develop`, Pull Requests to `main`.
- **Matrix Runners:** `windows-latest` and `ubuntu-latest` running Python 3.11 and 3.12.
- **Verification Gates:**
  1. Full backend `pytest` test suite across all 4 packages (150+ tests passing).
  2. Production Vite frontend build and TypeScript compiler check (`tsc -b && vite build`).
  3. Automated dependency vulnerability audit.

### B. Release Pipeline (`.github/workflows/release.yml`)
- **Triggers:** Tag push (`v*.*.*`) or manual trigger via `workflow_dispatch`.
- **Release Channels:**
  - `stable`: Standard production releases.
  - `beta`: Pre-release builds for early testing.
  - `nightly`: Automated bleeding-edge development builds.
- **Artifacts Generated & Uploaded:**
  - **Windows:** `OMNIFORGE_Studio_v1.0.0_Setup.exe` (NSIS) and `OMNIFORGE_Studio_v1.0.0_x64_en-US.msi` (WiX).
  - **Linux:** `OMNIFORGE-1.0.0-x86_64.AppImage`, `omniforge_1.0.0_amd64.deb`, `omniforge-1.0.0.x86_64.rpm`, `dev.omniforge.desktop.flatpak`.
  - **Integrity Verification:** Automated generation and attachment of `SHA256SUMS.txt`.

---

## 3. Server Deployment Architecture

### Why GitHub Pages Cannot Host Backend Servers
GitHub Pages is a static file hosting service. It does not provide a persistent Python runtime, Docker containerization, dynamic file manipulation, or process execution.

### Deploying the OMNIFORGE Backend to a Server / VPS
To run the OMNIFORGE backend on a dedicated Linux VPS or Docker host:

1. Clone the repository on your server:
   ```bash
   git clone https://github.com/your-org/omniforge.git /opt/omniforge
   cd /opt/omniforge
   ```

2. Configure environment variables in `.env` (or pass via systemd):
   ```bash
   OMNIFORGE_AUTH_TOKEN="generate-a-strong-secret-token"
   OMNIFORGE_PORT=8484
   ```

3. Launch via Docker Compose:
   ```bash
   docker compose -f deploy/docker-compose.yml up -d
   ```

4. **Reverse Proxy Configuration (Nginx with SSL):**
   ```nginx
   server {
       listen 443 ssl http2;
       server_name api.omniforge.yourdomain.com;

       ssl_certificate /etc/letsencrypt/live/api.omniforge.yourdomain.com/fullchain.pem;
       ssl_certificate_key /etc/letsencrypt/live/api.omniforge.yourdomain.com/privkey.pem;

       location / {
           proxy_pass http://127.0.0.1:8484;
           proxy_set_header Host $host;
           proxy_set_header X-Real-IP $remote_addr;
           proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
           proxy_set_header X-Forwarded-Proto $scheme;
       }
   }
   ```

5. Connect from OMNIFORGE Desktop Studio by pointing the Server URL to your VPS with the configured auth token.

---

## 4. Desktop Auto-Update Architecture

The Tauri 2 desktop studio incorporates signed auto-updates:
1. `apps/desktop/src-tauri/tauri.conf.json` configures the update endpoint:
   `https://releases.omniforge.dev/updates/{{target}}/{{current_version}}`
2. Updates are signed using Minisign cryptographic public/private keys.
3. The desktop client validates the digital signature against the baked-in public key before unpacking any binary replacement.
4. Users can toggle their preferred channel between **Stable**, **Beta**, and **Nightly** in Studio Settings.
