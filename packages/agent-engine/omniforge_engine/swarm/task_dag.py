"""
OMNIFORGE Task DAG - Dependency Graph, Topological Ordering, and Parallel Batching.
"""

from __future__ import annotations

import time
import uuid
from typing import Dict, List, Optional, Set
from .types import AgentRole, AgentStatus, TaskTicket


class TaskDAG:
    """
    Manages task tickets, prerequisites, and parallel execution sequencing.
    """

    def __init__(self):
        self.tickets: Dict[str, TaskTicket] = {}

    def add_ticket(
        self,
        title: str,
        description: str,
        assigned_role: AgentRole,
        dependencies: Optional[List[str]] = None,
        files_in_scope: Optional[List[str]] = None,
        ticket_id: Optional[str] = None,
    ) -> TaskTicket:
        """Adds a new ticket to the DAG."""
        t_id = ticket_id or f"ticket_{len(self.tickets)+1:03d}_{uuid.uuid4().hex[:4]}"
        ticket = TaskTicket(
            ticket_id=t_id,
            title=title,
            description=description,
            assigned_role=assigned_role,
            dependencies=dependencies or [],
            files_in_scope=files_in_scope or [],
            status=AgentStatus.IDLE,
            created_at=time.time(),
        )
        self.tickets[t_id] = ticket
        self._validate_no_cycles()
        return ticket

    def _validate_no_cycles(self) -> None:
        """Validates that the task graph contains no cyclic dependencies."""
        visited: Set[str] = set()
        rec_stack: Set[str] = set()

        def dfs(node_id: str) -> None:
            visited.add(node_id)
            rec_stack.add(node_id)

            ticket = self.tickets.get(node_id)
            if ticket:
                for dep in ticket.dependencies:
                    if dep not in visited:
                        dfs(dep)
                    elif dep in rec_stack:
                        raise ValueError(f"Cyclic dependency detected in Swarm Task DAG: {dep} <-> {node_id}")

            rec_stack.remove(node_id)

        for tid in list(self.tickets.keys()):
            if tid not in visited:
                dfs(tid)

    def get_ready_tickets(self) -> List[TaskTicket]:
        """
        Returns all uncompleted tickets whose dependencies have all reached COMPLETED status.
        These tickets can safely be executed in parallel!
        """
        ready: List[TaskTicket] = []
        for ticket in self.tickets.values():
            if ticket.status in {AgentStatus.IDLE, AgentStatus.WAITING_FOR_LOCK}:
                # Check all dependencies
                all_deps_done = True
                for dep_id in ticket.dependencies:
                    dep_ticket = self.tickets.get(dep_id)
                    if not dep_ticket or dep_ticket.status != AgentStatus.COMPLETED:
                        all_deps_done = False
                        break

                if all_deps_done:
                    ready.append(ticket)
        return ready

    def mark_completed(self, ticket_id: str, summary: str, diff: Optional[str] = None) -> None:
        if ticket_id in self.tickets:
            t = self.tickets[ticket_id]
            t.status = AgentStatus.COMPLETED
            t.result_summary = summary
            t.diff_produced = diff
            t.completed_at = time.time()

    def mark_failed(self, ticket_id: str, error: str) -> None:
        if ticket_id in self.tickets:
            t = self.tickets[ticket_id]
            t.status = AgentStatus.FAILED
            t.error_message = error

    def is_all_completed(self) -> bool:
        if not self.tickets:
            return True
        return all(t.status == AgentStatus.COMPLETED for t in self.tickets.values())

    def has_any_failed(self) -> bool:
        return any(t.status == AgentStatus.FAILED for t in self.tickets.values())

    def get_progress_percentage(self) -> int:
        if not self.tickets:
            return 100
        completed = sum(1 for t in self.tickets.values() if t.status == AgentStatus.COMPLETED)
        return int((completed / len(self.tickets)) * 100)
