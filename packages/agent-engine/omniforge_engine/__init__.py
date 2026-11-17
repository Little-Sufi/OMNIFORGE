"""
OMNIFORGE Agent Engine - Core Autonomous Coding Subsystem.
"""

from .types import (
    CommandRiskTier,
    EngineeringStage,
    ExecutionMode,
    ImplementationPlan,
    PlanStep,
    TaskHistory,
    ToolApprovalRequest,
)
from .security import (
    CommandRiskClassifier,
    FilesystemGuard,
    PermissionManager,
    SecurityViolationError,
)
from .filesystem import (
    CodeSearcher,
    DirectoryManager,
    FileDeleter,
    FileEditor,
    FileReader,
    FileWriter,
)
from .repo import (
    ContextRetrievalEngine,
    DependencyAnalyzer,
    ProjectIndexer,
    RepoAnalyzer,
)
from .terminal import (
    BuildVerifier,
    ErrorAnalyzer,
    PackageManager,
    TerminalExecutor,
    TestRunner,
)
from .git_ops import CheckpointManager, GitClient, RollbackEngine
from .engine import AutonomousCodingEngine, PlanManager, TaskHistoryRecorder
from .swarm import (
    AgentRole,
    AgentStatus,
    CentralizedOrchestrator,
    FileLockManager,
    SwarmAgent,
    SwarmGovernance,
    SwarmMessageBus,
    SwarmTopology,
    TaskDAG,
)
from .repair import (
    AutonomousErrorDetector,
    AutonomousRepairEngine,
    CandidatePatch,
    CapturedError,
    ErrorCategory,
    PatchSynthesizer,
    RepairAttempt,
    RepairSession,
    RepairSessionStatus,
    RootCauseDiagnostician,
    RootCauseHypothesis,
    StackFrame,
)

__version__ = "0.1.0"

__all__ = [
    "AutonomousCodingEngine",
    "AutonomousRepairEngine",
    "AutonomousErrorDetector",
    "RootCauseDiagnostician",
    "PatchSynthesizer",
    "ErrorCategory",
    "CapturedError",
    "StackFrame",
    "RootCauseHypothesis",
    "CandidatePatch",
    "RepairAttempt",
    "RepairSession",
    "RepairSessionStatus",
    "AgentRole",
    "AgentStatus",
    "CentralizedOrchestrator",
    "FileLockManager",
    "SwarmAgent",
    "SwarmGovernance",
    "SwarmMessageBus",
    "SwarmTopology",
    "TaskDAG",
    "CommandRiskClassifier",
    "CommandRiskTier",
    "EngineeringStage",
    "ExecutionMode",
    "FilesystemGuard",
    "PermissionManager",
    "SecurityViolationError",
    "FileReader",
    "FileWriter",
    "FileEditor",
    "FileDeleter",
    "DirectoryManager",
    "CodeSearcher",
    "ProjectIndexer",
    "RepoAnalyzer",
    "ContextRetrievalEngine",
    "DependencyAnalyzer",
    "TerminalExecutor",
    "PackageManager",
    "BuildVerifier",
    "TestRunner",
    "ErrorAnalyzer",
    "GitClient",
    "CheckpointManager",
    "RollbackEngine",
    "PlanManager",
    "TaskHistoryRecorder",
    "ImplementationPlan",
    "PlanStep",
    "TaskHistory",
    "ToolApprovalRequest",
]
