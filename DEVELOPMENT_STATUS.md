# OMNIFORGE — Development Status Tracker

> **Last Updated:** 2026-11-17
> **Current Phase:** Architecture Design (Complete)
> **Next Phase:** Foundation Implementation (Not Started)
> **Overall Progress:** Architecture 100% | Implementation 0%

---

## 1. Project Overview

OMNIFORGE is an open-source autonomous AI software engineering platform that unifies the capabilities of Claude Code, OpenAI Codex, Google Antigravity, Kimi, Cursor, Windsurf, OpenHands, and other AI development environments into a single extensible ecosystem. The platform is designed to run locally via a Tauri desktop shell, with a React/TypeScript frontend, a Python/FastAPI backend, and a provider-independent AI integration layer.

### Current State

The project has completed its **Architecture Design** phase. All eight core architecture documents have been authored, reviewed, and finalized. No implementation code has been written yet. The project is positioned at the transition point between design and development, pending final architecture approval before coding begins.

### Key Architecture Principles Established

- **AI Engine / Agent Engine Separation** — The model routing and inference layer is fully decoupled from the agent orchestration layer, allowing each to evolve, scale, and be tested independently.
- **Provider-Adapter Pattern** — Every AI provider (OpenAI, Anthropic, Google, Ollama, LM Studio, etc.) is accessed through a uniform adapter interface, enabling hot-swappable providers and multi-key rotation.
- **Plugin-First Extensibility** — Core platform capabilities are themselves implemented as plugins where feasible, ensuring the extension API is powerful enough for first-party use.
- **Universal Connector Architecture** — External tools, services, and protocols (MCP, LSP, DAP, Git, Docker) connect through a standardized connector interface.
- **Offline-First Where Possible** — Local model support via Ollama/LM Studio, SQLite as default database, and offline-capable UI ensure the platform functions without internet access for supported workflows.

### Technology Stack Summary

| Layer | Technology | Status |
|-------|-----------|--------|
| Frontend | React 18+, TypeScript 5+, Vite, Tailwind CSS, shadcn/ui, Monaco Editor | Selected |
| Backend | Python 3.11+, FastAPI, uvicorn, WebSockets | Selected |
| Desktop Shell | Tauri 2.x (Rust) | Selected |
| Database | SQLite (default), PostgreSQL (optional) | Selected |
| AI Integration | Provider-independent adapters, Ollama, LM Studio, OpenAI-compatible endpoints | Selected |
| Testing | Playwright (E2E), pytest (backend), Vitest (frontend) | Selected |
| Containerization | Docker, Docker Compose | Selected |
| Protocol Support | MCP (Model Context Protocol), LSP, DAP | Selected |
| Search | Vector search (local embeddings) | Selected |

---

## 2. Phase Status Dashboard

| Phase | Status | Progress | ETA | Dependencies |
|-------|--------|----------|-----|--------------|
| **Phase 0: Architecture Design** | ✅ Complete | 100% | Done | None |
| **Phase 1: Foundation** | 🔲 Not Started | 0% | TBD | Phase 0 approval |
| **Phase 2: AI Engine** | 🔲 Not Started | 0% | TBD | Phase 1 |
| **Phase 3: Agent Engine** | 🔲 Not Started | 0% | TBD | Phase 2 |
| **Phase 4: Frontend Shell** | 🔲 Not Started | 0% | TBD | Phase 1 |
| **Phase 5: Integration Layer** | 🔲 Not Started | 0% | TBD | Phases 2, 3, 4 |
| **Phase 6: Plugin System** | 🔲 Not Started | 0% | TBD | Phase 5 |
| **Phase 7: Advanced Features** | 🔲 Not Started | 0% | TBD | Phase 6 |
| **Phase 8: Polish and Release** | 🔲 Not Started | 0% | TBD | Phase 7 |

### Phase Descriptions

- **Phase 0 — Architecture Design:** Define all system architectures, data models, API contracts, and integration patterns. Produce eight comprehensive architecture documents.
- **Phase 1 — Foundation:** Project scaffolding, monorepo setup, Tauri shell, FastAPI skeleton, database layer, configuration system, logging, and CI/CD pipeline.
- **Phase 2 — AI Engine:** Provider adapters, model registry, routing engine, multi-key management, streaming infrastructure, token tracking, and local model integration.
- **Phase 3 — Agent Engine:** Agent lifecycle, orchestration framework, tool execution, context management, memory systems, single-provider and multi-provider swarm support.
- **Phase 4 — Frontend Shell:** React application shell, Monaco editor integration, terminal emulator, chat interface, file explorer, settings UI, and theme system.
- **Phase 5 — Integration Layer:** Tauri IPC bridge, WebSocket communication, frontend-backend state synchronization, real-time streaming UI, and error propagation.
- **Phase 6 — Plugin System:** Plugin loader, sandboxing, marketplace foundation, plugin API, lifecycle hooks, and core-as-plugin migration where appropriate.
- **Phase 7 — Advanced Features:** MCP server support, vector search, Docker integration, Git workflows, multi-workspace support, collaboration features, and advanced swarm patterns.
- **Phase 8 — Polish and Release:** Performance optimization, accessibility audit, documentation site, installer packaging, telemetry (opt-in), and v1.0 release candidate.

---

## 3. Architecture Documents Status

All eight architecture documents have been completed as part of Phase 0.

