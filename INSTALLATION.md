# OMNIFORGE — Comprehensive Installation & Setup Guide

This guide details the complete installation, environment configuration, local AI engine setup, and verification workflow for the **OMNIFORGE** Autonomous Software Engineering Platform.

---

## 1. System Requirements & Compatibility

### 1.1 Operating Systems
- **Windows:** Windows 10 or Windows 11 (64-bit / ARM64)
- **macOS:** macOS Monterey (12.0) or later (Apple Silicon M1/M2/M3/M4 or Intel x86_64)
- **Linux:** Ubuntu 20.04+, Debian 11+, Fedora 38+, Arch Linux, or compatible systemd distributions

### 1.2 Hardware Specifications

| Tier | Cloud Model Workflow | Local AI Inference Workflow |
|------|----------------------|-----------------------------|
| **Minimum** | 4-Core CPU, 8 GB RAM, 5 GB Disk Space | 6-Core CPU, 16 GB RAM, 20 GB SSD Storage |
| **Recommended** | 8-Core CPU, 16 GB RAM, 20 GB NVMe | 8-Core CPU, 32 GB RAM, NVIDIA RTX 3060/4060+ (8GB+ VRAM) or Apple M-Series with 24GB+ Unified Memory |

*Note: Real hardware acceleration (NVIDIA CUDA / Tensor Cores / Apple Metal) is automatically detected by the OMNIFORGE Telemetry and Local Engine subsystem.*

---

## 2. Core Software Prerequisites

Ensure the following tools are installed and present in your system `PATH`:

