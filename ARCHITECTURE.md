# OMNIFORGE — Master System Architecture Specification

> **Document Version:** 2.0.0  
> **Status:** Production Architecture Specification  
> **Target Release:** OMNIFORGE v1.0.0-GA  
> **Maintainer:** Principal Quality Assurance Engineer, Security Architect & Systems Lead  

---

## 1. Executive Summary & Design Tenets

### 1.1 Mission Statement
**OMNIFORGE** is an open-source, local-first, vendor-independent autonomous software engineering platform. It unifies and elevates developer capabilities beyond isolated point tools by providing a decoupled, resilient architecture for multi-agent swarms, visual workflows, intelligent model routing, automated self-repair, and an extensible connector and Model Context Protocol (MCP) ecosystem.

### 1.2 Architectural Tenets
1. **Strict Decoupling of Concerns:** The model inference tier (`omniforge_ai`) is completely isolated from agent orchestration logic (`omniforge_engine`). The agent engine treats model providers strictly as stateless reasoning oracles.
2. **Single-Provider Swarms:** The platform is architected to guarantee that **a single configured model/provider** (e.g. Gemini 2.0 Flash or local Llama 3) can power an entire 12-agent swarm. Agents are differentiated through system directives, prompt framing, memory domains, assigned tools, and task constraints.
3. **Local-First & Offline Resilience:** Core capabilities operate with zero network dependencies when local LLMs (Ollama, LM Studio, vLLM) are active. Provider outages never corrupt or destroy active task state or DAG execution history.
4. **Defense-in-Depth Sandboxing:** Code generation without strict execution boundaries invites catastrophic failure. All filesystem writes are jailed to canonical project roots (`FilesystemGuard`), commands are risk-classified (Tiers 0-3), and secrets are redacted prior to persistence (`SecretSanitizer`).
5. **Universal Extensibility:** Built-in capabilities, third-party plugins, and external MCP tool servers communicate over standardized, permission-gated protocols.

---

## 2. High-Level System Architecture

```mermaid
flowchart TD
    subgraph ClientUI["Client Frontend Layer (React 18 + TypeScript + Vite)"]
        Studio["3-Panel Developer Studio"]
        Monaco["Monaco Editor & Diff Engine"]
        WorkflowEditor["Visual Workflow Editor (14 Node Types)"]
        TelemetryDash["System Intelligence Dashboard (10 Monitors)"]
        BrowserWorkbench["Playwright Browser Workbench"]
        MemoryInspector["8-Tier Memory Inspector & TDR Manager"]
        PluginMarketplace["Plugin Marketplace & SDK Console"]
    end

    subgraph CoreBackend["Core Engine Backend (Python 3.10+ / FastAPI / WebSockets)"]
        APIGateway["REST API & WebSocket Multiplexer"]
        
        subgraph SwarmEngine["Agent Orchestration Engine (omniforge_engine)"]
            MasterOrchestrator["Master Orchestrator & Task Decomposer"]
            MessageBus["Swarm Structured Message Bus"]
            FileLocks["FileLockManager (Concurrent Write Jailing)"]
            RepairEngine["Autonomous Debug & Self-Repair Engine"]
            BrowserAgent["Playwright Browser Automation Agent"]
            MemorySubsystem["8-Tier Persistent Memory & Vector DB"]
            WorkflowRuntime["Visual Workflow Execution Engine"]
        end

        subgraph ModelEngine["Model & Routing Engine (omniforge_ai)"]
            ModelRouter["Intelligent Model Router (7 Strategies)"]
            KeyVault["Multi-Key Vault & Health Tracker"]
            Adapters["20+ Model Adapters (Cloud & Local)"]
            LocalEngine["Local AI Engine (Ollama / LM Studio / vLLM)"]
            TokenTracker["Token Consumption & Pricing Engine"]
        end

        subgraph ExtensibilityEngine["Extensibility & Ecosystem (omniforge_connectors / plugins)"]
            MCPSubsystem["Model Context Protocol Engine (stdio / sse / ws)"]
            Connectors["24 Universal Production Connectors"]
            PluginSandbox["Plugin Context & Sandbox Isolation Boundary"]
        end

        subgraph SecuritySubsystem["Security & Verification Guard"]
            FilesystemGuard["FilesystemGuard (Path Jailing & Traversal Prevention)"]
            CommandClassifier["CommandRiskClassifier (Tiers 0-3 Sandboxing)"]
            Sanitizer["SecretSanitizer (Automated Credential Redaction)"]
        end
    end

    ClientUI <-->|WebSockets & Localhost REST| APIGateway
    APIGateway --> SwarmEngine
    SwarmEngine --> ModelEngine
    SwarmEngine --> ExtensibilityEngine
    SwarmEngine --> SecuritySubsystem
```