- [x] **MASTER_ARCHITECTURE.md** — System-wide architecture overview, layer definitions, component relationships, data flow, and cross-cutting concerns
- [x] **AI_ENGINE_ARCHITECTURE.md** — Provider adapters, model registry, routing engine, multi-key management, streaming, token tracking, local model support
- [x] **AGENT_ARCHITECTURE.md** — Agent lifecycle, orchestration, tool execution, context management, memory, single-provider and multi-provider swarms
- [x] **FRONTEND_ARCHITECTURE.md** — React application structure, Monaco integration, terminal emulator, chat UI, state management, theming, accessibility
- [x] **BACKEND_ARCHITECTURE.md** — FastAPI service layer, WebSocket management, async execution, database layer, session management, security
- [x] **PLUGIN_ARCHITECTURE.md** — Plugin loader, sandboxing, API surface, lifecycle hooks, marketplace design, dependency resolution, versioning
- [x] **CONNECTOR_ARCHITECTURE.md** — Universal connector interface, MCP protocol, LSP/DAP integration, Git connector, Docker connector, filesystem connector
- [x] **DATA_MODELS.md** — Database schemas, entity relationships, migration strategy, SQLite/PostgreSQL compatibility, caching layer, data lifecycle

### Document Cross-Reference Matrix

| Document | Depends On | Referenced By |
|----------|-----------|---------------|
| MASTER_ARCHITECTURE | None | All others |
| AI_ENGINE_ARCHITECTURE | MASTER | AGENT, BACKEND, DATA_MODELS |
| AGENT_ARCHITECTURE | MASTER, AI_ENGINE | BACKEND, FRONTEND, PLUGIN |
| FRONTEND_ARCHITECTURE | MASTER | BACKEND (API contracts), CONNECTOR |
| BACKEND_ARCHITECTURE | MASTER | AI_ENGINE, AGENT, FRONTEND, DATA_MODELS |
| PLUGIN_ARCHITECTURE | MASTER | AGENT, CONNECTOR, FRONTEND |
| CONNECTOR_ARCHITECTURE | MASTER, PLUGIN | AGENT, BACKEND |
| DATA_MODELS | MASTER, BACKEND | AI_ENGINE, AGENT, PLUGIN |

---

## 4. Component Implementation Status

### 4.1 Foundation Components

| Component | Status | Priority | Dependencies | Assignee | Notes |
|-----------|--------|----------|-------------|----------|-------|
| Monorepo scaffolding (Turborepo/Nx) | 🔲 Not Started | P0 | None | — | Workspace config for frontend, backend, desktop, shared |
| Tauri desktop shell | 🔲 Not Started | P0 | Monorepo | — | Tauri 2.x with Rust sidecar for Python process |
| FastAPI application skeleton | 🔲 Not Started | P0 | Monorepo | — | App factory, middleware stack, CORS, health endpoints |
| Configuration system | 🔲 Not Started | P0 | FastAPI skeleton | — | TOML/YAML config, env overrides, validation with Pydantic |
| Logging infrastructure | 🔲 Not Started | P0 | FastAPI skeleton | — | Structured logging, rotation, per-component log levels |
| SQLite database layer | 🔲 Not Started | P0 | FastAPI skeleton | — | Async SQLite via aiosqlite, migration framework (Alembic) |
| PostgreSQL adapter | 🔲 Not Started | P2 | SQLite layer | — | asyncpg, same migration framework, connection pooling |
| Error handling framework | 🔲 Not Started | P0 | FastAPI skeleton | — | Typed error hierarchy, error codes, frontend error mapping |
| CI/CD pipeline | 🔲 Not Started | P1 | Monorepo | — | GitHub Actions: lint, test, build, release drafts |
| Development environment setup | 🔲 Not Started | P0 | Monorepo | — | Docker Compose dev, pre-commit hooks, editorconfig |

### 4.2 AI Engine Components

| Component | Status | Priority | Dependencies | Assignee | Notes |
|-----------|--------|----------|-------------|----------|-------|
| Provider adapter interface | 🔲 Not Started | P0 | Foundation | — | Abstract base, capability declaration, health check contract |
| OpenAI adapter | 🔲 Not Started | P0 | Adapter interface | — | GPT-4o, o1, o3 support, function calling, vision |
| Anthropic adapter | 🔲 Not Started | P0 | Adapter interface | — | Claude 3.5/4, extended thinking, tool use |
| Google Gemini adapter | 🔲 Not Started | P0 | Adapter interface | — | Gemini 2.x, grounding, code execution |
| Ollama adapter | 🔲 Not Started | P0 | Adapter interface | — | Local model discovery, pull, health monitoring |
| LM Studio adapter | 🔲 Not Started | P1 | Adapter interface | — | OpenAI-compatible endpoint, model listing |
| Generic OpenAI-compatible adapter | 🔲 Not Started | P1 | Adapter interface | — | For self-hosted and third-party compatible APIs |
| Model registry | 🔲 Not Started | P0 | Adapter interface | — | Model metadata, capability tags, context window tracking |
| Routing engine | 🔲 Not Started | P0 | Model registry | — | Cost-aware, capability-matched, fallback chain routing |
| Multi-key manager | 🔲 Not Started | P0 | Provider adapters | — | Key rotation, rate limit tracking, per-key usage quotas |
| Streaming infrastructure | 🔲 Not Started | P0 | Provider adapters | — | SSE/WebSocket streaming, backpressure, chunked delivery |
| Token counter | 🔲 Not Started | P1 | Model registry | — | tiktoken for OpenAI, provider-specific tokenizers, estimation |
| Cost tracker | 🔲 Not Started | P1 | Token counter | — | Per-request, per-session, per-project cost aggregation |
| Response cache | 🔲 Not Started | P2 | Database layer | — | Deterministic request hashing, TTL, cache invalidation |
| Provider health monitor | 🔲 Not Started | P1 | Provider adapters | — | Latency tracking, error rate, circuit breaker pattern |

