# OMNIFORGE — Master System Architecture

> **Document Version:** 1.0.0  
> **Status:** Final Architectural Proposal  
> **Target Release:** OMNIFORGE v0.1.0-alpha  
> **Architecture Lead:** Principal Software Architect & Technical Lead  

---

## 1. Executive Summary

### 1.1 Mission Statement
OMNIFORGE is an open-source, autonomous AI software engineering platform engineered to unify and transcend the capabilities of isolated developer tools—including Claude Code, OpenAI Codex, Google Antigravity, Kimi, Cursor, Windsurf, and OpenHands—into a single extensible, vendor-independent desktop and server ecosystem.

Modern software development requires fluid transitions between micro-assistance (inline code completion, chat explanations, refactoring) and macro-autonomy (end-to-end bug reproduction, multi-file architectural migrations, self-testing pull requests, and multi-agent consensus verification). Existing tooling is deeply fragmented, locked to proprietary model providers, or constrained by rigid client architectures. OMNIFORGE addresses this by delivering a modular, local-first, multi-provider platform capable of running fully offline on local silicon or scaling to multi-provider agent swarms across enterprise infrastructures.

### 1.2 Architectural Philosophy
1. **Strict Decoupling of Concerns:** The engine that talks to neural models must know nothing about agentic task loops; the agent orchestration system must know nothing about model provider quirks; the user interface must be isolated from execution engines via standard protocols.
2. **Provider-Agnostic & Model-Agnostic:** Any LLM conforming to OpenAI-compatible, Anthropic, Google Gemini, Ollama, LM Studio, or local vLLM formats can be seamlessly plugged in, dynamically swapped, load-balanced, or chained.
3. **Local-First & Offline-Capable:** Core capabilities (code navigation, semantic search, terminal execution, and local reasoning via Ollama or LM Studio) operate without an internet connection.
4. **Defense-in-Depth Security:** Autonomous code execution carries systemic risk. Terminal, filesystem, and network interactions must pass strict sandboxing, path isolation, cryptographic key management, and explicit user-grant authorization policies.
5. **Universal Extensibility:** Built-in capabilities and third-party extensions share identical APIs through our Plugin Framework, Model Context Protocol (MCP) servers, and Universal Connector Architecture.

---

## 2. High-Level System Architecture

OMNIFORGE operates as a multi-tier hybrid architecture combining a native desktop shell (Tauri), a high-performance reactive user interface (React + TypeScript + Monaco Editor), an asynchronous application engine (Python + FastAPI + WebSockets), and isolated execution runtimes (Native Sandbox, Docker, and MCP Hosts).

