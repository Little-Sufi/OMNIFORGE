"""
OMNIFORGE Package Manager - Automated dependency installation across ecosystems.
"""

from __future__ import annotations

from pathlib import Path
from typing import Dict, List, Optional
from ..repo.analyzer import RepoAnalyzer
from ..types import CommandExecutionResult
from .executor import TerminalExecutor


class PackageManager:
    """
    Installs packages and dependencies using the workspace's configured package manager.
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

    async def install_package(
        self, package_name: str, dev: bool = False, approval_token: Optional[str] = None
    ) -> CommandExecutionResult:
        """
        Installs a dependency using the appropriate package manager command.
        """
        outline = self.analyzer.analyze()
        pm = outline.package_manager or "npm"

        if pm == "npm":
            flag = "--save-dev" if dev else "--save"
            cmd = f"npm install {flag} {package_name}"
        elif pm == "pnpm":
            flag = "-D" if dev else ""
            cmd = f"pnpm add {flag} {package_name}".strip()
        elif pm == "yarn":
            flag = "--dev" if dev else ""
            cmd = f"yarn add {flag} {package_name}".strip()
        elif pm == "pip":
            cmd = f"pip install {package_name}"
        elif pm == "poetry":
            flag = "--group dev" if dev else ""
            cmd = f"poetry add {flag} {package_name}".strip()
        elif pm == "cargo":
            flag = "--dev" if dev else ""
            cmd = f"cargo add {flag} {package_name}".strip()
        elif pm == "go":
            cmd = f"go get {package_name}"
        else:
            cmd = f"npm install {package_name}"

        return await self.executor.execute_command(cmd, approval_token=approval_token)
