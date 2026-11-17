"""
OMNIFORGE Project Indexer - Scans workspace, respects .gitignore, extracts symbols and file metadata.
"""

from __future__ import annotations

import fnmatch
import os
import re
from pathlib import Path
from typing import Dict, List, Optional, Set
from ..types import FileMetadata, SymbolDefinition
from ..security.filesystem_guard import FilesystemGuard


class ProjectIndexer:
    """
    Crawls project workspace, indexes file trees, computes line counts,
    and extracts AST-level function and class signatures.
    """

    DEFAULT_IGNORES = {
        ".git", ".hg", ".svn", "node_modules", ".pnpm-store",
        "dist", "build", "out", ".next", ".nuxt", "__pycache__",
        ".pytest_cache", ".venv", "venv", "env", ".tox", ".idea",
        ".vscode", "*.egg-info", "target", "coverage", ".turbo",
        "*.pyc", "*.pyo", "*.pyd", "*.min.js", "*.min.css", "*.map",
    }

    LANGUAGE_EXTENSIONS = {
        ".py": "python",
        ".ts": "typescript",
        ".tsx": "typescript-react",
        ".js": "javascript",
        ".jsx": "javascript-react",
        ".rs": "rust",
        ".go": "go",
        ".c": "c",
        ".cpp": "cpp",
        ".h": "c-header",
        ".hpp": "cpp-header",
        ".java": "java",
        ".kt": "kotlin",
        ".rb": "ruby",
        ".php": "php",
        ".cs": "csharp",
        ".json": "json",
        ".yaml": "yaml",
        ".yml": "yaml",
        ".toml": "toml",
        ".md": "markdown",
        ".html": "html",
        ".css": "css",
        ".sql": "sql",
        ".sh": "shell",
        ".ps1": "powershell",
    }

    # Symbol extraction patterns
    SYMBOL_PATTERNS = {
        "python": [
            (r"^(?:async\s+)?def\s+([a-zA-Z0-9_]+)\s*\((.*?)\)", "function"),
            (r"^class\s+([a-zA-Z0-9_]+)(?:\((.*?)\))?:", "class"),
        ],
        "typescript": [
            (r"^(?:export\s+)?(?:async\s+)?function\s+([a-zA-Z0-9_]+)\s*\((.*?)\)", "function"),
            (r"^(?:export\s+)?class\s+([a-zA-Z0-9_]+)", "class"),
            (r"^(?:export\s+)?interface\s+([a-zA-Z0-9_]+)", "interface"),
            (r"^(?:export\s+)?type\s+([a-zA-Z0-9_]+)\s*=", "type"),
            (r"^(?:export\s+)?const\s+([a-zA-Z0-9_]+)\s*=\s*(?:async\s*)?\((.*?)\)\s*=>", "arrow_function"),
        ],
        "rust": [
            (r"^(?:pub\s+)?fn\s+([a-zA-Z0-9_]+)\s*\((.*?)\)", "function"),
            (r"^(?:pub\s+)?struct\s+([a-zA-Z0-9_]+)", "struct"),
            (r"^(?:pub\s+)?enum\s+([a-zA-Z0-9_]+)", "enum"),
            (r"^(?:pub\s+)?trait\s+([a-zA-Z0-9_]+)", "trait"),
        ],
        "go": [
            (r"^func\s+(?:\(.*?\)\s+)?([a-zA-Z0-9_]+)\s*\(", "function"),
            (r"^type\s+([a-zA-Z0-9_]+)\s+struct\b", "struct"),
            (r"^type\s+([a-zA-Z0-9_]+)\s+interface\b", "interface"),
        ],
    }

    def __init__(self, workspace_root: Path | str, guard: Optional[FilesystemGuard] = None):
        self.workspace_root = Path(workspace_root).resolve()
        self.guard = guard or FilesystemGuard(self.workspace_root)
        self.ignore_patterns: Set[str] = set(self.DEFAULT_IGNORES)
        self._load_gitignore()
        self.files_cache: Dict[str, FileMetadata] = {}
        self.symbols_cache: List[SymbolDefinition] = []

    def _load_gitignore(self) -> None:
        """Parses .gitignore patterns if present in the workspace root."""
        gitignore_path = self.workspace_root / ".gitignore"
        if gitignore_path.is_file():
            try:
                with open(gitignore_path, "r", encoding="utf-8") as f:
                    for line in f:
                        line = line.strip()
                        if line and not line.startswith("#"):
                            # Normalize ignore pattern
                            clean = line.rstrip("/")
                            self.ignore_patterns.add(clean)
            except Exception:
                pass

    def is_ignored(self, rel_path: str) -> bool:
        """Checks if a relative path matches any active ignore rule."""
        parts = Path(rel_path).parts
        for part in parts:
            if part in self.ignore_patterns:
                return True

        for pattern in self.ignore_patterns:
            if fnmatch.fnmatch(rel_path, pattern) or fnmatch.fnmatch(Path(rel_path).name, pattern):
                return True
        return False

    def index_workspace(self, max_files: int = 5000) -> Dict[str, FileMetadata]:
        """
        Walks workspace, parses files, extracts metadata and code symbols.
        """
        indexed: Dict[str, FileMetadata] = {}
        symbols: List[SymbolDefinition] = []

        count = 0
        for root, dirs, files in os.walk(self.workspace_root):
            # Prune ignored directories in-place for efficiency
            dirs[:] = [
                d for d in dirs
                if not self.is_ignored(
                    Path(root, d).resolve().relative_to(self.workspace_root).as_posix()
                )
            ]

            for file_name in files:
                if count >= max_files:
                    break

                full_path = Path(root, file_name).resolve()
                try:
                    rel_posix = full_path.relative_to(self.workspace_root).as_posix()
                except ValueError:
                    continue

                if self.is_ignored(rel_posix):
                    continue

                # Check security guard
                if not self.guard.is_safe_path(full_path, for_writing=False):
                    continue

                meta = self._inspect_file(full_path, rel_posix)
                indexed[rel_posix] = meta
                count += 1

                # Extract code symbols for recognized code files
                if not meta.is_binary and meta.size_bytes < 500_000:
                    file_symbols = self._extract_symbols(full_path, rel_posix, meta.language)
                    symbols.extend(file_symbols)

        self.files_cache = indexed
        self.symbols_cache = symbols
        return indexed

    def _inspect_file(self, full_path: Path, rel_path: str) -> FileMetadata:
        stat = full_path.stat()
        ext = full_path.suffix.lower()
        language = self.LANGUAGE_EXTENSIONS.get(ext, "text")

        is_binary = False
        line_count = 0

        # Fast binary detection & line count
        try:
            with open(full_path, "rb") as f:
                chunk = f.read(1024)
                if b"\x00" in chunk:
                    is_binary = True
                else:
                    f.seek(0)
                    line_count = sum(1 for _ in f)
        except Exception:
            is_binary = True

        return FileMetadata(
            path=str(full_path),
            relative_path=rel_path,
            size_bytes=stat.st_size,
            line_count=line_count,
            language=language,
            modified_time=stat.st_mtime,
            is_binary=is_binary,
        )

    def _extract_symbols(
        self, full_path: Path, rel_path: str, language: str
    ) -> List[SymbolDefinition]:
        lang_key = "typescript" if "typescript" in language or "javascript" in language else language
        patterns = self.SYMBOL_PATTERNS.get(lang_key, [])
        if not patterns:
            return []

        symbols: List[SymbolDefinition] = []
        try:
            with open(full_path, "r", encoding="utf-8", errors="ignore") as f:
                for line_idx, line in enumerate(f, start=1):
                    stripped = line.strip()
                    for pattern, kind in patterns:
                        m = re.match(pattern, stripped)
                        if m:
                            symbol_name = m.group(1)
                            symbols.append(
                                SymbolDefinition(
                                    name=symbol_name,
                                    kind=kind,
                                    line_number=line_idx,
                                    signature=stripped[:120],
                                    file_path=rel_path,
                                )
                            )
                            break
        except Exception:
            pass

        return symbols

    def find_symbols(self, query: str) -> List[SymbolDefinition]:
        """Finds symbols matching query substring (case-insensitive)."""
        lower = query.lower()
        return [s for s in self.symbols_cache if lower in s.name.lower()]