```mermaid
flowchart TD
    subgraph DesktopShell["Desktop Shell (Tauri 2.0 / Rust)"]
        NativeWindow["Native Window & OS Menus"]
        SystemTray["System Tray & Global Hotkeys"]
        SecureStorageBridge["OS Keychain Bridge (AES-256)"]
        NativeProcessMgr["Backend Process Supervisor"]
    end

    subgraph ClientUI["Client Frontend Layer (Vite + React + TS)"]
        ShellUI["App Shell & Navigation (shadcn/ui, Tailwind)"]
        MonacoCore["Monaco Multi-Buffer Editor & Diff Engine"]
        TerminalUI["xterm.js Interactive PTY Terminal"]
        AgentDash["Swarm Dashboard & Observability Canvas"]
        PluginSlots["Generative UI & Plugin Extension Slots"]
        WSClient["WebSocket Protocol Client & State Sync"]
    end

    subgraph CoreBackend["Core Engine Backend (Python 3.11+ / FastAPI)"]
        API_Gateway["API Gateway (REST & WebSocket Multiplexer)"]
        EventBus["Internal Async Event Bus (In-Memory Pub/Sub)"]
        
        subgraph ModelTier["Model & Provider Tier (Provider-Independent)"]
            Router["Intelligent Model Router & Fallback Chain"]
            KeyVault["Multi-Key Rotation & Token Quota Manager"]
            Adapters["Unified Model Adapters (Ollama, LM Studio, OpenAI, Anthropic, Google)"]
        end

        subgraph AgentTier["Agent & Swarm Orchestration Tier"]
            Orchestrator["Swarm Orchestrator & Task Decomposer"]
            AgentRuntime["Agent Execution Loop (Sense -> Plan -> Act -> Observe)"]
            AgentPool["Specialized Agent Pool (Coder, Terminal, Planner, Reviewer, Browser)"]
            MemorySystem["Dual Memory (Short-Term Window + Long-Term Vector Index)"]
        end

        subgraph ExtensibilityTier["Extensibility & Integration Tier"]
            PluginHost["Plugin Manager & Lifecycle Sandbox"]
            MCPClient["Model Context Protocol (MCP) Client Pool"]
            Connectors["Universal Connectors (Git, Docker, Playwright, LSP)"]
        end

        subgraph PersistenceTier["Storage & Indexing Tier"]
            SQLStorage["Relational Engine (SQLite Default / PostgreSQL Enterprise)"]
            VectorStorage["Vector Index (sqlite-vss / Chroma / pgvector)"]
            AuditLogger["Tamper-Evident Execution Audit Log"]
        end
    end

    subgraph ExecutionRuntimes["Execution & Tooling Runtimes"]
        LocalSandbox["Filesystem Scoped Sandbox & OS PTY"]
        DockerEnv["Docker Isolation Container (Optional)"]
        HeadlessBrowser["Playwright Headless Browser Worker"]
        ExtMCPServers["External MCP Servers (Filesystem, DB, GitHub, APIs)"]
    end

    DesktopShell --> ClientUI
    NativeProcessMgr --> CoreBackend
    ClientUI <-->|WebSocket & Localhost REST| API_Gateway
    API_Gateway --> EventBus
    EventBus <--> AgentTier
    AgentTier -->|Invoke Inferences| ModelTier
    AgentTier -->|Execute Tools| ExtensibilityTier
    ExtensibilityTier --> ExecutionRuntimes
    CoreBackend <--> PersistenceTier
```

---

## 3. Core Architectural Principles

### 3.1 Separation of AI Model Engine from Agent Engine
A foundational design flaw in first-generation AI coding tools is tight coupling between model inference and agent loop logic. In OMNIFORGE:
- **AI Model Engine:** Responsible solely for protocol normalization, prompt streaming, token estimation, rate-limit enforcement, provider failover, multiple API-key cycling, and raw tool-call decoding. It possesses zero domain knowledge of what an agent, git repository, or build system is.
- **Agent Engine:** Responsible for goal decomposition, step-by-step reasoning, context construction, tool selection, action verification, error recovery, and collaborative multi-agent communication. The Agent Engine treats the Model Engine strictly as an abstract computation oracle.

### 3.2 Separation of Providers from Model Routing
Model endpoints and model selection policies are distinct abstraction layers:
- **Providers:** Define raw connection parameters, credentials, protocol adapters (e.g., SSE streams vs. chunked WebSocket), and health checks.
- **Model Router:** Implements intelligent routing rules based on cost, latency, context-window requirements, task domain (e.g., fast local 7B model for code completion vs. frontier model for system design), active quotas, and fallback cascades.

### 3.3 Separation of Agent Orchestration from Individual Agents
- **Individual Agents:** Self-contained state machines executing within bounded roles (e.g., `CodingAgent`, `ReviewAgent`, `TerminalAgent`). Each maintains its local context, assigned tools, and prompt constraints.
- **Agent Orchestrator:** Manages topological execution graphs, task dispatching, inter-agent messaging, shared blackboard memory, conflict resolution, consensus verification, and token budget governance across swarms.

### 3.4 Extensible Plugin & Universal Connector Architecture
- The **Plugin System** enables third-party contributors to declare custom tools, lifecycle hooks (e.g., `pre_code_generation`, `post_tool_execution`), generative UI components, and custom agent archetypes without modifying core codebase files.
- The **Universal Connector Architecture** standardizes tool abstraction, wrapping Model Context Protocol (MCP) endpoints, Language Server Protocol (LSP) daemons, Debug Adapter Protocol (DAP) targets, Playwright browser instances, and Docker containers into uniform tool interfaces.

### 3.5 Local-First & Offline Operation
OMNIFORGE is fully functional in air-gapped and disconnected environments:
- Local database storage via SQLite (zero external network requirements).
- Local embeddings and vector search via embedded vector engines (`sqlite-vss` / local HuggingFace embeddings).
- Local inference via native Ollama or LM Studio endpoints.
- UI assets bundled completely within the Tauri application binary.

