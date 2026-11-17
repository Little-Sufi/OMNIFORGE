"""
OMNIFORGE Build Verification Engine - Executes builds and detects compile-time errors.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any, Dict, List, Optional
from ..repo.analyzer import RepoAnalyzer
from ..types import CommandExecutionResult
from .executor import TerminalExecutor


class BuildVerifier:
    """
    Executes project build or type-checking scripts to verify code correctness.
    """

    def __init__(
        self,
        workspace_root: Path | str,
        executor: Optional[TerminalExecutor] = None,
        analyzer: Optional[RepoAnalyzer] = None,
    ):
        self.workspace_root = Path(workspace_root).resolve()
        self.executor = executor or TerminalExecutor(self.workspace_root)
        self.analyzer = analyzer or RepoAnalyzer(self.workspace_root)

    def resolve_build_command(self) -> str:
        """Determines the appropriate build command for the repository."""
        outline = self.analyzer.analyze()

        # Check npm scripts
        if "build" in outline.build_scripts:
            pm = outline.package_manager or "npm"
            return f"{pm} run build"
        if "compile" in outline.build_scripts:
            pm = outline.package_manager or "npm"
            return f"{pm} run compile"

        # Check project type
        if outline.project_type == "rust":
            return "cargo check"
        if outline.project_type == "go":
            return "go build ./..."
        if outline.project_type == "python":
            return "python -m compileall -q ."

        # Fallback TypeScript check if tsconfig.json exists
        if (self.workspace_root / "tsconfig.json").is_file():
            return "npx tsc --noEmit"

        return "echo 'No explicit build script declared.'"

    async def verify_build(
        self, custom_command: Optional[str] = None, timeout_seconds: int = 180
    ) -> Dict[str, Any]:
        """
        Executes build verification and returns success status, logs, and execution metrics.
        """
        cmd = custom_command or self.resolve_build_command()
        result: CommandExecutionResult = await self.executor.execute_command(
            cmd, timeout_seconds=timeout_seconds
        )

        success = (result.exit_code == 0) and not result.timed_out

        return {
            "success": success,
            "command": cmd,
            "exit_code": result.exit_code,
            "execution_time_ms": result.execution_time_ms,
            "stdout": result.stdout,
            "stderr": result.stderr,
            "timed_out": result.timed_out,
        }
