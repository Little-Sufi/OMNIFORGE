"""
OMNIFORGE Filesystem Operations - Atomic File Creation and Overwriting.
"""

from __future__ import annotations

import os
import tempfile
from pathlib import Path
from typing import Dict, Optional
from ..security.filesystem_guard import FilesystemGuard


class FileWriter:
    """
    Safely creates or overwrites files inside the workspace root.
    Uses atomic writes and parent directory auto-creation.
    """

    def __init__(self, workspace_root: Path | str, guard: Optional[FilesystemGuard] = None):
        self.workspace_root = Path(workspace_root).resolve()
        self.guard = guard or FilesystemGuard(self.workspace_root)

    def write_file(
        self,
        target_path: Path | str,
        content: str,
        overwrite: bool = True,
    ) -> Dict[str, Any]:
        """
        Atomically writes content to a file inside the workspace root.
        """
        resolved = self.guard.validate_path(target_path, for_writing=True)

        if resolved.exists() and not overwrite:
            raise FileExistsError(f"File already exists and overwrite is False: {target_path}")

        # Ensure parent directory exists
        resolved.parent.mkdir(parents=True, exist_ok=True)

        # Atomic write pattern: write to temp in same folder, then replace
        parent_dir = resolved.parent
        temp_fd, temp_path = tempfile.mkstemp(dir=parent_dir, prefix=".omniforge_tmp_")
        try:
            with os.fdopen(temp_fd, "w", encoding="utf-8") as f:
                f.write(content)
            # Atomic rename / replace
            os.replace(temp_path, resolved)
        except Exception:
            if os.path.exists(temp_path):
                os.remove(temp_path)
            raise

        lines = content.count("\n") + (1 if content and not content.endswith("\n") else 0)
        bytes_written = len(content.encode("utf-8"))

        return {
            "path": resolved.relative_to(self.workspace_root).as_posix(),
            "bytes_written": bytes_written,
            "lines_written": lines,
            "status": "created" if not resolved.exists() else "updated",
        }
