"""
OMNIFORGE Context Retrieval Engine - Slices repository context to prevent context-window saturation.
"""

from __future__ import annotations

from pathlib import Path
from typing import Dict, List, Optional
from ..types import FileMetadata, SymbolDefinition
from .analyzer import RepoAnalyzer
from .indexer import ProjectIndexer


class ContextRetrievalEngine:
    """
    Synthesizes targeted repository context for the LLM.
    Avoids dumping massive codebases into prompt windows by using signature outlines,
    symbol tables, and sliced file snippets.
    """

    def __init__(
        self,
        workspace_root: Path | str,
        indexer: Optional[ProjectIndexer] = None,
        analyzer: Optional[RepoAnalyzer] = None,
    ):
        self.workspace_root = Path(workspace_root).resolve()
        self.indexer = indexer or ProjectIndexer(self.workspace_root)
        self.analyzer = analyzer or RepoAnalyzer(self.workspace_root)

    def generate_compact_tree(self, max_depth: int = 3) -> str:
        """
        Builds a compact directory tree representation of the project,
        omitting ignored and binary files.
        """
        if not self.indexer.files_cache:
            self.indexer.index_workspace()

        files_by_dir: Dict[str, List[str]] = {}
        for rel_path in sorted(self.indexer.files_cache.keys()):
            parts = Path(rel_path).parts
            if len(parts) <= max_depth + 1:
                parent = str(Path(rel_path).parent).replace("\\", "/")
                files_by_dir.setdefault(parent, []).append(Path(rel_path).name)

        lines: List[str] = [f"📁 {self.workspace_root.name}/"]
        for directory, filenames in sorted(files_by_dir.items()):
            indent = "  " * (directory.count("/") + 1 if directory != "." else 1)
            if directory != ".":
                lines.append(f"{indent}📁 {directory}/")
            for fname in filenames[:20]:  # Cap files per folder
                lines.append(f"{indent}  📄 {fname}")
            if len(filenames) > 20:
                lines.append(f"{indent}  ... ({len(filenames) - 20} more files)")

        return "\n".join(lines[:120])  # Cap tree total lines

    def get_file_outline(self, rel_path: str) -> str:
        """
        Returns high-level signatures (functions, classes, interfaces)
        for a given file without full implementation bodies.
        """
        symbols = [s for s in self.indexer.symbols_cache if s.file_path == rel_path]
        if not symbols:
            return f"# No high-level symbols indexed for {rel_path}"

        lines = [f"# Symbol Signatures for {rel_path}:"]
        for sym in symbols:
            lines.append(f"  Line {sym.line_number:4d} [{sym.kind.upper()}]: {sym.signature}")
        return "\n".join(lines)

    def retrieve_context_for_task(
        self,
        task_prompt: str,
        target_files: Optional[List[str]] = None,
        max_token_budget: int = 4000,
    ) -> Dict[str, str]:
        """
        Extracts high-relevance code context for a task.
        Combines project manifest outline, candidate file outlines, and symbol matches.
        """
        if not self.indexer.files_cache:
            self.indexer.index_workspace()

        context_blocks: Dict[str, str] = {}

        # 1. Project Manifest & Architecture
        outline = self.analyzer.analyze()
        arch_summary = (
            f"Project: {self.workspace_root.name} ({outline.project_type})\n"
            f"Package Manager: {outline.package_manager or 'standard'}\n"
            f"Test Framework: {outline.test_framework or 'none'}\n"
            f"Entry Points: {', '.join(outline.entry_points) or 'none'}\n"
            f"Key Dependencies: {', '.join(outline.manifest_dependencies[:15])}"
        )
        context_blocks["architecture_summary"] = arch_summary

        # 2. Compact Directory Map
        context_blocks["compact_tree"] = self.generate_compact_tree(max_depth=2)

        # 3. Targeted Symbol Lookups based on prompt keywords
        keywords = [w.strip("(),;:.!?\"'") for w in task_prompt.split() if len(w) > 3]
        matched_symbols: List[SymbolDefinition] = []
        for kw in keywords[:10]:
            matched_symbols.extend(self.indexer.find_symbols(kw))

        if matched_symbols:
            # Deduplicate
            seen = set()
            sym_lines = []
            for s in matched_symbols:
                key = (s.file_path, s.line_number)
                if key not in seen:
                    seen.add(key)
                    sym_lines.append(f"• {s.file_path}:{s.line_number} -> {s.signature}")
            context_blocks["relevant_symbols"] = "\n".join(sym_lines[:25])

        # 4. Outlines of specified target files
        if target_files:
            for tf in target_files:
                tf_clean = tf.replace("\\", "/").lstrip("/")
                if tf_clean in self.indexer.files_cache:
                    context_blocks[f"outline_{tf_clean}"] = self.get_file_outline(tf_clean)

        return context_blocks
