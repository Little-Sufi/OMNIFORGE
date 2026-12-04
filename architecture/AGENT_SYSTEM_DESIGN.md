# OMNIFORGE — Agent System Design & Swarm Orchestration Engine

> **Document Version:** 1.0.0  
> **Status:** Final Architectural Specification  
> **Target Subsystem:** `packages/agent-engine`  
> **Core Principle:** Strict Separation of Agent Logic from Neural Model Inference  

---

## 1. Agent Engine vs. AI Model Engine Separation

A primary architectural flaw in early AI coding tools was the conflation of the **AI Model Engine** and the **Agent Engine**. OMNIFORGE enforces an immutable separation:

```mermaid
flowchart LR
    subgraph AgentEngine["Agent Engine (packages/agent-engine)"]
        Orchestrator["Swarm Orchestrator & Task DAG"]
        AgentFSM["Agent State Machine (BaseAgent)"]
        Memory["Dual Memory & Context Builder"]
        ToolBinder["Tool Dispatcher & Permission Guard"]
    end

    subgraph ModelEngine["AI Model Engine (packages/ai-engine)"]
        Router["Model Router & Load Balancer"]
        Adapters["Provider Adapters (Ollama, Claude, etc.)"]
        Vault["Multi-Key Vault & Token Accounting"]
    end

    subgraph ToolsRuntimes["Execution Runtimes"]
        PTY["Native PTY Sandbox"]
        FS["Workspace Filesystem"]
        MCP["MCP Server Pool"]
    end

    AgentFSM -->|1. Request Inference with Tools| Router
    Router --> Adapters
    Adapters --> Vault
    Adapters -- "2. Stream Tokens & Tool Calls" --> AgentFSM
    AgentFSM -->|3. Dispatch Tool Execution| ToolBinder
    ToolBinder --> PTY & FS & MCP
    PTY & FS & MCP -- "4. Tool Output / Error" --> AgentFSM
```

- **The AI Model Engine** has zero awareness of files, projects, terminals, or Git branches. It is a stateless computation engine for tokens and tool-call serialization.
- **The Agent Engine** owns domain logic: understanding software tasks, maintaining memory, sequencing actions, evaluating tool outputs, detecting build failures, and coordinating collaborative agent swarms.

---

## 2. Agent Architecture & Lifecycle State Machine

Every agent in OMNIFORGE is an instance of `BaseAgent`, running an explicit, auditable Finite State Machine (FSM):

```mermaid
stateDiagram-v2
    [*] --> INITIALIZING
    INITIALIZING --> PLANNING : Goal Ingested
    PLANNING --> REQUESTING_INFERENCE : Plan Formulated
    REQUESTING_INFERENCE --> STREAMING_RESPONSE : Stream Connected
    STREAMING_RESPONSE --> EVALUATING_ACTION : Tokens Finished
    
    EVALUATING_ACTION --> EXECUTING_TOOL : Action is Tool Call
    EVALUATING_ACTION --> AWAITING_FEEDBACK : Action Requires Approval
    EVALUATING_ACTION --> COMPLETED : Goal Met
    EVALUATING_ACTION --> FAILED : Unrecoverable Error

    AWAITING_FEEDBACK --> EXECUTING_TOOL : User Approved
    AWAITING_FEEDBACK --> PLANNING : User Rejected / Feedback
    
    EXECUTING_TOOL --> OBSERVING_OUTPUT : Tool Completed
    OBSERVING_OUTPUT --> PLANNING : Re-evaluate with Output
    
    COMPLETED --> [*]
    FAILED --> [*]
```

### 2.1 Core Python Agent Contract

