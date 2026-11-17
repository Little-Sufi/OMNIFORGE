"""
OMNIFORGE Git Operations Engine - Status, diff, commit, and branch management.
"""

from __future__ import annotations

from pathlib import Path
from typing import Dict, List, Optional
from ..terminal.executor import TerminalExecutor
from ..types import CommandExecutionResult


class GitClient:
    """
    Interfaces with the Git CLI inside the workspace repository.
    """

    def __init__(self, workspace_root: Path | str, executor: Optional[TerminalExecutor] = None):
        self.workspace_root = Path(workspace_root).resolve()
        self.executor = executor or TerminalExecutor(self.workspace_root)

    async def get_status(self) -> Dict[str, Any]:
        """Runs `git status --porcelain=v1 -b` and parses working tree state."""
        res = await self.executor.execute_command("git status --porcelain=v1 -b")
        if res.exit_code != 0:
            return {
                "is_git_repo": False,
                "branch": None,
                "uncommitted_files": [],
                "staged_files": [],
            }

        lines = res.stdout.splitlines()
        branch = "unknown"
        uncommitted: List[str] = []
        staged: List[str] = []

        for line in lines:
            if line.startswith("## "):
                branch = line[3:].split("...")[0].strip()
            elif len(line) >= 3:
                x = line[0]
                y = line[1]
                path = line[3:].strip()
                if x in {"M", "A", "D", "R"}:
                    staged.append(path)
                if y in {"M", "D", "?"}:
                    uncommitted.append(path)

        return {
            "is_git_repo": True,
            "branch": branch,
            "uncommitted_files": uncommitted,
            "staged_files": staged,
            "is_clean": len(uncommitted) == 0 and len(staged) == 0,
        }

    async def get_diff(self, cached: bool = False, file_path: Optional[str] = None) -> str:
        """Generates unified git diff."""
        cmd = "git diff"
        if cached:
            cmd += " --cached"
        if file_path:
            cmd += f" -- {file_path}"

        res = await self.executor.execute_command(cmd)
        return res.stdout

    async def stage_files(self, files: Optional[List[str]] = None) -> CommandExecutionResult:
        """Stages files for commit."""
        target = " ".join(files) if files else "."
        return await self.executor.execute_command(f"git add {target}")

    async def create_commit(self, message: str) -> CommandExecutionResult:
        """Creates a git commit."""
        # Sanitize message
        safe_msg = message.replace('"', '\\"')
        return await self.executor.execute_command(f'git commit -m "{safe_msg}"')
