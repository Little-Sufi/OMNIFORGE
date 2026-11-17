"""
OMNIFORGE Universal Connector SDK - Base Connector Specification.
"""

from __future__ import annotations
from abc import ABC, abstractmethod
import time
from typing import Any, Dict, List, Optional

from .auth import AuthConfig
from .exceptions import OperationNotFoundError, PermissionDeniedError
from .manifest import ConnectorManifest
from .operations import ConnectorOperation, OperationResult
from .permissions import PermissionPolicy, PermissionScope


class BaseConnector(ABC):
    """
    Abstract Universal Connector.
    Each connector encapsulates a Manifest, Configuration, Auth, Operations,
    Permissions, Documentation, and Connection Testing.
    """

    def __init__(
        self,
        auth_config: Optional[AuthConfig] = None,
        permission_policy: Optional[PermissionPolicy] = None,
        base_url: Optional[str] = None,
        custom_config: Optional[Dict[str, Any]] = None,
    ):
        self.auth_config = auth_config or AuthConfig()
        self.permission_policy = permission_policy or PermissionPolicy()
        self.custom_config = custom_config or {}
        self.base_url = base_url or self.manifest.default_base_url or ""

    @property
    @abstractmethod
    def manifest(self) -> ConnectorManifest:
        """Returns the connector's static manifest."""
        pass

    @abstractmethod
    def list_operations(self) -> List[ConnectorOperation]:
        """Returns all operations supported by this connector."""
        pass

    def get_operation(self, operation_id: str) -> Optional[ConnectorOperation]:
        for op in self.list_operations():
            if op.id == operation_id:
                return op
        return None

    @abstractmethod
    async def test_connection(self) -> OperationResult:
        """Executes a live health check / ping against the upstream endpoint."""
        pass

    async def execute(self, operation_id: str, params: Optional[Dict[str, Any]] = None) -> OperationResult:
        """
        Executes an operation with permission validation, timing, and error handling.
        """
        params = params or {}
        op = self.get_operation(operation_id)
        if not op:
            raise OperationNotFoundError(operation_id, self.manifest.id)

        # Enforce permissions
        if not self.permission_policy.can_perform(op.required_scope):
            raise PermissionDeniedError(
                f"Connector '{self.manifest.id}' lacks scope '{op.required_scope.value}' for operation '{operation_id}'",
                connector_id=self.manifest.id,
                required_scope=op.required_scope.value,
            )

        start_time = time.time()
        try:
            result_data = await self._execute_operation_impl(operation_id, params)
            elapsed_ms = (time.time() - start_time) * 1000
            return OperationResult(
                success=True,
                data=result_data,
                status_code=200,
                latency_ms=round(elapsed_ms, 2),
            )
        except Exception as e:
            elapsed_ms = (time.time() - start_time) * 1000
            status = getattr(e, "status_code", 500)
            return OperationResult(
                success=False,
                error=str(e),
                status_code=status,
                latency_ms=round(elapsed_ms, 2),
            )

    @abstractmethod
    async def _execute_operation_impl(self, operation_id: str, params: Dict[str, Any]) -> Any:
        """Internal operation implementation dispatched by child classes."""
        pass

    def get_documentation(self) -> str:
        """Returns markdown documentation for this connector and its operations."""
        m = self.manifest
        lines = [
            f"# {m.name} Connector (`{m.id}`)",
            f"**Version:** {m.version} | **Category:** {m.category.value} | **Author:** {m.author}",
            "",
            m.description,
            "",
            "## Supported Protocols",
            ", ".join(f"`{p.value}`" for p in m.supported_protocols),
            "",
            "## Available Operations",
        ]

        for op in self.list_operations():
            lines.append(f"### `{op.id}` - {op.name}")
            lines.append(f"*{op.description}* (Scope: `{op.required_scope.value}`)")
            if op.parameters:
                lines.append("| Parameter | Type | Required | Description |")
                lines.append("| :--- | :--- | :--- | :--- |")
                for p in op.parameters:
                    lines.append(f"| `{p.name}` | {p.param_type} | {'Yes' if p.required else 'No'} | {p.description} |")
            lines.append("")

        return "\n".join(lines)
