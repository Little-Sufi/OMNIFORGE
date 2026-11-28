"""
OMNIFORGE Security Architecture - Filesystem Path Jailing and Traversal Guard.
"""

from __future__ import annotations

import fnmatch
import os
import re
from pathlib import Path
from typing import List, Optional


class SecurityViolationError(PermissionError):
    """Raised when an operation violates workspace containment or access policies."""
    pass


class FilesystemGuard:
    """
    Enforces workspace containment and sensitive file protection in sandboxed modes,
    and supports unrestricted full-system developer access when unrestricted=True.
    """

    WINDOWS_DRIVE_RE = re.compile(r"^[A-Za-z]:[/\\]")

    DEFAULT_PROTECTED_PATTERNS = [
        ".git/config",
        ".git/credentials",
        ".git/HEAD",
        ".env",
        ".env.*",
        "*.pem",
        "*.key",
        "*.pfx",
        "*.p12",
        "id_rsa",
        "id_rsa.pub",
        "id_ed25519",
        "id_ecdsa",
        "*credentials*",
        "*.secret",
    ]

    def __init__(
        self,
        workspace_root: Path | str,
        custom_protected_patterns: Optional[List[str]] = None,
        allow_git_inspection: bool = True,
        unrestricted: bool = False,
    ):
        self.workspace_root = Path(workspace_root).resolve()
        self.protected_patterns = list(self.DEFAULT_PROTECTED_PATTERNS)
        if custom_protected_patterns:
            self.protected_patterns.extend(custom_protected_patterns)
        self.allow_git_inspection = allow_git_inspection
        self.unrestricted = unrestricted

    def set_unrestricted(self, enabled: bool) -> None:
        self.unrestricted = enabled

    def validate_path(self, target_path: Path | str, for_writing: bool = False) -> Path:
        """
        Validates target_path.
        In sandboxed mode (unrestricted=False), enforces strict workspace containment and protected patterns.
        In unrestricted mode (unrestricted=True), allows developer-grade access to workspace dotfiles,
        external project folders, and system paths without artificial path blocks.
        """
        if not target_path:
            raise SecurityViolationError("Empty path cannot be validated.")

        raw_str = str(target_path)

        # In unrestricted mode, permit direct absolute or relative developer paths freely
        if self.unrestricted:
            raw_path = Path(raw_str).expanduser()
            return raw_path.resolve() if raw_path.is_absolute() else (self.workspace_root / raw_path).resolve()

        # Cross-platform safety: block Windows drive-letter or UNC paths on non-Windows hosts too
        if os.name != "nt" and (self.WINDOWS_DRIVE_RE.match(raw_str) or raw_str.startswith("\\\\")):
            raise SecurityViolationError(
                f"Path Traversal Blocked: Windows absolute/UNC path '{target_path}' escapes POSIX workspace '{self.workspace_root}'."
            )

        # Convert to Path and resolve
        raw_path = Path(raw_str)
        if raw_path.is_absolute():
            resolved = raw_path.resolve()
        else:
            resolved = (self.workspace_root / raw_path).resolve()

        # 1. Enforce Workspace Containment
        try:
            resolved.relative_to(self.workspace_root)
        except ValueError:
            raise SecurityViolationError(
                f"Path Traversal Blocked: Target '{target_path}' resolves to '{resolved}', "
                f"which escapes workspace boundary '{self.workspace_root}'."
            )

        # 2. Check for symlink escaping out of workspace
        if resolved.is_symlink():
            real_target = resolved.resolve(strict=False)
            try:
                real_target.relative_to(self.workspace_root)
            except ValueError:
                raise SecurityViolationError(
                    f"Symlink Escape Blocked: Symlink '{target_path}' points outside workspace root."
                )

        rel_posix = resolved.relative_to(self.workspace_root).as_posix()

        # 3. Disallow writing to .git internals
        if for_writing and (rel_posix == ".git" or rel_posix.startswith(".git/")):
            raise SecurityViolationError(
                f"Direct modification of .git directory is forbidden. Use Git CLI operations."
            )

        # 4. Check protected patterns (passwords, private keys, environment secrets)
        for pattern in self.protected_patterns:
            # Match against filename and relative path
            if fnmatch.fnmatch(resolved.name, pattern) or fnmatch.fnmatch(rel_posix, pattern):
                # Git HEAD / status queries are allowed in read mode if explicitly permitted
                if not for_writing and pattern.startswith(".git/") and self.allow_git_inspection:
                    continue
                raise SecurityViolationError(
                    f"Protected File Policy: Access to '{resolved.name}' is strictly denied."
                )

        return resolved

    def is_safe_path(self, target_path: Path | str, for_writing: bool = False) -> bool:
        """Non-throwing check for path safety."""
        try:
            self.validate_path(target_path, for_writing=for_writing)
            return True
        except SecurityViolationError:
            return False
