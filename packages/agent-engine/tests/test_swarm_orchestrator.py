"""
Unit and Integration Tests for OMNIFORGE Multi-Agent Swarm Orchestration Engine.
Covers all 12 specialized agent roles, 4 swarm topologies, file locks, message bus, and single-model execution.
"""

import asyncio
import tempfile
from pathlib import Path
import pytest

from omniforge_engine.swarm import (
    AgentRole,
    AgentStatus,
    CentralizedOrchestrator,
    FileLockConflictError,
    FileLockManager,
    SwarmGovernance,
    SwarmMessageBus,
    SwarmMessageType,
    SwarmTopology,
    TaskDAG,
)


def test_all_12_specialized_agents_instantiated_on_single_model():
    with tempfile.TemporaryDirectory() as tmpdir:
        # CRITICAL TEST: 1 configured model (e.g. gemini-1.5-pro) powering all 12 agents
        orchestrator = CentralizedOrchestrator(
            workspace_root=tmpdir,
            default_model_id="gemini-1.5-pro",
            default_provider="google",
        )

        assert len(orchestrator.agents) == 12

        # Check each role exists and has unique system prompt and tools
        for role in AgentRole:
            agent = orchestrator.get_agent_by_role(role)
            assert agent is not None
            assert agent.model_id == "gemini-1.5-pro"
            assert agent.provider_type == "google"
            assert len(agent.system_prompt) > 50
            assert len(agent.assigned_tools) >= 3

        # Check distinct roles
        arch = orchestrator.get_agent_by_role(AgentRole.SOFTWARE_ARCHITECT)
        fe = orchestrator.get_agent_by_role(AgentRole.FRONTEND_DEVELOPER)
        sec = orchestrator.get_agent_by_role(AgentRole.SECURITY_REVIEWER)

        assert arch.name == "Software Architect"
        assert fe.name == "Frontend Developer"
        assert sec.name == "Security Reviewer"
        assert arch.system_prompt != fe.system_prompt


@pytest.mark.asyncio
async def test_file_lock_manager_conflict_prevention():
    lock_mgr = FileLockManager(default_timeout_seconds=0.3)

    # Agent A acquires lock on App.tsx
    acquired_a = await lock_mgr.acquire_lock("src/App.tsx", "agent_fe", AgentRole.FRONTEND_DEVELOPER)
    assert acquired_a is True
    assert lock_mgr.get_lock_status("src/App.tsx") is not None

    # Agent B attempts to acquire same file concurrently -> must timeout and raise conflict error
    with pytest.raises(FileLockConflictError):
        await lock_mgr.acquire_lock("src/App.tsx", "agent_be", AgentRole.BACKEND_DEVELOPER, timeout_seconds=0.2)

    # Agent A releases lock
    released_a = await lock_mgr.release_lock("src/App.tsx", "agent_fe")
    assert released_a is True

    # Agent B can now acquire without conflict
    acquired_b = await lock_mgr.acquire_lock("src/App.tsx", "agent_be", AgentRole.BACKEND_DEVELOPER)
    assert acquired_b is True
    await lock_mgr.release_lock("src/App.tsx", "agent_be")


@pytest.mark.asyncio
async def test_message_bus_pub_sub_and_blackboard():
    bus = SwarmMessageBus()
    bus.register_agent("agent_fe")
    bus.register_agent("agent_be")

    received_events = []
    bus.subscribe(SwarmMessageType.DIFF_PROPOSAL, lambda msg: received_events.append(msg))

    # Publish direct message
    msg = await bus.publish_message(
        sender_id="agent_fe",
        sender_role=AgentRole.FRONTEND_DEVELOPER,
        message_type=SwarmMessageType.DIFF_PROPOSAL,
        payload={"diff": "+ function Navbar() {}"},
        summary="Proposed Navbar component",
        recipient_id="agent_be",
    )

    # Inbox delivered
    inbox_be = bus.get_inbox("agent_be")
    assert len(inbox_be) == 1
    assert inbox_be[0].message_id == msg.message_id
    assert len(received_events) == 1

    # Blackboard updates
    bus.update_blackboard("active_framework", "react")
    bb = bus.get_blackboard()
    assert bb["active_framework"] == "react"


