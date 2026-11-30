<p align="center">
  <img src="docs/assets/omniforge-banner.svg" alt="OMNIFORGE Studio Banner" width="880" />
</p>

<p align="center">
  <strong>Restriction-free, local-first, zero-hallucination autonomous AI coding studio &amp; native desktop IDE.</strong><br/>
  Unifying a Cline-style autonomous coding loop, 24+ local &amp; free online AI providers (NVIDIA NIM, Pollinations, OpenRouter, Groq, Cerebras, Ollama), 16 live Studio panels, CyberSec/VPN Ops, and native Windows/Linux installers.
</p>

<p align="center">
  <a href="https://little-sufi.github.io/OMNIFORGE/"><img src="https://img.shields.io/badge/🌐%20Launch%20Web%20Studio-little--sufi.github.io%2FOMNIFORGE-00f0ff?style=for-the-badge" alt="Launch OMNIFORGE Web Studio on GitHub Pages" /></a>
  <a href="https://github.com/Little-Sufi/OMNIFORGE/releases/latest"><img src="https://img.shields.io/badge/⬇️%20Download%20Desktop%20App-Windows%20.exe%20%2F%20.msi%20%2B%20Linux-10b981?style=for-the-badge" alt="Download Desktop App" /></a>
</p>

<p align="center">
  <a href="#test-status"><img src="https://img.shields.io/badge/Tests-Pytest%20%2B%20Playwright%20Verified-brightgreen?style=flat-square" alt="Test Status" /></a>
  <a href="https://github.com/Little-Sufi/OMNIFORGE/pkgs/container/omniforge"><img src="https://img.shields.io/badge/Cloud%20Server-Docker%20GHCR%20Ready-0ea5e9?style=flat-square" alt="GHCR Cloud Image" /></a>
  <a href="#typescript"><img src="https://img.shields.io/badge/TypeScript-5.6%20Strict-blue?style=flat-square" alt="TypeScript Strict" /></a>
  <a href="#python"><img src="https://img.shields.io/badge/Python-3.11%2B-blue?style=flat-square" alt="Python 3.11+" /></a>
  <a href="#vite"><img src="https://img.shields.io/badge/Vite-6.4%2B-purple?style=flat-square" alt="Vite 6" /></a>
  <a href="#license"><img src="https://img.shields.io/badge/License-Apache%202.0-orange?style=flat-square" alt="License" /></a>
</p>

