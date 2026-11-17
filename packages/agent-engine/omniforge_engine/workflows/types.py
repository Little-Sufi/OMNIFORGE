"""
Data models and typed contracts for the OMNIFORGE Visual Workflow Automation Subsystem.
"""

from __future__ import annotations

import time
import uuid
from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Dict, List, Optional


class WorkflowNodeType(str, Enum):
    """The 14 supported workflow node types."""
    AI_AGENT = "ai_agent"
    MODEL_SELECTION = "model_selection"
    MCP_TOOL = "mcp_tool"
    API_REQUEST = "api_request"
    FILE_OPERATION = "file_operation"
    TERMINAL_COMMAND = "terminal_command"
    BROWSER_ACTION = "browser_action"
    CONDITION = "condition"
    LOOP = "loop"
    DELAY = "delay"
    HUMAN_APPROVAL = "human_approval"
    TESTING = "testing"
    GIT_OPERATION = "git_operation"
    NOTIFICATION = "notification"


class ErrorHandlingStrategy(str, Enum):
    """Error management policy when a node execution fails."""
    FAIL_FAST = "fail_fast"
    CONTINUE = "continue"
    FALLBACK = "fallback"


class WorkflowRunStatus(str, Enum):
    """Lifecycle state of an executed workflow instance."""
    IDLE = "idle"
    RUNNING = "running"
    PAUSED_FOR_APPROVAL = "paused_for_approval"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"


class NodeExecutionStatus(str, Enum):
    """Execution status of an individual node in a run."""
    PENDING = "pending"
    RUNNING = "running"
    SUCCESS = "success"
    FAILED = "failed"
    SKIPPED = "skipped"
    WAITING_APPROVAL = "waiting_approval"


@dataclass
class WorkflowNode:
    """A node inside a DAG workflow definition."""
    node_id: str = field(default_factory=lambda: f"node-{uuid.uuid4().hex[:6]}")
    node_type: WorkflowNodeType = WorkflowNodeType.AI_AGENT
    name: str = "New Step"
    config: Dict[str, Any] = field(default_factory=dict)
    max_retries: int = 0
    retry_delay_s: float = 1.0
    error_strategy: ErrorHandlingStrategy = ErrorHandlingStrategy.FAIL_FAST
    fallback_node_id: Optional[str] = None
    position_x: float = 0.0
    position_y: float = 0.0


@dataclass
class WorkflowEdge:
    """A directed edge connecting two workflow nodes."""
    edge_id: str = field(default_factory=lambda: f"edge-{uuid.uuid4().hex[:6]}")
    source_node_id: str = ""
    target_node_id: str = ""
    condition_branch: Optional[bool] = None  # None: unconditional, True: on True, False: on False


@dataclass
class WorkflowDefinition:
    """Full visual workflow specification."""
    workflow_id: str = field(default_factory=lambda: f"wf-{uuid.uuid4().hex[:8]}")
    name: str = "Untitled Workflow"
    description: str = ""
    version: str = "1.0.0"
    nodes: List[WorkflowNode] = field(default_factory=list)
    edges: List[WorkflowEdge] = field(default_factory=list)
    created_at: float = field(default_factory=time.time)
    updated_at: float = field(default_factory=time.time)
    tags: List[str] = field(default_factory=list)
    is_template: bool = False


@dataclass
class NodeExecutionResult:
    """Execution telemetry and output for a single node."""
    node_id: str
    status: NodeExecutionStatus = NodeExecutionStatus.PENDING
    output: Any = None
    error: Optional[str] = None
    start_time: float = 0.0
    end_time: float = 0.0
    duration_ms: float = 0.0
    retry_count: int = 0


@dataclass
class WorkflowRun:
    """An execution instance of a workflow definition."""
    run_id: str = field(default_factory=lambda: f"run-{uuid.uuid4().hex[:8]}")
    workflow_id: str = ""
    status: WorkflowRunStatus = WorkflowRunStatus.IDLE
    node_results: Dict[str, NodeExecutionResult] = field(default_factory=dict)
    variables: Dict[str, Any] = field(default_factory=dict)
    start_time: float = field(default_factory=time.time)
    end_time: Optional[float] = None
    pending_approval_node_id: Optional[str] = None
    logs: List[str] = field(default_factory=list)