### 4.3 Agent Engine Components

| Component | Status | Priority | Dependencies | Assignee | Notes |
|-----------|--------|----------|-------------|----------|-------|
| Agent base class | 🔲 Not Started | P0 | AI Engine | — | Lifecycle hooks, state machine, capability declaration |
| Agent lifecycle manager | 🔲 Not Started | P0 | Agent base class | — | Create, start, pause, resume, stop, destroy |
| Orchestration framework | 🔲 Not Started | P0 | Lifecycle manager | — | Sequential, parallel, hierarchical execution modes |
| Tool execution runtime | 🔲 Not Started | P0 | Agent base class | — | Sandboxed tool calls, timeout, retry, result validation |
| Context manager | 🔲 Not Started | P0 | Agent base class | — | Context window packing, sliding window, summarization |
| Short-term memory | 🔲 Not Started | P0 | Context manager | — | Conversation history, working memory, session-scoped |
| Long-term memory | 🔲 Not Started | P1 | Database, Vector search | — | Persistent memory, semantic retrieval, cross-session |
| Single-provider swarm | 🔲 Not Started | P1 | Orchestration | — | Multiple agents sharing one provider, coordinated tasks |
| Multi-provider swarm | 🔲 Not Started | P2 | Single-provider swarm | — | Agents across providers, capability-based assignment |
| Task decomposition engine | 🔲 Not Started | P1 | Orchestration | — | Break complex tasks into subtasks, dependency graphs |
| Agent communication bus | 🔲 Not Started | P1 | Orchestration | — | Inter-agent messaging, shared blackboard, event bus |
| Execution sandbox | 🔲 Not Started | P0 | Tool execution | — | Process isolation, resource limits, filesystem jailing |
| Agent template system | 🔲 Not Started | P2 | Agent base class | — | Pre-built agent archetypes: coder, reviewer, researcher |

### 4.4 Frontend Components

| Component | Status | Priority | Dependencies | Assignee | Notes |
|-----------|--------|----------|-------------|----------|-------|
| React app shell | 🔲 Not Started | P0 | Monorepo | — | Vite, React Router, layout system, error boundaries |
| Theme system | 🔲 Not Started | P0 | App shell | — | Dark/light/system, CSS variables, shadcn/ui theming |
| Monaco Editor integration | 🔲 Not Started | P0 | App shell | — | Multi-tab, syntax highlighting, diff view, minimap |
| Terminal emulator | 🔲 Not Started | P0 | App shell | — | xterm.js, PTY via backend, multiple terminal sessions |
| Chat interface | 🔲 Not Started | P0 | App shell | — | Message rendering, markdown, code blocks, streaming |
| File explorer panel | 🔲 Not Started | P1 | App shell | — | Tree view, context menus, drag-drop, file operations |
| Settings UI | 🔲 Not Started | P1 | App shell | — | Provider config, model selection, key management |
| State management layer | 🔲 Not Started | P0 | App shell | — | Zustand stores, WebSocket sync, optimistic updates |
| Command palette | 🔲 Not Started | P1 | State management | — | Fuzzy search, keybindings, action registry |
| Notification system | 🔲 Not Started | P2 | State management | — | Toast, persistent alerts, action-required banners |
| Workspace manager UI | 🔲 Not Started | P2 | File explorer | — | Multi-project, workspace switching, recent projects |
| Agent dashboard | 🔲 Not Started | P2 | Chat interface | — | Agent status, resource usage, task progress, logs |
| Accessibility layer | 🔲 Not Started | P1 | App shell | — | ARIA labels, keyboard navigation, screen reader support |

### 4.5 Integration Components

| Component | Status | Priority | Dependencies | Assignee | Notes |
|-----------|--------|----------|-------------|----------|-------|
| Tauri IPC bridge | 🔲 Not Started | P0 | Tauri shell, FastAPI | — | Command/event system, serialization, error propagation |
| WebSocket manager | 🔲 Not Started | P0 | FastAPI, React app | — | Auto-reconnect, heartbeat, multiplexed channels |
| Frontend-backend state sync | 🔲 Not Started | P0 | WebSocket, State mgmt | — | Bidirectional sync, conflict resolution, offline queue |
| Streaming UI pipeline | 🔲 Not Started | P0 | Streaming infra, Chat UI | — | Token-by-token rendering, code block detection, abort |
| File system bridge | 🔲 Not Started | P0 | Tauri IPC | — | Read/write/watch via Tauri, path normalization |
| Process manager | 🔲 Not Started | P0 | Tauri IPC | — | Python sidecar lifecycle, crash recovery, port management |

### 4.6 Plugin System Components

| Component | Status | Priority | Dependencies | Assignee | Notes |
|-----------|--------|----------|-------------|----------|-------|
| Plugin loader | 🔲 Not Started | P1 | Foundation | — | Discovery, validation, dependency resolution, load order |
| Plugin API surface | 🔲 Not Started | P1 | Plugin loader | — | Hooks, extension points, service registration |
| Plugin sandbox | 🔲 Not Started | P1 | Plugin loader | — | Process isolation, capability-based permissions |
| Plugin manifest schema | 🔲 Not Started | P1 | None | — | JSON schema, capability declaration, dependency spec |
| Plugin lifecycle manager | 🔲 Not Started | P1 | Plugin loader | — | Install, enable, disable, update, uninstall |
| Marketplace foundation | 🔲 Not Started | P3 | Plugin system | — | Registry, search, install-from-URL, version management |

