"""
OMNIFORGE Swarm Message Bus - Structured communication bus and shared blackboard memory.
"""

from __future__ import annotations

import asyncio
import time
import uuid
from typing import Any, Callable, Dict, List, Optional
from .types import AgentRole, SwarmMessage, SwarmMessageType


class SwarmMessageBus:
    """
    Coordinates asynchronous inter-agent communication, broadcast broadcasts,
    and maintains the shared blackboard project context.
    """

    def __init__(self):
        self.message_history: List[SwarmMessage] = []
        self.blackboard: Dict[str, Any] = {
            "project_name": "OMNIFORGE Workspace",
            "active_milestone": None,
            "architectural_decisions": [],
            "shared_variables": {},
            "verified_artifacts": [],
        }
        self._subscribers: Dict[str, List[Callable[[SwarmMessage], None]]] = {}
        self._inboxes: Dict[str, List[SwarmMessage]] = {}
        self._lock = asyncio.Lock()

    def register_agent(self, agent_id: str) -> None:
        """Initializes dedicated inbox for a registered agent."""
        if agent_id not in self._inboxes:
            self._inboxes[agent_id] = []

    def unregister_agent(self, agent_id: str) -> None:
        """Removes agent inbox on shutdown."""
        self._inboxes.pop(agent_id, None)

    async def publish_message(
        self,
        sender_id: str,
        sender_role: AgentRole,
        message_type: SwarmMessageType,
        payload: Dict[str, Any],
        summary: str,
        recipient_id: Optional[str] = None,
    ) -> SwarmMessage:
        """
        Publishes a message to the bus.
        Dispatches to target recipient or broadcasts to all active agents.
        """
        msg_id = f"msg_{int(time.time()*1000)}_{uuid.uuid4().hex[:6]}"
        msg = SwarmMessage(
            message_id=msg_id,
            sender_agent_id=sender_id,
            sender_role=sender_role,
            recipient_agent_id=recipient_id,
            message_type=message_type,
            payload=payload,
            summary=summary,
            timestamp=time.time(),
        )

        async with self._lock:
            self.message_history.append(msg)

            # Route to recipient inbox or broadcast
            if recipient_id:
                if recipient_id in self._inboxes:
                    self._inboxes[recipient_id].append(msg)
            else:
                # Broadcast to every agent except sender
                for aid, inbox in self._inboxes.items():
                    if aid != sender_id:
                        inbox.append(msg)

            # Trigger type-specific event listeners
            listeners = self._subscribers.get(message_type.value, [])
            for callback in listeners:
                try:
                    callback(msg)
                except Exception:
                    pass

        return msg

    def subscribe(self, message_type: SwarmMessageType, callback: Callable[[SwarmMessage], None]) -> None:
        """Registers a callback for a specific message type."""
        self._subscribers.setdefault(message_type.value, []).append(callback)

    def get_inbox(self, agent_id: str, consume: bool = True) -> List[SwarmMessage]:
        """Retrieves and optionally clears messages waiting in an agent's inbox."""
        inbox = self._inboxes.get(agent_id, [])
        if consume:
            self._inboxes[agent_id] = []
        return list(inbox)

    # Blackboard Management
    def update_blackboard(self, key: str, value: Any) -> None:
        """Updates shared context key on the blackboard."""
        self.blackboard[key] = value

    def get_blackboard(self) -> Dict[str, Any]:
        """Returns snapshot of shared project context."""
        return dict(self.blackboard)

    def get_history(
        self,
        filter_type: Optional[SwarmMessageType] = None,
        filter_agent_id: Optional[str] = None,
        limit: int = 50,
    ) -> List[SwarmMessage]:
        """Returns filtered message history for the UI dashboard."""
        res = self.message_history
        if filter_type:
            res = [m for m in res if m.message_type == filter_type]
        if filter_agent_id:
            res = [m for m in res if m.sender_agent_id == filter_agent_id or m.recipient_agent_id == filter_agent_id]
        return res[-limit:]
