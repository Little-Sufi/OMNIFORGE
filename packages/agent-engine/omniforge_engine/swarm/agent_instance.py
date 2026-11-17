"""
OMNIFORGE Dynamic Swarm Agent Instance.
"""

from __future__ import annotations

import asyncio
import time
from typing import Any, Callable, Dict, List, Optional
from .agent_definitions import ROLE_METADATA
from .lock_manager import FileLockManager
from .message_bus import SwarmMessageBus
from .types import (
    AgentRole,
    AgentStatus,
    AgentTelemetry,
    SwarmMessageType,
    TaskTicket,
)


class SwarmAgent:
    """
    An active autonomous agent in the OMNIFORGE swarm.
    Operates on a configured AI model with specialized role instructions,
    private scratchpad memory, and assigned tools.
    """

    def __init__(
        self,
        agent_id: str,
        role: AgentRole,
        model_id: str = "gemini-1.5-pro",
        provider_type: str = "google",
        custom_system_prompt: Optional[str] = None,
        custom_tools: Optional[List[str]] = None,
        token_budget: int = 150_000,
    ):
        self.agent_id = agent_id
        self.role = role
        self.model_id = model_id
        self.provider_type = provider_type
        self.token_budget = token_budget

        meta = ROLE_METADATA.get(role, {})
        self.name = meta.get("title", role.value.replace("_", " ").title())
        self.description = meta.get("description", "")
        self.avatar_color = meta.get("avatar_color", "#00f0ff")
        self.system_prompt = custom_system_prompt or meta.get("system_prompt", "")
        self.assigned_tools = custom_tools or list(meta.get("assigned_tools", []))

        self.status = AgentStatus.IDLE
        self.current_ticket: Optional[TaskTicket] = None
        self.active_tool: Optional[str] = None
        self.progress: int = 0
        self.tokens_used: int = 0
        self.tasks_completed: int = 0

        # Private agent memory (scratchpad & local state)
        self.private_memory: Dict[str, Any] = {
            "scratchpad": [],
            "learned_context": {},
            "active_hypotheses": [],
        }

        self._cancelled = False
        self._current_task_future: Optional[asyncio.Task] = None

    def get_telemetry(self) -> AgentTelemetry:
        """Returns structured metrics for the Swarm Dashboard."""
        return AgentTelemetry(
            agent_id=self.agent_id,
            name=self.name,
            role=self.role,
            model_id=self.model_id,
            provider_type=self.provider_type,
            status=self.status,
            current_task=self.current_ticket.title if self.current_ticket else None,
            active_tool=self.active_tool,
            progress=self.progress,
            tokens_used=self.tokens_used,
            tasks_completed=self.tasks_completed,
            assigned_tools=self.assigned_tools,
        )

    async def execute_ticket(
        self,
        ticket: TaskTicket,
        message_bus: SwarmMessageBus,
        lock_manager: FileLockManager,
        action_executor: Optional[Callable[[TaskTicket, SwarmAgent], Any]] = None,
    ) -> TaskTicket:
        """
        Executes an assigned task ticket.
        Acquires file locks for files in scope, dispatches work, and publishes updates.
        """
        self.current_ticket = ticket
        self.status = AgentStatus.THINKING
        self.progress = 10
        ticket.status = AgentStatus.THINKING
        ticket.assigned_agent_id = self.agent_id

        # Publish task start notification
        await message_bus.publish_message(
            sender_id=self.agent_id,
            sender_role=self.role,
            message_type=SwarmMessageType.TASK_UPDATE,
            payload={"ticket_id": ticket.ticket_id, "status": "started"},
            summary=f"{self.name} started working on ticket '{ticket.title}'",
        )

        acquired_locks: List[str] = []
        try:
            # 1. Acquire necessary file locks to prevent conflicting edits
            if ticket.files_in_scope:
                self.status = AgentStatus.WAITING_FOR_LOCK
                for f_path in ticket.files_in_scope:
                    await lock_manager.acquire_lock(
                        file_path=f_path,
                        agent_id=self.agent_id,
                        agent_role=self.role,
                    )
                    acquired_locks.append(f_path)
                    await message_bus.publish_message(
                        sender_id=self.agent_id,
                        sender_role=self.role,
                        message_type=SwarmMessageType.LOCK_REQUEST,
                        payload={"file": f_path, "status": "acquired"},
                        summary=f"{self.name} acquired exclusive lock on '{f_path}'",
                    )

            # 2. Execute work
            self.status = AgentStatus.EXECUTING
            self.progress = 50

            # Execute real or simulated action
            result_summary = f"Completed engineering ticket: {ticket.title}"
            diff_produced = None
            if action_executor:
                exec_result = await action_executor(ticket, self)
                if isinstance(exec_result, dict):
                    result_summary = exec_result.get("summary", result_summary)
                    diff_produced = exec_result.get("diff")
                elif isinstance(exec_result, str):
                    result_summary = exec_result
            else:
                # Default baseline execution time
                await asyncio.sleep(0.05)

            # Account for tokens consumed in this step
            step_tokens = 1200
            self.tokens_used += step_tokens
            ticket.tokens_used += step_tokens

            # 3. Mark completed
            self.status = AgentStatus.COMPLETED
            self.progress = 100
            self.tasks_completed += 1
            ticket.status = AgentStatus.COMPLETED
            ticket.result_summary = result_summary
            ticket.diff_produced = diff_produced
            ticket.completed_at = time.time()

            await message_bus.publish_message(
                sender_id=self.agent_id,
                sender_role=self.role,
                message_type=SwarmMessageType.TASK_COMPLETE,
                payload={
                    "ticket_id": ticket.ticket_id,
                    "summary": result_summary,
                    "diff": diff_produced,
                },
                summary=f"{self.name} finished ticket '{ticket.title}' successfully",
            )

            return ticket

        except Exception as ex:
            self.status = AgentStatus.FAILED
            ticket.status = AgentStatus.FAILED
            ticket.error_message = str(ex)

            await message_bus.publish_message(
                sender_id=self.agent_id,
                sender_role=self.role,
                message_type=SwarmMessageType.TASK_UPDATE,
                payload={"ticket_id": ticket.ticket_id, "error": str(ex)},
                summary=f"{self.name} failed on ticket '{ticket.title}': {str(ex)[:100]}",
            )
            raise

        finally:
            # 4. Release all acquired file locks
            for f_path in acquired_locks:
                await lock_manager.release_lock(f_path, self.agent_id)
                await message_bus.publish_message(
                    sender_id=self.agent_id,
                    sender_role=self.role,
                    message_type=SwarmMessageType.LOCK_RELEASED,
                    payload={"file": f_path},
                    summary=f"{self.name} released lock on '{f_path}'",
                )
            self.status = AgentStatus.IDLE
            self.current_ticket = None

    def cancel(self) -> None:
        """Immediately signals cancellation."""
        self._cancelled = True
        self.status = AgentStatus.CANCELLED
        if self._current_task_future and not self._current_task_future.done():
            self._current_task_future.cancel()