### 4.7 Connector Components

| Component | Status | Priority | Dependencies | Assignee | Notes |
|-----------|--------|----------|-------------|----------|-------|
| Connector interface | 🔲 Not Started | P1 | Foundation | — | Abstract base, capability negotiation, health contract |
| MCP server connector | 🔲 Not Started | P1 | Connector interface | — | MCP protocol client, tool discovery, stdio/SSE transport |
| Git connector | 🔲 Not Started | P1 | Connector interface | — | pygit2/gitpython, diff, commit, branch, merge operations |
| Docker connector | 🔲 Not Started | P2 | Connector interface | — | Container lifecycle, image management, exec, logs |
| Filesystem connector | 🔲 Not Started | P0 | Connector interface | — | Sandboxed read/write, watch, glob, search |
| LSP connector | 🔲 Not Started | P2 | Connector interface | — | Language Server Protocol client, diagnostics, completion |
| DAP connector | 🔲 Not Started | P3 | Connector interface | — | Debug Adapter Protocol, breakpoints, variable inspection |
| Vector search connector | 🔲 Not Started | P2 | Connector interface | — | Local embedding, FAISS/ChromaDB, semantic code search |

### 4.8 Security Components

| Component | Status | Priority | Dependencies | Assignee | Notes |
|-----------|--------|----------|-------------|----------|-------|
| Secure terminal execution | 🔲 Not Started | P0 | Process manager | — | PTY isolation, command allowlisting, output sanitization |
| Filesystem sandboxing | 🔲 Not Started | P0 | Filesystem connector | — | Workspace jailing, path traversal prevention |
| API key encryption | 🔲 Not Started | P0 | Config system | — | OS keychain integration, encrypted config file fallback |
| Plugin permission model | 🔲 Not Started | P1 | Plugin system | — | Capability-based access, user consent prompts |
| Session management | 🔲 Not Started | P1 | Backend | — | Token-based sessions, timeout, secure storage |

---

## 5. Technical Risks Register

| # | Risk | Severity | Likelihood | Mitigation Strategy | Status | Owner |
|---|------|----------|------------|---------------------|--------|-------|
| R1 | **Tauri + Python IPC performance** — Latency between Rust/Tauri frontend shell and Python backend sidecar may bottleneck real-time streaming and UI responsiveness | 🔴 High | 🟡 Medium | Use sidecar process with direct TCP/Unix socket communication rather than Tauri command round-trips for high-frequency data. Benchmark IPC latency early in Phase 1. Establish 50ms round-trip budget for interactive operations. Fall back to embedded HTTP server if Tauri sidecar IPC proves insufficient. | 🔲 Not Mitigated | — |
| R2 | **SQLite concurrency under multi-agent load** — Multiple agents performing simultaneous database writes may hit SQLite's single-writer lock, causing contention and agent stalls | 🟡 Medium | 🟡 Medium | Use WAL (Write-Ahead Logging) mode for concurrent reads. Implement write queue with batching for high-throughput scenarios. Design schema to minimize write contention (append-only patterns where possible). Provide PostgreSQL upgrade path for heavy workloads. Load test with 10+ concurrent agents in Phase 3. | 🔲 Not Mitigated | — |
| R3 | **Provider rate limiting across swarms** — Multi-agent swarms making parallel API calls may exhaust provider rate limits rapidly, causing cascading failures | 🔴 High | 🔴 High | Implement centralized rate limiter in multi-key manager that tracks per-key and per-organization limits. Use token bucket algorithm with provider-specific configurations. Support automatic key rotation on 429 responses. Implement exponential backoff with jitter. Add swarm-level request budgeting. | 🔲 Not Mitigated | — |
| R4 | **Plugin sandboxing complexity** — Achieving meaningful isolation for Python plugins without excessive performance overhead or developer friction is architecturally challenging | 🟡 Medium | 🟡 Medium | Start with process-level isolation using subprocess with restricted permissions. Define minimal capability-based permission model. Use allowlist approach for filesystem and network access. Defer full sandboxing (e.g., seccomp, namespaces) to post-v1 if process isolation proves adequate. Benchmark plugin call overhead. | 🔲 Not Mitigated | — |
| R5 | **Vector search scaling** — Local vector search with FAISS/ChromaDB may struggle with large codebases (100K+ files), causing slow semantic search and high memory usage | 🟡 Medium | 🟡 Medium | Use incremental indexing — only re-embed changed files. Implement tiered index: hot (current project) vs. cold (archived). Set configurable index size limits with graceful degradation. Benchmark with 50K and 100K file repositories. Consider chunk-level rather than file-level embeddings for memory efficiency. | 🔲 Not Mitigated | — |
| R6 | **MCP protocol stability** — The Model Context Protocol is relatively new and may undergo breaking changes, requiring adapter rewrites | 🟡 Medium | 🟡 Medium | Isolate MCP implementation behind connector interface so protocol changes do not propagate. Pin to specific MCP SDK versions. Monitor MCP specification repository for breaking change proposals. Maintain compatibility test suite against reference MCP servers. | 🔲 Not Mitigated | — |
| R7 | **Offline feature parity** — Maintaining equivalent functionality between online (cloud provider) and offline (local model) modes increases testing surface and may confuse users | 🟡 Medium | 🔴 High | Define explicit capability tiers: Tier 1 (works offline with local models), Tier 2 (requires cloud, gracefully degrades). Surface capability availability in UI clearly. Use capability tags on model registry to auto-disable features when selected model lacks support. Document offline limitations prominently. | 🔲 Not Mitigated | — |
| R8 | **Tauri 2.x maturity** — Tauri 2.x is newer than Electron and may have undiscovered bugs, missing APIs, or ecosystem gaps for complex desktop application patterns | 🟡 Medium | 🟡 Medium | Build Tauri integration as a thin shell layer so the application can theoretically run as a web app without Tauri. Monitor Tauri issue tracker and Discord. Contribute upstream fixes where encountered. Maintain a "web mode" fallback for development and testing. | 🔲 Not Mitigated | — |
| R9 | **Cross-platform Python sidecar distribution** — Bundling a Python runtime with Tauri for Windows, macOS, and Linux introduces packaging complexity and large binary sizes | 🟡 Medium | 🟡 Medium | Use PyInstaller or Nuitka to create standalone Python executables per platform. Explore embedded Python (PyO3) as an alternative for critical paths. Target a maximum 150MB installer size. Test packaging pipeline early in Phase 1. Consider optional system Python detection as lightweight alternative. | 🔲 Not Mitigated | — |

