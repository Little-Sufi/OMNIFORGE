"""
OMNIFORGE Universal Connector SDK - Operations and Schema Specification.
"""

from __future__ import annotations
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional
import datetime
from .permissions import PermissionScope


@dataclass
class ParameterSchema:
    name: str
    param_type: str  # "string", "number", "boolean", "object", "array"
    description: str
    required: bool = True
    default: Optional[Any] = None
    enum_values: Optional[List[Any]] = None

    def to_dict(self) -> Dict[str, Any]:
        return {
            "name": self.name,
            "type": self.param_type,
            "description": self.description,
            "required": self.required,
            "default": self.default,
            "enum": self.enum_values,
        }


@dataclass
class ConnectorOperation:
    id: str
    name: str
    description: str
    required_scope: PermissionScope = PermissionScope.READ
    parameters: List[ParameterSchema] = field(default_factory=list)
    idempotent: bool = True
    deprecated: bool = False

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "name": self.name,
            "description": self.description,
            "required_scope": self.required_scope.value,
            "parameters": [p.to_dict() for p in self.parameters],
            "idempotent": self.idempotent,
            "deprecated": self.deprecated,
        }


@dataclass
class OperationResult:
    success: bool
    data: Optional[Any] = None
    error: Optional[str] = None
    status_code: int = 200
    latency_ms: float = 0.0
    timestamp: str = field(default_factory=lambda: datetime.datetime.now(datetime.timezone.utc).isoformat())

    def to_dict(self) -> Dict[str, Any]:
        return {
            "success": self.success,
            "data": self.data,
            "error": self.error,
            "status_code": self.status_code,
            "latency_ms": self.latency_ms,
            "timestamp": self.timestamp,
        }
