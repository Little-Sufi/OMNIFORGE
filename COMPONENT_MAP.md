# OMNIFORGE — Comprehensive Component Map & Package Architecture

> **Document Version:** 1.0.0  
> **Status:** Final Structural Architecture  
> **Monorepo Architecture:** Polyglot Monorepo (Rust, TypeScript, Python)  

---

## 1. Monorepo Directory Tree

```
omniforge/
├── .github/                             # CI/CD Workflows, Issue Templates & PR Bots
│   └── workflows/
│       ├── ci-backend.yml               # Python linting (ruff, mypy), pytest
│       ├── ci-frontend.yml              # TypeScript linting (eslint), Vitest
│       └── build-desktop.yml            # Tauri multi-platform matrix build
├── apps/
│   ├── desktop/                         # Native Desktop Shell (Tauri 2.0 / Rust)
│   │   ├── src-tauri/
│   │   │   ├── src/
│   │   │   │   ├── main.rs              # Tauri process entry point
│   │   │   │   ├── supervisor.rs        # Backend daemon supervisor & health check
│   │   │   │   ├── keychain.rs          # OS Keychain bridge (Windows Credential, etc.)
│   │   │   │   └── menu.rs              # Native application menu & system tray
│   │   │   ├── Cargo.toml               # Rust dependencies
│   │   │   └── tauri.conf.json          # Tauri application configuration
│   ├── web/                             # Primary Frontend Client (React 18 / Vite)
│   │   ├── src/
│   │   │   ├── components/              # Reusable UI component library (shadcn/ui)
│   │   │   │   ├── ui/                  # Button, Dialog, Dropdown, Tabs, etc.
│   │   │   │   ├── editor/              # Monaco Editor wrapper, tabs, diff engine
│   │   │   │   ├── chat/                # Conversational streaming chat & thought foldout
│   │   │   │   ├── terminal/            # xterm.js PTY terminal emulator
│   │   │   │   ├── swarm/               # Multi-agent visualizer & DAG graph
│   │   │   │   └── settings/            # Provider, Key Vault, Plugin settings
│   │   │   ├── hooks/                   # React hooks (useWebSocket, useAgentStream)
│   │   │   ├── stores/                  # Zustand global state stores (editor, chat, agent)
│   │   │   ├── lib/                     # Utilities, API client, formatting
│   │   │   ├── App.tsx                  # Root layout & routing
│   │   │   └── main.tsx                 # Web entry point
│   │   ├── package.json                 # Web dependencies
│   │   ├── vite.config.ts               # Vite bundler configuration
│   │   └── tailwind.config.js           # Tailwind theme configuration
│   └── server/                          # Dedicated Headless Backend Server (FastAPI)
│       ├── omniforge/
│       │   ├── api/                     # REST routers & WebSocket endpoint handlers
│       │   └── main.py                  # Server bootstrap & ASGI lifespan
│       └── pyproject.toml               # Poetry/Hatch backend dependencies
├── packages/                            # Shared Engine Packages
│   ├── ai-engine/                       # Provider-Independent AI & Model Tier
│   │   ├── adapters/                    # Ollama, LM Studio, OpenAI, Anthropic, Google
│   │   ├── router/                      # Model routing rules & fallback cascades
│   │   ├── vault/                       # Multi-key rotation & rate limit governance
│   │   └── types.py                     # Provider & Model abstract interfaces
│   ├── agent-engine/                    # Agent & Swarm Orchestration Tier
│   │   ├── agents/                      # CodingAgent, ReviewAgent, TerminalAgent, Planner
│   │   ├── orchestrator/                # Swarm manager, task decomposer, DAG runner
│   │   ├── memory/                      # Context window optimizer & vector recall
│   │   └── state.py                     # Agent finite state machine models
│   ├── plugin-system/                   # Extensible Plugin Framework
│   │   ├── loader.py                    # Manifest parser & dependency resolver
│   │   ├── hooks.py                     # Event pub/sub & interceptor pipeline
│   │   └── sandbox.py                   # Process-isolated plugin runtime
│   ├── connectors/                      # Universal Connector Architecture
│   │   ├── mcp/                         # Model Context Protocol Client (stdio / sse)
│   │   ├── git/                         # Git CLI / pygit2 asynchronous bridge
│   │   ├── docker/                      # Docker isolation container connector
│   │   └── playwright/                  # Headless browser automation driver
│   ├── security/                        # Security, Sandboxing & Cryptography
│   │   ├── sandbox/                     # Filesystem path jail & command risk classifier
│   │   ├── crypto/                      # AES-256-GCM encryption & key derivation
│   │   └── policies.py                  # Green/Yellow/Red command rule engine
│   └── storage/                         # Database Repositories & Migrations
│       ├── db.py                        # SQLite WAL connection manager & pragmas
│       ├── repositories/                # Typed data access objects (DAO)
│       ├── vector/                      # Vector embedding indexing & cosine search
│       └── migrations/                  # Alembic migration scripts
├── plugins/                             # Built-in Official Plugins
│   ├── web-search/                      # DuckDuckGo / Brave search plugin
│   ├── ast-indexer/                     # Tree-sitter semantic AST indexer
│   └── code-metrics/                    # Code complexity & test coverage inspector
├── docs/                                # Technical Architecture & Developer Guides
│   └── architecture/                    # Master architecture specifications
└── tools/                               # Engineering Scripts & Dev Tooling
    ├── dev.py                           # Local monorepo hot-reloading dev launcher
    └── setup.py                         # One-click dependency bootstrapper
```

