"""
OMNIFORGE Filesystem Operations - Safe File Reading with line slicing and token guard.
"""

from __future__ import annotations

from pathlib import Path
from typing import Dict, List, Optional, Tuple
from ..security.filesystem_guard import FilesystemGuard, SecurityViolationError


class FileReader:
    """
    Safely reads file contents within workspace bounds with support for line-range slicing.
    """

    MAX_SAFE_BYTES = 500_000
    MAX_LINES_DEFAULT = 800

    def __init__(self, workspace_root: Path | str, guard: Optional[FilesystemGuard] = None):
        self.workspace_root = Path(workspace_root).resolve()
        self.guard = guard or FilesystemGuard(self.workspace_root)

    def read_file(
        self,
        target_path: Path | str,
        start_line: int = 1,
        end_line: Optional[int] = None,
        with_line_numbers: bool = True,
    ) -> Dict[str, Any]:
        """
        Reads lines from a file inside workspace.
        
        Returns a dictionary containing:
            - path: Canonical relative path
            - lines: Formatted string of lines
            - total_lines: Total lines in the file
            - start_line: 1-based start line
            - end_line: 1-based end line
            - truncated: Boolean flag indicating if file content was sliced
        """
        resolved = self.guard.validate_path(target_path, for_writing=False)

        if not resolved.exists():
            raise FileNotFoundError(f"File not found: {target_path}")

        if resolved.is_dir():
            raise IsADirectoryError(f"Target '{target_path}' is a directory, not a file.")

        stat = resolved.stat()
        if stat.st_size > self.MAX_SAFE_BYTES and end_line is None:
            # Enforce max default slice for large files
            end_line = start_line + self.MAX_LINES_DEFAULT - 1

        # Detect binary
        with open(resolved, "rb") as f:
            chunk = f.read(1024)
            if b"\x00" in chunk:
                raise ValueError(f"Cannot read binary file '{resolved.name}' as text.")

        with open(resolved, "r", encoding="utf-8", errors="replace") as f:
            all_lines = f.readlines()

        total_lines = len(all_lines)
        if start_line < 1:
            start_line = 1

        actual_end = end_line if end_line is not None else total_lines
        actual_end = min(actual_end, total_lines)

        sliced = all_lines[start_line - 1 : actual_end]

        formatted_lines: List[str] = []
        for idx, line in enumerate(sliced, start=start_line):
            line_clean = line.rstrip("\r\n")
            if with_line_numbers:
                formatted_lines.append(f"{idx:4d} | {line_clean}")
            else:
                formatted_lines.append(line_clean)

        return {
            "path": resolved.relative_to(self.workspace_root).as_posix(),
            "content": "\n".join(formatted_lines),
            "total_lines": total_lines,
            "start_line": start_line,
            "end_line": actual_end,
            "truncated": actual_end < total_lines,
        }

    def read_raw(self, target_path: Path | str) -> str:
        """Reads complete raw text without formatting or line numbers."""
        resolved = self.guard.validate_path(target_path, for_writing=False)
        with open(resolved, "r", encoding="utf-8", errors="replace") as f:
            return f.read()
