"""
OMNIFORGE Visual Workflow Automation Subsystem.
"""

from .types import (
    ErrorHandlingStrategy,
    NodeExecutionResult,
    NodeExecutionStatus,
    WorkflowDefinition,
    WorkflowEdge,
    WorkflowNode,
    WorkflowNodeType,
    WorkflowRun,
    WorkflowRunStatus,
)
from .nodes import NodeExecutionDispatcher
from .engine import WorkflowEngine
from .templates import (
    create_autonomous_bug_fix_template,
    create_full_stack_feature_template,
)

__all__ = [
    "ErrorHandlingStrategy",
    "NodeExecutionDispatcher",
    "NodeExecutionResult",
    "NodeExecutionStatus",
    "WorkflowDefinition",
    "WorkflowEdge",
    "WorkflowEngine",
    "WorkflowNode",
    "WorkflowNodeType",
    "WorkflowRun",
    "WorkflowRunStatus",
    "create_autonomous_bug_fix_template",
    "create_full_stack_feature_template",
]