---

## 2. Frontend Component Hierarchy (React 18 + TypeScript)

```mermaid
flowchart TD
    AppShell["AppLayout (Root App Shell)"]
    
    AppShell --> TitleBar["NativeTitleBar (Window Controls, Status, Sync)"]
    AppShell --> ActivityBar["ActivityBar (Navigation Icons & Quick Toggles)"]
    AppShell --> MainSplit["MainSplitWorkspace (Resizable Panes)"]
    AppShell --> StatusBar["StatusBar (Token Count, Active Model, PTY State)"]

    MainSplit --> LeftSidebar["LeftSidebar (File Explorer, Swarm View, MCP)"]
    MainSplit --> CenterWorkspace["CenterWorkspace (Monaco Tabs & Diff Viewer)"]
    MainSplit --> RightChat["RightChatPane (Streaming Chat & Thought Accordion)"]
    MainSplit --> BottomDock["BottomDock (xterm.js Terminal & Output Logs)"]

    CenterWorkspace --> MonacoEditor["MonacoMultiBufferEditor"]
    CenterWorkspace --> DiffView["MonacoSplitDiffView"]

    RightChat --> MessageList["MessageVirtualList (Virtual Scrolling)"]
    RightChat --> ThoughtBlock["AgentThoughtAccordion (Realtime Reasoning)"]
    RightChat --> ActionCard["ToolExecutionCard (Approve / Reject Action)"]
    RightChat --> PromptInput["PromptTextArea (Slash Commands & File Mentions)"]

    BottomDock --> TerminalTabs["TerminalTabs (Multiple Shell Sessions)"]
    BottomDock --> PTYInstance["xterm.js Terminal Emulator"]
    BottomDock --> AuditView["SecurityAuditStream"]
```

---

## 3. Backend Module Specifications (Python 3.11+)

| Module Path | Primary Class / Function | Responsibility |
|-------------|--------------------------|----------------|
| `omniforge.api.gateway` | `APIGateway` | Manages REST endpoints and WebSocket client multiplexing |
| `omniforge.api.ws_handler`| `WebSocketSession` | Handles bi-directional JSON/binary message streaming |
| `omniforge.ai.adapters` | `BaseModelAdapter` | Standardizes LLM requests, token streams, and tool calling |
| `omniforge.ai.router` | `ModelRouter` | Rule-based model selection, load balancing, and fallbacks |
| `omniforge.ai.vault` | `KeyVault` | AES-256-GCM encryption, key rotation, and rate-limit tracking |
| `omniforge.agents.orchestrator` | `SwarmOrchestrator` | Coordinates multi-agent workflows and task DAG execution |
| `omniforge.agents.base` | `BaseAgent` | Core state machine (`Sense -> Plan -> Act -> Observe`) |
| `omniforge.agents.specialized` | `CodingAgent`, etc. | Role-specific prompt templates and tool bindings |
| `omniforge.plugins.loader`| `PluginManager` | Discovers, validates, and initializes plugin manifests |
| `omniforge.plugins.hooks` | `EventBus` | Dispatches lifecycle events (`pre_tool_call`, etc.) |
| `omniforge.connectors.mcp`| `MCPClient` | Manages Model Context Protocol transports (stdio/sse) |
| `omniforge.security.sandbox` | `ExecutionSandbox` | Path jailing, command risk evaluation, permission guards |
| `omniforge.storage.db` | `DatabaseSession` | SQLite connection pooling, WAL configuration, transactions |
| `omniforge.storage.vector`| `VectorStore` | Chunking, embedding calculation, and cosine search |