---

## 4. Subsystem Deep-Dive

### 4.1 Frontend Layer
- **Framework:** React 18+ with TypeScript 5 (Strict Mode).
- **Bundler & Build Tool:** Vite with Hot Module Replacement (HMR).
- **Styling & Component Library:** Tailwind CSS coupled with shadcn/ui primitives built on Radix UI, providing accessible, themeable, high-density development controls.
- **Code Editor & Diff Viewer:** Monaco Editor (`@monaco-editor/react`), supporting syntax highlighting, Language Server Protocol (LSP) bridges, inline semantic completions, split-pane three-way diffing, and gutter decorations.
- **Terminal Emulator:** `xterm.js` with WebGL addon and PTY WebSocket streaming, providing full VT100/ANSI terminal emulation with split-terminal workflows.
- **State Management:** Zustand for ultra-lightweight client-side UI state, TanStack Query for server state caching, and native WebSocket listeners for streaming agent events.

### 4.2 Desktop Shell (Tauri)
- **Framework:** Tauri 2.0 (Rust backend, webview frontend).
- **Operating Systems Supported:** Windows 10/11 (x64, ARM64), macOS 12+ (Apple Silicon & Intel), Linux (Ubuntu 20.04+, Debian, Fedora).
- **Responsibilities:**
  - Native window framing, multi-window layout persistence, and title bar customizations.
  - Lifecycle supervision of the local Python FastAPI backend process (spawning, port negotiation, health checks, clean shutdown).
  - Secure hardware-backed storage bridge for API credentials using OS-native Keychains (Windows Credential Manager, macOS Keychain, Linux Secret Service / Keyutils).
  - Native file dialogs, system notifications, and shell protocol handling (`omniforge://`).

### 4.3 Backend Core (FastAPI & Async IO)
- **Runtime:** Python 3.11+ using `asyncio` event loops.
- **Web Framework:** FastAPI for type-safe REST endpoints and high-concurrency WebSocket multiplexing.
- **Process Model:** Single-process event loop for orchestration, with isolated sub-processes and thread pools for CPU-intensive tasks (AST parsing, vector embedding generation, terminal command execution).
- **Inter-Process Communication (IPC):** Unix domain sockets or localhost loopback TCP with dynamic token-based mutual authentication between Tauri, React, and FastAPI.

### 4.4 AI Model Engine
The AI Model Engine abstracts all model interactions behind a standardized contract:
- **`BaseProvider` & `BaseModelAdapter`:** Common abstractions handling payload formatting, function call serialization, token counting (via `tiktoken` and provider-specific tokenizers), and streaming token delivery.
- **Supported Providers:**
  - Local: Ollama, LM Studio, vLLM, LocalAI, text-generation-webui.
  - Cloud: Anthropic (Claude 3.5 Sonnet, Haiku, Opus), OpenAI (GPT-4o, o1, o3-mini), Google Gemini (Gemini 1.5 Pro, Flash, 2.0 Flash), DeepSeek, Mistral, Groq, OpenRouter, and generic OpenAI-compatible gateways.
- **Multi-Key Management & Rotation:** Each provider can store multiple API keys. The Key Vault supports round-robin cycling, rate-limit backoff handling (HTTP 429 dynamic penalty routing), and per-key usage/cost quotas.
- **Model Router:** Evaluates request requirements (e.g., needs image input, needs >100k context, needs strict structured JSON, maximum cost threshold) and selects the optimal active model and provider endpoint.

### 4.5 Agent Engine & Swarm Orchestration
- **Agent Lifecycle:** Governed by an explicit finite state machine: `IDLE -> INITIALIZING -> PLANNING -> EXECUTING_TOOL -> AWAITING_FEEDBACK -> EVALUATING -> COMPLETED / FAILED`.
- **Built-in Agent Types:**
  - `PlannerAgent`: Analyzes task goals, creates dependency trees, splits work into discrete actionable tickets.
  - `CodingAgent`: Writes, refactors, and edits files using exact block replacements or full writes.
  - `TerminalAgent`: Operates shell commands, monitors continuous output, detects errors, and suggests remediation.
  - `ReviewAgent`: Inspects AST diffs, checks test coverage, enforces linters, and verifies acceptance criteria.
  - `BrowserAgent`: Controls Playwright headless/headed sessions for UI testing, documentation research, and live web preview validation.
  - `ResearchAgent`: Performs codebase-wide semantic search, reads project documentation, and summarizes architecture.
