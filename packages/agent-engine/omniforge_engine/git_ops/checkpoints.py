"""
OMNIFORGE Checkpoints Engine - Creates atomic workspace snapshots for safe rollbacks.
"""

from __future__ import annotations

import json
import time
import uuid
from pathlib import Path
from typing import Dict, List, Optional
from ..types import CheckpointSnapshot
from ..security.filesystem_guard import FilesystemGuard


class CheckpointManager:
    """
    Manages pre-mutation checkpoints.
    Records file snapshots so any failed edit or unintended regression can be completely reversed.
    """

    def __init__(self, workspace_root: Path | str, guard: Optional[FilesystemGuard] = None):
        self.workspace_root = Path(workspace_root).resolve()
        self.guard = guard or FilesystemGuard(self.workspace_root)
        self.checkpoints_dir = self.workspace_root / ".omniforge" / "checkpoints"
        self.in_memory_checkpoints: Dict[str, CheckpointSnapshot] = {}

    def create_checkpoint(
        self, files: List[str], description: str = "Pre-mutation snapshot"
    ) -> CheckpointSnapshot:
        """
        Snapshots the current contents of target files.
        """
        chk_id = f"chk_{int(time.time())}_{uuid.uuid4().hex[:6]}"
        file_map: Dict[str, str] = {}

        for f_path in files:
            try:
                resolved = self.guard.validate_path(f_path, for_writing=False)
                if resolved.is_file():
                    with open(resolved, "r", encoding="utf-8", errors="replace") as f:
                        file_map[resolved.relative_to(self.workspace_root).as_posix()] = f.read()
                elif not resolved.exists():
                    # Record that file did not exist initially (so rollback can delete it)
                    file_map[resolved.relative_to(self.workspace_root).as_posix()] = "__OMNIFORGE_NOT_EXIST__"
            except Exception:
                continue

        snapshot = CheckpointSnapshot(
            checkpoint_id=chk_id,
            timestamp=time.time(),
            description=description,
            files=file_map,
        )

        # Store in memory
        self.in_memory_checkpoints[chk_id] = snapshot

        # Persist to disk
        try:
            self.checkpoints_dir.mkdir(parents=True, exist_ok=True)
            chk_file = self.checkpoints_dir / f"{chk_id}.json"
            with open(chk_file, "w", encoding="utf-8") as f:
                json.dump(snapshot.model_dump(), f, indent=2)
        except Exception:
            pass

        return snapshot

    def get_checkpoint(self, checkpoint_id: str) -> Optional[CheckpointSnapshot]:
        """Retrieves a checkpoint by ID."""
        if checkpoint_id in self.in_memory_checkpoints:
            return self.in_memory_checkpoints[checkpoint_id]

        disk_path = self.checkpoints_dir / f"{checkpoint_id}.json"
        if disk_path.is_file():
            try:
                with open(disk_path, "r", encoding="utf-8") as f:
                    data = json.load(f)
                    snapshot = CheckpointSnapshot(**data)
                    self.in_memory_checkpoints[checkpoint_id] = snapshot
                    return snapshot
            except Exception:
                return None
        return None

    def list_checkpoints(self) -> List[CheckpointSnapshot]:
        """Lists all available checkpoints."""
        res: List[CheckpointSnapshot] = list(self.in_memory_checkpoints.values())
        if self.checkpoints_dir.is_dir():
            for p in self.checkpoints_dir.glob("*.json"):
                chk_id = p.stem
                if chk_id not in self.in_memory_checkpoints:
                    chk = self.get_checkpoint(chk_id)
                    if chk:
                        res.append(chk)
        return sorted(res, key=lambda c: c.timestamp, reverse=True)