---

## 3. The 12 Specialized Agent Roles

OMNIFORGE implements 12 distinct agent personas, each with tailored system instructions, contextual awareness, and tool authorization matrices:

```mermaid
graph LR
    Master["1. Master Orchestrator"]
    Architect["2. Software Architect"]
    Front["3. Frontend Dev"]
    Back["4. Backend Dev"]
    DB["5. Database Eng"]
    Debug["6. Debugging Eng"]
    Test["7. Testing Eng"]
    Sec["8. Security Reviewer"]
    Research["9. Research Eng"]
    Doc["10. Documentation Eng"]
    Review["11. Code Reviewer"]
    Integration["12. Integration Eng"]

    Master --> Architect
    Master --> Front
    Master --> Back
    Master --> DB
    Master --> Debug
    Master --> Test
    Master --> Sec
    Master --> Research
    Master --> Doc
    Master --> Review
    Master --> Integration
```

1. **Master Orchestrator:** Decomposes complex user initiatives into structured task graphs, governs swarm budgets, resolves agent deadlocks, and coordinates rollbacks.
2. **Software Architect:** Authors Architecture Decision Records (ADRs), module boundary contracts, and interface schemas.
3. **Frontend Developer:** React/TypeScript, CSS/Tailwind, state management, component lifecycles, and UI accessibility.
4. **Backend Developer:** Asynchronous services, REST/GraphQL endpoints, business domain logic, and middleware.
5. **Database Engineer:** Relational/NoSQL schemas, migration scripts, index tuning, and ORM query optimization.
6. **Debugging Engineer:** Root cause analysis, stack trace diagnosis, regression isolation, and hotfix generation.
7. **Testing Engineer:** Automated test generation (unit, integration, E2E), mock frameworks, and regression suites.
8. **Security Reviewer:** Static code analysis, vulnerability assessments, OWASP Top 10 mitigation, and secret auditing.
9. **Research Engineer:** Live web documentation discovery, browser-driven API verification, and library evaluation via Playwright.
10. **Documentation Engineer:** OpenAPI specifications, developer guides, READMEs, and technical release notes.
11. **Code Reviewer:** Linting enforcement, algorithmic complexity review, anti-pattern detection, and clean code governance.
12. **Integration Engineer:** CI/CD pipeline automation, Docker containerization, environment configuration, and packaging.

---

## 4. Swarm Execution Architectures

OMNIFORGE supports four distinct swarm topologies designed to scale from single-threaded workflows to massive enterprise migrations:

### 4.1 Parallel Swarm
- **Mechanism:** Independent tasks are dispatched concurrently across multiple specialized agents.
- **Coordination:** The `FileLockManager` enforces non-overlapping write locks on project paths. If Agent A acquires a write lock on `src/auth.ts`, Agent B must wait or work on an isolated file worktree.
- **Use Case:** Mass codebase refactoring, parallel test suite execution, multi-module scaffolding.

### 4.2 Hierarchical Swarm
- **Mechanism:** Master Orchestrator delegates high-level milestones to specialized lead agents (Architect, Backend Lead), who decompose them into tickets for worker agents.
- **Coordination:** Workers report completion back up the hierarchy. Unresolved errors or test failures bubble up for structural replanning.
- **Use Case:** Full-stack feature development (Database -> API -> Frontend -> E2E Tests).

### 4.3 Competitive Swarm
- **Mechanism:** Two or more agents independently author rival solutions to the same specification (e.g., Performance-optimized vs. Memory-optimized).
- **Coordination:** A designated Judge agent (Code Reviewer or Security Reviewer) benchmarks, scores, and selects the winning candidate.
- **Use Case:** High-stakes algorithmic optimization, complex bug fixes, critical security implementations.

### 4.4 Hybrid Swarm
- **Mechanism:** Combines hierarchical management for project planning with competitive sub-swarms for mission-critical modules.
- **Use Case:** Large-scale enterprise migrations, protocol conversions, high-reliability backend systems.

---

## 5. Intelligent Model Routing & Multi-Key Vault