1. **Python 3.10 to 3.14:**
   - Verify: `python --version`
   - [Download Python](https://www.python.org/downloads/) (Make sure to check "Add Python to PATH" on Windows).
2. **Node.js 18.0+ & npm 9.0+:**
   - Verify: `node -v` and `npm -v`
   - [Download Node.js](https://nodejs.org/)
3. **Git 2.30+:**
   - Verify: `git --version`
   - [Download Git](https://git-scm.com/)
4. **Playwright Browser Binaries (For Web Research & UI Automation):**
   - Automatically installed during backend setup via `playwright install chromium`.

---

## 3. Step-by-Step Installation

### Step 3.1: Clone the Repository
```bash
git clone https://github.com/omniforge/omniforge.git
cd omniforge
```

### Step 3.2: Configure Python Virtual Environment
Always install OMNIFORGE inside an isolated virtual environment:

**On Windows (PowerShell):**
```powershell
python -m venv .venv
# If script execution is restricted, run: Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.venv\Scripts\Activate.ps1
```

**On macOS / Linux:**
```bash
python3 -m venv .venv
source .venv/bin/activate
```

### Step 3.3: Install Monorepo Backend Packages (Editable Mode)
OMNIFORGE is organized as a unified Python monorepo across four interconnected packages:
```bash
# Upgrade pip and build tools
python -m pip install --upgrade pip setuptools wheel

# Install all packages in editable development mode
pip install -e packages/ai-engine
pip install -e packages/agent-engine
pip install -e packages/connectors
pip install -e packages/plugins

# Install Playwright browser engine for the Research Agent
playwright install chromium
```

### Step 3.4: Install & Build Frontend Studio
```bash
cd apps/web
npm install
npm run build
cd ../..
```

---

## 4. Environment Configuration

Copy the example environment file or create a `.env` in the repository root:

```bash
# Create local .env file
cp .env.example .env
```

### 4.1 Sample Configuration (`.env`)

```ini
# ==============================================================================
# OMNIFORGE Core Configuration
# ==============================================================================
OMNIFORGE_ENV=development
OMNIFORGE_WORKSPACE_ROOT=d:\OMNIFORGE Project
OMNIFORGE_LOG_LEVEL=INFO
OMNIFORGE_PORT=8000
OMNIFORGE_HOST=127.0.0.1

# ==============================================================================
# Security & Path Confinement
# ==============================================================================
# All agent file writes and edits are jailed strictly to this directory:
OMNIFORGE_JAIL_ROOT=d:\OMNIFORGE Project
OMNIFORGE_AUTO_APPROVE_TIER0=true
OMNIFORGE_REQUIRE_CONFIRMATION_TIER3=true

# ==============================================================================
# AI Provider Credentials (Configure at least ONE to start)
# ==============================================================================
# Google Gemini (Supports 12-Agent Swarm with single key!)
GEMINI_API_KEY=your_gemini_api_key_here

# Anthropic Claude
ANTHROPIC_API_KEY=your_anthropic_api_key_here

# OpenAI
OPENAI_API_KEY=your_openai_api_key_here

# DeepSeek
DEEPSEEK_API_KEY=your_deepseek_api_key_here

# Groq (High-Speed Inference)
GROQ_API_KEY=your_groq_api_key_here

# OpenRouter
OPENROUTER_API_KEY=your_openrouter_api_key_here

# ==============================================================================
# Local AI Engine Configuration (100% Offline Mode)
# ==============================================================================
LOCAL_ENGINE_ENABLED=true
OLLAMA_BASE_URL=http://localhost:11434
LM_STUDIO_BASE_URL=http://localhost:1234/v1
LOCAL_DEFAULT_MODEL=llama3.3:8b
OFFLINE_MODE=false

# ==============================================================================
# Telemetry & Hardware Monitoring
# ==============================================================================
ENABLE_GPU_TELEMETRY=true
TELEMETRY_REFRESH_INTERVAL_MS=1000
```

---

## 5. Local AI Engine Setup (100% Offline Operation)

OMNIFORGE allows full autonomous coding without an active internet connection using locally hosted models.

### 5.1 Using Ollama
1. Download and install [Ollama](https://ollama.ai/).
2. Pull recommended engineering models:
   ```bash
   # General Reasoning & Orchestration
   ollama pull llama3.3:8b
   # Code Synthesis & Refactoring
   ollama pull qwen2.5-coder:7b
   # Fast Linting & Review
   ollama pull mistral:7b
   ```
3. Start the Ollama server:
   ```bash
   ollama serve
   ```
4. In OMNIFORGE, set `LOCAL_ENGINE_ENABLED=true` in your `.env` or navigate to the **Model Control Center** in the Web UI to test the connection.

### 5.2 Using LM Studio
1. Download [LM Studio](https://lmstudio.ai/).
2. Load any GGUF coding model (e.g., `Qwen2.5-Coder-7B-Instruct-GGUF` or `DeepSeek-Coder-V2-Lite`).
3. Click **Start Server** on port `1234`.
4. OMNIFORGE will automatically connect to `http://localhost:1234/v1`.

---

## 6. Running OMNIFORGE

### Option A: Complete Development Mode (Recommended for Developers)

**Terminal 1 — Core Backend Server:**
```powershell
# Windows
$env:PYTHONPATH="packages/ai-engine;packages/agent-engine;packages/connectors;packages/plugins"
python -m uvicorn omniforge_engine.server:app --host 127.0.0.1 --port 8000 --reload
```

**Terminal 2 — Frontend Studio:**
```bash
cd apps/web
npm run dev
```
Open [http://localhost:5173](http://localhost:5173) in your browser.

### Option B: Production Preview Mode

```bash
cd apps/web
npm run build
npm run preview -- --port 3000
```
Open [http://localhost:3000](http://localhost:3000) in your browser.

---

## 7. Verification & Sanity Checks

Verify that your installation is 100% operational by running the comprehensive backend test suite:

```powershell
# On Windows (PowerShell):
$env:PYTHONPATH="packages/ai-engine;packages/agent-engine;packages/connectors;packages/plugins"
python -m pytest packages/ai-engine/tests packages/agent-engine/tests packages/connectors/tests packages/plugins/tests -v
```

Expected output:
```
============================= 112 passed in 8.87s =============================
```

### Verifying Single-Provider Swarm Execution
Run the dedicated swarm test to confirm that a single configured provider can drive all 12 specialized agent roles:
```powershell
$env:PYTHONPATH="packages/ai-engine;packages/agent-engine;packages/connectors;packages/plugins"
python -m pytest packages/agent-engine/tests/test_swarm_orchestrator.py -v
```

---

## 8. Troubleshooting

### 1. `ModuleNotFoundError: No module named 'omniforge_ai'`
**Cause:** The monorepo packages are not in your Python search path.  
**Resolution:** Set the `PYTHONPATH` environment variable before invoking scripts or pytest:
```powershell
$env:PYTHONPATH="packages/ai-engine;packages/agent-engine;packages/connectors;packages/plugins"
```

### 2. Playwright Executable Missing (`Executable doesn't exist at ... chromium`)
**Cause:** Chromium headless binaries were not downloaded.  
**Resolution:** Run:
```bash
playwright install chromium
```

### 3. Port 8000 or 3000 Already in Use
**Cause:** A previous instance of the server is still running.  
**Resolution:**
```powershell
# Windows: Identify and terminate the PID holding port 3000 or 8000:
Get-Process -Id (Get-NetTCPConnection -LocalPort 3000).OwningProcess | Stop-Process -Force
```

### 4. GPU Telemetry Not Showing in System Dashboard
**Cause:** NVIDIA drivers or `nvidia-smi` are not in the system path, or the machine lacks an NVIDIA GPU.  
**Resolution:** OMNIFORGE gracefully falls back to CPU & RAM metrics when GPU telemetry is not present. Verify `nvidia-smi` runs from your terminal.
