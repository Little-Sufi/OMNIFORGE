"""
WebSocket streaming server and broadcaster for live System Intelligence telemetry.
Streams real hardware stats, agent swarm state, and execution metrics to web clients.
"""

from __future__ import annotations

import asyncio
import json
import logging
from dataclasses import asdict
from typing import Any, Callable, Dict, List, Optional, Set

from .collector import SystemIntelligenceCollector
from .types import SystemIntelligenceSnapshot

logger = logging.getLogger("omniforge.telemetry.websocket")


class TelemetryBroadcaster:
    """
    Broadcaster streaming real-time telemetry snapshots to connected WebSocket clients.
    Supports asynchronous frame streaming, client subscriptions, and event pushing.
    """

    def __init__(self, collector: Optional[SystemIntelligenceCollector] = None):
        self.collector = collector or SystemIntelligenceCollector()
        self._subscribers: Set[asyncio.Queue] = set()
        self._is_streaming = False
        self._broadcast_task: Optional[asyncio.Task] = None

    def subscribe(self) -> asyncio.Queue:
        """Subscribes a client queue to receive live telemetry frames."""
        q = asyncio.Queue()
        self._subscribers.add(q)
        return q

    def unsubscribe(self, q: asyncio.Queue) -> None:
        """Unsubscribes a client queue."""
        self._subscribers.discard(q)

    async def broadcast_frame(self, snapshot: Optional[SystemIntelligenceSnapshot] = None) -> Dict[str, Any]:
        """Pushes a snapshot frame to all active client queues."""
        snap = snapshot or self.collector.get_snapshot()
        data = asdict(snap)

        dead_queues = set()
        for q in self._subscribers:
            try:
                q.put_nowait(data)
            except Exception:
                dead_queues.add(q)

        for dq in dead_queues:
            self._subscribers.discard(dq)

        return data

    async def start_broadcasting(self, interval_seconds: float = 1.0) -> None:
        """Starts the recurring telemetry broadcast loop."""
        if self._is_streaming:
            return
        self._is_streaming = True

        async def _loop():
            while self._is_streaming:
                try:
                    await self.broadcast_frame()
                except Exception as e:
                    logger.warning(f"Error in telemetry broadcast frame: {e}")
                await asyncio.sleep(interval_seconds)

        self._broadcast_task = asyncio.create_task(_loop())

    async def stop_broadcasting(self) -> None:
        """Halts the broadcast loop."""
        self._is_streaming = False
        if self._broadcast_task:
            self._broadcast_task.cancel()
            self._broadcast_task = None
