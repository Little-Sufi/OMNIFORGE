"""
OMNIFORGE Rollback Engine - Restores files from checkpoint snapshots or git state.
"""

from __future__ import annotations

from pathlib import Path
from typing import Dict, List, Optional
from ..filesystem.writer import FileWriter
from ..security.filesystem_guard import FilesystemGuard
from ..terminal.executor import TerminalExecutor
from .checkpoints import CheckpointManager


class RollbackEngine:
    """
    Safely undoes file modifications, creations, and regressions.
    Restores workspace to previous verified state.
    """

    def __init__(
        self,
        workspace_root: Path | str,
        checkpoint_manager: Optional[CheckpointManager] = None,
        guard: Optional[FilesystemGuard] = None,
        executor: Optional[TerminalExecutor] = None,
    ):
        self.workspace_root = Path(workspace_root).resolve()
        self.guard = guard or FilesystemGuard(self.workspace_root)
        self.checkpoints = checkpoint_manager or CheckpointManager(self.workspace_root, self.guard)
        self.writer = FileWriter(self.workspace_root, self.guard)
        self.executor = executor or TerminalExecutor(self.workspace_root)

    def rollback_to_checkpoint(self, checkpoint_id: str) -> Dict[str, Any]:
        """
        Reverts all files in a checkpoint back to their snapshotted state.
        """
        snapshot = self.checkpoints.get_checkpoint(checkpoint_id)
        if not snapshot:
            raise KeyError(f"Checkpoint '{checkpoint_id}' not found.")

        restored_files: List[str] = []
        deleted_files: List[str] = []

        for rel_path, original_content in snapshot.files.items():
            full_path = self.guard.validate_path(rel_path, for_writing=True)

            if original_content == "__OMNIFORGE_NOT_EXIST__":
                # File was newly created during the task, so delete it on rollback
                if full_path.is_file():
                    full_path.unlink()
                    deleted_files.append(rel_path)
            else:
                # File existed previously, restore original content
                self.writer.write_file(full_path, original_content, overwrite=True)
                restored_files.append(rel_path)

        return {
            "checkpoint_id": checkpoint_id,
            "status": "success",
            "restored_files": restored_files,
            "deleted_files": deleted_files,
        }

    async def rollback_git_file(self, rel_path: str) -> Dict[str, Any]:
        """Restores a single file using Git."""
        resolved = self.guard.validate_path(rel_path, for_writing=True)
        res = await self.executor.execute_command(f"git checkout -- {resolved.name}")
        return {
            "path": rel_path,
            "success": res.exit_code == 0,
            "stdout": res.stdout,
            "stderr": res.stderr,
        }
