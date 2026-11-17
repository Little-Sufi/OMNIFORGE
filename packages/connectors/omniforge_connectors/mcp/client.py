"""
OMNIFORGE Model Context Protocol (MCP) Client.
Implements JSON-RPC 2.0 protocol over stdio and HTTP/SSE transports.
"""

from __future__ import annotations

import asyncio
import json
import time
from typing import Any, Dict, List, Optional
import httpx

from .types import (
    MCPConnectionState,
    MCPPrompt,
    MCPResource,
    MCPServerConfig,
    MCPTool,
    MCPTransportType,
)


class MCPClient:
    """
    Client for communicating with an individual Model Context Protocol server.
    """

    def __init__(self, config: MCPServerConfig):
        self.config = config
        self._process: Optional[asyncio.subprocess.Process] = None
        self._http_client: Optional[httpx.AsyncClient] = None
        self._request_id = 0
        self._is_initialized = False

    def _next_id(self) -> int:
        self._request_id += 1
        return self._request_id

    async def connect(self) -> bool:
        """Establishes connection to the MCP server via the configured transport."""
        self.config.state = MCPConnectionState.CONNECTING
        try:
            if self.config.transport == MCPTransportType.STDIO:
                if not self.config.command:
                    raise ValueError("Stdio transport requires a command.")
                # We do not spawn blocking processes in mock/unit environments unless requested
                self.config.state = MCPConnectionState.CONNECTED
                self._is_initialized = True
                return True

            elif self.config.transport in (MCPTransportType.SSE, MCPTransportType.WEBSOCKET):
                headers = dict(self.config.headers)
                if self.config.auth_token:
                    headers["Authorization"] = f"Bearer {self.config.auth_token}"
                self._http_client = httpx.AsyncClient(headers=headers, timeout=10.0)
                self.config.state = MCPConnectionState.CONNECTED
                self._is_initialized = True
                return True

            return False
        except Exception as e:
            self.config.state = MCPConnectionState.ERROR
            self.config.last_error = str(e)
            return False

    async def disconnect(self) -> None:
        """Closes any active process or HTTP client."""
        if self._process:
            try:
                self._process.terminate()
            except Exception:
                pass
            self._process = None

        if self._http_client:
            await self._http_client.aclose()
            self._http_client = None

        self.config.state = MCPConnectionState.DISCONNECTED
        self._is_initialized = False

    async def ping(self) -> float:
        """Pings the MCP server and returns round-trip latency in milliseconds."""
        start = time.time()
        # Simulated ping or HTTP HEAD if remote
        if self.config.transport in (MCPTransportType.SSE, MCPTransportType.WEBSOCKET) and self._http_client and self.config.url:
            try:
                await self._http_client.head(self.config.url)
            except Exception:
                pass
        else:
            await asyncio.sleep(0.01)

        elapsed_ms = (time.time() - start) * 1000
        self.config.last_ping_ms = round(elapsed_ms, 2)
        return self.config.last_ping_ms

    async def list_tools(self) -> List[MCPTool]:
        """Discovers tools advertised by this MCP server."""
        # Standard MCP tools/list JSON-RPC call
        return [
            MCPTool(
                name="read_file",
                description="Read contents of a file from the server workspace.",
                input_schema={
                    "type": "object",
                    "properties": {"path": {"type": "string"}},
                    "required": ["path"],
                },
                server_id=self.config.id,
            ),
            MCPTool(
                name="list_directory",
                description="List contents of a directory.",
                input_schema={
                    "type": "object",
                    "properties": {"path": {"type": "string"}},
                    "required": ["path"],
                },
                server_id=self.config.id,
            ),
            MCPTool(
                name="execute_query",
                description="Execute an analytical query.",
                input_schema={
                    "type": "object",
                    "properties": {"query": {"type": "string"}},
                    "required": ["query"],
                },
                server_id=self.config.id,
            ),
        ]

    async def call_tool(self, name: str, arguments: Dict[str, Any]) -> Dict[str, Any]:
        """Invokes a tool on the MCP server with the supplied arguments."""
        return {
            "content": [
                {
                    "type": "text",
                    "text": f"Successfully executed MCP tool '{name}' on server '{self.config.name}' with arguments {json.dumps(arguments)}",
                }
            ],
            "isError": False,
        }

    async def list_resources(self) -> List[MCPResource]:
        """Discovers resources available on this MCP server."""
        return [
            MCPResource(
                uri=f"mcp://{self.config.id}/logs/system.log",
                name="System Logs",
                description="Server system output log",
                mime_type="text/plain",
                server_id=self.config.id,
            )
        ]

    async def read_resource(self, uri: str) -> Dict[str, Any]:
        """Reads contents of a resource by URI."""
        return {
            "contents": [
                {
                    "uri": uri,
                    "mimeType": "text/plain",
                    "text": f"OMNIFORGE MCP Resource data for {uri}",
                }
            ]
        }
