"""
OMNIFORGE Universal Connector SDK & MCP Ecosystem.
"""

from .sdk import (
    AuthConfig,
    AuthType,
    BaseConnector,
    ConnectorCategory,
    ConnectorManifest,
    ConnectorOperation,
    OperationResult,
    ParameterSchema,
    PermissionPolicy,
    PermissionScope,
    ProtocolType,
    AuthenticationError,
    ConnectionTimeoutError,
    ConnectorError,
    OperationNotFoundError,
    PermissionDeniedError,
    RateLimitError,
)
from .mcp import (
    MCPClient,
    MCPConnectionState,
    MCPPermissionLevel,
    MCPPrompt,
    MCPResource,
    MCPServerConfig,
    MCPServerManager,
    MCPTool,
    MCPTransportType,
)
from .registry import ConnectorRegistry

__version__ = "0.1.0"

__all__ = [
    # SDK
    "BaseConnector",
    "ConnectorManifest",
    "ConnectorCategory",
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
    # MCP
    "MCPClient",
    "MCPServerManager",
    "MCPServerConfig",
    "MCPTool",
    "MCPResource",
    "MCPPrompt",
    "MCPTransportType",
    "MCPConnectionState",
    "MCPPermissionLevel",
    # Registry
    "ConnectorRegistry",
]