---

## 4. Inter-Component Dependency Graph

```mermaid
flowchart TD
    subgraph Frontend["Frontend Layer (apps/web)"]
        UI_Components["React Components & Monaco"]
        UI_Stores["Zustand Global State Stores"]
    end

    subgraph Desktop["Desktop Shell (apps/desktop)"]
        Tauri_Rust["Tauri Shell & Native Supervisor"]
    end

    subgraph BackendCore["Backend Core (apps/server)"]
        API_Layer["omniforge.api (Gateway & WebSockets)"]
    end

    subgraph SharedPackages["Shared Packages (packages/*)"]
        PKG_Agent["packages/agent-engine"]
        PKG_AI["packages/ai-engine"]
        PKG_Plugins["packages/plugin-system"]
        PKG_Connectors["packages/connectors"]
        PKG_Security["packages/security"]
        PKG_Storage["packages/storage"]
    end

    Tauri_Rust --> Frontend
    Tauri_Rust -->|Supervises Process| BackendCore
    Frontend <-->|WebSocket & REST| API_Layer

    API_Layer --> PKG_Agent
    API_Layer --> PKG_Storage
    API_Layer --> PKG_Security

    PKG_Agent --> PKG_AI
    PKG_Agent --> PKG_Connectors
    PKG_Agent --> PKG_Plugins
    PKG_Agent --> PKG_Storage

    PKG_Connectors --> PKG_Security
    PKG_AI --> PKG_Security
    PKG_Plugins --> PKG_Security
```

---

## 5. Component Implementation Status & Roadmap Mapping

| Component | Package / App | Priority | Implementation Phase | Initial Status |
|-----------|---------------|----------|----------------------|----------------|
| **Tauri Desktop Shell** | `apps/desktop` | P0 (Critical) | Phase 0 (Foundation) | Planned |
| **Daemon Supervisor** | `apps/desktop` | P0 (Critical) | Phase 0 (Foundation) | Planned |
| **React App Shell & Monaco** | `apps/web` | P0 (Critical) | Phase 0 / 1 (MVP) | Planned |
| **FastAPI Gateway & WS** | `apps/server` | P0 (Critical) | Phase 0 (Foundation) | Planned |
| **SQLite WAL Storage Engine**| `packages/storage` | P0 (Critical) | Phase 0 (Foundation) | Planned |
| **Ollama & OpenAI Adapters** | `packages/ai-engine` | P0 (Critical) | Phase 1 (Core Engine) | Planned |
| **Key Vault & Encryption** | `packages/ai-engine` | P1 (High) | Phase 1 (Core Engine) | Planned |
| **BaseAgent & CodingAgent** | `packages/agent-engine` | P0 (Critical) | Phase 1 (Core Engine) | Planned |
| **Filesystem & PTY Sandbox** | `packages/security` | P0 (Critical) | Phase 1 (Core Engine) | Planned |
| **Swarm Orchestrator** | `packages/agent-engine` | P1 (High) | Phase 2 (Multi-Agent) | Planned |
| **MCP Client Protocol** | `packages/connectors` | P1 (High) | Phase 2 (Multi-Agent) | Planned |
| **Plugin Framework Core** | `packages/plugin-system` | P1 (High) | Phase 2 (Multi-Agent) | Planned |
| **Tree-sitter Vector Store** | `packages/storage` | P1 (High) | Phase 3 (Advanced) | Planned |
| **Playwright Browser Agent** | `packages/connectors` | P2 (Medium) | Phase 3 (Advanced) | Planned |
| **Docker Workspace Sandbox** | `packages/connectors` | P2 (Medium) | Phase 3 (Advanced) | Planned |
| **PostgreSQL Adapter** | `packages/storage` | P2 (Medium) | Phase 4 (Enterprise) | Planned |

---

*End of COMPONENT_MAP.md*
