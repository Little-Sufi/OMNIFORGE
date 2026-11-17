"""
OMNIFORGE Terminal Execution Engine - Async subprocess sandbox with Three-Tier Security Guard.
"""

from __future__ import annotations

import asyncio
import os
import sys
import time
from pathlib import Path
from typing import Dict, List, Optional
from ..security.command_classifier import CommandRiskClassifier
from ..security.filesystem_guard import FilesystemGuard
from ..security.permissions import PermissionDeniedError, PermissionManager
from ..types import CommandExecutionResult, CommandRiskTier


class TerminalExecutor:
    """
    Executes shell commands within workspace boundaries.
    Applies real-time security classification, timeout limits, and approval gating.
    """

    def __init__(
        self,
        workspace_root: Path | str,
        guard: Optional[FilesystemGuard] = None,
        classifier: Optional[CommandRiskClassifier] = None,
        permission_manager: Optional[PermissionManager] = None,
        default_timeout_seconds: int = 120,
    ):
        self.workspace_root = Path(workspace_root).resolve()
        self.guard = guard or FilesystemGuard(self.workspace_root)
        self.classifier = classifier or CommandRiskClassifier()
        self.permissions = permission_manager or PermissionManager()
        self.default_timeout = default_timeout_seconds

    async def execute_command(
        self,
        command_line: str,
        cwd: Optional[Path | str] = None,
        timeout_seconds: Optional[int] = None,
        env_vars: Optional[Dict[str, str]] = None,
        approval_token: Optional[str] = None,
    ) -> CommandExecutionResult:
        """
        Executes a shell command inside the workspace directory.
        """
        cleaned_cmd = command_line.strip()
        if not cleaned_cmd:
            return CommandExecutionResult(
                command=command_line,
                exit_code=0,
                stdout="",
                stderr="",
                execution_time_ms=0,
                risk_tier=CommandRiskTier.GREEN,
            )

        # 1. Enforce Working Directory Containment
        exec_cwd = self.workspace_root
        if cwd:
            exec_cwd = self.guard.validate_path(cwd, for_writing=False)

        # 2. Classify Command Risk
        risk_tier, rationale = self.classifier.classify(cleaned_cmd)

        # 3. Check Permissions
        if approval_token and approval_token in self.permissions.approved_requests:
            req = self.permissions.approved_requests[approval_token]
        else:
            req = self.permissions.request_authorization(
                action_type="terminal_command",
                target=cleaned_cmd,
                description=f"Terminal command: {cleaned_cmd} ({rationale})",
                risk_tier=risk_tier,
            )

        self.permissions.check_authorized(req)

        # 4. Prepare Environment
        run_env = os.environ.copy()
        if env_vars:
            run_env.update(env_vars)

        # 5. Execute Async Subprocess
        start_time = time.time()
        timeout = timeout_seconds or self.default_timeout

        try:
            # On Windows, use cmd or powershell depending on requirements
            if sys.platform == "win32":
                proc = await asyncio.create_subprocess_shell(
                    cleaned_cmd,
                    cwd=str(exec_cwd),
                    env=run_env,
                    stdout=asyncio.subprocess.PIPE,
                    stderr=asyncio.subprocess.PIPE,
                )
            else:
                proc = await asyncio.create_subprocess_shell(
                    cleaned_cmd,
                    cwd=str(exec_cwd),
                    env=run_env,
                    stdout=asyncio.subprocess.PIPE,
                    stderr=asyncio.subprocess.PIPE,
                )

            stdout_bytes, stderr_bytes = await asyncio.wait_for(
                proc.communicate(), timeout=timeout
            )
            exit_code = proc.returncode or 0
            timed_out = False

        except asyncio.TimeoutError:
            try:
                proc.kill()
            except Exception:
                pass
            stdout_bytes, stderr_bytes = b"", b"Execution timed out."
            exit_code = -1
            timed_out = True

        duration_ms = int((time.time() - start_time) * 1000)

        stdout_str = stdout_bytes.decode("utf-8", errors="replace")
        stderr_str = stderr_bytes.decode("utf-8", errors="replace")

        return CommandExecutionResult(
            command=cleaned_cmd,
            exit_code=exit_code,
            stdout=stdout_str,
            stderr=stderr_str,
            execution_time_ms=duration_ms,
            risk_tier=risk_tier,
            timed_out=timed_out,
        )
