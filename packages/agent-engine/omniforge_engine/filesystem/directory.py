"""
OMNIFORGE Filesystem Operations - Directory Management.
"""

from __future__ import annotations

import os
import shutil
from pathlib import Path
from typing import Any, Dict, List, Optional
from ..security.filesystem_guard import FilesystemGuard
from ..security.permissions import PermissionManager
from ..types import CommandRiskTier


class DirectoryManager:
    """
    Safely manages directories within the workspace root.
    """

    def __init__(
        self,
        workspace_root: Path | str,
        guard: Optional[FilesystemGuard] = None,
        permission_manager: Optional[PermissionManager] = None,
    ):
        self.workspace_root = Path(workspace_root).resolve()
        self.guard = guard or FilesystemGuard(self.workspace_root)
        self.permissions = permission_manager or PermissionManager()

    def list_directory(
        self,
        target_path: Path | str = ".",
        recursive: bool = False,
        max_items: int = 200,
    ) -> Dict[str, Any]:
        """
        Lists files and subdirectories in target_path.
        """
        resolved = self.guard.validate_path(target_path, for_writing=False)

        if not resolved.exists():
            raise FileNotFoundError(f"Directory not found: {target_path}")

        if not resolved.is_dir():
            raise NotADirectoryError(f"Target '{target_path}' is not a directory.")

        entries: List[Dict[str, Any]] = []
        count = 0

        if recursive:
            for root, dirs, files in os.walk(resolved):
                for d in dirs:
                    if count >= max_items:
                        break
                    p = Path(root, d).resolve()
                    if self.guard.is_safe_path(p):
                        entries.append({
                            "name": d,
                            "type": "directory",
                            "path": p.relative_to(self.workspace_root).as_posix(),
                        })
                        count += 1
                for f in files:
                    if count >= max_items:
                        break
                    p = Path(root, f).resolve()
                    if self.guard.is_safe_path(p):
                        entries.append({
                            "name": f,
                            "type": "file",
                            "path": p.relative_to(self.workspace_root).as_posix(),
                            "size": p.stat().st_size,
                        })
                        count += 1
        else:
            for child in sorted(resolved.iterdir()):
                if count >= max_items:
                    break
                if not self.guard.is_safe_path(child):
                    continue
                entries.append({
                    "name": child.name,
                    "type": "directory" if child.is_dir() else "file",
                    "path": child.relative_to(self.workspace_root).as_posix(),
                    "size": child.stat().st_size if child.is_file() else None,
                })
                count += 1

        return {
            "directory": resolved.relative_to(self.workspace_root).as_posix(),
            "count": len(entries),
            "entries": entries,
            "truncated": count >= max_items,
        }

    def make_directory(self, target_path: Path | str) -> Dict[str, Any]:
        """Creates directory and any missing parent directories."""
        resolved = self.guard.validate_path(target_path, for_writing=True)
        resolved.mkdir(parents=True, exist_ok=True)
        return {
            "path": resolved.relative_to(self.workspace_root).as_posix(),
            "status": "created",
        }

    def delete_directory(
        self, target_path: Path | str, approval_token: Optional[str] = None
    ) -> Dict[str, Any]:
        """Deletes a directory recursively. Mandatory user authorization required."""
        resolved = self.guard.validate_path(target_path, for_writing=True)

        if not resolved.exists():
            raise FileNotFoundError(f"Directory not found: {target_path}")

        if not resolved.is_dir():
            raise NotADirectoryError(f"Target '{target_path}' is not a directory.")

        rel_path = resolved.relative_to(self.workspace_root).as_posix()
        if rel_path in {".", "", "/"}:
            raise PermissionError("Cannot delete workspace root directory.")

        # Check authorization
        if approval_token and approval_token in self.permissions.approved_requests:
            req = self.permissions.approved_requests[approval_token]
        else:
            req = self.permissions.request_authorization(
                action_type="directory_delete",
                target=rel_path,
                description=f"Delete directory tree '{rel_path}'",
                risk_tier=CommandRiskTier.RED,
            )

        self.permissions.check_authorized(req)

        shutil.rmtree(resolved)
        return {
            "path": rel_path,
            "status": "deleted",
            "approval_token": req.request_id,
        }
