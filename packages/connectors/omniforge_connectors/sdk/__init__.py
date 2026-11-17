"""
OMNIFORGE Universal Connector SDK.
"""

from .manifest import ConnectorCategory, ConnectorManifest, ProtocolType
from .auth import AuthConfig, AuthType
from .permissions import PermissionPolicy, PermissionScope
from .operations import ConnectorOperation, OperationResult, ParameterSchema
from .exceptions import (
    AuthenticationError,
    ConnectionTimeoutError,
    ConnectorError,
    OperationNotFoundError,
    PermissionDeniedError,
    RateLimitError,
)
from .base import BaseConnector

__all__ = [
    "ConnectorCategory",
    "ConnectorManifest",
    "ProtocolType",
    "AuthConfig",
    "AuthType",
    "PermissionPolicy",
    "PermissionScope",
    "ConnectorOperation",
    "OperationResult",
    "ParameterSchema",
    "ConnectorError",
    "AuthenticationError",
    "PermissionDeniedError",
    "OperationNotFoundError",
    "RateLimitError",
    "ConnectionTimeoutError",
    "BaseConnector",
]
