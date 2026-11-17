"""
OMNIFORGE Model Context Protocol (MCP) Types and Contracts.
"""

from __future__ import annotations
from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Dict, List, Optional
import datetime


class MCPTransportType(str, Enum):
    STDIO = "stdio"
    SSE = "sse"
    WEBSOCKET = "websocket"


class MCPConnectionState(str, Enum):
    DISCONNECTED = "disconnected"
    CONNECTING = "connecting"
    CONNECTED = "connected"
    ERROR = "error"


class MCPPermissionLevel(str, Enum):
    READ_ONLY = "read_only"
    APPROVAL_REQUIRED = "approval_required"
    FULL_ACCESS = "full_access"


@dataclass
class MCPTool:
    name: str
    description: str
    input_schema: Dict[str, Any]
    server_id: str

    def to_dict(self) -> Dict[str, Any]:
        return {
            "name": self.name,
            "description": self.description,
            "input_schema": self.input_schema,
            "server_id": self.server_id,
        }


@dataclass
class MCPResource:
    uri: str
    name: str
    description: Optional[str] = None
    mime_type: Optional[str] = None
    server_id: str = ""

    def to_dict(self) -> Dict[str, Any]:
        return {
            "uri": self.uri,
            "name": self.name,
            "description": self.description,
            "mime_type": self.mime_type,
            "server_id": self.server_id,
        }


@dataclass
class MCPPrompt:
    name: str
    description: Optional[str] = None
    arguments: List[Dict[str, Any]] = field(default_factory=list)
    server_id: str = ""

    def to_dict(self) -> Dict[str, Any]:
        return {
            "name": self.name,
            "description": self.description,
            "arguments": self.arguments,
            "server_id": self.server_id,
        }


@dataclass
class MCPServerConfig:
    id: str
    name: str
    transport: MCPTransportType
    command: Optional[str] = None
    args: List[str] = field(default_factory=list)
    env: Dict[str, str] = field(default_factory=dict)
    url: Optional[str] = None
    headers: Dict[str, str] = field(default_factory=dict)
    auth_token: Optional[str] = None
    permission_level: MCPPermissionLevel = MCPPermissionLevel.APPROVAL_REQUIRED
    auto_start: bool = True
    state: MCPConnectionState = MCPConnectionState.DISCONNECTED
    last_ping_ms: Optional[float] = None
    last_error: Optional[str] = None

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "name": self.name,
            "transport": self.transport.value,
            "command": self.command,
            "args": self.args,
            "env": self.env,
            "url": self.url,
            "headers": self.headers,
            "auth_token": self.auth_token,
            "permission_level": self.permission_level.value,
            "auto_start": self.auto_start,
            "state": self.state.value,
            "last_ping_ms": self.last_ping_ms,
            "last_error": self.last_error,
        }
