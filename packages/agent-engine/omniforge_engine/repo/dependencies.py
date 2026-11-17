"""
OMNIFORGE Dependency Analysis Engine - Parses dependency graphs and cross-references source imports.
"""

from __future__ import annotations

import re
from pathlib import Path
from typing import Dict, List, Set
from .analyzer import RepoAnalyzer
from .indexer import ProjectIndexer


class DependencyAnalyzer:
    """
    Analyzes project imports and dependencies across supported language ecosystems.
    """

    IMPORT_PATTERNS = {
        "python": [
            r"^\s*import\s+([a-zA-Z0-9_\.]+)",
            r"^\s*from\s+([a-zA-Z0-9_\.]+)\s+import",
        ],
        "typescript": [
            r"""import\s+.*?\s+from\s+['"]([^'"]+)['"]""",
            r"""import\s+['"]([^'"]+)['"]""",
            r"""require\s*\(\s*['"]([^'"]+)['"]\s*\)""",
        ],
        "rust": [
            r"^\s*use\s+([a-zA-Z0-9_]+)::",
            r"^\s*extern\s+crate\s+([a-zA-Z0-9_]+);",
        ],
    }

    def __init__(self, workspace_root: Path | str):
        self.workspace_root = Path(workspace_root).resolve()
        self.analyzer = RepoAnalyzer(self.workspace_root)
        self.indexer = ProjectIndexer(self.workspace_root)

    def analyze_dependencies(self) -> Dict[str, Any]:
        """
        Extracts declared dependencies from manifests and compares them with source imports.
        """
        outline = self.analyzer.analyze()
        declared = set(outline.manifest_dependencies)

        if not self.indexer.files_cache:
            self.indexer.index_workspace()

        used_imports: Set[str] = set()

        for rel_path, meta in self.indexer.files_cache.items():
            if meta.is_binary or meta.size_bytes > 500_000:
                continue

            lang_key = "typescript" if "typescript" in meta.language or "javascript" in meta.language else meta.language
            patterns = self.IMPORT_PATTERNS.get(lang_key, [])
            if not patterns:
                continue

            full_path = self.workspace_root / rel_path
            try:
                with open(full_path, "r", encoding="utf-8", errors="ignore") as f:
                    content = f.read()
                    for pat in patterns:
                        for match in re.finditer(pat, content, re.MULTILINE):
                            imp = match.group(1).split(".")[0].split("/")[0]
                            # Filter local relative imports
                            if not imp.startswith(".") and not imp.startswith("@/") and imp:
                                used_imports.add(imp)
            except Exception:
                pass

        return {
            "declared_dependencies": sorted(list(declared)),
            "imported_packages": sorted(list(used_imports)),
            "project_type": outline.project_type,
            "package_manager": outline.package_manager,
        }