---

## 6. Architectural Dependencies Graph

```mermaid
flowchart TD
    subgraph Phase0["Phase 0: Architecture"]
        ARCH["Architecture Documents"]
    end

    subgraph Phase1["Phase 1: Foundation"]
        MONO["Monorepo Setup"]
        TAURI["Tauri Shell"]
        FASTAPI["FastAPI Skeleton"]
        CONFIG["Config System"]
        DB["Database Layer"]
        LOG["Logging"]
        CI["CI/CD Pipeline"]
        ERR["Error Framework"]
    end

    subgraph Phase2["Phase 2: AI Engine"]
        ADAPTER["Provider Adapter Interface"]
        OPENAI["OpenAI Adapter"]
        ANTH["Anthropic Adapter"]
        GEMINI["Gemini Adapter"]
        OLLAMA["Ollama Adapter"]
        REGISTRY["Model Registry"]
        ROUTER["Routing Engine"]
        MULTIKEY["Multi-Key Manager"]
        STREAM["Streaming Infra"]
        TOKENS["Token Counter"]
    end

    subgraph Phase3["Phase 3: Agent Engine"]
        AGENTBASE["Agent Base Class"]
        LIFECYCLE["Lifecycle Manager"]
        ORCH["Orchestration Framework"]
        TOOLS["Tool Execution Runtime"]
        CTX["Context Manager"]
        MEM_SHORT["Short-Term Memory"]
        MEM_LONG["Long-Term Memory"]
        SWARM_SP["Single-Provider Swarm"]
        SWARM_MP["Multi-Provider Swarm"]
        SANDBOX_EXEC["Execution Sandbox"]
    end

    subgraph Phase4["Phase 4: Frontend"]
        REACT["React App Shell"]
        MONACO["Monaco Editor"]
        TERMINAL["Terminal Emulator"]
        CHAT["Chat Interface"]
        FILEEXP["File Explorer"]
        STATEMGMT["State Management"]
    end

    subgraph Phase5["Phase 5: Integration"]
        IPC["Tauri IPC Bridge"]
        WS["WebSocket Manager"]
        SYNC["State Sync"]
        STREAM_UI["Streaming UI Pipeline"]
        FSBR["File System Bridge"]
        PROCMGR["Process Manager"]
    end

    subgraph Phase6["Phase 6: Plugins and Connectors"]
        PLUGLOAD["Plugin Loader"]
        PLUGAPI["Plugin API"]
        PLUGSAND["Plugin Sandbox"]
        CONN["Connector Interface"]
        MCP["MCP Connector"]
        GIT["Git Connector"]
        DOCKER["Docker Connector"]
        VECSEARCH["Vector Search"]
    end

    %% Phase 0 to Phase 1
    ARCH --> MONO
    ARCH --> TAURI
    ARCH --> FASTAPI

    %% Phase 1 internal
    MONO --> TAURI
    MONO --> FASTAPI
    MONO --> CI
    FASTAPI --> CONFIG
    FASTAPI --> DB
    FASTAPI --> LOG
    FASTAPI --> ERR

    %% Phase 1 to Phase 2
    CONFIG --> ADAPTER
    DB --> REGISTRY
    ERR --> ADAPTER
    LOG --> ADAPTER
    FASTAPI --> STREAM

    %% Phase 2 internal
    ADAPTER --> OPENAI
    ADAPTER --> ANTH
    ADAPTER --> GEMINI
    ADAPTER --> OLLAMA
    ADAPTER --> REGISTRY
    REGISTRY --> ROUTER
    ADAPTER --> MULTIKEY
    ADAPTER --> STREAM
    REGISTRY --> TOKENS

    %% Phase 2 to Phase 3
    ROUTER --> AGENTBASE
    STREAM --> AGENTBASE

    %% Phase 3 internal
    AGENTBASE --> LIFECYCLE
    LIFECYCLE --> ORCH
    AGENTBASE --> TOOLS
    AGENTBASE --> CTX
    CTX --> MEM_SHORT
    DB --> MEM_LONG
    ORCH --> SWARM_SP
    SWARM_SP --> SWARM_MP
    TOOLS --> SANDBOX_EXEC

    %% Phase 1 to Phase 4
    MONO --> REACT

    %% Phase 4 internal
    REACT --> MONACO
    REACT --> TERMINAL
    REACT --> CHAT
    REACT --> FILEEXP
    REACT --> STATEMGMT

    %% Phase 4 + Phase 1 to Phase 5
    TAURI --> IPC
    FASTAPI --> WS
    REACT --> IPC
    STATEMGMT --> SYNC
    WS --> SYNC
    STREAM --> STREAM_UI
    CHAT --> STREAM_UI
    IPC --> FSBR
    IPC --> PROCMGR

    %% Phase 5 to Phase 6
    FASTAPI --> CONN
    PLUGLOAD --> PLUGAPI
    PLUGAPI --> PLUGSAND
    CONN --> MCP
    CONN --> GIT
    CONN --> DOCKER
    CONN --> VECSEARCH
    MEM_LONG --> VECSEARCH
```

