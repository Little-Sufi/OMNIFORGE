"""
OMNIFORGE Swarm Lock Manager - Prevents conflicting concurrent modifications to source files.
"""

from __future__ import annotations

import asyncio
import time
from typing import Dict, List, Optional
from .types import AgentRole, FileLock, FileLockStatus


class FileLockConflictError(Exception):
    """Raised when a file lock cannot be acquired within the designated timeout."""
    pass


class FileLockManager:
    """
    Coordinates exclusive read/write access to files across multiple concurrent agents.
    Prevents race conditions, overlapping diffs, and write collisions.
    """

    def __init__(self, default_timeout_seconds: float = 30.0):
        self.default_timeout = default_timeout_seconds
        self.active_locks: Dict[str, FileLock] = {}
        self._waiters: Dict[str, List[asyncio.Event]] = {}
        self._mutex = asyncio.Lock()

    def _normalize_path(self, path: str) -> str:
        return path.replace("\\", "/").strip("/").lower()

    async def acquire_lock(
        self,
        file_path: str,
        agent_id: str,
        agent_role: AgentRole,
        timeout_seconds: Optional[float] = None,
    ) -> bool:
        """
        Acquires an exclusive lock for an agent on the specified file.
        Waits asynchronously if another agent currently holds the lock.
        """
        norm_path = self._normalize_path(file_path)
        timeout = timeout_seconds or self.default_timeout
        start_time = time.time()

        while True:
            async with self._mutex:
                now = time.time()
                existing_lock = self.active_locks.get(norm_path)

                # 1. Lock is free or expired
                if not existing_lock or (now - existing_lock.acquired_at > existing_lock.timeout_seconds):
                    new_lock = FileLock(
                        file_path=norm_path,
                        holding_agent_id=agent_id,
                        holding_agent_role=agent_role,
                        acquired_at=now,
                        timeout_seconds=timeout,
                    )
                    self.active_locks[norm_path] = new_lock
                    return True

                # 2. Already held by the same agent
                if existing_lock.holding_agent_id == agent_id:
                    # Renew lock timestamp
                    existing_lock.acquired_at = now
                    return True

                # 3. Add to queue
                if agent_id not in existing_lock.queued_agent_ids:
                    existing_lock.queued_agent_ids.append(agent_id)

            # Check timeout
            elapsed = time.time() - start_time
            if elapsed >= timeout:
                raise FileLockConflictError(
                    f"Agent '{agent_id}' ({agent_role.value}) timed out waiting for lock on '{file_path}' "
                    f"held by '{existing_lock.holding_agent_id}' ({existing_lock.holding_agent_role.value})."
                )

            # Wait briefly before checking lock release
            await asyncio.sleep(0.1)

    async def release_lock(self, file_path: str, agent_id: str, force: bool = False) -> bool:
        """
        Releases an exclusive file lock held by an agent.
        """
        norm_path = self._normalize_path(file_path)

        async with self._mutex:
            existing = self.active_locks.get(norm_path)
            if not existing:
                return True

            if existing.holding_agent_id == agent_id or force:
                del self.active_locks[norm_path]
                return True
            return False

    async def release_all_for_agent(self, agent_id: str) -> List[str]:
        """Releases all locks held by a specific agent (e.g. upon completion or crash)."""
        released: List[str] = []
        async with self._mutex:
            to_remove = [
                path for path, lock in self.active_locks.items()
                if lock.holding_agent_id == agent_id
            ]
            for path in to_remove:
                del self.active_locks[path]
                released.append(path)
        return released

    def get_lock_status(self, file_path: str) -> Optional[FileLock]:
        norm_path = self._normalize_path(file_path)
        return self.active_locks.get(norm_path)

    def list_active_locks(self) -> List[FileLock]:
        return list(self.active_locks.values())
