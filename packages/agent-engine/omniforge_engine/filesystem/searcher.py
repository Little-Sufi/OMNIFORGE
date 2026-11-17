"""
OMNIFORGE Filesystem Operations - High-Speed Workspace Code Search.
"""

from __future__ import annotations

import fnmatch
import os
import re
from pathlib import Path
from typing import Any, Dict, List, Optional
from ..security.filesystem_guard import FilesystemGuard
from ..repo.indexer import ProjectIndexer


class CodeSearcher:
    """
    Searches workspace files for code patterns, regular expressions, or symbol usages.
    """

    def __init__(
        self,
        workspace_root: Path | str,
        guard: Optional[FilesystemGuard] = None,
        indexer: Optional[ProjectIndexer] = None,
    ):
        self.workspace_root = Path(workspace_root).resolve()
        self.guard = guard or FilesystemGuard(self.workspace_root)
        self.indexer = indexer or ProjectIndexer(self.workspace_root)

    def search(
        self,
        query: str,
        is_regex: bool = False,
        case_sensitive: bool = False,
        file_pattern: str = "*",
        max_results: int = 50,
    ) -> List[Dict[str, Any]]:
        """
        Executes code search across workspace files.
        
        Returns list of matches:
            [{"file": "src/app.py", "line": 42, "text": "def compute():"}]
        """
        if not self.indexer.files_cache:
            self.indexer.index_workspace()

        flags = 0 if case_sensitive else re.IGNORECASE
        if is_regex:
            pattern = re.compile(query, flags)
        else:
            pattern = re.compile(re.escape(query), flags)

        results: List[Dict[str, Any]] = []

        for rel_path, meta in self.indexer.files_cache.items():
            if meta.is_binary or meta.size_bytes > 1_000_000:
                continue

            if file_pattern != "*" and not fnmatch.fnmatch(Path(rel_path).name, file_pattern):
                continue

            full_path = self.workspace_root / rel_path
            try:
                with open(full_path, "r", encoding="utf-8", errors="ignore") as f:
                    for line_idx, line in enumerate(f, start=1):
                        if pattern.search(line):
                            results.append({
                                "file": rel_path,
                                "line": line_idx,
                                "text": line.strip()[:140],
                            })
                            if len(results) >= max_results:
                                return results
            except Exception:
                continue

        return results
