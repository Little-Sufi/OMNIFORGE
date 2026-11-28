# OMNIFORGE — Master Production Implementation Roadmap (Phases A–I)

> **Document Version:** 1.0.0-PROD  
> **Target:** Transformation from Prototype to Production-Grade Desktop & Hosted Platform  
> **Philosophy:** Strict Evidence-Based Engineering — Zero Simulated Responses, Zero Mocked Execution

---

## Overall Transformation Strategy

OMNIFORGE contains over 65,000 lines of solid frontend React/TypeScript and backend Python code, but was previously disconnected at the seams. This roadmap defines the phased implementation plan to reconnect the UI to the AI engine, wire real streaming models, enable autonomous code modification loops, compile a true installable desktop application, and containerize the hosted server.

```mermaid
flowchart TD
    subgraph Phase_A ["Phase A: Audit (DONE)"]
        A1[Codebase Inventory] --> A2[Defect Diagnostics]
        A2 --> A3[Roadmap Synthesis]
    end

    subgraph Phase_B ["Phase B: AI Provider Engine"]
        B1[Sidecar /api/chat/completions] --> B2[Frontend Streaming Integration]
        B2 --> B3[Multi-Provider Verification & Key Rotation]
    end

    subgraph Phase_C ["Phase C: Autonomous Agent Engine"]
        C1[LLM Prompt Reasoning Loop] --> C2[Tool Execution Dispatch]
        C2 --> C3[Error Diagnosis & Code Repair]
    end

    subgraph Phase_D ["Phase D: Observability & Swarms"]
        D1[Real Terminal PTY Session] --> D2[Live Swarm WebSocket Telemetry]
    end

    subgraph Phase_E_F ["Phase E & F: Desktop Packaging"]
        EF1[Windows PySide6 / Edge App Launcher] --> EF2[NSIS & MSI Packaging]
        EF2 --> EF3[Linux AppImage & Tarball]
    end

    subgraph Phase_G ["Phase G: Hosted Server"]
        G1[FastAPI Server Engine] --> G2[PostgreSQL & Redis Stack]
        G2 --> G3[Docker Compose with SSL Proxy]
    end

    subgraph Phase_H_I ["Phase H & I: Verification & Release"]
        HI1[12 Acceptance Tests Live] --> HI2[Production Release v1.0.0]
    end

    Phase_A --> Phase_B
    Phase_B --> Phase_C
    Phase_C --> Phase_D
    Phase_D --> Phase_E_F
    Phase_E_F --> Phase_G
    Phase_G --> Phase_H_I
```

---

## Detailed Phase Execution Plans

### Phase A: Complete Project Inventory & Root-Cause Audit (STATUS: COMPLETED)
- **Objective:** Exhaustively map the codebase, test live sockets, identify simulated pathways, and produce ground-truth documentation.
- **Deliverables:**
  - `OMNIFORGE_COMPLETE_PROJECT_INVENTORY.md`
  - `OMNIFORGE_CRITICAL_BUG_REPORT.md`
  - `OMNIFORGE_IMPLEMENTATION_ROADMAP.md`
  - Updated `DEVELOPMENT_STATUS.md`
- **Exit Gate:** All core defects diagnosed with file and line evidence.

---

### Phase B: Repair AI Model Engine & Live Streaming Pipeline (STATUS: NEXT)
- **Objective:** Eliminate all simulated `setTimeout()` chat responses and connect the React frontend directly to real AI models (Ollama, Gemini, Claude, OpenAI) via the desktop sidecar.
- **Key Tasks:**
  1. **Sidecar Inference Route (`sidecar.py`):**
     - Add `do_POST` route for `/api/chat/completions`.
     - Accept standard OpenAI/OMNIFORGE chat message schema (`messages`, `model`, `temperature`, `tools`, `stream`).
     - Route request through `UniversalModelClient.stream_completion()`.
     - Stream Server-Sent Events (SSE) `data: {"delta": "...", "done": false}` to client.
  2. **Frontend `sendMessage` Rewrite (`AppContext.tsx`):**
     - Completely eliminate `setTimeout()` block in `sendMessage()`.
     - Issue `fetch('http://127.0.0.1:8484/api/chat/completions', ...)` with `X-Omniforge-Token` header.
     - Parse SSE stream via `ReadableStreamDefaultReader` and update `assistantMsg.content` in real time.
     - Ensure conversational fast-path responds immediately without tools, while autonomous tasks display live thinking.
  3. **Multi-Model Support:**
     - Verify local streaming with `qwen2.5-coder:7b`.
     - Verify cloud streaming with Google Gemini / OpenAI when API keys are configured.
     - Support graceful fallback and user-facing error indicators when models time out or are offline.
- **Acceptance Criteria:**
  - User types "Hello" -> Real model generates token-by-token greeting in under 1 second.
  - User asks "Write a binary search in Python" -> Active model streams real Python code into the chat window.

---

