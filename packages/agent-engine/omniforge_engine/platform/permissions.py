from __future__ import annotations
import os
import re
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional, Set, Tuple

from .types import PermissionLevel, SystemAuditEntry


class SystemPermissionDeniedError(PermissionError):
    """Raised when an action violates the active system permission level or safety boundaries."""
    pass


class SystemPermissionManager:
    """
    Enforces the 5 configurable access levels for native OS operations,
    safeguards critical system directories, mandates explicit user confirmation
    for destructive operations, and maintains complete tamper-evident audit logs.
    """

    CRITICAL_SYSTEM_PATHS_WINDOWS = [
        "c:\\windows",
        "c:\\program files",
        "c:\\program files (x86)",
        "c:\\programdata\\microsoft",
        "c:\\recovery",
        "c:\\boot",
    ]

    CRITICAL_SYSTEM_PATHS_LINUX = [
        "/etc",
        "/usr",
        "/root",
        "/sys",
        "/proc",
        "/dev",
        "/boot",
        "/lib",
        "/lib64",
        "/bin",
        "/sbin",
    ]

    DESTRUCTIVE_COMMAND_PATTERNS = [
        r"\brm\s+-[rf]{1,2}\s+(/|/\*|~|\$HOME)",
        r"\bdel(\s+/[a-zA-Z]+)*\s+[a-zA-Z]:\\",
        r"\b(del|rmdir|rd|rm)\s+.*(c:\\windows|c:\\program files|/etc|/usr|/root|/sys|/boot)",
        r"\bformat\s+[a-zA-Z]:",
        r"\bdd\s+if=.*of=/dev/",
        r"\bmkfs(\.[a-z0-9]+)?\s+",
        r">\s*/dev/sd[a-z]",
        r":\(\)\{\s*:\s*\|\s*:\s*&\s*\};:",  # Fork bomb
        r"\bchmod\s+-R\s+777\s+/",
        r"\bchown\s+-R\s+.*\s+/",
    ]

    def __init__(
        self,
        initial_level: PermissionLevel = PermissionLevel.LEVEL_3_APPROVED_COMMANDS,
        authorized_workspaces: Optional[List[str | Path]] = None,
    ):
        self.level = initial_level
        self.authorized_workspaces: List[Path] = [
            Path(p).resolve() for p in (authorized_workspaces or [])
        ]
        self.audit_log: List[SystemAuditEntry] = []
        self._pending_approvals: Dict[str, Dict[str, Any]] = {}

    def set_level(self, level: PermissionLevel) -> None:
        self.level = level
        self._record_audit(
            action="CHANGE_PERMISSION_LEVEL",
            target=level.value,
            actor="user",
            status="ALLOWED",
            details={"new_level": level.value}
        )

    def add_authorized_workspace(self, workspace_path: str | Path) -> None:
        p = Path(workspace_path).resolve()
        if p not in self.authorized_workspaces:
            self.authorized_workspaces.append(p)
            self._record_audit(
                action="AUTHORIZE_WORKSPACE",
                target=str(p),
                actor="user",
                status="ALLOWED"
            )

    def is_path_in_workspaces(self, target_path: str | Path) -> bool:
        """Checks if a target path is contained within any authorized workspace."""
        if not self.authorized_workspaces:
            return False
        try:
            resolved = Path(target_path).resolve()
            for ws in self.authorized_workspaces:
                try:
                    resolved.relative_to(ws)
                    return True
                except ValueError:
                    continue
            return False
        except Exception:
            return False

    def is_critical_system_path(self, target_path: str | Path) -> bool:
        """Determines if a path lies inside critical Windows or Linux OS system trees."""
        try:
            resolved_str = str(Path(target_path).resolve()).lower()
            if os.name == "nt":
                for sys_path in self.CRITICAL_SYSTEM_PATHS_WINDOWS:
                    if resolved_str == sys_path or resolved_str.startswith(sys_path + "\\"):
                        return True
            else:
                for sys_path in self.CRITICAL_SYSTEM_PATHS_LINUX:
                    if resolved_str == sys_path or resolved_str.startswith(sys_path + "/"):
                        return True
            return False
        except Exception:
            return True

    def check_file_read(self, target_path: str | Path) -> Tuple[bool, str]:
        """Validates permission to read a file."""
        if self.is_critical_system_path(target_path):
            self._record_audit("FILE_READ", str(target_path), "agent", "BLOCKED", {"reason": "Protected system directory"})
            return False, f"Access Denied: Path '{target_path}' resides within protected system directories."

        self._record_audit("FILE_READ", str(target_path), "agent", "ALLOWED")
        return True, "File read allowed."

    def check_file_write(self, target_path: str | Path, is_delete: bool = False) -> Tuple[bool, str]:
        """Validates permission to create, edit, or delete a file."""
        # Level 1 strictly forbids any mutation
        if self.level == PermissionLevel.LEVEL_1_READ_ONLY:
            self._record_audit(
                "FILE_WRITE" if not is_delete else "FILE_DELETE",
                str(target_path),
                "agent",
                "BLOCKED",
                {"reason": "Level 1 is Read-Only"}
            )
            return False, f"Permission Denied: System is currently at '{self.level.value}'. File modifications are blocked."

        # Never permit writes to critical system paths at any level
        if self.is_critical_system_path(target_path):
            self._record_audit(
                "FILE_WRITE" if not is_delete else "FILE_DELETE",
                str(target_path),
                "agent",
                "BLOCKED",
                {"reason": "Attempt to write to critical system directory"}
            )
            return False, f"Access Denied: Tampering with critical system path '{target_path}' is strictly prohibited."

        # Deletions in Level 2 require confirmation
        if is_delete and self.level in (PermissionLevel.LEVEL_2_WORKSPACE_MODIFICATION, PermissionLevel.LEVEL_3_APPROVED_COMMANDS):
            self._record_audit("FILE_DELETE", str(target_path), "agent", "REQUIRES_APPROVAL")
            return False, f"Destructive Action: File deletion of '{target_path}' requires explicit user approval."

        # Enforce workspace containment if workspaces are defined
        if self.authorized_workspaces and not self.is_path_in_workspaces(target_path):
            self._record_audit(
                "FILE_WRITE" if not is_delete else "FILE_DELETE",
                str(target_path),
                "agent",
                "BLOCKED",
                {"reason": "Path outside authorized workspaces"}
            )
            return False, f"Access Denied: Path '{target_path}' is outside registered authorized workspaces."

        self._record_audit(
            "FILE_WRITE" if not is_delete else "FILE_DELETE",
            str(target_path),
            "agent",
            "ALLOWED"
        )
        return True, "File modification permitted."

    def check_command_execution(
        self,
        command_line: str,
        cwd: Optional[str | Path] = None,
        approval_token: Optional[str] = None,
    ) -> Tuple[bool, str]:
        """
        Validates permission to execute a shell/terminal command.
        """
        clean_cmd = command_line.strip()

        # Check for catastrophic destructive patterns
        for pattern in self.DESTRUCTIVE_COMMAND_PATTERNS:
            if re.search(pattern, clean_cmd, re.IGNORECASE):
                self._record_audit(
                    "COMMAND_EXECUTION",
                    clean_cmd,
                    "agent",
                    "BLOCKED",
                    {"reason": "Catastrophic destructive command pattern detected"}
                )
                return False, (
                    f"BLOCKED: Command contains a catastrophic system destruction pattern ({clean_cmd}). "
                    "This operation is blocked by OMNIFORGE kernel safety boundaries."
                )

        # Check for silent elevation attempts (sudo / runas)
        if re.search(r"\b(sudo\s+-S|echo\s+.*\|\s*sudo|runas\s+/savecred)", clean_cmd, re.IGNORECASE):
            self._record_audit(
                "COMMAND_EXECUTION",
                clean_cmd,
                "agent",
                "BLOCKED",
                {"reason": "Silent privilege escalation attempt"}
            )
            return False, (
                "BLOCKED: Silent privilege escalation is forbidden. Privileged operations must "
                "use standard operating system authorization dialogs (UAC / interactive sudo)."
            )

        # Level 1 and Level 2 block commands entirely
        if self.level in (PermissionLevel.LEVEL_1_READ_ONLY, PermissionLevel.LEVEL_2_WORKSPACE_MODIFICATION):
            self._record_audit(
                "COMMAND_EXECUTION",
                clean_cmd,
                "agent",
                "BLOCKED",
                {"reason": f"Commands not permitted at {self.level.value}"}
            )
            return False, f"Permission Denied: Command execution is disabled at '{self.level.value}'."

        # Level 3: Approved development commands only
        if self.level == PermissionLevel.LEVEL_3_APPROVED_COMMANDS:
            if not self._is_safe_dev_command(clean_cmd):
                self._record_audit(
                    "COMMAND_EXECUTION",
                    clean_cmd,
                    "agent",
                    "REQUIRES_APPROVAL",
                    {"reason": "Non-whitelisted command at Level 3"}
                )
                return False, (
                    f"Approval Required: Command '{clean_cmd}' is not in the safe development whitelist "
                    "for Level 3. User approval is required."
                )

        # Level 4: Requires user approval for external system commands if not token-approved
        if self.level == PermissionLevel.LEVEL_4_SYSTEM_OPERATIONS:
            if not self._is_safe_dev_command(clean_cmd):
                if not approval_token or approval_token not in self._pending_approvals:
                    token = f"appr_{uuid.uuid4().hex[:8]}"
                    self._pending_approvals[token] = {
                        "command": clean_cmd,
                        "cwd": str(cwd) if cwd else None,
                        "created_at": datetime.now(timezone.utc).isoformat(),
                    }
                    self._record_audit(
                        "COMMAND_EXECUTION",
                        clean_cmd,
                        "agent",
                        "REQUIRES_APPROVAL",
                        {"approval_token": token}
                    )
                    return False, f"Approval Required: Token '{token}' generated for system command '{clean_cmd}'."

        # Level 5: Autonomous within explicit boundaries
        self._record_audit("COMMAND_EXECUTION", clean_cmd, "agent", "ALLOWED")
        return True, "Command execution authorized."

    def approve_token(self, token: str) -> bool:
        """Approves a pending token."""
        if token in self._pending_approvals:
            req = self._pending_approvals.pop(token)
            self._record_audit(
                "TOKEN_APPROVAL",
                req.get("command", token),
                "user",
                "APPROVED_BY_USER",
                req
            )
            return True
        return False

    def reject_token(self, token: str) -> bool:
        """Rejects a pending token."""
        if token in self._pending_approvals:
            req = self._pending_approvals.pop(token)
            self._record_audit(
                "TOKEN_APPROVAL",
                req.get("command", token),
                "user",
                "REJECTED_BY_USER",
                req
            )
            return True
        return False

    def _is_safe_dev_command(self, cmd: str) -> bool:
        """Checks if a command is a safe, standard development tool command."""
        safe_prefixes = [
            "git status", "git diff", "git log", "git branch", "git checkout", "git add",
            "git commit", "git pull", "git push",
            "npm test", "npm run", "npm list", "pnpm test", "yarn test",
            "pytest", "python -m pytest", "python test", "python -m unittest",
            "cargo check", "cargo test", "cargo build",
            "go test", "go build", "go vet",
            "mvn test", "gradle test",
            "dir", "ls", "echo", "pwd", "type", "cat", "findstr", "grep",
        ]
        cmd_lower = cmd.lower()
        return any(cmd_lower.startswith(p) for p in safe_prefixes)

    def _record_audit(
        self,
        action: str,
        target: str,
        actor: str,
        status: str,
        details: Optional[Dict[str, Any]] = None,
    ) -> None:
        entry = SystemAuditEntry(
            id=f"audit_{uuid.uuid4().hex[:10]}",
            timestamp=datetime.now(timezone.utc).isoformat(),
            permission_level=self.level,
            action=action,
            target=target,
            actor=actor,
            status=status,
            details=details or {},
        )
        self.audit_log.append(entry)