### Critical Path

The longest dependency chain that determines minimum time-to-functional-prototype:

```
Architecture → Monorepo → FastAPI Skeleton → Config System → Provider Adapter Interface
→ Model Registry → Routing Engine → Agent Base Class → Lifecycle Manager
→ Orchestration Framework → Single-Provider Swarm
```

This chain must be executed sequentially. Parallel work is possible on the frontend track (React App Shell → Monaco/Terminal/Chat) once the monorepo is set up, but full integration requires both tracks to converge at Phase 5.

---

## 7. Known Technical Debt

No technical debt has been accumulated yet, as the project is in the pre-implementation phase. This section establishes the tracking format for future use.

### Debt Tracking Format

| ID | Description | Category | Severity | Introduced In | Target Resolution | Status | Notes |
|----|-------------|----------|----------|---------------|-------------------|--------|-------|
| TD-001 | *(Example)* Hardcoded timeout values in provider adapters | Code Quality | Low | Phase 2 | Phase 5 | Open | Move to configuration system |

### Debt Categories

- **Code Quality** — Shortcuts, hardcoded values, missing abstractions, copy-paste patterns
- **Testing** — Missing test coverage, flaky tests, untested edge cases
- **Performance** — Known slow paths, unoptimized queries, missing caching
- **Security** — Temporary permission bypasses, placeholder auth, unvalidated inputs
- **Documentation** — Outdated docs, missing API documentation, undocumented behavior
- **Architecture** — Deviations from architecture documents, temporary workarounds

### Debt Review Cadence

Technical debt will be reviewed at the end of each implementation phase. Debt items with severity "High" or above must be resolved before the phase is marked complete. A debt budget of no more than 15 open items per category will be maintained — exceeding this triggers a mandatory debt reduction sprint.

---

## 8. Decision Log

### ADR-001: Tauri Over Electron

| Field | Value |
|-------|-------|
| **Decision** | Use Tauri 2.x as the desktop shell instead of Electron |
| **Date** | 2026-11-17 |
| **Status** | Accepted |
| **Context** | OMNIFORGE requires a desktop application shell that can host a web-based frontend, manage native processes (Python sidecar), and provide filesystem access. The two mature options are Electron and Tauri. |
| **Rationale** | Tauri produces significantly smaller binaries (10-20MB vs 150MB+), uses less memory at runtime (system webview vs bundled Chromium), provides Rust-native security features, and has first-class support for sidecar processes. The Rust core aligns with performance requirements for IPC-heavy workloads. Tauri 2.x adds stable mobile support and improved plugin APIs. |
| **Trade-offs** | Smaller ecosystem than Electron. System webview means rendering differences across platforms. Rust learning curve for contributors modifying the shell layer. Fewer battle-tested examples for complex desktop patterns. |
| **Alternatives Considered** | Electron (rejected: bloat, memory usage), Neutralinojs (rejected: less mature, limited API surface), pure web app (rejected: need native filesystem and process access) |

### ADR-002: FastAPI Over Django

| Field | Value |
|-------|-------|
| **Decision** | Use FastAPI as the Python backend framework instead of Django |
| **Date** | 2026-11-17 |
| **Status** | Accepted |
| **Context** | The backend must handle WebSocket connections for real-time streaming, async AI provider calls, concurrent agent execution, and a REST API for frontend communication. |
| **Rationale** | FastAPI is async-native (built on Starlette/uvicorn), provides automatic OpenAPI documentation, has first-class WebSocket support, and uses Pydantic for request/response validation. Its lightweight nature fits the sidecar deployment model better than Django's batteries-included approach. The async foundation is essential for non-blocking AI provider calls and agent concurrency. |
| **Trade-offs** | No built-in ORM (using SQLAlchemy separately), no admin panel, requires assembling more components manually than Django provides out of the box. |
| **Alternatives Considered** | Django + Channels (rejected: heavier, async is bolted on), Flask (rejected: no async, no WebSocket), Litestar (rejected: smaller community, less ecosystem support) |

### ADR-003: SQLite as Default Database

| Field | Value |
|-------|-------|
| **Decision** | Use SQLite as the default database with PostgreSQL as an optional upgrade |
| **Date** | 2026-11-17 |
| **Status** | Accepted |
| **Context** | OMNIFORGE is a desktop application that must work offline and without external service dependencies. Data includes configuration, session history, agent state, and project metadata. |
| **Rationale** | SQLite requires zero configuration, runs embedded in the application process, supports offline operation natively, and handles the typical single-user desktop workload well. WAL mode provides adequate concurrent read performance. The upgrade path to PostgreSQL ensures scalability for power users or server deployments. Using SQLAlchemy as the ORM layer abstracts the database engine and makes the switch transparent. |
| **Trade-offs** | Single-writer limitation may bottleneck under heavy multi-agent concurrent writes. No built-in full-text search as capable as PostgreSQL. No network-accessible database for multi-machine setups without PostgreSQL. |
| **Alternatives Considered** | PostgreSQL-only (rejected: requires external process, blocks offline use), DuckDB (rejected: optimized for analytics not OLTP), LevelDB/RocksDB (rejected: key-value only, no relational queries) |

