"""
Pre-configured industrial workflow templates for OMNIFORGE.
Includes Autonomous Bug Fix, Full-Stack Feature, and Browser Testing pipelines.
"""

from __future__ import annotations

from .types import (
    ErrorHandlingStrategy,
    WorkflowDefinition,
    WorkflowEdge,
    WorkflowNode,
    WorkflowNodeType,
)


def create_autonomous_bug_fix_template() -> WorkflowDefinition:
    """Pre-built template: Reproduce, Diagnose, Patch, Verify, and Commit."""
    n1 = WorkflowNode(
        node_id="step-1-reproduce",
        node_type=WorkflowNodeType.TERMINAL_COMMAND,
        name="Reproduce Failure",
        config={"command": "python -m pytest tests/test_failing.py"},
        position_x=100,
        position_y=150,
    )
    n2 = WorkflowNode(
        node_id="step-2-diagnose",
        node_type=WorkflowNodeType.AI_AGENT,
        name="Diagnose & Synthesize Patch",
        config={"role": "debugging_engineer", "prompt": "Diagnose stack trace and generate candidate patch."},
        position_x=350,
        position_y=150,
    )
    n3 = WorkflowNode(
        node_id="step-3-apply-patch",
        node_type=WorkflowNodeType.FILE_OPERATION,
        name="Apply Code Patch",
        config={"operation": "edit", "path": "src/module.py"},
        position_x=600,
        position_y=150,
    )
    n4 = WorkflowNode(
        node_id="step-4-verify",
        node_type=WorkflowNodeType.TESTING,
        name="Run Regression Tests",
        config={"test_suite": "all"},
        position_x=850,
        position_y=150,
    )
    n5 = WorkflowNode(
        node_id="step-5-commit",
        node_type=WorkflowNodeType.GIT_OPERATION,
        name="Git Commit Fix",
        config={"operation": "commit", "message": "fix: resolve autonomous bug"},
        position_x=1100,
        position_y=150,
    )

    edges = [
        WorkflowEdge(source_node_id=n1.node_id, target_node_id=n2.node_id),
        WorkflowEdge(source_node_id=n2.node_id, target_node_id=n3.node_id),
        WorkflowEdge(source_node_id=n3.node_id, target_node_id=n4.node_id),
        WorkflowEdge(source_node_id=n4.node_id, target_node_id=n5.node_id),
    ]

    return WorkflowDefinition(
        workflow_id="tpl-bug-fix",
        name="Autonomous Bug Reproduction & Fix",
        description="Automated 5-stage pipeline: reproduces failure, synthesizes code patch, validates regressions, and commits.",
        nodes=[n1, n2, n3, n4, n5],
        edges=edges,
        tags=["debugging", "testing", "git"],
        is_template=True,
    )


def create_full_stack_feature_template() -> WorkflowDefinition:
    """Parallel template: Architect plan, parallel Backend & Frontend, E2E test, and Approval."""
    n_arch = WorkflowNode(
        node_id="step-arch",
        node_type=WorkflowNodeType.AI_AGENT,
        name="System Architecture Plan",
        config={"role": "software_architect", "prompt": "Draft architectural blueprint and API contract."},
        position_x=100,
        position_y=200,
    )
    n_be = WorkflowNode(
        node_id="step-backend",
        node_type=WorkflowNodeType.AI_AGENT,
        name="Implement Backend API",
        config={"role": "backend_developer", "prompt": "Create FastAPI endpoints and database models."},
        position_x=380,
        position_y=100,
    )
    n_fe = WorkflowNode(
        node_id="step-frontend",
        node_type=WorkflowNodeType.AI_AGENT,
        name="Implement Frontend UI",
        config={"role": "frontend_developer", "prompt": "Create React view and component state."},
        position_x=380,
        position_y=300,
    )
    n_test = WorkflowNode(
        node_id="step-e2e-test",
        node_type=WorkflowNodeType.TESTING,
        name="Integration & E2E Tests",
        config={"test_suite": "e2e"},
        position_x=650,
        position_y=200,
    )
    n_approval = WorkflowNode(
        node_id="step-approval",
        node_type=WorkflowNodeType.HUMAN_APPROVAL,
        name="Production Approval Gate",
        config={"prompt": "Approve merging new full-stack feature into main branch?"},
        position_x=900,
        position_y=200,
    )
    n_git = WorkflowNode(
        node_id="step-merge",
        node_type=WorkflowNodeType.GIT_OPERATION,
        name="Merge & Tag Release",
        config={"operation": "merge", "message": "feat: full-stack feature release"},
        position_x=1150,
        position_y=200,
    )

    edges = [
        # Fan out
        WorkflowEdge(source_node_id=n_arch.node_id, target_node_id=n_be.node_id),
        WorkflowEdge(source_node_id=n_arch.node_id, target_node_id=n_fe.node_id),
        # Fan in
        WorkflowEdge(source_node_id=n_be.node_id, target_node_id=n_test.node_id),
        WorkflowEdge(source_node_id=n_fe.node_id, target_node_id=n_test.node_id),
        # Approval gate & merge
        WorkflowEdge(source_node_id=n_test.node_id, target_node_id=n_approval.node_id),
        WorkflowEdge(source_node_id=n_approval.node_id, target_node_id=n_git.node_id),
    ]

    return WorkflowDefinition(
        workflow_id="tpl-full-stack",
        name="Full-Stack Feature Implementation",
        description="Parallel development workflow: architecture decomposition, concurrent backend & frontend development, automated testing, and human approval gate.",
        nodes=[n_arch, n_be, n_fe, n_test, n_approval, n_git],
        edges=edges,
        tags=["fullstack", "parallel", "approval"],
        is_template=True,
    )
