"""
Type definitions for the OMNIFORGE Autonomous Debugging and Repair Engine.
"""

from __future__ import annotations
from dataclasses import dataclass, field
from enum import Enum
from typing import Dict, List, Optional, Any
import datetime
import uuid


class ErrorCategory(str, Enum):
    SYNTAX_ERROR = "syntax_error"
    RUNTIME_EXCEPTION = "runtime_exception"
    DEPENDENCY_CONFLICT = "dependency_conflict"
    TYPE_ERROR = "type_error"
    BUILD_FAILURE = "build_failure"
    DATABASE_ERROR = "database_error"
    API_ERROR = "api_error"
    CONFIGURATION_ERROR = "configuration_error"
    FRONTEND_RENDERING_ERROR = "frontend_rendering_error"
    TEST_FAILURE = "test_failure"


@dataclass
class StackFrame:
    file_path: str
    line_number: int
    column_number: Optional[int] = None
    function_name: Optional[str] = None
    code_snippet: Optional[str] = None
    is_user_code: bool = True

    def to_dict(self) -> Dict[str, Any]:
        return {
            "file_path": self.file_path,
            "line_number": self.line_number,
            "column_number": self.column_number,
            "function_name": self.function_name,
            "code_snippet": self.code_snippet,
            "is_user_code": self.is_user_code,
        }


@dataclass
class CapturedError:
    error_id: str
    category: ErrorCategory
    title: str
    message: str
    raw_logs: str
    stack_trace: List[StackFrame] = field(default_factory=list)
    affected_files: List[str] = field(default_factory=list)
    exit_code: Optional[int] = None
    severity: str = "medium"  # low, medium, high, critical
    timestamp: str = field(default_factory=lambda: datetime.datetime.now(datetime.timezone.utc).isoformat())

    def to_dict(self) -> Dict[str, Any]:
        return {
            "error_id": self.error_id,
            "category": self.category.value,
            "title": self.title,
            "message": self.message,
            "raw_logs": self.raw_logs,
            "stack_trace": [f.to_dict() for f in self.stack_trace],
            "affected_files": self.affected_files,
            "exit_code": self.exit_code,
            "severity": self.severity,
            "timestamp": self.timestamp,
        }


@dataclass
class RootCauseHypothesis:
    hypothesis_id: str
    category: ErrorCategory
    summary: str
    detailed_analysis: str
    confidence_score: float  # 0.0 to 1.0
    relevant_files: List[str] = field(default_factory=list)
    suggested_approach: str = ""
    requires_user_approval: bool = False
    risk_level: str = "low"  # low, medium, high

    def to_dict(self) -> Dict[str, Any]:
        return {
            "hypothesis_id": self.hypothesis_id,
            "category": self.category.value,
            "summary": self.summary,
            "detailed_analysis": self.detailed_analysis,
            "confidence_score": self.confidence_score,
            "relevant_files": self.relevant_files,
            "suggested_approach": self.suggested_approach,
            "requires_user_approval": self.requires_user_approval,
            "risk_level": self.risk_level,
        }


@dataclass
class CandidatePatch:
    patch_id: str
    hypothesis_id: str
    file_path: str
    original_content: str
    patched_content: str
    unified_diff: str
    rationale: str
    risk_level: str = "low"  # low, medium, high
    requires_user_approval: bool = False

    def to_dict(self) -> Dict[str, Any]:
        return {
            "patch_id": self.patch_id,
            "hypothesis_id": self.hypothesis_id,
            "file_path": self.file_path,
            "original_content": self.original_content,
            "patched_content": self.patched_content,
            "unified_diff": self.unified_diff,
            "rationale": self.rationale,
            "risk_level": self.risk_level,
            "requires_user_approval": self.requires_user_approval,
        }


class AttemptOutcome(str, Enum):
    ACCEPTED = "ACCEPTED"
    ROLLED_BACK = "ROLLED_BACK"
    AWAITING_APPROVAL = "AWAITING_APPROVAL"
    FAILED = "FAILED"


@dataclass
class RepairAttempt:
    attempt_number: int
    patch: CandidatePatch
    applied: bool
    checkpoint_id: Optional[str] = None
    regression_passed: bool = False
    regression_output: str = ""
    outcome: AttemptOutcome = AttemptOutcome.FAILED
    notes: str = ""
    timestamp: str = field(default_factory=lambda: datetime.datetime.now(datetime.timezone.utc).isoformat())

    def to_dict(self) -> Dict[str, Any]:
        return {
            "attempt_number": self.attempt_number,
            "patch": self.patch.to_dict(),
            "applied": self.applied,
            "checkpoint_id": self.checkpoint_id,
            "regression_passed": self.regression_passed,
            "regression_output": self.regression_output,
            "outcome": self.outcome.value,
            "notes": self.notes,
            "timestamp": self.timestamp,
        }


class RepairSessionStatus(str, Enum):
    DETECTED = "DETECTED"
    DIAGNOSING = "DIAGNOSING"
    PATCHING = "PATCHING"
    TESTING = "TESTING"
    RESOLVED = "RESOLVED"
    MAX_ATTEMPTS_EXCEEDED = "MAX_ATTEMPTS_EXCEEDED"
    ROLLED_BACK = "ROLLED_BACK"
    AWAITING_APPROVAL = "AWAITING_APPROVAL"


@dataclass
class RepairSession:
    session_id: str
    error: CapturedError
    max_attempts: int = 3
    current_attempt: int = 0
    hypotheses: List[RootCauseHypothesis] = field(default_factory=list)
    attempts: List[RepairAttempt] = field(default_factory=list)
    status: RepairSessionStatus = RepairSessionStatus.DETECTED
    history: List[str] = field(default_factory=list)
    final_patch_applied: Optional[CandidatePatch] = None
    started_at: str = field(default_factory=lambda: datetime.datetime.now(datetime.timezone.utc).isoformat())
    completed_at: Optional[str] = None

    def log(self, entry: str) -> None:
        ts = datetime.datetime.now(datetime.timezone.utc).strftime("%H:%M:%S")
        self.history.append(f"[{ts}] {entry}")

    def to_dict(self) -> Dict[str, Any]:
        return {
            "session_id": self.session_id,
            "error": self.error.to_dict(),
            "max_attempts": self.max_attempts,
            "current_attempt": self.current_attempt,
            "hypotheses": [h.to_dict() for h in self.hypotheses],
            "attempts": [a.to_dict() for a in self.attempts],
            "status": self.status.value,
            "history": self.history,
            "final_patch_applied": self.final_patch_applied.to_dict() if self.final_patch_applied else None,
            "started_at": self.started_at,
            "completed_at": self.completed_at,
        }
