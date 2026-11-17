"""
OMNIFORGE Filesystem Operations - Approval-Gated File Deletion.
"""

from __future__ import annotations

import os
from pathlib import Path
from typing import Dict, Optional
from ..security.filesystem_guard import FilesystemGuard
from ..security.permissions import PermissionManager, PermissionDeniedError
from ..types import CommandRiskTier


class FileDeleter:
    """
    Safely deletes files only after appropriate user authorization has been granted.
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

    def delete_file(
        self, target_path: Path | str, approval_token: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Deletes a file inside workspace. Requires user authorization.
        """
        resolved = self.guard.validate_path(target_path, for_writing=True)

        if not resolved.exists():
            raise FileNotFoundError(f"Cannot delete non-existent file: {target_path}")

        if resolved.is_dir():
            raise IsADirectoryError(f"Target '{target_path}' is a directory, not a file.")

        rel_path = resolved.relative_to(self.workspace_root).as_posix()

        # Check authorization
        if approval_token and approval_token in self.permissions.approved_requests:
            req = self.permissions.approved_requests[approval_token]
        else:
            req = self.permissions.request_authorization(
                action_type="file_delete",
                target=rel_path,
                description=f"Delete workspace file '{rel_path}'",
                risk_tier=CommandRiskTier.RED,
            )

        self.permissions.check_authorized(req)

        # Proceed with deletion
        resolved.unlink()

        return {
            "path": rel_path,
            "status": "deleted",
            "approval_token": req.request_id,
        }
