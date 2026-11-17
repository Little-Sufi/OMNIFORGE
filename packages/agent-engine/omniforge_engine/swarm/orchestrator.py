"""
OMNIFORGE Centralized Swarm Orchestrator.
Supports Parallel, Hierarchical, Competitive, and Hybrid Swarm Topologies.
Enables multi-agent collaboration with a single configured model or heterogeneous models.
"""

from __future__ import annotations

import asyncio
import time
import uuid
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional

from .agent_definitions import ROLE_METADATA
from .agent_instance import SwarmAgent
from .lock_manager import FileLockManager
from .message_bus import SwarmMessageBus
from .task_dag import TaskDAG
from .types import (
    AgentRole,
    AgentStatus,
    AgentTelemetry,
    FileLock,
    SwarmGovernance,
    SwarmMessage,
    SwarmMessageType,
    SwarmTopology,
    TaskTicket,
)


class CentralizedOrchestrator:
    """
    Central brain of the OMNIFORGE Multi-Agent System.
    Orchestrates dynamic agent creation, DAG task assignment, file locking,
    blackboard message communication, and topology execution.
    """

    def __init__(
        self,
        workspace_root: Path | str,
        default_model_id: str = "gemini-1.5-pro",
        default_provider: str = "google",
        governance: Optional[SwarmGovernance] = None,
    ):
        self.workspace_root = Path(workspace_root).resolve()
        self.default_model_id = default_model_id
        self.default_provider = default_provider
        self.governance = governance or SwarmGovernance()

        self.message_bus = SwarmMessageBus()
        self.lock_manager = FileLockManager(
            default_timeout_seconds=self.governance.lock_timeout_seconds
        )
        self.agents: Dict[str, SwarmAgent] = {}
        self.dag = TaskDAG()

        self._active_topology = SwarmTopology.HIERARCHICAL
        self._is_paused = False
        self._is_cancelled = False

        # Pre-initialize all 12 specialized agents
        self.initialize_full_roster()

    def register_agent(
        self,
        role: AgentRole,
        model_id: Optional[str] = None,
        provider_type: Optional[str] = None,
        agent_id: Optional[str] = None,
    ) -> SwarmAgent:
        """
        Dynamically registers a specialized agent.
        Defaults to the single configured model if none is specified.
        """
        a_id = agent_id or f"agent_{role.value}"
        model = model_id or self.default_model_id
        provider = provider_type or self.default_provider

        agent = SwarmAgent(
            agent_id=a_id,
            role=role,
            model_id=model,
            provider_type=provider,
            token_budget=self.governance.task_budget_tokens,
        )
        self.agents[a_id] = agent
        self.message_bus.register_agent(a_id)
        return agent

    def initialize_full_roster(self) -> None:
        """
        Creates all 12 specialized agents, ensuring all are ready even with only 1 model.
        """
        for role in AgentRole:
            self.register_agent(role=role)

    def get_agent_by_role(self, role: AgentRole) -> Optional[SwarmAgent]:
        """Finds first registered agent possessing a given role."""
        for agent in self.agents.values():
            if agent.role == role:
                return agent
        return None

    # -------------------------------------------------------------------------
    # TOPOLOGY TASK DECOMPOSITION
    # -------------------------------------------------------------------------
    def decompose_goal(
        self, goal_description: str, topology: SwarmTopology
    ) -> TaskDAG:
        """
        Synthesizes a structured DAG tailored to the selected swarm topology.
        """
        dag = TaskDAG()
        self._active_topology = topology

        if topology == SwarmTopology.PARALLEL:
            # All tasks run simultaneously with no dependencies
            dag.add_ticket("Inspect Codebase", "Analyze repository structure", AgentRole.RESEARCH_ENGINEER)
            dag.add_ticket("Draft Frontend Components", "Build UI modules", AgentRole.FRONTEND_DEVELOPER, files_in_scope=["src/App.tsx"])
            dag.add_ticket("Draft Backend Endpoints", "Build API endpoints", AgentRole.BACKEND_DEVELOPER, files_in_scope=["server/main.py"])
            dag.add_ticket("Draft Database Schema", "Define tables and migrations", AgentRole.DATABASE_ENGINEER, files_in_scope=["db/schema.sql"])
            dag.add_ticket("Author Test Specs", "Prepare test assertions", AgentRole.TESTING_ENGINEER)

        elif topology == SwarmTopology.HIERARCHICAL:
            # Top-down manager-worker pipeline
            # Step 1: Architect plans
            t1 = dag.add_ticket("Architect System Design", f"Create architecture plan for: {goal_description}", AgentRole.SOFTWARE_ARCHITECT)
            # Step 2: Implementation workers (depend on Architect)
            t2 = dag.add_ticket("Implement Database Schema", "Create persistence layer", AgentRole.DATABASE_ENGINEER, dependencies=[t1.ticket_id], files_in_scope=["db/schema.sql"])
            t3 = dag.add_ticket("Implement Backend APIs", "Create core endpoints", AgentRole.BACKEND_DEVELOPER, dependencies=[t1.ticket_id, t2.ticket_id], files_in_scope=["server/api.py"])
            t4 = dag.add_ticket("Implement Frontend Studio", "Build client interface", AgentRole.FRONTEND_DEVELOPER, dependencies=[t1.ticket_id], files_in_scope=["apps/web/src/App.tsx"])
            # Step 3: Verification & Security (depend on implementation)
            t5 = dag.add_ticket("Run Test Verification", "Execute test runner and verify coverage", AgentRole.TESTING_ENGINEER, dependencies=[t3.ticket_id, t4.ticket_id])
            t6 = dag.add_ticket("Security & Vulnerability Audit", "Inspect diffs for security violations", AgentRole.SECURITY_REVIEWER, dependencies=[t3.ticket_id, t4.ticket_id])
            # Step 4: Final Integration
            dag.add_ticket("Assemble & Integrate", "Validate end-to-end integration and commit", AgentRole.INTEGRATION_ENGINEER, dependencies=[t5.ticket_id, t6.ticket_id])

        elif topology == SwarmTopology.COMPETITIVE:
            # Competitive synthesis: 2 agents build rival approaches, Arbiter chooses
            t_spec = dag.add_ticket("Define Competitive Benchmark", "Establish performance and correctness metrics", AgentRole.SOFTWARE_ARCHITECT)
            t_sol_a = dag.add_ticket("Approach A: High Performance", "Synthesize optimized implementation", AgentRole.BACKEND_DEVELOPER, dependencies=[t_spec.ticket_id], files_in_scope=["src/solver_a.py"])
            t_sol_b = dag.add_ticket("Approach B: Robust Resilient", "Synthesize error-tolerant implementation", AgentRole.FRONTEND_DEVELOPER, dependencies=[t_spec.ticket_id], files_in_scope=["src/solver_b.py"])
            # Arbiter compares and selects
            dag.add_ticket("Arbitrate & Benchmark Solutions", "Select superior approach based on test benchmark", AgentRole.CODE_REVIEWER, dependencies=[t_sol_a.ticket_id, t_sol_b.ticket_id])

        elif topology == SwarmTopology.HYBRID:
            # Hybrid: Hierarchical plan + Parallel worker waves + Peer review
            t_arch = dag.add_ticket("Decompose & Architect", goal_description, AgentRole.SOFTWARE_ARCHITECT)
            t_db = dag.add_ticket("Build Database Engine", "Initialize tables", AgentRole.DATABASE_ENGINEER, dependencies=[t_arch.ticket_id], files_in_scope=["db/schema.sql"])
            t_be = dag.add_ticket("Build Backend Services", "Create API routes", AgentRole.BACKEND_DEVELOPER, dependencies=[t_db.ticket_id], files_in_scope=["src/server.py"])
            t_fe = dag.add_ticket("Build Frontend Components", "Create views", AgentRole.FRONTEND_DEVELOPER, dependencies=[t_arch.ticket_id], files_in_scope=["src/views.tsx"])
            t_test = dag.add_ticket("Verify Test Coverage", "Run full test harness", AgentRole.TESTING_ENGINEER, dependencies=[t_be.ticket_id, t_fe.ticket_id])
            t_sec = dag.add_ticket("Audit Security Bounds", "Scan for path escapes and injections", AgentRole.SECURITY_REVIEWER, dependencies=[t_be.ticket_id, t_fe.ticket_id])
            dag.add_ticket("Integrate & Document Release", "Merge patches and update docs", AgentRole.INTEGRATION_ENGINEER, dependencies=[t_test.ticket_id, t_sec.ticket_id])

        self.dag = dag
        return dag

    # -------------------------------------------------------------------------
    # SWARM EXECUTION LOOP
    # -------------------------------------------------------------------------
    async def run_swarm(
        self,
        topology: SwarmTopology,
        goal_description: str,
        custom_dag: Optional[TaskDAG] = None,
        action_handler: Optional[Callable[[TaskTicket, SwarmAgent], Any]] = None,
    ) -> Dict[str, Any]:
        """
        Executes the multi-agent swarm according to the chosen topology.
        Enforces concurrency bounds, dependency sequencing, file locking, and retry logic.
        """
        self._is_cancelled = False
        self._is_paused = False

        dag = custom_dag or self.decompose_goal(goal_description, topology)
        self.dag = dag

        # Broadcast initial goal to shared blackboard
        self.message_bus.update_blackboard("active_goal", goal_description)
        self.message_bus.update_blackboard("active_topology", topology.value)
        await self.message_bus.publish_message(
            sender_id="orchestrator",
            sender_role=AgentRole.MASTER_ORCHESTRATOR,
            message_type=SwarmMessageType.BROADCAST_CONTEXT,
            payload={"goal": goal_description, "topology": topology.value},
            summary=f"Master Orchestrator dispatched {len(dag.tickets)} tickets under {topology.value.upper()} topology",
        )

        semaphore = asyncio.Semaphore(self.governance.concurrency_limit)
        active_tasks: Set[asyncio.Task] = set()

        async def _run_ticket_with_governance(ticket: TaskTicket) -> None:
            async with semaphore:
                if self._is_cancelled:
                    return

                agent = self.get_agent_by_role(ticket.assigned_role)
                if not agent:
                    agent = self.register_agent(ticket.assigned_role)

                # Retry loop
                retries = 0
                while retries < self.governance.retry_limit:
                    try:
                        await agent.execute_ticket(
                            ticket=ticket,
                            message_bus=self.message_bus,
                            lock_manager=self.lock_manager,
                            action_executor=action_handler,
                        )
                        break
                    except Exception:
                        retries += 1
                        if retries >= self.governance.retry_limit:
                            dag.mark_failed(ticket.ticket_id, f"Exceeded retry limit ({retries})")
                        else:
                            await asyncio.sleep(0.1)

        # Loop until DAG completes or fails
        while not dag.is_all_completed() and not dag.has_any_failed() and not self._is_cancelled:
            if self._is_paused:
                await asyncio.sleep(0.2)
                continue

            ready_tickets = dag.get_ready_tickets()
            if not ready_tickets and not active_tasks:
                # No tickets ready and no active tasks: deadlock or all complete
                break

            # Launch ready tickets concurrently
            for ticket in ready_tickets:
                ticket.status = AgentStatus.EXECUTING
                task = asyncio.create_task(_run_ticket_with_governance(ticket))
                active_tasks.add(task)

            # Wait for at least one active task to finish
            if active_tasks:
                done, active_tasks = await asyncio.wait(
                    active_tasks, return_when=asyncio.FIRST_COMPLETED
                )

            await asyncio.sleep(0.02)

        # Clean up any remaining locks
        for agent in self.agents.values():
            await self.lock_manager.release_all_for_agent(agent.agent_id)

        success = dag.is_all_completed() and not self._is_cancelled
        total_tokens = sum(a.tokens_used for a in self.agents.values())

        return {
            "success": success,
            "topology": topology.value,
            "goal": goal_description,
            "total_tickets": len(dag.tickets),
            "completed_tickets": sum(1 for t in dag.tickets.values() if t.status == AgentStatus.COMPLETED),
            "failed_tickets": sum(1 for t in dag.tickets.values() if t.status == AgentStatus.FAILED),
            "total_tokens_consumed": total_tokens,
            "is_cancelled": self._is_cancelled,
            "messages_exchanged": len(self.message_bus.message_history),
        }

    def pause_swarm(self) -> None:
        self._is_paused = True

    def resume_swarm(self) -> None:
        self._is_paused = False

    def cancel_swarm(self) -> None:
        """Emergency stop for all running swarm agents."""
        self._is_cancelled = True
        for agent in self.agents.values():
            agent.cancel()

    # -------------------------------------------------------------------------
    # TELEMETRY & DASHBOARD INSPECTION
    # -------------------------------------------------------------------------
    def get_swarm_telemetry(self) -> Dict[str, Any]:
        """
        Exports comprehensive live metrics for the Visual Swarm Dashboard.
        """
        return {
            "active_topology": self._active_topology.value,
            "is_paused": self._is_paused,
            "is_cancelled": self._is_cancelled,
            "governance": self.governance.model_dump(),
            "default_model": self.default_model_id,
            "default_provider": self.default_provider,
            "agents": [a.get_telemetry().model_dump() for a in self.agents.values()],
            "active_locks": [l.model_dump() for l in self.lock_manager.list_active_locks()],
            "dag_progress": self.dag.get_progress_percentage(),
            "tickets": [t.model_dump() for t in self.dag.tickets.values()],
            "recent_messages": [m.model_dump() for m in self.message_bus.get_history(limit=25)],
            "blackboard": self.message_bus.get_blackboard(),
        }
