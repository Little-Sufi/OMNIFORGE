"""
OMNIFORGE Autonomous Coding Engine - Type Definitions and Data Contracts.
"""

from __future__ import annotations

from enum import Enum
from pathlib import Path
from typing import Any, Dict, List, Optional, Set
from pydantic import BaseModel, Field


class ExecutionMode(str, Enum):
    """Execution autonomy level."""
    SUPERVISED = "supervised"          # User must approve all file writes, edits, deletes, and non-green commands
    AUTONOMOUS = "autonomous"          # Auto-executes Green and Yellow actions; prompts for Red (destructive) actions
    AIR_GAPPED = "air_gapped"          # Combines autonomous execution with strict local offline AI and filesystem jailing
    UNRESTRICTED = "unrestricted"      # Complete restriction-free Cline-style coding: auto-approves all file & shell operations


class CommandRiskTier(str, Enum):
    """Three-Tier command security classification."""
    GREEN = "green"    # Read-only queries: ls, git status, cat, echo
    YELLOW = "yellow"  # Build, test, package management, local linting: npm test, pytest, cargo build
    RED = "red"        # Destructive, process kill, privilege escalation: rm, kill, sudo, curl


class EngineeringStage(str, Enum):
    """The 9-Stage Autonomous Software Engineering Execution Loop."""
    UNDERSTAND = "understand"    # Ingest task, parse requirements, establish constraints
    ANALYZE = "analyze"          # Inspect existing codebase, identify symbols, dependencies, avoid rewrites
    PLAN = "plan"                # Synthesize structured implementation plan with verification criteria
    IMPLEMENT = "implement"      # Execute incremental code edits/creations with atomic safety
    EXECUTE = "execute"          # Run build/compile to verify syntax and type sanity
    TEST = "test"                # Run test suites or execute targeted verification scripts
    DEBUG = "debug"              # Diagnose failures, analyze stack traces, synthesize repairs, retry
    REVIEW = "review"            # Generate unified diffs, audit regressions and security bounds
    COMPLETE = "complete"        # Produce final changelog, verification proof, and commit readiness


class ApprovalStatus(str, Enum):
    PENDING = "pending"
    APPROVED = "approved"
    REJECTED = "rejected"
    AUTO_APPROVED = "auto_approved"


class ToolApprovalRequest(BaseModel):
    """Pending user authorization token for mutating or dangerous actions."""
    request_id: str
    action_type: str                 # 'file_edit', 'file_delete', 'terminal_command'
    target: str                      # file path or shell command
    description: str
    risk_tier: CommandRiskTier
    status: ApprovalStatus = ApprovalStatus.PENDING
    diff_preview: Optional[str] = None
    created_at: float = Field(default_factory=lambda: 0.0)


class FileEditHunk(BaseModel):
    """Targeted replacement block."""
    target_text: str
    replacement_text: str
    line_start: Optional[int] = None
    line_end: Optional[int] = None


class FileMetadata(BaseModel):
    """Metadata for indexed workspace files."""
    path: str
    relative_path: str
    size_bytes: int
    line_count: int
    language: str
    modified_time: float
    is_binary: bool = False


class SymbolDefinition(BaseModel):
    """Extracted code signature / symbol."""
    name: str
    kind: str                        # 'function', 'class', 'method', 'interface', 'variable'
    line_number: int
    signature: str
    file_path: str


class ProjectOutline(BaseModel):
    """Repository structural snapshot for context retrieval."""
    project_type: str                # 'node', 'python', 'rust', 'go', 'polyglot', 'unknown'
    package_manager: Optional[str] = None
    entry_points: List[str] = Field(default_factory=list)
    build_scripts: Dict[str, str] = Field(default_factory=dict)
    test_framework: Optional[str] = None
    total_files: int = 0
    total_lines: int = 0
    primary_languages: Dict[str, int] = Field(default_factory=dict)
    manifest_dependencies: List[str] = Field(default_factory=list)


class DiagnosticError(BaseModel):
    """Normalized compiler, linter, or runtime error."""
    file_path: Optional[str] = None
    line_number: Optional[int] = None
    column_number: Optional[int] = None
    error_type: str                  # 'SyntaxError', 'TypeError', 'ImportError', 'TestFailure', 'BuildFailure'
    message: str
    raw_traceback: str
    suggested_fix: Optional[str] = None


class CommandExecutionResult(BaseModel):
    """Output from terminal process."""
    command: str
    exit_code: int
    stdout: str
    stderr: str
    execution_time_ms: int
    risk_tier: CommandRiskTier
    timed_out: bool = False


class TestExecutionResult(BaseModel):
    """Parsed test run summary."""
    __test__ = False
    framework: str
    total_tests: int
    passed_tests: int
    failed_tests: int
    skipped_tests: int
    failures: List[DiagnosticError] = Field(default_factory=list)
    duration_ms: int
    raw_output: str


class CheckpointSnapshot(BaseModel):
    """State of files before a mutation batch."""
    checkpoint_id: str
    timestamp: float
    description: str
    files: Dict[str, str]           # path -> file content before mutation
    active_branch: Optional[str] = None


class PlanStep(BaseModel):
    """Atomic step in an engineering implementation plan."""
    step_id: int
    title: str
    description: str
    files_to_inspect: List[str] = Field(default_factory=list)
    files_to_modify: List[str] = Field(default_factory=list)
    verification_command: Optional[str] = None
    is_completed: bool = False
    result_summary: Optional[str] = None


class ImplementationPlan(BaseModel):
    """Complete implementation blueprint for complex tasks."""
    plan_id: str
    task_goal: str
    rationale: str
    steps: List[PlanStep]
    estimated_files_affected: List[str] = Field(default_factory=list)
    verification_strategy: str
    created_at: float = Field(default_factory=lambda: 0.0)


class EngineStepRecord(BaseModel):
    """Single step in the persistent task history."""
    step_index: int
    stage: EngineeringStage
    action_description: str
    tools_invoked: List[str] = Field(default_factory=list)
    observations: str
    diff_produced: Optional[str] = None
    tokens_consumed: int = 0
    timestamp: float = Field(default_factory=lambda: 0.0)
    error: Optional[str] = None


class TaskHistory(BaseModel):
    """Persistent audit trail for an engineering mission."""
    task_id: str
    task_prompt: str
    execution_mode: ExecutionMode
    current_stage: EngineeringStage
    plan: Optional[ImplementationPlan] = None
    checkpoints: List[str] = Field(default_factory=list)
    steps: List[EngineStepRecord] = Field(default_factory=list)
    total_tokens: int = 0
    is_cancelled: bool = False
    is_completed: bool = False
    final_summary: Optional[str] = None

    @property
    def status(self) -> str:
        """Backward-compatible status property for telemetry and UI reporters."""
        if self.is_completed:
            return "completed"
        if self.is_cancelled:
            return "cancelled"
        return self.current_stage.value