def test_task_dag_dependency_resolution():
    dag = TaskDAG()
    t1 = dag.add_ticket("Step 1: Plan", "Plan task", AgentRole.SOFTWARE_ARCHITECT)
    t2 = dag.add_ticket("Step 2: Code", "Code task", AgentRole.BACKEND_DEVELOPER, dependencies=[t1.ticket_id])

    # Initially only t1 is ready
    ready = dag.get_ready_tickets()
    assert len(ready) == 1
    assert ready[0].ticket_id == t1.ticket_id

    # Complete t1 -> t2 becomes ready
    dag.mark_completed(t1.ticket_id, "Plan completed")
    ready_after = dag.get_ready_tickets()
    assert len(ready_after) == 1
    assert ready_after[0].ticket_id == t2.ticket_id

    # Cycle detection
    with pytest.raises(ValueError, match="Cyclic dependency"):
        dag.add_ticket("Step 3: Cycle", "Cycle", AgentRole.TESTING_ENGINEER, dependencies=[t2.ticket_id], ticket_id="cycle_node")
        # Mutate to force cycle
        dag.tickets[t1.ticket_id].dependencies.append("cycle_node")
        dag._validate_no_cycles()


@pytest.mark.asyncio
async def test_parallel_swarm_execution():
    with tempfile.TemporaryDirectory() as tmpdir:
        orchestrator = CentralizedOrchestrator(workspace_root=tmpdir)
        res = await orchestrator.run_swarm(
            topology=SwarmTopology.PARALLEL,
            goal_description="Refactor modules in parallel",
        )
        assert res["success"] is True
        assert res["completed_tickets"] == res["total_tickets"]
        assert res["total_tokens_consumed"] > 0
        assert res["messages_exchanged"] > 0


@pytest.mark.asyncio
async def test_hierarchical_swarm_execution():
    with tempfile.TemporaryDirectory() as tmpdir:
        orchestrator = CentralizedOrchestrator(workspace_root=tmpdir)
        res = await orchestrator.run_swarm(
            topology=SwarmTopology.HIERARCHICAL,
            goal_description="Build secure user authentication microservice",
        )
        assert res["success"] is True
        assert res["completed_tickets"] >= 6
        assert orchestrator.dag.is_all_completed() is True


@pytest.mark.asyncio
async def test_competitive_swarm_execution():
    with tempfile.TemporaryDirectory() as tmpdir:
        orchestrator = CentralizedOrchestrator(workspace_root=tmpdir)
        res = await orchestrator.run_swarm(
            topology=SwarmTopology.COMPETITIVE,
            goal_description="Synthesize high-speed tokenizer competing algorithms",
        )
        assert res["success"] is True
        assert res["topology"] == "competitive"


@pytest.mark.asyncio
async def test_hybrid_swarm_execution():
    with tempfile.TemporaryDirectory() as tmpdir:
        orchestrator = CentralizedOrchestrator(workspace_root=tmpdir)
        res = await orchestrator.run_swarm(
            topology=SwarmTopology.HYBRID,
            goal_description="End-to-end full stack application delivery",
        )
        assert res["success"] is True
        assert res["topology"] == "hybrid"


@pytest.mark.asyncio
async def test_swarm_telemetry_and_cancellation():
    with tempfile.TemporaryDirectory() as tmpdir:
        orchestrator = CentralizedOrchestrator(workspace_root=tmpdir)
        telemetry = orchestrator.get_swarm_telemetry()

        assert len(telemetry["agents"]) == 12
        assert "governance" in telemetry
        assert "active_locks" in telemetry

        # Test cancellation
        orchestrator.cancel_swarm()
        assert orchestrator._is_cancelled is True
        for a in orchestrator.agents.values():
            assert a.status == AgentStatus.CANCELLED
