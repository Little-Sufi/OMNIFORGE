"""
OMNIFORGE Filesystem Operations - Exact-Match Targeted File Editor with Diff Preview.
"""

from __future__ import annotations

import difflib
from pathlib import Path
from typing import Dict, Optional
from ..security.filesystem_guard import FilesystemGuard
from .writer import FileWriter


class FileEditor:
    """
    Performs precise targeted text replacements and patch applications in source files.
    Generates unified diffs and prevents ambiguous or accidental over-writing.
    """

    def __init__(self, workspace_root: Path | str, guard: Optional[FilesystemGuard] = None):
        self.workspace_root = Path(workspace_root).resolve()
        self.guard = guard or FilesystemGuard(self.workspace_root)
        self.writer = FileWriter(self.workspace_root, self.guard)

    def edit_file(
        self,
        target_path: Path | str,
        target_text: str,
        replacement_text: str,
        replace_all: bool = True,
    ) -> Dict[str, Any]:
        """
        Replaces target_text with replacement_text in target_path.
        
        Returns:
            Dict containing:
                - path: Relative path
                - replacements_count: Number of occurrences replaced
                - diff: Unified diff string representing the change
        """
        resolved = self.guard.validate_path(target_path, for_writing=True)

        if not resolved.is_file():
            raise FileNotFoundError(f"File not found to edit: {target_path}")

        with open(resolved, "r", encoding="utf-8", errors="replace") as f:
            original_content = f.read()

        if target_text not in original_content:
            raise ValueError(
                f"Target text was not found in '{target_path}'. "
                f"Ensure whitespace and indentation match the file exactly."
            )

        occurrences = original_content.count(target_text)
        if replace_all:
            updated_content = original_content.replace(target_text, replacement_text)
            count = occurrences
        else:
            updated_content = original_content.replace(target_text, replacement_text, 1)
            count = 1

        # Generate Unified Diff
        diff_lines = list(
            difflib.unified_diff(
                original_content.splitlines(keepends=True),
                updated_content.splitlines(keepends=True),
                fromfile=f"a/{resolved.relative_to(self.workspace_root).as_posix()}",
                tofile=f"b/{resolved.relative_to(self.workspace_root).as_posix()}",
                n=3,
            )
        )
        diff_text = "".join(diff_lines)

        # Apply edit via atomic writer
        self.writer.write_file(resolved, updated_content, overwrite=True)

        return {
            "path": resolved.relative_to(self.workspace_root).as_posix(),
            "replacements_count": count,
            "diff": diff_text,
        }

    def generate_diff_preview(
        self, target_path: Path | str, target_text: str, replacement_text: str
    ) -> str:
        """Generates unified diff without modifying the actual file."""
        resolved = self.guard.validate_path(target_path, for_writing=False)
        with open(resolved, "r", encoding="utf-8", errors="replace") as f:
            original_content = f.read()

        if target_text not in original_content:
            return ""

        updated_content = original_content.replace(target_text, replacement_text)
        diff_lines = list(
            difflib.unified_diff(
                original_content.splitlines(keepends=True),
                updated_content.splitlines(keepends=True),
                fromfile=f"a/{resolved.name}",
                tofile=f"b/{resolved.name}",
                n=3,
            )
        )
        return "".join(diff_lines)
