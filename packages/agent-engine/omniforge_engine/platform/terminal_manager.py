from __future__ import annotations
import asyncio
import os
import sys
import uuid
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, AsyncGenerator, Dict, List, Optional, Tuple

from .adapter import OperatingSystemIntegrationEngine
from .permissions import SystemPermissionManager
from .types import ProcessInfo, ShellProfile


@dataclass
class TerminalTab:
    id: str
    title: str
    shell_id: str
    cwd: str
    env_vars: Dict[str, str] = field(default_factory=dict)
    history: List[str] = field(default_factory=list)
    active_pid: Optional[int] = None
    is_running: bool = False
    created_at: float = field(default_factory=time.time)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "title": self.title,
            "shell_id": self.shell_id,
            "cwd": self.cwd,
            "env_vars": self.env_vars,
            "history": self.history,
            "active_pid": self.active_pid,
            "is_running": self.is_running,
            "created_at": self.created_at,
        }


class NativeTerminalManager:
    """
    Manages multi-tab native terminal sessions, shell profiles (PowerShell, CMD, WSL, Bash, Zsh, Fish),
    command streaming, process monitoring, background jobs, cancellation, and history.
    """

    def __init__(
        self,
        engine: Optional[OperatingSystemIntegrationEngine] = None,
        permissions: Optional[SystemPermissionManager] = None,
        default_cwd: Optional[str | Path] = None,
    ):
        self.engine = engine or OperatingSystemIntegrationEngine()
        self.permissions = permissions or SystemPermissionManager()
        self.default_cwd = str(Path(default_cwd or os.getcwd()).resolve())
        self.tabs: Dict[str, TerminalTab] = {}
        self.active_processes: Dict[str, asyncio.subprocess.Process] = {}
        self.background_processes: Dict[str, ProcessInfo] = {}

        # Initialize default tab
        default_shell = self.engine.get_default_shell()
        self.create_tab(shell_id=default_shell.id, title=f"Terminal 1 ({default_shell.name})")

    def create_tab(
        self,
        shell_id: Optional[str] = None,
        cwd: Optional[str] = None,
        env_vars: Optional[Dict[str, str]] = None,
        title: Optional[str] = None,
    ) -> TerminalTab:
        tab_id = f"term-{uuid.uuid4().hex[:6]}"
        available_shells = self.engine.get_available_shells()

        selected_shell = None
        if shell_id:
            selected_shell = next((s for s in available_shells if s.id == shell_id), None)
        if not selected_shell:
            selected_shell = self.engine.get_default_shell()

        tab_title = title or f"Terminal {len(self.tabs) + 1} ({selected_shell.name})"
        exec_cwd = str(Path(cwd).resolve()) if cwd else self.default_cwd

        tab = TerminalTab(
            id=tab_id,
            title=tab_title,
            shell_id=selected_shell.id,
            cwd=exec_cwd,
            env_vars=env_vars or {},
            history=[],
        )
        self.tabs[tab_id] = tab
        return tab

    def close_tab(self, tab_id: str) -> bool:
        if tab_id in self.tabs:
            self.cancel_command(tab_id)
            del self.tabs[tab_id]
            return True
        return False

    def get_tab(self, tab_id: str) -> Optional[TerminalTab]:
        return self.tabs.get(tab_id)

    def list_tabs(self) -> List[TerminalTab]:
        return list(self.tabs.values())

    async def execute_command(
        self,
        tab_id: str,
        command_line: str,
        approval_token: Optional[str] = None,
        timeout_seconds: Optional[int] = None,
    ) -> Tuple[int, str, str]:
        """
        Executes a command within the specified terminal tab's shell and working directory.
        Returns (exit_code, stdout, stderr).
        """
        tab = self.tabs.get(tab_id)
        if not tab:
            return -1, "", f"Terminal tab '{tab_id}' does not exist."

        clean_cmd = command_line.strip()
        if not clean_cmd:
            return 0, "", ""

        # Check permission level
        allowed, perm_msg = self.permissions.check_command_execution(
            clean_cmd,
            cwd=tab.cwd,
            approval_token=approval_token
        )
        if not allowed:
            tab.history.append(f"$ {clean_cmd} [BLOCKED]")
            return -1, "", perm_msg

        tab.history.append(f"$ {clean_cmd}")
        tab.is_running = True

        # Resolve shell profile
        shell = next((s for s in self.engine.get_available_shells() if s.id == tab.shell_id), None)
        if not shell:
            shell = self.engine.get_default_shell()

        run_env = os.environ.copy()
        run_env.update(tab.env_vars)

        try:
            # Build command list for shell execution
            if shell.id in ("pwsh", "powershell"):
                cmd_args = [shell.binary_path, "-NoProfile", "-NonInteractive", "-Command", clean_cmd]
            elif shell.id == "cmd":
                cmd_args = [shell.binary_path, "/c", clean_cmd]
            elif shell.id in ("bash", "zsh", "fish", "sh"):
                cmd_args = [shell.binary_path, "-c", clean_cmd]
            elif shell.id == "wsl":
                cmd_args = [shell.binary_path, "-e", "bash", "-c", clean_cmd]
            else:
                cmd_args = [clean_cmd]

            proc = await asyncio.create_subprocess_exec(
                *cmd_args,
                cwd=tab.cwd,
                env=run_env,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
                creationflags=0
            )

            tab.active_pid = proc.pid
            self.active_processes[tab_id] = proc

            try:
                stdout_b, stderr_b = await asyncio.wait_for(
                    proc.communicate(),
                    timeout=timeout_seconds or 120
                )
                exit_code = proc.returncode or 0
            except asyncio.TimeoutError:
                self.cancel_command(tab_id)
                return -1, "", f"Command timed out after {timeout_seconds or 120} seconds."

            stdout_str = stdout_b.decode("utf-8", errors="replace")
            stderr_str = stderr_b.decode("utf-8", errors="replace")
            return exit_code, stdout_str, stderr_str

        except Exception as e:
            return -1, "", str(e)
        finally:
            tab.is_running = False
            tab.active_pid = None
            self.active_processes.pop(tab_id, None)

    def cancel_command(self, tab_id: str) -> bool:
        """Cancels an active running process in the specified tab."""
        proc = self.active_processes.get(tab_id)
        tab = self.tabs.get(tab_id)
        if not proc:
            return False

        try:
            if sys.platform == "win32":
                subprocess.run(
                    ["taskkill", "/F", "/T", "/PID", str(proc.pid)],
                    capture_output=True,
                    timeout=2.0,
                    creationflags=subprocess.CREATE_NO_WINDOW
                )
            else:
                proc.kill()
            if tab:
                tab.is_running = False
                tab.active_pid = None
            self.active_processes.pop(tab_id, None)
            return True
        except Exception:
            return False