```mermaid
flowchart LR
    Request["Agent Inference Request"] --> Vault["Multi-Key Vault"]
    Vault --> Router["Model Router"]
    
    subgraph Strategies["7 Routing Strategies"]
        S1["Best Quality"]
        S2["Best Speed"]
        S3["Lowest Cost"]
        S4["Local First"]
        S5["Cloud First"]
        S6["Balanced"]
        S7["User Defined"]
    end
    
    Router --> Strategies
    Strategies --> Primary["Primary Provider (e.g. Gemini)"]
    Primary -.->|Rate Limit / Quota Failure| Secondary["Secondary Provider (e.g. OpenAI)"]
    Secondary -.->|Offline / Network Failure| Fallback["Local Fallback (Ollama / LM Studio)"]
```

### 5.1 Multi-Key Vault Management
- **Multiple Keys per Provider:** Store multiple API keys for the same provider (e.g. Gemini Key A, B, C; OpenAI Key A, B).
- **Key Selection Strategies:** Round Robin, Least Recently Used (LRU), Lowest Usage, Health-Based, and Manual Assignment.
- **Ethical Quota Compliance:** Does not rotate keys to circumvent provider billing policies or terms of service. Exponential backoff is strictly enforced on HTTP 429 rate limits, and exhausted keys are temporarily parked until their reset window expires.

### 5.2 7 Model Routing Strategies
1. **Best Quality:** Selects highest-reasoning frontier models (e.g., Claude 3.5 Sonnet, GPT-4o, Gemini 1.5 Pro).
2. **Best Speed:** Selects low-latency streaming models (e.g., Groq Llama 3.3, Gemini 2.0 Flash).
3. **Lowest Cost:** Optimizes for minimum token expenditure across eligible providers.
4. **Local First:** Directs queries to local hardware (Ollama / LM Studio) before falling back to cloud.
5. **Cloud First:** Prioritizes cloud models, using local models only when offline.
6. **Balanced:** Balances cost, latency, and reasoning capability based on task complexity tiers.
7. **User Defined:** Pin specific agents or tasks to exact models.

---

## 6. Autonomous Debugging & Self-Repair Engine

OMNIFORGE implements an autonomous self-repair engine capable of detecting, diagnosing, and repairing 10 categories of software defects:

```mermaid
flowchart TD
    D1["1. Detect Error (Logs / Tests)"] --> D2["2. Capture Logs & Stack Trace"]
    D2 --> D3["3. Analyze AST & Source Files"]
    D3 --> D4["4. Investigate Root Cause (Debug Agent)"]
    D4 --> D5["5. Generate Candidate Patches"]
    D5 --> D6["6. Snapshot State (Rollback Checkpoint)"]
    D6 --> D7["7. Apply Controlled Patch"]
    D7 --> D8["8. Run Regression Tests"]
    D8 --> Decision{Tests Passed?}
    Decision -- Yes --> D9["9. Accept Patch & Commit History"]
    Decision -- No --> D10["10. Rollback to Snapshot & Retry / Escalate"]
```

### Supported Error Categories:
1. Syntax errors
2. Runtime exceptions
3. Dependency conflicts
4. Type errors (`tsc`, `mypy`)
5. Build failures (`vite build`, `cargo build`)
6. Database errors (migrations, syntax, constraints)
7. API errors (HTTP 4xx/5xx, schema mismatch)
8. Configuration errors (`.env`, `tsconfig.json`)
9. Frontend rendering errors (React hydration, DOM crashes)
10. Test failures (`pytest`, `jest`, `vitest`)

---

## 7. 8-Tier Persistent Memory Architecture

OMNIFORGE features an 8-tier hierarchical memory model combining short-term working context with long-term vector-indexed semantic recall:

```mermaid
graph TD
    subgraph MemoryTiers["8-Tier Persistent Memory Subsystem"]
        M1["1. Conversation Memory (Dialog & Turns)"]
        M2["2. Project Memory (Goals & Milestones)"]
        M3["3. Repository Knowledge (AST & Symbols)"]
        M4["4. Agent-Specific Memory (Scratchpad)"]
        M5["5. Shared Agent Memory (Blackboard)"]
        M6["6. Technical Decision Records (TDRs)"]
        M7["7. Task History (Execution Audits)"]
        M8["8. User Project Instructions (Rules)"]
    end
    
    MemoryTiers --> Sanitizer["SecretSanitizer Engine"]
    Sanitizer --> VectorDB["Vector Store & Semantic Retrieval Engine"]
```

- **Vector Database Abstraction:** Pluggable semantic search over codebase embeddings and project history.
- **Secret Sanitizer:** Automatic regex redaction for API keys (OpenAI, Anthropic, Gemini), JWTs, private keys, and database passwords before data reaches vector indices or disk logs.
- **Context Compression:** Automatic conversation summarization and token compression when prompt context approaches window limits.

