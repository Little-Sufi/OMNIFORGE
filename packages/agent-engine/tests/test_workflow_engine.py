"""
Unit tests for the OMNIFORGE Workflow Engine: DAG scheduling, parallel branches,
conditional execution, retries, approval pause/resume, and persistence.
"""

import pytest
from omniforge_engine.workflows import (
    ErrorHandlingStrategy,
    WorkflowDefinition,
    WorkflowEdge,
    WorkflowEngine,
    WorkflowNode,
    WorkflowNodeType,
    WorkflowRunStatus,
    create_autonomous_bug_fix_template,
    create_full_stack_feature_template,
)


@pytest.mark.asyncio
async def test_sequential_workflow_execution():
    engine = WorkflowEngine()

    n1 = WorkflowNode(node_id="step-1", node_type=WorkflowNodeType.TERMINAL_COMMAND, name="Step 1")
    n2 = WorkflowNode(node_id="step-2", node_type=WorkflowNodeType.AI_AGENT, name="Step 2")

    wf = WorkflowDefinition(
        workflow_id="wf-seq-1",
        name="Sequential Workflow",
        nodes=[n1, n2],
        edges=[WorkflowEdge(source_node_id="step-1", target_node_id="step-2")],
    )

    engine.register_workflow(wf)
    run = await engine.execute_workflow("wf-seq-1")

    assert run.status == WorkflowRunStatus.COMPLETED
    assert len(run.node_results) == 2
    assert run.node_results["step-1"].output is not None
    assert run.node_results["step-2"].output is not None


@pytest.mark.asyncio
async def test_parallel_fan_out_fan_in_workflow():
    engine = WorkflowEngine()

    n_start = WorkflowNode(node_id="start", node_type=WorkflowNodeType.AI_AGENT, name="Start")
    n_p1 = WorkflowNode(node_id="parallel-1", node_type=WorkflowNodeType.FILE_OPERATION, name="Branch 1")
    n_p2 = WorkflowNode(node_id="parallel-2", node_type=WorkflowNodeType.TESTING, name="Branch 2")
    n_end = WorkflowNode(node_id="end", node_type=WorkflowNodeType.NOTIFICATION, name="End")

    wf = WorkflowDefinition(
        workflow_id="wf-parallel-1",
        name="Parallel Fan-Out Fan-In",
        nodes=[n_start, n_p1, n_p2, n_end],
        edges=[
            WorkflowEdge(source_node_id="start", target_node_id="parallel-1"),
            WorkflowEdge(source_node_id="start", target_node_id="parallel-2"),
            WorkflowEdge(source_node_id="parallel-1", target_node_id="end"),
            WorkflowEdge(source_node_id="parallel-2", target_node_id="end"),
        ],
    )

    engine.register_workflow(wf)
    run = await engine.execute_workflow("wf-parallel-1")

    assert run.status == WorkflowRunStatus.COMPLETED
    assert len(run.node_results) == 4


@pytest.mark.asyncio
async def test_conditional_branching_workflow():
    engine = WorkflowEngine()

    n_cond = WorkflowNode(
        node_id="cond-1",
        node_type=WorkflowNodeType.CONDITION,
        name="CheckCondition",
        config={"expression": "10 > 5"},
    )
    n_true = WorkflowNode(node_id="true-branch", node_type=WorkflowNodeType.NOTIFICATION, name="OnTrue")
    n_false = WorkflowNode(node_id="false-branch", node_type=WorkflowNodeType.NOTIFICATION, name="OnFalse")

    wf = WorkflowDefinition(
        workflow_id="wf-cond-1",
        name="Conditional Workflow",
        nodes=[n_cond, n_true, n_false],
        edges=[
            WorkflowEdge(source_node_id="cond-1", target_node_id="true-branch", condition_branch=True),
            WorkflowEdge(source_node_id="cond-1", target_node_id="false-branch", condition_branch=False),
        ],
    )

    engine.register_workflow(wf)
    run = await engine.execute_workflow("wf-cond-1")

    assert run.status == WorkflowRunStatus.COMPLETED
    assert run.node_results["true-branch"].status.value == "success"
    assert run.node_results["false-branch"].status.value == "skipped"


@pytest.mark.asyncio
async def test_human_approval_gate_pause_and_resume():
    engine = WorkflowEngine()

    n_step1 = WorkflowNode(node_id="build", node_type=WorkflowNodeType.TERMINAL_COMMAND, name="Build Step")
    n_approval = WorkflowNode(node_id="approval", node_type=WorkflowNodeType.HUMAN_APPROVAL, name="Approval Gate")
    n_deploy = WorkflowNode(node_id="deploy", node_type=WorkflowNodeType.API_REQUEST, name="Deploy Step")

    wf = WorkflowDefinition(
        workflow_id="wf-approval-1",
        name="Approval Workflow",
        nodes=[n_step1, n_approval, n_deploy],
        edges=[
            WorkflowEdge(source_node_id="build", target_node_id="approval"),
            WorkflowEdge(source_node_id="approval", target_node_id="deploy"),
        ],
    )

    engine.register_workflow(wf)

    # 1. Execution should pause at approval gate
    run = await engine.execute_workflow("wf-approval-1")
    assert run.status == WorkflowRunStatus.PAUSED_FOR_APPROVAL
    assert run.pending_approval_node_id == "approval"
    assert "deploy" not in run.node_results

    # 2. Resume with approval granted
    resumed_run = await engine.resume_run(run.run_id, approved=True)
    assert resumed_run.status == WorkflowRunStatus.COMPLETED
    assert "deploy" in resumed_run.node_results


@pytest.mark.asyncio
async def test_workflow_templates_instantiation_and_execution():
    engine = WorkflowEngine()

    tpl_bug = create_autonomous_bug_fix_template()
    tpl_fs = create_full_stack_feature_template()

    assert len(tpl_bug.nodes) == 5
    assert len(tpl_fs.nodes) == 6

    engine.register_workflow(tpl_bug)
    run = await engine.execute_workflow(tpl_bug.workflow_id)
    assert run.status == WorkflowRunStatus.COMPLETED
    assert len(run.node_results) == 5


def test_workflow_persistence(tmp_path):
    storage_dir = str(tmp_path / "workflows")
    engine = WorkflowEngine(storage_dir=storage_dir)

    tpl = create_autonomous_bug_fix_template()
    engine.register_workflow(tpl)

    saved_file = tmp_path / "workflows" / f"{tpl.workflow_id}.json"
    assert saved_file.exists()
