"""
OMNIFORGE Multi-Agent Swarm Orchestration Engine - Data Models and Contracts.
"""

from __future__ import annotations

from enum import Enum
from typing import Any, Dict, List, Optional, Set
from pydantic import BaseModel, Field


class AgentRole(str, Enum):
    """The 12 Specialized Autonomous Engineering Agent Archetypes."""
    MASTER_ORCHESTRATOR = "master_orchestrator"  # Task decomposition, DAG scheduling, lifecycle oversight
    SOFTWARE_ARCHITECT = "software_architect"    # System design, modularity, tech stack choices, interface contracts
    FRONTEND_DEVELOPER = "frontend_developer"    # UI components, layout, state management, CSS, accessibility
    BACKEND_DEVELOPER = "backend_developer"      # APIs, routing, server logic, business workflows, background jobs
    DATABASE_ENGINEER = "database_engineer"      # Schema design, SQL queries, migrations, indexing, constraints
    DEBUGGING_ENGINEER = "debugging_engineer"    # Root cause analysis, stack trace diagnosis, bug fixing
    TESTING_ENGINEER = "testing_engineer"        # Unit, integration, and E2E test suites, regression testing
    SECURITY_REVIEWER = "security_reviewer"      # Vulnerability auditing, path jailing, secret detection, OWASP
    RESEARCH_ENGINEER = "research_engineer"      # Documentation lookup, algorithmic exploration, API references
    DOCUMENTATION_ENGINEER = "documentation_engineer"  # Technical documentation, API specs, architectural records
    CODE_REVIEWER = "code_reviewer"              # Static code analysis, style conventions, code quality critique
    INTEGRATION_ENGINEER = "integration_engineer"  # Patch merging, worktree synchronization, conflict resolution


class SwarmTopology(str, Enum):
    """The 4 Swarm Orchestration Topologies."""
    PARALLEL = "parallel"          # Independent parallel execution of unblocked DAG tickets
    HIERARCHICAL = "hierarchical"  # Top-down manager-worker pipeline with QA review gating
    COMPETITIVE = "competitive"    # Competing synthesis: multiple agents draft solutions, Arbiter selects best
    HYBRID = "hybrid"              # Hierarchical plan + parallel workers + peer review + competitive synthesis


class AgentStatus(str, Enum):
    """Lifecycle status of a swarm agent."""
    IDLE = "idle"
    THINKING = "thinking"
    EXECUTING = "executing"
    WAITING_FOR_LOCK = "waiting_for_lock"
    AWAITING_INPUT = "awaiting_input"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"


class SwarmMessageType(str, Enum):
    """Typed inter-agent message categories."""
    TASK_ASSIGNMENT = "task_assignment"
    TASK_UPDATE = "task_update"
    TASK_COMPLETE = "task_complete"
    DIFF_PROPOSAL = "diff_proposal"
    CODE_CRITIQUE = "code_critique"
    APPROVAL_REQUEST = "approval_request"
    APPROVAL_RESPONSE = "approval_response"
    CONFLICT_DETECTED = "conflict_detected"
    LOCK_REQUEST = "lock_request"
    LOCK_RELEASED = "lock_released"
    BROADCAST_CONTEXT = "broadcast_context"
    RESEARCH_REPORT = "research_report"


class SwarmMessage(BaseModel):
    """Message exchanged through the Swarm Message Bus."""
    message_id: str
    sender_agent_id: str
    sender_role: AgentRole
    recipient_agent_id: Optional[str] = None  # None indicates broadcast to all swarm members
    message_type: SwarmMessageType
    payload: Dict[str, Any]
    summary: str
    timestamp: float = Field(default_factory=lambda: 0.0)


class FileLockStatus(str, Enum):
    AVAILABLE = "available"
    LOCKED = "locked"


class FileLock(BaseModel):
    """Exclusive access lock to prevent conflicting edits to the same file."""
    file_path: str
    holding_agent_id: str
    holding_agent_role: AgentRole
    acquired_at: float
    timeout_seconds: float = 30.0
    queued_agent_ids: List[str] = Field(default_factory=list)


class TaskTicket(BaseModel):
    """Discrete task in the Swarm DAG."""
    ticket_id: str
    title: str
    description: str
    assigned_role: AgentRole
    assigned_agent_id: Optional[str] = None
    dependencies: List[str] = Field(default_factory=list)  # Ticket IDs that must complete first
    files_in_scope: List[str] = Field(default_factory=list)
    status: AgentStatus = AgentStatus.IDLE
    result_summary: Optional[str] = None
    diff_produced: Optional[str] = None
    tokens_used: int = 0
    created_at: float = Field(default_factory=lambda: 0.0)
    completed_at: Optional[float] = None
    error_message: Optional[str] = None


class AgentTelemetry(BaseModel):
    """Snapshot of an agent's operational metrics."""
    agent_id: str
    name: str
    role: AgentRole
    model_id: str
    provider_type: str
    status: AgentStatus
    current_task: Optional[str] = None
    active_tool: Optional[str] = None
    progress: int = 0
    tokens_used: int = 0
    tasks_completed: int = 0
    assigned_tools: List[str] = Field(default_factory=list)


class SwarmGovernance(BaseModel):
    """Concurrency, budget, and governance limits for a swarm run."""
    concurrency_limit: int = 4         # Maximum active concurrent agents
    recursion_limit: int = 5           # Maximum depth for subtask decomposition
    task_budget_tokens: int = 150_000  # Token budget before pausing
    retry_limit: int = 3               # Maximum retries on failure
    lock_timeout_seconds: float = 30.0 # Maximum time an agent can hold a file lock
