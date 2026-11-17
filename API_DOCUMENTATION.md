# OMNIFORGE — Comprehensive API & SDK Reference Specification

This document provides the definitive reference for the **OMNIFORGE Python Core SDK**, **FastAPI REST API**, and **WebSocket Streaming Protocols**.

---

## 1. Python SDK Architecture & Core Packages

OMNIFORGE provides programmatic Python interfaces across four core packages:

1. `omniforge_ai`: Model adapters, multi-key vault, 7 model routing strategies, local inference engine, token tracking.
2. `omniforge_engine`: Swarm orchestrator, 12 specialized agent roles, autonomous repair, 8-tier memory, visual workflows, Playwright browser automation.
3. `omniforge_connectors`: Universal Connector SDK, 24 production connectors, Model Context Protocol (MCP) client subsystem.
4. `omniforge_plugins`: Plugin SDK, sandbox boundaries, lifecycle manager, marketplace catalog.

---

## 2. Model & Routing Engine (`omniforge_ai`)

### 2.1 `UniversalAIClient`
The high-level interface for model completions and streaming:

```python
from omniforge_ai import UniversalAIClient, ModelRouter, RoutingStrategy, MultiKeyVault

vault = MultiKeyVault()
vault.register_key(provider="gemini", key="AIzaSy...", label="Primary Gemini Key")

router = ModelRouter(vault=vault, strategy=RoutingStrategy.BALANCED)
client = UniversalAIClient(router=router)

# Async generation
response = await client.generate(
    prompt="Explain the difference between optimistic and pessimistic locking.",
    system_instruction="You are a principal database engineer.",
    temperature=0.2,
    max_tokens=2048,
)
print(response.text)
```

### 2.2 `MultiKeyVault` & Routing Strategies
Supported selection strategies:
- `RoutingStrategy.BEST_QUALITY`: Top reasoning models (Claude 3.5 Sonnet, GPT-4o, Gemini 1.5 Pro).
- `RoutingStrategy.BEST_SPEED`: Lowest latency streaming models (Groq, Gemini 2.0 Flash).
- `RoutingStrategy.LOWEST_COST`: Minimum token expenditure.
- `RoutingStrategy.LOCAL_FIRST`: Dispatches to local Ollama / LM Studio before cloud.
- `RoutingStrategy.CLOUD_FIRST`: Dispatches to cloud providers, falling back to local.
- `RoutingStrategy.BALANCED`: Optimal cost-latency-reasoning balance.
- `RoutingStrategy.USER_DEFINED`: Explicit model pinning.

---

## 3. Agent Orchestration Engine (`omniforge_engine`)

### 3.1 `MasterOrchestrator`
Coordinates multi-agent swarms across parallel, hierarchical, competitive, and hybrid topologies:

```python
from omniforge_engine.swarm import MasterOrchestrator, SwarmTopology, AgentRole

orchestrator = MasterOrchestrator(
    topology=SwarmTopology.PARALLEL,
    max_concurrent_agents=6,
    task_budget_tokens=100_000,
)

# Launch a swarm goal
execution = await orchestrator.dispatch_initiative(
    title="Refactor Authentication Service",
    description="Migrate JWT signing from RS256 to Ed25519 and add regression tests.",
    workspace_path="d:/OMNIFORGE Project",
    roles=[
        AgentRole.SOFTWARE_ARCHITECT,
        AgentRole.BACKEND_DEVELOPER,
        AgentRole.SECURITY_REVIEWER,
        AgentRole.TESTING_ENGINEER,
    ],
)
```

### 3.2 `AutonomousRepairEngine`
Detects, diagnoses, and patches software failures with rollback guarantees:

```python
from omniforge_engine.repair import AutonomousRepairEngine, ErrorCategory

repair_engine = AutonomousRepairEngine(workspace_path="d:/OMNIFORGE Project")

# Diagnose and patch an error
result = await repair_engine.diagnose_and_repair(
    category=ErrorCategory.TEST_FAILURE,
    error_message="AssertionError: expected status 200, got 401",
    stack_trace="Traceback (most recent call last):\n  File 'test_auth.py', line 45...",
    target_files=["src/auth/service.py", "tests/test_auth.py"],
    max_attempts=3,
)

if result.success:
    print(f"Patched successfully in {result.attempts_used} attempts. Patch ID: {result.patch_id}")
else:
    print("Repair unsuccessful; rolled back workspace to original snapshot.")
```

### 3.3 `PersistentMemorySystem`
8-tier persistent memory with automated secret redaction:

```python
from omniforge_engine.memory import PersistentMemorySystem, MemoryTier

memory = PersistentMemorySystem(storage_path=".omniforge/memory.db")

# Store architectural decision
entry_id = await memory.store(
    tier=MemoryTier.TECHNICAL_DECISION_RECORDS,
    title="ADR-005: Adopt Playwright for UI Testing",
    content="Decision: We standardize on Playwright for headless and headed browser automation.",
    tags=["testing", "architecture", "browser"],
)

# Semantic retrieval
results = await memory.search(query="browser automation", limit=5)
```

---

## 4. Universal Connectors & MCP Subsystem (`omniforge_connectors`)

### 4.1 Connecting to Model Context Protocol (MCP) Servers
```python
from omniforge_connectors.mcp import MCPEngine, MCPTransport

mcp = MCPEngine()

# Register a local stdio MCP server (e.g. GitHub or SQLite)
server = await mcp.register_server(
    server_id="github-mcp",
    transport=MCPTransport.STDIO,
    command="npx",
    args=["-y", "@modelcontextprotocol/server-github"],
    env={"GITHUB_PERSONAL_ACCESS_TOKEN": "ghp_..."},
)

# Discover available tools
tools = await mcp.discover_tools(server_id="github-mcp")
for tool in tools:
    print(f"Tool: {tool.name}, Schema: {tool.input_schema}")
```

---

## 5. REST API Specification (FastAPI)

Base URL: `http://localhost:8000/api/v1`

### 5.1 System & Telemetry Endpoints
- **`GET /health`**
  - Returns overall platform health, active database connection, and local model engine availability.
  - Response: `{"status": "ok", "version": "1.0.0", "local_engine": true}`
- **`GET /telemetry`**
  - Returns real-time hardware telemetry (GPU VRAM, GPU Temp, CPU, RAM) and provider statistics.

### 5.2 Model & Vault Endpoints
- **`GET /models`**
  - Lists all configured models and their health/reachability status.
- **`POST /models/route`**
  - Evaluates prompt parameters and returns the optimal model route based on selected strategy.
- **`GET /vault/keys`**
  - Returns registered provider key accounts with masked keys and quota statistics.
- **`POST /vault/keys`**
  - Registers a new API key for a specified provider.

### 5.3 Swarm Orchestration Endpoints
- **`POST /swarm/execute`**
  - Initiates a swarm task execution graph.
  - Body:
    ```json
    {
      "title": "Build REST API",
      "topology": "hierarchical",
      "agents": ["software_architect", "backend_developer", "testing_engineer"],
      "parameters": {"max_tokens": 50000}
    }
    ```
- **`POST /swarm/cancel/{task_id}`**
  - Gracefully cancels an active swarm task, rolling back in-flight file edits.

### 5.4 Visual Workflow Endpoints
- **`GET /workflows`**
  - Lists all saved visual workflow DAGs.
- **`POST /workflows/execute`**
  - Executes a visual workflow graph.
- **`POST /workflows/approve/{approval_id}`**
  - Grants human approval to resume an execution halted at a `Human Approval` node.

---

## 6. WebSocket Protocol Specifications

### 6.1 Agent Execution Stream (`/ws/agent-stream`)
Streams real-time agent thoughts, tool execution steps, and observations.

**Client Connection:**
```
ws://localhost:8000/ws/agent-stream?session_id=SESSION_UUID
```

**Message Format (JSON):**
```json
{
  "event": "agent_thought",
  "agent_id": "agent-backend-01",
  "role": "backend_developer",
  "content": "Analyzing src/auth.py to verify token expiration logic...",
  "timestamp": "2026-11-18T01:30:00Z"
}
```

Other event types:
- `tool_started`: Dispatched when an agent invokes a tool.
- `tool_completed`: Dispatched when tool output is received.
- `file_modified`: Dispatched with file path and diff preview.
- `task_completed`: Dispatched when swarm execution terminates.

### 6.2 Interactive Terminal PTY Stream (`/ws/terminal`)
Enables bidirectional interactive shell streaming for the Monaco/xterm.js terminal.

**Client Connection:**
```
ws://localhost:8000/ws/terminal?cols=120&rows=30
```

- **Client -> Server:** Raw keyboard input, ANSI escape sequences, or resize events (`{"type": "resize", "cols": 140, "rows": 40}`).
- **Server -> Client:** Raw binary or UTF-8 output stream from the spawned terminal process.

### 6.3 System Intelligence Telemetry Stream (`/ws/telemetry`)
Emits high-frequency hardware and execution metrics once per second:

```json
{
  "cpu_percent": 14.2,
  "ram_used_gb": 9.4,
  "ram_total_gb": 16.0,
  "gpu": {
    "name": "NVIDIA GeForce GTX 1650",
    "utilization_percent": 8.0,
    "memory_used_mb": 1120.0,
    "memory_total_mb": 4096.0,
    "temperature_c": 54.0
  },
  "active_agents": 3,
  "tokens_per_second": 45.8
}
```