### ADR-004: Provider-Adapter Pattern

| Field | Value |
|-------|-------|
| **Decision** | Access all AI providers through a uniform adapter interface with a common request/response contract |
| **Date** | 2026-11-17 |
| **Status** | Accepted |
| **Context** | OMNIFORGE must support OpenAI, Anthropic, Google, Ollama, LM Studio, and any OpenAI-compatible endpoint. Each provider has different APIs, authentication, streaming formats, and capabilities. |
| **Rationale** | The adapter pattern decouples the agent engine from provider specifics. Adding a new provider requires implementing a single adapter class without modifying any agent or routing code. The uniform interface enables the routing engine to make provider-agnostic decisions based on model capabilities, cost, and availability. Multi-key management and rate limiting are centralized at the adapter layer. |
| **Trade-offs** | Lowest-common-denominator risk — provider-specific features (e.g., Anthropic's extended thinking, Google's grounding) must be exposed through capability extensions rather than the base interface, adding complexity. Adapter maintenance burden increases with each provider. |
| **Alternatives Considered** | Direct provider SDK integration (rejected: tight coupling, duplicate logic), LiteLLM as abstraction layer (rejected: external dependency, less control over streaming and error handling, opaque routing) |

### ADR-005: AI Engine / Agent Engine Separation

| Field | Value |
|-------|-------|
| **Decision** | The AI model engine (providers, routing, streaming) and the agent engine (orchestration, tools, memory) are architecturally separate systems communicating through a defined internal API |
| **Date** | 2026-11-17 |
| **Status** | Accepted |
| **Context** | Many AI development tools tightly couple the model interaction layer with agent behavior, making it difficult to swap models, add providers, or modify agent patterns independently. |
| **Rationale** | Separation enables: (1) testing agents with mock model responses, (2) swapping providers without touching agent code, (3) evolving routing logic without agent regressions, (4) running the same agent definition against different models for comparison, (5) independent scaling of model connection pools and agent execution pools. This is the foundational architectural decision that enables multi-provider swarms. |
| **Trade-offs** | Additional abstraction layer adds latency (bounded by internal API call overhead, expected sub-millisecond). More interfaces to maintain. Developers must understand the boundary to contribute effectively. |
| **Alternatives Considered** | Monolithic AI+Agent layer (rejected: coupling prevents multi-provider swarms and independent testing), microservice split (rejected: overkill for desktop application, adds deployment complexity) |

### ADR-006: Monorepo Structure

| Field | Value |
|-------|-------|
| **Decision** | Organize all OMNIFORGE code (frontend, backend, desktop shell, shared types, documentation) in a single monorepo |
| **Date** | 2026-11-17 |
| **Status** | Accepted |
| **Context** | The project spans multiple languages (TypeScript, Python, Rust) and deployment targets (web, desktop, backend). Code sharing and coordinated versioning are essential. |
| **Rationale** | A monorepo enables atomic commits across frontend and backend, shared type definitions, unified CI/CD, and simplified dependency management. Turborepo or Nx can handle polyglot builds. Shared TypeScript types can be generated from Python Pydantic models, ensuring API contract consistency. |
| **Trade-offs** | Larger repository size. CI must be smart about running only affected pipelines. Contributors working on a single layer still clone the entire repository. |
| **Alternatives Considered** | Polyrepo (rejected: coordination overhead, version drift between frontend and backend APIs), git submodules (rejected: poor developer experience, merge complexity) |

---

## 9. Next Steps

### Immediate Action Items (Post-Architecture Approval)

These tasks should be executed in order, with parallelization where noted.

#### Step 1: Project Scaffolding (Week 1)

- [ ] Initialize monorepo with package manager workspace configuration
- [ ] Set up directory structure: `apps/desktop`, `apps/web`, `packages/backend`, `packages/shared`, `docs/`
- [ ] Configure TypeScript, ESLint, Prettier for frontend packages
- [ ] Configure Python project with pyproject.toml, ruff, mypy for backend
- [ ] Set up Rust/Cargo configuration for Tauri shell
- [ ] Create root `docker-compose.yml` for development environment
- [ ] Initialize Git repository with `.gitignore`, `.editorconfig`, branch protection rules
- [ ] Set up pre-commit hooks (lint, format, type-check)

#### Step 2: Foundation Layer (Weeks 2-3)

*Can be parallelized between frontend and backend tracks.*

**Backend Track:**
- [ ] Create FastAPI application factory with middleware stack
- [ ] Implement configuration system (TOML parsing, environment overrides, Pydantic validation)
- [ ] Set up SQLite database layer with async support (aiosqlite)
- [ ] Configure Alembic for database migrations
- [ ] Implement structured logging with per-component log levels
- [ ] Define error hierarchy and error code system
- [ ] Write health check and system info endpoints
- [ ] Set up pytest with fixtures, factories, and async test support

**Frontend Track:**
- [ ] Scaffold React application with Vite
- [ ] Configure Tailwind CSS and shadcn/ui component library
- [ ] Implement application shell layout (sidebar, main content, bottom panel)
- [ ] Set up Zustand state management stores
- [ ] Create theme system (dark/light/system detection)
- [ ] Set up Vitest with component testing utilities

**Desktop Track:**
- [ ] Initialize Tauri 2.x project
- [ ] Configure sidecar process management for Python backend
- [ ] Implement basic IPC commands (health check, config read/write)
- [ ] Set up Tauri build pipeline for dev and release