- **Swarm Topologies:**
  - *Single-Provider Swarms:* Multiple specialized agents sharing a single model deployment, coordinated via role prompts and memory isolation.
  - *Multi-Provider Swarms:* Heterogeneous swarms combining models (e.g., DeepSeek R1 for logic planning, Claude 3.5 Sonnet for code synthesis, local Ollama Llama 3 for linting and test execution).
  - *Coordination Modes:* Parallel Fan-Out/Fan-In, Sequential Pipeline, Hierarchical Manager-Worker, and Adversarial Review/Consensus.

### 4.6 Extensibility & Universal Connectors
- **Plugin System:** Sandboxed Python and JavaScript plugin runtimes that subscribe to lifecycle events (`on_project_open`, `before_tool_run`, `after_file_edit`) and inject custom UI widgets or custom agent roles.
- **Model Context Protocol (MCP) Integration:** Native support for both Client and Server roles under Anthropic's MCP specification. OMNIFORGE can connect to any stdio or SSE-based MCP server (e.g., GitHub, PostgreSQL, Brave Search, Filesystem, Slack) to instantly expose external capabilities to all agents.
- **Universal Connectors:**
  - `GitConnector`: High-performance asynchronous Git operations (status, diff, branch, stage, commit, cherry-pick) via `pygit2` / native binary.
  - `DockerConnector`: Container creation, volume mounting, resource constraining, and isolated command execution.
  - `PlaywrightConnector`: Automated web interaction, DOM snapshots, network interception, and console log capture.

### 4.7 Storage & Indexing Layer
- **Relational Storage:** SQLite 3 with Write-Ahead Logging (WAL) and memory-mapped I/O enabled by default for zero-config, portable desktop usage. Optional configuration switch to PostgreSQL for team/enterprise server deployments.
- **Vector Search Engine:** Modular embedding store utilizing `sqlite-vss` / SQLite vector extensions or an embedded vector database, supporting cosine similarity search across chunked project source code and conversation history.
- **Audit Log:** Immutable, append-only SQLite log recording every terminal command executed, file modified, API token consumed, and network request initiated.

### 4.8 Security Architecture & Execution Sandbox
- **Path Confinement:** Agent filesystem tools are strictly jailed to the active project workspace root. Absolute paths resolving outside the workspace (including symlink traversals) trigger permission violations unless explicitly whitelisted by the user.
- **Terminal Execution Policies:** Command classification engine categorizes operations into Green (safe read: `git status`, `ls`, `cat`), Yellow (build/test: `npm test`, `cargo build`), and Red (dangerous/destructive: `rm -rf`, `sudo`, `curl | bash`, disk writes). Red commands require explicit user confirmation via UI prompt.
- **Credential Protection:** Zero plaintext storage of API keys. Keys are encrypted at rest using AES-256-GCM with keys derived from OS hardware keychains.

---

## 5. System Communication Patterns

OMNIFORGE relies on three core communication protocols:

```mermaid
sequenceDiagram
    autonumber
    participant UI as Frontend (React / Monaco)
    participant GW as API Gateway & WebSocket Multiplexer
    participant ORCH as Agent Orchestrator
    participant AGENT as Coding Agent
    participant ROUTER as Model Router
    participant MODEL as AI Model Provider (e.g. Claude / Ollama)
    participant TOOL as Tool Runtime (PTY / Filesystem)

    UI->>GW: WS Connect (Session Auth Token)
    GW-->>UI: WS Connection Established (Heartbeat ACK)
    
    UI->>GW: Send User Prompt ("Refactor database repository")
    GW->>ORCH: Dispatch Task to Active Workspace Session
    ORCH->>AGENT: Instantiate & Initialize Agent Context
    
    rect rgb(240, 248, 255)
        Note over AGENT, ROUTER: Inference & Planning Cycle
        AGENT->>ROUTER: Route Inference Request (Prompt + Tool Schemas)
        ROUTER->>MODEL: Stream Completion Request (SSE / Stream)
        MODEL-->>ROUTER: Stream Tokens & Tool Call Payloads
        ROUTER-->>AGENT: Normalized Streamed Delta
        AGENT-->>GW: Stream Agent Thought & Status
        GW-->>UI: Broadcast Stream Event to Chat Window
    end

    rect rgb(255, 245, 238)
        Note over AGENT, TOOL: Tool Execution & Observation
        AGENT->>TOOL: Execute Tool (e.g. read_file / run_command)
        TOOL-->>AGENT: Tool Execution Output / Diff Result
        AGENT->>GW: Emit Tool Execution Log Event
        GW-->>UI: Render Terminal Output / File Diff Preview
    end

    AGENT->>ORCH: Report Step Completion & Updated State
    ORCH->>GW: Task Step Completed Event
    GW-->>UI: Update Swarm Status & Release UI Input Lock
```