```python
from abc import ABC, abstractmethod
from enum import Enum
from typing import Any, AsyncGenerator, Dict, List, Optional
from pydantic import BaseModel

class AgentState(str, Enum):
    INITIALIZING = "initializing"
    PLANNING = "planning"
    REQUESTING_INFERENCE = "requesting_inference"
    STREAMING_RESPONSE = "streaming_response"
    EVALUATING_ACTION = "evaluating_action"
    AWAITING_FEEDBACK = "awaiting_feedback"
    EXECUTING_TOOL = "executing_tool"
    OBSERVING_OUTPUT = "observing_output"
    COMPLETED = "completed"
    FAILED = "failed"

class AgentStepEvent(BaseModel):
    step_number: int
    state: AgentState
    thought: Optional[str] = None
    tool_name: Optional[str] = None
    tool_arguments: Optional[Dict[str, Any]] = None
    tool_output: Optional[str] = None
    is_terminal: bool = False

class BaseAgent(ABC):
    """Abstract base class for all OMNIFORGE autonomous agents."""

    def __init__(
        self,
        instance_id: str,
        name: str,
        role_description: str,
        system_prompt: str,
        assigned_tools: List[str],
        token_budget: int = 150000,
    ):
        self.instance_id = instance_id
        self.name = name
        self.role_description = role_description
        self.system_prompt = system_prompt
        self.assigned_tools = assigned_tools
        self.token_budget = token_budget
        self.consumed_tokens = 0
        self.state = AgentState.INITIALIZING
        self.scratchpad: Dict[str, Any] = {}

    @abstractmethod
    async def step(self, user_feedback: Optional[str] = None) -> AsyncGenerator[AgentStepEvent, None]:
        """Executes a single cycle in the agent's sense-plan-act loop."""
        pass

    @abstractmethod
    async def reset(self) -> None:
        """Resets transient memory and returns agent to INITIALIZING state."""
        pass
```

---

## 3. Specialized Built-In Agent Archetypes

| Agent Archetype | Primary Role | Assigned Core Tools | Ideal Model Tier |
|-----------------|--------------|---------------------|------------------|
| `PlannerAgent` | Decomposes complex user goals into dependency-ordered DAG task tickets. | `read_file`, `list_directory`, `search_codebase` | High Reasoning (Claude 3.5 Sonnet / o3-mini) |
| `CodingAgent` | Writes, edits, refactors code, and creates unit tests. | `read_file`, `write_file`, `edit_file`, `list_directory` | Code Frontier (Claude 3.5 Sonnet / GPT-4o) |
| `TerminalAgent` | Executes CLI commands, builds projects, runs test suites, monitors logs. | `run_command`, `read_terminal_output`, `kill_process` | Fast Local/Cloud (Ollama 14B / DeepSeek V3) |
| `ReviewAgent` | Inspects code diffs for bugs, security vulnerabilities, and style violations. | `read_file`, `get_git_diff`, `run_linter` | High Precision (Claude 3.5 Sonnet / o1) |
| `BrowserAgent` | Operates headless/headed browser for web app validation and documentation. | `playwright_navigate`, `click`, `type`, `screenshot` | Multimodal (Gemini 1.5 Pro / GPT-4o) |
| `ResearchAgent` | Performs semantic vector queries and AST index lookups across repositories. | `search_vector_index`, `find_references`, `read_file` | Fast Embedder + Local LLM |

---

## 4. Swarm Orchestration & Topologies

OMNIFORGE supports multi-agent swarms operating across diverse topological configurations:

```mermaid
flowchart TD
    subgraph Hierarchical["1. Hierarchical Manager-Worker Topology"]
        Manager["Planner / Manager Agent"]
        Worker1["Coding Agent (Backend)"]
        Worker2["Coding Agent (Frontend)"]
        Reviewer["Review Agent (Auditor)"]
        
        Manager -->|Decomposes Task| Worker1 & Worker2
        Worker1 & Worker2 -->|Submit Diffs| Reviewer
        Reviewer -->|Approve / Reject| Manager
    end

    subgraph Pipeline["2. Sequential Assembly-Line Pipeline"]
        PlanStep["Architect Agent"] --> CodeStep["Coding Agent"] --> TestStep["Terminal Test Agent"] --> DocStep["Docs Agent"]
    end

    subgraph Consensus["3. Collaborative Consensus / Peer Review"]
        AgentA["Synthesizer A (Claude)"] <--> Blackboard["Shared Blackboard Memory"]
        AgentB["Synthesizer B (GPT-4o)"] <--> Blackboard
        Judge["Consensus Arbiter Agent"] --> Blackboard
    end
```