> **🌐 Instant Browser Access (`github.io`):** Open **[https://little-sufi.github.io/OMNIFORGE/](https://little-sufi.github.io/OMNIFORGE/)** directly from GitHub Pages with 21+ providers (including NVIDIA NIM, Pollinations Zero-Key, OpenRouter `:free`, Groq, Cerebras, SambaNova & local Ollama) — zero installation required. Optionally pair with `python3 scripts/omniforge_terminal_bridge.py` for local shell/filesystem access.
>
> **📦 Why is the Native Windows Installer ~25 MB instead of 150–300 MB?**
> Apps built on Electron/Chromium (Antigravity, VS Code, Codex Desktop, Claude Code Desktop) bundle a duplicate ~130–220 MB Chromium browser runtime inside every installer. **OMNIFORGE Desktop uses Tauri 2 + Rust + Microsoft Edge WebView2** (already built into Windows 10/11) and LZMA solid compression over the compiled React frontend (`apps/web/dist`) + standalone Python Agent Sidecar (`omniforge-sidecar.exe`) — delivering **all 16 workspace views, Monaco Editor, MCP/Plugin runtimes, CyberSec/VPN Ops, and 24+ AI providers** in ~25 MB compressed with lower RAM usage and faster cold startup.

---

## 🌟 Executive Overview

**OMNIFORGE** is an enterprise-grade autonomous software engineering ecosystem built from first principles. It decouples reasoning, orchestration, and execution into isolated, secure architectural layers:

- **100% Vendor-Independent:** Run using cloud frontier models (Google Gemini, Anthropic Claude, OpenAI, DeepSeek, Mistral, Groq) or 100% locally and offline on your own silicon (Ollama, LM Studio, vLLM).
- **Single-Provider Swarms:** Execute 12 specialized agent roles in parallel, hierarchical, competitive, or hybrid swarms using *only a single configured provider* (e.g. Gemini 2.0 Flash or local Llama 3.3). Agents are differentiated by system prompts, memory scopes, tools, and responsibilities.
- **Autonomous Self-Repair:** Detects, diagnoses, and patches 10 categories of software faults (syntax, runtime exceptions, build failures, frontend rendering, test regressions) through a controlled 10-step repair loop with automatic rollback.
- **8-Tier Persistent Memory:** Unified semantic memory with automatic secret sanitization, repository AST indexing, decision tracking, and cross-agent context sharing.
- **Visual Workflow Engine:** Drag-and-drop canvas supporting 14 visual node types, parallel DAG execution, human-in-the-loop approval gates, and error recovery.
- **Universal Connectors & MCP:** Built-in support for Anthropic Model Context Protocol (MCP) clients and 24 real-world connectors across Cloud, DevOps, Databases, and Productivity.
- **Hardened Execution Sandbox:** Path-jailed filesystem guard preventing path traversals, command risk classification (Green/Yellow/Red), and tamper-evident audit logging.
- **Real-Time Telemetry:** System Intelligence Dashboard streaming actual CPU, RAM, GPU (NVIDIA CUDA / VRAM), token consumption, latency, and provider health over WebSockets.

---

## 🏗️ Architecture & Component Topology

```mermaid
flowchart TD
    subgraph UI_Layer["Client Frontend Layer (React 18 + TypeScript + Vite)"]
        Studio["3-Panel Developer Studio"]
        Monaco["Monaco Editor & Diff Engine"]
        Workflow["Visual Workflow Editor (14 Nodes)"]
        Dashboard["System Intelligence Dashboard (10 Monitors)"]
        BrowserTab["Browser Research & Playwright Workbench"]
        MemTab["8-Tier Memory Inspector"]
    end

    subgraph Core_Backend["Core Engine (Python 3.10+ / FastAPI / WebSockets)"]
        direction TB
        
        subgraph Orchestrator["Agent Orchestration Engine (omniforge_engine)"]
            MasterOrch["Master Orchestrator"]
            SwarmBus["Swarm Message Bus"]
            FileLocks["Concurrent File Lock Manager"]
            RepairEngine["Autonomous Debug & Repair Engine"]
            BrowserAgent["Playwright Browser Automation Agent"]
            MemSystem["8-Tier Persistent Memory & Vector DB"]
        end

        subgraph ProviderTier["AI Model & Routing Engine (omniforge_ai)"]
            MultiKeyVault["Multi-Key Vault & Health Tracker"]
            ModelRouter["Intelligent Model Router (7 Strategies)"]
            Adapters["20+ Universal Model Adapters"]
            LocalEngine["Local AI Engine (Ollama / LM Studio / vLLM)"]
        end

        subgraph Extensibility["Connectors & Plugins (omniforge_connectors / plugins)"]
            MCPEngine["MCP Protocol Engine (stdio / sse / ws)"]
            Connectors["24 Universal Connectors"]
            PluginSandbox["Plugin SDK & Isolated Sandbox"]
        end
        
        subgraph Security["Defense-in-Depth Security Guard"]
            FSGuard["FilesystemGuard (Path Jailing)"]
            RiskClassifier["CommandRiskClassifier (Tiers 0-3)"]
            SecretSanitizer["SecretSanitizer (Regex Redaction)"]
        end
    end

    UI_Layer <-->|REST & WebSockets| Core_Backend
    Orchestrator --> ProviderTier
    Orchestrator --> Extensibility
    Orchestrator --> Security
```

---

## 🚀 Quick Start Guide

### Prerequisites
- **Python:** 3.10 or higher (`python --version`)
- **Node.js:** 18.0 or higher (`node -v`)
- **Git:** 2.30 or higher

### 1. Clone & Set Up Monorepo
```bash
git clone https://github.com/omniforge/omniforge.git
cd omniforge
```

### 2. Configure Python Virtual Environment
```bash
python -m venv .venv
# On Windows (PowerShell):
.venv\Scripts\Activate.ps1
# On macOS/Linux:
source .venv/bin/activate

# Install dependencies for all monorepo packages
pip install -e packages/ai-engine
pip install -e packages/agent-engine
pip install -e packages/connectors
pip install -e packages/plugins
```

### 3. Run Backend Verification Suite (112 Tests)
```bash
# On Windows PowerShell:
$env:PYTHONPATH="packages/ai-engine;packages/agent-engine;packages/connectors;packages/plugins"
python -m pytest packages/ai-engine/tests packages/agent-engine/tests packages/connectors/tests packages/plugins/tests -v

# On macOS/Linux:
PYTHONPATH="packages/ai-engine:packages/agent-engine:packages/connectors:packages/plugins" pytest -v
```

### 4. Build & Launch Frontend Studio
```bash
cd apps/web
npm install
npm run build
npm run preview -- --port 3000
```
Open [http://localhost:3000](http://localhost:3000) in your browser to access the OMNIFORGE Developer Studio.

---

## 📦 Monorepo Packages

| Package | Path | Purpose | Test Coverage |
|---------|------|---------|---------------|
| `@omniforge/ai-engine` | `packages/ai-engine` | 20+ Model Adapters, Multi-Key Vault, Model Router, Local LLMs, Token Tracking | 25 Tests Passing |
| `@omniforge/agent-engine` | `packages/agent-engine` | 12 Swarm Agents, 4 Topologies, Self-Repair, 8-Tier Memory, Workflows, Browser | 66 Tests Passing |
| `@omniforge/connectors` | `packages/connectors` | Universal Connector SDK, 24 Production Connectors, MCP Client Subsystem | 12 Tests Passing |
| `@omniforge/plugins` | `packages/plugins` | Plugin SDK, Sandbox Boundaries, Marketplace Catalog, Lifecycle Manager | 9 Tests Passing |
| `@omniforge/web` | `apps/web` | React 18, TypeScript, Monaco Editor, Visual Workflow Studio, Telemetry | 0 Build Errors |

---

## 🤖 12 Specialized Agent Roles

OMNIFORGE features 12 dedicated agent personas designed to work cooperatively:

1. **Master Orchestrator:** Goal decomposition, swarm scheduling, ticket assignment, and dependency resolution.
2. **Software Architect:** High-level system design, module boundary contracts, and ADR creation.
3. **Frontend Developer:** React/TypeScript, CSS/Tailwind, state management, and UI component construction.
4. **Backend Developer:** REST/GraphQL API implementation, business logic, asynchronous pipelines, and services.
5. **Database Engineer:** Schema design, SQL migrations, index tuning, ORMs, and query optimization.
6. **Debugging Engineer:** Root cause analysis, stack trace diagnosis, and regression mitigation.
7. **Testing Engineer:** Unit, integration, E2E, snapshot testing, and mock generation.
8. **Security Reviewer:** Vulnerability audits, OWASP Top 10 mitigation, secret scanning, and sanitization.
9. **Research Engineer:** Playwright web navigation, documentation synthesis, and technical evaluation.
10. **Documentation Engineer:** API specifications, architecture documentation, changelogs, and READMEs.
11. **Code Reviewer:** Linting, style consistency, algorithmic complexity, and refactoring analysis.
12. **Integration Engineer:** CI/CD workflows, Docker packaging, environment configuration, and deployments.

---

## 🐝 4 Swarm Execution Architectures

| Architecture | Description | Typical Use Case |
|--------------|-------------|------------------|
| **Parallel Swarm** | Autonomous agents execute independent task slices concurrently with file-lock synchronization. | Mass codebase refactoring, parallel testing, multi-module generation. |
| **Hierarchical Swarm** | Master Orchestrator directs work to team leads who delegate to worker agents with feedback loops. | Complex multi-tier feature development (DB -> API -> UI). |
| **Competitive Swarm** | Multiple agents generate rival implementations; a judge agent scores and selects the optimal solution. | High-stakes algorithmic optimization, critical security fixes. |
| **Hybrid Swarm** | Combines hierarchical decomposition with competitive branching for mission-critical submodules. | Enterprise application redesigns, end-to-end migrations. |

---

## 🔒 Security & Sandboxing

OMNIFORGE implements defense-in-depth protection across all execution surfaces:

- **Filesystem Path Jailing (`FilesystemGuard`):** Strict canonical root validation. Prevents symlink attacks, null-byte poisoning, and parent-directory traversals (`../../`).
- **Command Risk Tiers (`CommandRiskClassifier`):**
  - **Tier 0 (Read-Only):** `git status`, `ls`, `cat`, `grep` — Auto-approved.
  - **Tier 1 (Safe Mutations):** `npm run build`, `pytest`, `cargo check` — Logged execution.
  - **Tier 2 (System Modifying):** `pip install`, `npm install`, `docker run` — Monitored execution.
  - **Tier 3 (Dangerous/Destructive):** `rm -rf`, `sudo`, `curl | bash`, disk formatting — Blocked unless explicit human approval is granted.
- **Zero Plaintext Secrets (`SecretSanitizer`):** API keys, JWTs, AWS credentials, and database URIs are automatically redacted before reaching memory, vector indices, or disk logs.
- **Plugin Sandbox Isolation:** Third-party plugins execute in constrained contexts with explicit capability grants (Network, Filesystem, Terminal).

---

## 📚 Master Documentation Index

Comprehensive documentation for developers, contributors, and enterprise architects:

- [INSTALLATION.md](file:///d:/OMNIFORGE%20Project/INSTALLATION.md) — Detailed installation, environment variables, local LLMs, and setup guides.
- [ARCHITECTURE.md](file:///d:/OMNIFORGE%20Project/ARCHITECTURE.md) — Comprehensive architectural specification and design records.
- [CONTRIBUTING.md](file:///d:/OMNIFORGE%20Project/CONTRIBUTING.md) — Development workflow, code style, testing guidelines, and PR procedures.
- [SECURITY.md](file:///d:/OMNIFORGE%20Project/SECURITY.md) — Threat model, security boundaries, sandboxing policies, and vulnerability disclosure.
- [API_DOCUMENTATION.md](file:///d:/OMNIFORGE%20Project/API_DOCUMENTATION.md) — Complete Python SDK reference, REST endpoints, and WebSocket specifications.
- [PLUGIN_DEVELOPMENT.md](file:///d:/OMNIFORGE%20Project/PLUGIN_DEVELOPMENT.md) — Guide to authoring custom plugins, tools, and UI extensions.
- [MCP_INTEGRATION.md](file:///d:/OMNIFORGE%20Project/MCP_INTEGRATION.md) — Connecting local and remote Model Context Protocol (MCP) servers.

---

## 📄 License

OMNIFORGE is licensed under the [Apache License 2.0](LICENSE).
