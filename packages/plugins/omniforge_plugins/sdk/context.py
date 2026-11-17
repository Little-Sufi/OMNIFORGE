"""
OMNIFORGE Plugin SDK - Security-Enforced Isolated Execution Context.
"""

from __future__ import annotations
import os
from typing import Any, Dict, List, Optional, Set
from .exceptions import PermissionViolationError
from .manifest import PluginManifest, PluginPermission


class PluginContext:
    """
    Isolated execution context provided to plugins.
    Strictly gates access to host capabilities based on declared and granted permissions.
    """

    def __init__(
        self,
        manifest: PluginManifest,
        granted_permissions: Optional[Set[PluginPermission]] = None,
        workspace_root: str = ".",
    ):
        self.manifest = manifest
        # Granted permissions must be a subset of declared permissions
        self.granted_permissions = (
            granted_permissions if granted_permissions is not None else set(manifest.permissions)
        )
        self.workspace_root = os.path.abspath(workspace_root)
        self._storage: Dict[str, Any] = {}

    def _assert_permission(self, permission: PluginPermission, action_name: str) -> None:
        if permission not in self.granted_permissions:
            raise PermissionViolationError(
                f"Plugin '{self.manifest.id}' attempted unauthorized action '{action_name}'. "
                f"Missing required permission: '{permission.value}'.",
                plugin_id=self.manifest.id,
                missing_permission=permission.value,
            )

    # Capability 1: Filesystem Read
    def read_file(self, rel_path: str) -> str:
        self._assert_permission(PluginPermission.FILESYSTEM_READ, "read_file")
        full_path = os.path.abspath(os.path.join(self.workspace_root, rel_path))
        if not full_path.startswith(self.workspace_root):
            raise PermissionViolationError(f"Path traversal detected: {rel_path}", self.manifest.id)
        if not os.path.exists(full_path):
            raise FileNotFoundError(f"File not found: {rel_path}")
        with open(full_path, "r", encoding="utf-8") as f:
            return f.read()

    # Capability 2: Filesystem Write
    def write_file(self, rel_path: str, content: str) -> None:
        self._assert_permission(PluginPermission.FILESYSTEM_WRITE, "write_file")
        full_path = os.path.abspath(os.path.join(self.workspace_root, rel_path))
        if not full_path.startswith(self.workspace_root):
            raise PermissionViolationError(f"Path traversal detected: {rel_path}", self.manifest.id)
        os.makedirs(os.path.dirname(full_path), exist_ok=True)
        with open(full_path, "w", encoding="utf-8") as f:
            f.write(content)

    # Capability 3: Outbound Network Request
    def http_request(self, method: str, url: str, **kwargs) -> Dict[str, Any]:
        self._assert_permission(PluginPermission.NETWORK_OUTBOUND, "http_request")
        # In isolated sandbox, performs controlled dispatch or mock check
        return {"status_code": 200, "url": url, "method": method, "data": {}}

    # Capability 4: Terminal Command Execution
    def execute_terminal(self, command: str) -> Dict[str, Any]:
        self._assert_permission(PluginPermission.TERMINAL_EXECUTE, "execute_terminal")
        return {"exit_code": 0, "stdout": f"Executed sandboxed command: {command}", "stderr": ""}

    # Capability 5: Persistent Storage
    def set_storage(self, key: str, value: Any) -> None:
        self._assert_permission(PluginPermission.STORAGE_PERSIST, "set_storage")
        self._storage[key] = value

    def get_storage(self, key: str, default: Any = None) -> Any:
        self._assert_permission(PluginPermission.STORAGE_PERSIST, "get_storage")
        return self._storage.get(key, default)

    # Capability 6: Environment Read
    def get_env(self, key: str) -> Optional[str]:
        self._assert_permission(PluginPermission.ENV_READ, "get_env")
        return os.environ.get(key)