### 4.1 Single-Provider Swarms
- Multiple agents sharing a single provider endpoint (e.g., local Ollama instance or Anthropic API key).
- Agents run sequentially or in managed concurrency with strict token budget quotas to avoid local GPU VRAM exhaustion or cloud rate-limit bans.

### 4.2 Multi-Provider Heterogeneous Swarms
- Diverse models collaborating simultaneously:
  - **Planner:** DeepSeek-R1 (Deep reasoning on architecture)
  - **Coder:** Claude 3.5 Sonnet (Nuanced, bug-free implementation)
  - **Test Runner:** Local Ollama Qwen 2.5 Coder 14B (Rapid terminal test cycles with zero API cost)
  - **Visual Inspector:** Gemini 1.5 Pro (Multimodal UI screenshot verification)

### 4.3 Shared Memory & Inter-Agent Communication
Agents communicate through a typed **Blackboard Message Bus**:
```python
class BlackboardMessage(BaseModel):
    sender_agent_id: str
    recipient_agent_id: Optional[str]  # None = Broadcast to all
    message_type: str                  # 'task_assignment', 'diff_proposal', 'critique', 'status'
    payload: Dict[str, Any]
    timestamp: float
```

---

## 5. Unified Tool Execution & Permission System

All tools conform to a universal schema whether originating from built-in modules, external MCP servers, or third-party plugins:

```mermaid
flowchart LR
    Agent["Agent Requests Tool: run_command('npm test')"] --> Classifier["Risk Classifier Engine"]
    
    Classifier -->|Read-Only (Green)| ExecAuto["Execute Immediately"]
    Classifier -->|Reversible (Yellow)| PolicyCheck{"Policy: Auto-Approve?"}
    Classifier -->|Destructive (Red)| UserPrompt["Halt: Prompt User for Interactive Approval"]
    
    PolicyCheck -- Yes --> ExecAuto
    PolicyCheck -- No --> UserPrompt
    
    UserPrompt -- User Approves --> ExecAuto
    UserPrompt -- User Rejects --> RejectFeedback["Return Error Feedback to Agent"]
```

### 5.1 Tool Definition Contract
```python
class ToolRiskLevel(str, Enum):
    LOW = "low"          # Read-only operations (read_file, list_dir, git status)
    MEDIUM = "medium"    # Reversible edits (write_file in workspace, git commit)
    HIGH = "high"        # Shell execution, network mutation, file deletions

class BaseTool(ABC):
    name: str
    description: str
    parameters_schema: Dict[str, Any]
    risk_level: ToolRiskLevel

    @abstractmethod
    async def execute(self, arguments: Dict[str, Any], context: Dict[str, Any]) -> str:
        pass
```

---

## 6. Context Window Optimization & Memory Architecture

Large-scale autonomous software engineering easily exhausts even 200k token context windows if unmanaged. OMNIFORGE implements a three-tier memory hierarchy:

1. **Working Memory (Scratchpad):** The active prompt containing immediate task requirements, recent action observations, and currently opened file buffers.
2. **Context Compression (Summarizer):** When conversation history exceeds 70% of the active model's context ceiling, older tool outputs are automatically compressed into declarative bullet-point summaries (preserving file paths, function signatures, and error messages while discarding raw terminal dumps).
3. **Long-Term Semantic Memory (Vector Store):** Codebase AST chunks, API documentation, and historical architectural decisions are indexed in the vector store and retrieved via similarity search on demand.

---

## 7. Error Handling, Self-Healing & Escalation

Autonomous agents must recover gracefully from real-world failures:
- **Lint/Compile Failures:** If `TerminalAgent` observes a non-zero exit code or stack trace from a compiler or test suite, the error log is fed back into `CodingAgent` with a prompt to diagnose the exact line and file failure.
- **Infinite Loop Detection:** The orchestrator tracks repeated identical tool calls or cyclical state transitions. If an agent repeats an action 3 times without progress, execution halts and escalates to human interactive guidance.
- **Budget Exceeded:** When an agent consumes 90% of its assigned token budget, it receives a system warning to finalize active diffs and present a status summary to the user.

---

*End of AGENT_SYSTEM_DESIGN.md*