### Phase C: Repair Autonomous Agent Execution & Code Repair
- **Objective:** Enable `AutonomousCodingEngine` to autonomously synthesize plans, generate code edits, run builds/tests, parse diagnostics, and iteratively repair failures.
- **Key Tasks:**
  1. **LLM Synthesis Integration:**
     - Connect `AutonomousCodingEngine` to `UniversalModelClient`.
     - In Stage 1 & 2 (`UNDERSTAND` & `ANALYZE`): Generate architectural context prompt.
     - In Stage 3 (`PLAN`): Prompt LLM to output structured JSON implementation steps.
     - In Stage 4 (`IMPLEMENT`): Prompt LLM to output precise surgical search/replace blocks or file contents.
  2. **Automated Feedback & Repair Loop:**
     - In Stage 7 (`DEBUG`): Feed stderr, build failures, or pytest failures back to LLM with the prompt: *"The following error occurred: {error}. Provide surgical replacement to fix it."*
     - Re-run Stage 5 & 6 up to `max_debug_retries` (default 3).
     - If all retries fail, trigger `RollbackEngine.rollback_to_checkpoint()`.
  3. **Live Execution Events:**
     - Stream stage transitions (`UNDERSTAND` -> `ANALYZE` -> ... -> `COMPLETE`) over SSE/WebSocket to the UI.
- **Acceptance Criteria:**
  - Given a buggy Python function, the autonomous agent identifies the bug, writes a fix, runs pytest, verifies the fix passes, and displays a unified git diff.

---

### Phase D: Real System Observability, Terminal PTY & Swarm Telemetry
- **Objective:** Connect frontend UI views to real operating system processes and live telemetry.
- **Key Tasks:**
  1. **Native Terminal PTY Bridge:**
     - Replace simulated terminal in `TerminalView.tsx` with a WebSocket connecting to `OperatingSystemIntegrationEngine`.
     - Support PowerShell and CMD interactive sessions on Windows, Bash/Zsh on Linux.
  2. **Live Swarm Orchestration Telemetry:**
     - Connect `AgentSwarmView.tsx` to Python `SwarmMessageBus`.
     - Display real agent states (`IDLE`, `PLANNING`, `EXECUTING`, `COMPLETED`) as agents process DAG tasks.

---

### Phase E: Complete Native Windows Desktop Application
- **Objective:** Deliver an installable and runnable Windows desktop application (`.exe`).
- **Key Tasks:**
  1. **Native Desktop Window Launcher (`desktop_launcher.py`):**
     - Provide a robust launcher wrapping the local web server and authenticated sidecar in a dedicated Edge App Mode / Chromium webview window.
     - Ensure Start Menu shortcut, desktop icon, and single-click startup.
  2. **Executable Packaging:**
     - Package the desktop launcher into an independent standalone Windows executable using PyInstaller / NSIS installer script (`apps/desktop/build/windows/installer.nsi`).
     - Generate verified setup executable in `dist-desktop/windows/OMNIFORGE_Studio_Setup.exe`.

---

### Phase F: Complete Linux Desktop Packaging
- **Objective:** Deliver native Linux distribution packages (AppImage, DEB, RPM, Flatpak).
- **Key Tasks:**
  1. **Linux Launcher (`omniforge-studio.sh`):**
     - Script verifying Python 3.10+, WebKitGTK / browser availability, and launching sidecar + UI.
  2. **Package Generation:**
     - Generate standalone AppImage with embedded runtime.
     - Generate Debian `.deb` package with dependencies (`libwebkit2gtk-4.1-0`, `gtk3`).
     - Generate RedHat/Fedora `.rpm` package.

---

### Phase G: Hosted Backend & Cloud Server Deployment
- **Objective:** Provide a production-grade remote server deployment stack for hosting OMNIFORGE on a VPS or cloud instance.
- **Key Tasks:**
  1. **Production ASGI Server (`deploy/server/main.py`):**
     - Wrap engine APIs in FastAPI with Uvicorn.
     - Support JWT user authentication, workspace persistence, and session management.
  2. **Production Docker Compose Stack (`deploy/docker-compose.prod.yml`):**
     - FastAPI Backend service.
     - PostgreSQL database container for user accounts, project metadata, and memory.
     - Redis container for message queues and task caching.
     - Nginx / Caddy container with automatic Let's Encrypt SSL/TLS termination and reverse proxying.

---

### Phase H: Security Audit & Automated End-to-End Acceptance Testing
- **Objective:** Execute all 12 platform acceptance tests against live services without mocks.
- **Test Scenarios:**
  1. Single Gemini provider multi-agent execution.
  2. Multi-key manager rotation and rate-limit backoff.
  3. Offline local LLM execution via Ollama (`qwen2.5-coder:7b`).
  4. Free model discovery and availability probe.
  5. Model capability comparison with benchmark citations.
  6. Autonomous coding agent: analyze, modify, build, test, and rollback.

---

### Phase I: Production Release v1.0.0 & Final Sign-Off
- **Objective:** Final build verification, documentation, checksum validation, and release distribution.
- **Deliverables:**
  - Windows installer `.exe` verified and tested.
  - Linux packages generated.
  - Docker images tagged and documented.
  - Clean `DEVELOPMENT_STATUS.md` signed off with 100% verified evidence.