#### Step 3: CI/CD Pipeline (Week 2, parallel with Step 2)

- [ ] Configure GitHub Actions for multi-language CI
- [ ] Set up lint, type-check, and test jobs for each package
- [ ] Configure build jobs for Tauri (Windows, macOS, Linux)
- [ ] Set up release draft automation
- [ ] Configure dependency update automation (Dependabot/Renovate)

#### Step 4: First Vertical Slice (Weeks 4-5)

- [ ] Implement one provider adapter (OpenAI) end-to-end
- [ ] Create minimal model registry with the OpenAI adapter registered
- [ ] Implement basic streaming from provider to WebSocket to frontend
- [ ] Display streamed response in a minimal chat interface
- [ ] Execute the full path: user types message → frontend → Tauri IPC → backend → OpenAI → streamed response → frontend display

> [!IMPORTANT]
> The first vertical slice (Step 4) is the most critical milestone. It validates the entire architecture by proving that data flows correctly through every layer of the stack. If this slice reveals architectural problems, they must be resolved before proceeding to Phase 2 in full.

---

## 10. Contributing Guide Stub

### Welcome to OMNIFORGE

Thank you for your interest in contributing to OMNIFORGE. This section provides orientation for new contributors. A full `CONTRIBUTING.md` will be published when the project enters active development.

### Getting Oriented

1. **Read the architecture documents** — Start with `MASTER_ARCHITECTURE.md` for the system overview, then read the document specific to your area of interest.
2. **Understand the dependency graph** — Section 6 of this document shows what blocks what. Pick work items that have their dependencies satisfied.
3. **Review the decision log** — Section 8 explains why key technology choices were made. Understanding these prevents re-litigating settled decisions.
4. **Check the risk register** — Section 5 identifies known challenges. If you have expertise in any risk area, your input on mitigation strategies is valuable.

### Repository Structure (Planned)

```
omniforge/
├── apps/
│   ├── desktop/          # Tauri shell (Rust)
│   └── web/              # React frontend (TypeScript)
├── packages/
│   ├── backend/          # FastAPI backend (Python)
│   │   ├── ai_engine/    # Provider adapters, routing, streaming
│   │   ├── agent_engine/ # Agent lifecycle, orchestration, tools
│   │   ├── connectors/   # MCP, Git, Docker, filesystem
│   │   ├── plugins/      # Plugin loader, sandbox, API
│   │   ├── api/          # REST and WebSocket endpoints
│   │   ├── db/           # Database models, migrations
│   │   └── core/         # Config, logging, errors, security
│   └── shared/           # Shared types, constants, utilities
├── plugins/              # Built-in plugins
├── docs/                 # Architecture docs, guides, API reference
├── scripts/              # Build, dev, and utility scripts
├── tests/                # Integration and E2E tests
│   ├── integration/
│   └── e2e/
├── docker-compose.yml
├── package.json          # Monorepo root
├── pyproject.toml        # Python project config
└── Cargo.toml            # Rust workspace config
```

### Development Prerequisites

| Tool | Version | Purpose |
|------|---------|---------|
| Node.js | 20+ LTS | Frontend build, monorepo tooling |
| Python | 3.11+ | Backend runtime |
| Rust | stable (latest) | Tauri shell compilation |
| Docker | 24+ | Development services, testing |
| Git | 2.40+ | Version control |

### Contribution Areas

| Area | Language | Difficulty | Good First Issue? |
|------|----------|------------|-------------------|
| Provider adapters | Python | Medium | Yes — follow the adapter interface pattern |
| Frontend components | TypeScript/React | Medium | Yes — shadcn/ui component additions |
| Connector implementations | Python | Medium | Yes — follow the connector interface pattern |
| Agent templates | Python | Hard | No — requires deep understanding of agent engine |
| Tauri shell | Rust | Hard | No — requires Tauri and IPC expertise |
| Plugin system | Python | Hard | No — security-sensitive sandboxing |
| Documentation | Markdown | Easy | Yes — always welcome |
| Testing | Python/TypeScript | Medium | Yes — test coverage is always needed |

### Code Standards

- **Python:** Formatted with `ruff`, type-checked with `mypy`, tested with `pytest`
- **TypeScript:** Formatted with `Prettier`, linted with `ESLint`, tested with `Vitest`
- **Rust:** Formatted with `rustfmt`, linted with `clippy`, tested with `cargo test`
- **Commits:** Conventional Commits format (`feat:`, `fix:`, `docs:`, `refactor:`, `test:`, `chore:`)
- **PRs:** Must include tests, pass CI, and reference an issue or architecture document section

### Communication

- **Issues:** Use GitHub Issues for bugs, feature requests, and architecture discussions
- **Discussions:** Use GitHub Discussions for open-ended questions and proposals
- **Architecture Changes:** Any change to an architecture document requires an ADR (Architecture Decision Record) added to the Decision Log

---

## Appendix: Status Legend

| Icon | Meaning |
|------|---------|
| ✅ | Complete |
| 🔄 | In Progress |
| 🔲 | Not Started |
| ⚠️ | Blocked |
| ❌ | Cancelled |
| 🔴 | High severity/likelihood |
| 🟡 | Medium severity/likelihood |
| 🟢 | Low severity/likelihood |
| P0 | Critical — must be in first working build |
| P1 | High — required for MVP |
| P2 | Medium — important but can follow MVP |
| P3 | Low — nice to have, post-v1 |

---

*This is a living document. It will be updated as the project progresses through implementation phases. All dates, assignments, and estimates will be filled in as development begins.*