---

## 8. Visual Workflow Automation Engine

OMNIFORGE includes a visual DAG workflow editor and execution engine supporting 14 visual node types:

| Category | Node Types |
|----------|------------|
| **AI & Models** | `AI Agent`, `Model Selection` |
| **Tools & APIs** | `MCP Tool`, `API Request`, `Terminal Command`, `Browser Action` |
| **Files & Storage** | `File Operation`, `Git Operation` |
| **Logic & Control** | `Condition`, `Loop`, `Delay`, `Human Approval` |
| **Quality & Comms** | `Testing`, `Notification` |

- **Execution Modes:** Sequential, Parallel branching, Conditional routing, and Loop iterations.
- **Human-in-the-Loop:** `Human Approval` nodes halt workflow execution, notifying the user in the UI before proceeding with destructive or production-affecting actions.

---

## 9. Universal Connectors & Model Context Protocol (MCP)

### 9.1 24 Production Connectors
- **Development:** GitHub, GitLab, Bitbucket, Docker, Kubernetes.
- **Productivity:** Notion, Slack, Discord, Google Drive.
- **Cloud:** AWS, Azure, Google Cloud, Cloudflare, Vercel.
- **Databases:** PostgreSQL, MySQL, MongoDB, Redis, Supabase, Firebase.
- **AI Ecosystem:** Hugging Face, OpenRouter, Ollama, ComfyUI.

### 9.2 MCP Client Subsystem
- **Transports:** `stdio` (local subprocess), `sse` (Server-Sent Events), `websocket`.
- **Dynamic Tool Discovery:** Automatic inspection of tool definitions, input schemas, and execution boundaries.
- **Permission Enforcement:** Granular per-tool grant policies (Auto-Approve, Ask Every Time, Blocked).

---

## 10. System Intelligence & Hardware Telemetry

OMNIFORGE streams real system metrics via WebSockets into 10 real-time dashboard monitors:

1. **Agent Swarm Monitor:** Live agent states (`idle`, `busy`, `error`), task queues, and active locks.
2. **Model Control Center:** Real-time latency, provider reachability, and model parameters.
3. **Provider Health Monitor:** Dynamic success rates, HTTP 429 status, and backoff timers.
4. **API Usage Dashboard:** Request counts and throughput across providers.
5. **Token Consumption Dashboard:** Input, output, and cache token tracking.
6. **Cost Analytics:** Real-time financial estimation based on current token pricing.
7. **Local LLM Monitor:** Active Ollama/LM Studio model status, memory footprint, and generation speed.
8. **Terminal Process Monitor:** Background PTY sessions, active processes, and exit codes.
9. **Workflow Execution Monitor:** Live DAG node execution visualizer and step logs.
10. **Project Activity Monitor:** Filesystem changes, Git diffs, and security audit events.

*Hardware Telemetry:* Real GPU utilization, VRAM allocation, and core temperatures queried directly via `nvidia-smi` and system hardware APIs.

---

## 11. Defense-in-Depth Security Guard

OMNIFORGE enforces strict operational security boundaries:

```mermaid
flowchart LR
    ToolCall["Agent Tool Call"] --> Jailing{"Filesystem Jailed?"}
    Jailing -- No --> BlockPath["REJECT: Path Traversal Detected"]
    Jailing -- Yes --> Risk{"Command Risk Tier"}
    
    Risk -- "Tier 0 (Read)" --> Execute["Execute Directly"]
    Risk -- "Tier 1 (Safe Build)" --> LogExec["Execute & Log"]
    Risk -- "Tier 2 (Modifying)" --> MonExec["Execute Monitored"]
    Risk -- "Tier 3 (Destructive)" --> UserPrompt{"User Granted Permission?"}
    
    UserPrompt -- Yes --> AuditExec["Execute & Audit Log"]
    UserPrompt -- No --> BlockCmd["REJECT: Blocked by User"]
```

- **Filesystem Path Jailing (`FilesystemGuard`):** Resolves canonical paths and blocks any attempt to traverse outside the workspace root (`../../`, symlink poisoning, drive escaping).
- **Command Risk Classification (`CommandRiskClassifier`):** Classifies shell operations into Tiers 0 to 3. Dangerous commands (`rm -rf`, `sudo`, `dd`) require explicit UI confirmation.
- **Secret Redaction:** Guarantees zero credential leakage in logs, memory, or UI transcripts.
- **Plugin Sandbox (`PluginContext`):** Constrains plugin capabilities via explicit permission manifests.