---

## 6. End-to-End Data Flow

1. **User Request Ingestion:** User inputs a task via the React chat interface or selects a file section in Monaco with an instruction.
2. **Context Assembly:** The Agent Engine builds the prompt context:
   - System prompt defining role boundaries and available tools.
   - Active file context, selection ranges, and recent editor interactions.
   - Relevant codebase knowledge retrieved via semantic vector search.
   - Recent conversation transcript and agent memory scratchpad.
3. **Model Selection & Routing:**
   - The Model Router evaluates available providers, checks active rate limits, and selects the configured or optimal model.
   - The selected Model Adapter serializes the messages, formats tool definitions into provider-native specifications, and initiates an async stream.
4. **Agent Action Generation:**
   - The LLM streams its thinking process followed by structured tool invocation requests (e.g., `write_file`, `run_terminal_command`).
   - The Frontend renders reasoning tokens in real time.
5. **Tool Authorization & Execution:**
   - Security middleware verifies permissions. If the command requires user validation, the agent halts in `AWAITING_FEEDBACK` until the user confirms.
   - Upon authorization, the Universal Connector or Native Sandbox executes the tool.
6. **Observation Feedback Loop:**
   - Tool output (STDOUT, STDERR, file content diff, or compiler exit code) is captured, truncated if exceeding window limits, and appended to the agent's short-term history.
   - The agent evaluates whether the goal has been achieved or if further corrections/actions are required.
7. **Completion & State Persistence:**
   - The conversation and file state are committed to SQLite. Git diff snapshots are recorded for one-click rollback.

---

## 7. Deployment Modes

OMNIFORGE supports four distinct operational architectures:

| Deployment Mode | Client Shell | Backend Runtime | Storage | AI Inference | Use Case |
|-----------------|--------------|-----------------|---------|--------------|----------|
| **1. Desktop Standalone (Default)** | Tauri Desktop Application | Embedded local FastAPI sub-process | Embedded SQLite + local vectors | Local Ollama/LM Studio or direct Cloud API keys | Individual developers, full privacy, offline work |
| **2. Client-Server (Headless Server)** | Web Browser or Remote Tauri App | Dedicated remote Linux/Windows server | Central SQLite or PostgreSQL | Shared enterprise models or local GPUs (vLLM) | Team shared compute, powerful remote build servers |
| **3. Containerized (Docker DevEnv)** | Web Browser or Host Desktop | Docker container running FastAPI + Toolchains | Container Volume / Bind Mount | Host Ollama via host network or Cloud APIs | Sandboxed execution of untrusted repositories |
| **4. Hybrid Edge-Cloud** | Tauri Desktop Application | Local FastAPI orchestrator | Local SQLite with cloud sync | Hybrid: Local 8B model for autocomplete + Cloud for reasoning | Optimized latency, cost, and intelligence |

---

## 8. Extension Points & Ecosystem APIs

OMNIFORGE provides clean extension interfaces across four dimensions:

```mermaid
flowchart LR
    Core["OMNIFORGE Core Architecture"]
    
    Core --> Ext1["1. Custom AI Provider Adapters"]
    Core --> Ext2["2. MCP Servers (Anthropic Standard)"]
    Core --> Ext3["3. Agent Archetypes & Swarm Roles"]
    Core --> Ext4["4. Custom Generative UI & Editor Plugins"]

    Ext1 -.-> Ex1["Custom Private LLM Endpoints, vLLM, TensorRT-LLM"]
    Ext2 -.-> Ex2["GitHub, Jira, AWS, Kubernetes, Postgres, Web Search"]
    Ext3 -.-> Ex3["Security Auditor, SQL Optimizer, Migration Specialist"]
    Ext4 -.-> Ex4["Interactive Diagrams, Custom AST Visualizers, Kanban"]
```

