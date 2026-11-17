"""
OMNIFORGE Workflow Engine - DAG orchestration, parallel execution,
branching, retries, approval pause/resume, and execution history.
"""

from __future__ import annotations

import asyncio
import json
import logging
import os
import time
import uuid
from typing import Any, Dict, List, Optional, Set

from .nodes import NodeExecutionDispatcher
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

logger = logging.getLogger("omniforge.workflows.engine")


class WorkflowEngine:
    """
    Core runtime orchestrator for visual automation workflows.
    Executes Directed Acyclic Graphs (DAGs) supporting parallel branches,
    conditions, loops, retries, and human approval gates.
    """

    def __init__(self, storage_dir: Optional[str] = None):
        self.storage_dir = storage_dir
        self._workflows: Dict[str, WorkflowDefinition] = {}
        self._runs: Dict[str, WorkflowRun] = {}
        self._active_tasks: Dict[str, asyncio.Task] = {}

    def register_workflow(self, workflow: WorkflowDefinition) -> None:
        """Saves a workflow definition in the engine."""
        self._workflows[workflow.workflow_id] = workflow
        if self.storage_dir:
            self._persist_workflow(workflow)

    def get_workflow(self, workflow_id: str) -> Optional[WorkflowDefinition]:
        return self._workflows.get(workflow_id)

    def list_workflows(self) -> List[WorkflowDefinition]:
        return list(self._workflows.values())

    def delete_workflow(self, workflow_id: str) -> bool:
        if workflow_id in self._workflows:
            del self._workflows[workflow_id]
            return True
        return False

    def get_run(self, run_id: str) -> Optional[WorkflowRun]:
        return self._runs.get(run_id)

    def list_runs(self, workflow_id: Optional[str] = None) -> List[WorkflowRun]:
        runs = list(self._runs.values())
        if workflow_id:
            runs = [r for r in runs if r.workflow_id == workflow_id]
        runs.sort(key=lambda r: r.start_time, reverse=True)
        return runs

    async def execute_workflow(
        self,
        workflow_id: str,
        initial_variables: Optional[Dict[str, Any]] = None,
    ) -> WorkflowRun:
        """Starts executing a workflow definition."""
        workflow = self.get_workflow(workflow_id)
        if not workflow:
            raise ValueError(f"Workflow '{workflow_id}' not found.")

        run_id = f"run-{uuid.uuid4().hex[:8]}"
        run = WorkflowRun(
            run_id=run_id,
            workflow_id=workflow_id,
            status=WorkflowRunStatus.RUNNING,
            variables=dict(initial_variables or {}),
            start_time=time.time(),
        )
        self._runs[run_id] = run

        # Execute DAG
        await self._run_dag(workflow, run)
        return run

    async def resume_run(self, run_id: str, approved: bool) -> WorkflowRun:
        """Resumes a workflow run that was paused for human approval."""
        run = self.get_run(run_id)
        if not run or run.status != WorkflowRunStatus.PAUSED_FOR_APPROVAL:
            raise ValueError(f"Run '{run_id}' is not currently paused for approval.")

        workflow = self.get_workflow(run.workflow_id)
        if not workflow:
            raise ValueError(f"Workflow definition for run '{run_id}' not found.")

        pending_node_id = run.pending_approval_node_id
        run.pending_approval_node_id = None

        if not approved:
            run.status = WorkflowRunStatus.CANCELLED
            run.logs.append(f"Human approval REJECTED for step '{pending_node_id}'")
            if pending_node_id:
                run.node_results[pending_node_id] = NodeExecutionResult(
                    node_id=pending_node_id,
                    status=NodeExecutionStatus.FAILED,
                    error="Rejected by user",
                )
            run.end_time = time.time()
            return run

        # Approved: mark node success and resume DAG
        run.logs.append(f"Human approval GRANTED for step '{pending_node_id}'")
        if pending_node_id:
            run.node_results[pending_node_id] = NodeExecutionResult(
                node_id=pending_node_id,
                status=NodeExecutionStatus.SUCCESS,
                output={"approved": True},
            )

        run.status = WorkflowRunStatus.RUNNING
        await self._run_dag(workflow, run)
        return run

    async def _run_dag(self, workflow: WorkflowDefinition, run: WorkflowRun) -> None:
        """Traverses the DAG executing ready nodes in parallel/sequential batches."""
        nodes_by_id = {n.node_id: n for n in workflow.nodes}
        incoming_edges: Dict[str, List[WorkflowEdge]] = {n.node_id: [] for n in workflow.nodes}
        outgoing_edges: Dict[str, List[WorkflowEdge]] = {n.node_id: [] for n in workflow.nodes}

        for edge in workflow.edges:
            if edge.target_node_id in incoming_edges:
                incoming_edges[edge.target_node_id].append(edge)
            if edge.source_node_id in outgoing_edges:
                outgoing_edges[edge.source_node_id].append(edge)

        # Track completed and skipped nodes
        completed_nodes = {nid for nid, res in run.node_results.items() if res.status == NodeExecutionStatus.SUCCESS}
        skipped_nodes = {nid for nid, res in run.node_results.items() if res.status == NodeExecutionStatus.SKIPPED}

        while True:
            # Find nodes ready to execute:
            # 1. Not yet executed
            # 2. All incoming dependencies satisfied
            ready_nodes: List[WorkflowNode] = []

            for node in workflow.nodes:
                nid = node.node_id
                if nid in completed_nodes or nid in skipped_nodes or nid in run.node_results:
                    continue

                in_edges = incoming_edges.get(nid, [])
                if not in_edges:
                    # Root node
                    ready_nodes.append(node)
                else:
                    all_deps_satisfied = True
                    for edge in in_edges:
                        src_id = edge.source_node_id
                        if src_id not in completed_nodes:
                            all_deps_satisfied = False
                            break
                        # Check condition branch if edge specifies it
                        if edge.condition_branch is not None:
                            src_res = run.node_results[src_id]
                            # If condition boolean didn't match this branch, edge is inactive
                            if bool(src_res.output) != bool(edge.condition_branch):
                                all_deps_satisfied = False
                                break

                    if all_deps_satisfied:
                        ready_nodes.append(node)

            if not ready_nodes:
                # No more nodes ready to execute
                break

            # Check if any ready node is HUMAN_APPROVAL
            approval_node = next((n for n in ready_nodes if n.node_type == WorkflowNodeType.HUMAN_APPROVAL), None)
            if approval_node and approval_node.node_id not in run.node_results:
                run.status = WorkflowRunStatus.PAUSED_FOR_APPROVAL
                run.pending_approval_node_id = approval_node.node_id
                run.logs.append(f"Workflow paused at step '{approval_node.name}' awaiting approval.")
                return

            # Execute ready nodes concurrently (Parallel Execution!)
            run.logs.append(f"Executing batch of {len(ready_nodes)} parallel nodes: {[n.name for n in ready_nodes]}")
            tasks = [
                NodeExecutionDispatcher.execute_node(n, run.variables)
                for n in ready_nodes
            ]
            batch_results = await asyncio.gather(*tasks)

            has_fatal_failure = False

            for node, res in zip(ready_nodes, batch_results):
                run.node_results[node.node_id] = res

                if res.status == NodeExecutionStatus.SUCCESS:
                    completed_nodes.add(node.node_id)
                    run.logs.append(f"Node '{node.name}' completed successfully ({res.duration_ms:.1f}ms).")

                    # Handle Condition Branching: mark unchosen branches as skipped
                    if node.node_type == WorkflowNodeType.CONDITION:
                        cond_val = bool(res.output)
                        run.variables[f"{node.name}_result"] = cond_val
                        for edge in outgoing_edges.get(node.node_id, []):
                            if edge.condition_branch is not None and edge.condition_branch != cond_val:
                                skipped_nodes.add(edge.target_node_id)
                                run.node_results[edge.target_node_id] = NodeExecutionResult(
                                    node_id=edge.target_node_id,
                                    status=NodeExecutionStatus.SKIPPED,
                                )

                elif res.status == NodeExecutionStatus.FAILED:
                    run.logs.append(f"Node '{node.name}' FAILED: {res.error}")
                    if node.error_strategy == ErrorHandlingStrategy.FAIL_FAST:
                        has_fatal_failure = True
                    elif node.error_strategy == ErrorHandlingStrategy.FALLBACK and node.fallback_node_id:
                        fallback_node = nodes_by_id.get(node.fallback_node_id)
                        if fallback_node:
                            ready_nodes.append(fallback_node)

            if has_fatal_failure:
                run.status = WorkflowRunStatus.FAILED
                run.end_time = time.time()
                return

        # Complete run if all nodes resolved
        if run.status != WorkflowRunStatus.PAUSED_FOR_APPROVAL:
            run.status = WorkflowRunStatus.COMPLETED
            run.end_time = time.time()
            run.logs.append("Workflow run reached final state COMPLETED.")

    def _persist_workflow(self, workflow: WorkflowDefinition) -> None:
        """Saves workflow definition as JSON."""
        if not self.storage_dir:
            return
        os.makedirs(self.storage_dir, exist_ok=True)
        path = os.path.join(self.storage_dir, f"{workflow.workflow_id}.json")
        data = {
            "workflow_id": workflow.workflow_id,
            "name": workflow.name,
            "description": workflow.description,
            "version": workflow.version,
            "created_at": workflow.created_at,
            "nodes": [
                {
                    "node_id": n.node_id,
                    "node_type": n.node_type.value,
                    "name": n.name,
                    "config": n.config,
                    "max_retries": n.max_retries,
                    "error_strategy": n.error_strategy.value,
                    "position_x": n.position_x,
                    "position_y": n.position_y,
                }
                for n in workflow.nodes
            ],
            "edges": [
                {
                    "edge_id": e.edge_id,
                    "source_node_id": e.source_node_id,
                    "target_node_id": e.target_node_id,
                    "condition_branch": e.condition_branch,
                }
                for e in workflow.edges
            ],
        }
        with open(path, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2)
