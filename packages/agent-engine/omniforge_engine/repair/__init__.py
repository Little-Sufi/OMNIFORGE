"""
OMNIFORGE Autonomous Debugging and Repair Engine.
Detects, diagnoses, synthesizes patches, verifies regressions, and rolls back failures.
"""

from .types import (
    ErrorCategory,
    StackFrame,
    CapturedError,
    RootCauseHypothesis,
    CandidatePatch,
    RepairAttempt,
    RepairSession,
    RepairSessionStatus,
    AttemptOutcome,
)
from .detector import AutonomousErrorDetector
from .diagnostician import RootCauseDiagnostician
from .patcher import PatchSynthesizer
from .engine import AutonomousRepairEngine

__all__ = [
    "ErrorCategory",
    "StackFrame",
    "CapturedError",
    "RootCauseHypothesis",
    "CandidatePatch",
    "RepairAttempt",
    "RepairSession",
    "RepairSessionStatus",
    "AttemptOutcome",
    "AutonomousErrorDetector",
    "RootCauseDiagnostician",
    "PatchSynthesizer",
    "AutonomousRepairEngine",
]