1. **Provider Adapters:** Implement `BaseModelAdapter` to introduce novel LLM runtimes (e.g., custom enterprise inference servers).
2. **MCP Tool Servers:** Drop in any external MCP-compliant server via simple JSON configuration (`stdio` or `sse`).
3. **Agent Archetypes:** Define custom agent behavior, system instructions, and tool whitelists via declarative YAML or Python classes.
4. **UI Slots:** Frontend plugin architecture enables custom side-panels, status bar items, and interactive generative UI components.

---

## 9. Technical Constraints & Non-Goals

To maintain high architectural integrity and prevent scope creep, OMNIFORGE explicitly defines the following non-goals:

- **Non-Goal: Proprietary Model Training:** OMNIFORGE is an engineering platform and runtime orchestrator; it does not train, fine-tune, or host proprietary foundational model weights.
- **Non-Goal: Full General-Purpose OS Virtualization:** OMNIFORGE provides process sandboxing and Docker container bridging, but does not implement a custom microkernel or full virtual machine hypervisor.
- **Non-Goal: Heavyweight Electron Shell:** OMNIFORGE intentionally rejects Electron in favor of Tauri 2.0 to ensure a minimal memory footprint (<100MB idle vs. >800MB in Electron) and native OS integration.
- **Non-Goal: Proprietary Cloud Lock-In:** No feature will ever require an OMNIFORGE cloud account or proprietary subscription to operate. The software remains 100% self-hostable and independent.

---

## 10. Architectural Decision Records (ADR)

### ADR-001: Selection of Tauri 2.0 over Electron
- **Context:** The desktop shell requires cross-platform support, low idle resource consumption, high security, and seamless webview integration.
- **Decision:** Adopt Tauri 2.0 (Rust + Webview2/WebKitGTK/WKWebView).
- **Rationale:** Electron bundles a full Chromium and Node.js runtime, consuming hundreds of megabytes of RAM before project loading. Tauri binaries are lightweight (<15MB installer), consume minimal RAM, and provide native Rust bridges for OS-level sandboxing, file system hooks, and secure keychain access.

### ADR-002: Selection of Python / FastAPI for Engine Core
- **Context:** The engine requires rapid integration with AI ecosystems, asynchronous event loops, mature AST tools, and robust WebSocket streaming.
- **Decision:** Build the engine backend in Python 3.11+ using FastAPI and `asyncio`.
- **Rationale:** The entire modern AI and agentic research ecosystem (tokenizers, LangChain, LlamaIndex, LiteLLM, vLLM, HuggingFace, Playwright) is Python-first. FastAPI provides high-performance asynchronous networking, automatic OpenAPI schema generation, and native WebSocket support.

### ADR-003: SQLite Default with Optional PostgreSQL
- **Context:** Data storage must support instant zero-configuration local installation while allowing enterprise multi-user server deployments.
- **Decision:** Use SQLite 3 (WAL mode) as the standard default storage engine with an abstract repository pattern supporting PostgreSQL.
- **Rationale:** SQLite requires zero server daemon setup, eliminates installation friction, allows entire workspace databases to be easily backed up, and handles tens of thousands of read/write operations per second when configured with WAL and memory mapping.

### ADR-004: Decoupled AI Model Engine and Agent Engine
- **Context:** Early AI tools tightly coupled prompt generation, model API calls, and agent workflows, creating fragile codebases that broke upon new model releases.
- **Decision:** Mandate strict architectural boundaries between `omniforge.ai` and `omniforge.agents`.
- **Rationale:** AI models evolve on a weekly cadence with changing API schemas, context lengths, and tokenization formats. The agent loop represents software engineering domain logic (testing, editing, refactoring) which should remain invariant regardless of whether the underlying model is Claude, GPT-4, Gemini, or a local Llama 3 model.

---

*End of ARCHITECTURE.md*
