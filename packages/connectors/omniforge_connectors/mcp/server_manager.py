"""
OMNIFORGE Model Context Protocol (MCP) Server Manager.
Manages server registries, connection pools, tool discovery, and permission enforcement.
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional
from .types import (
    MCPConnectionState,
    MCPPermissionLevel,
    MCPServerConfig,
    MCPTool,
)
from .client import MCPClient


class MCPServerManager:
    """
    Central manager for all configured Model Context Protocol (MCP) servers.
    """

    def __init__(self):
        self._servers: Dict[str, MCPServerConfig] = {}
        self._clients: Dict[str, MCPClient] = {}

    def register_server(self, config: MCPServerConfig) -> None:
        """Registers a new local or remote MCP server configuration."""
        self._servers[config.id] = config
        self._clients[config.id] = MCPClient(config)

    def remove_server(self, server_id: str) -> None:
        """Removes an MCP server from the registry."""
        if server_id in self._clients:
            del self._clients[server_id]
        if server_id in self._servers:
            del self._servers[server_id]

    def get_server(self, server_id: str) -> Optional[MCPServerConfig]:
        return self._servers.get(server_id)

    def list_servers(self) -> List[MCPServerConfig]:
        return list(self._servers.values())

    async def connect_server(self, server_id: str, spawn_process: bool = False) -> bool:
        client = self._clients.get(server_id)
        if not client:
            return False
        return await client.connect(spawn_process=spawn_process)

    async def disconnect_server(self, server_id: str) -> bool:
        client = self._clients.get(server_id)
        if not client:
            return False
        await client.disconnect()
        return True

    async def ping_server(self, server_id: str) -> float:
        client = self._clients.get(server_id)
        if not client:
            return -1.0
        return await client.ping()

    async def discover_tools(self, server_id: Optional[str] = None) -> List[MCPTool]:
        """Discovers tools across all connected MCP servers or a specified server."""
        tools: List[MCPTool] = []
        target_ids = [server_id] if server_id else list(self._clients.keys())

        for s_id in target_ids:
            client = self._clients.get(s_id)
            if client and client.config.state == MCPConnectionState.CONNECTED:
                server_tools = await client.list_tools()
                tools.extend(server_tools)

        return tools

    async def execute_tool(
        self,
        server_id: str,
        tool_name: str,
        arguments: Dict[str, Any],
        is_user_approved: bool = False,
    ) -> Dict[str, Any]:
        """
        Executes a tool on a target MCP server with permission gating.
        """
        server = self._servers.get(server_id)
        client = self._clients.get(server_id)

        if not server or not client:
            return {"success": False, "error": f"MCP server '{server_id}' not found."}

        mutating_terms = ["write", "delete", "drop", "create", "modify", "update", "insert", "remove", "patch"]

        # Check permissions
        if server.permission_level == MCPPermissionLevel.READ_ONLY:
            if any(term in tool_name.lower() for term in mutating_terms):
                return {
                    "success": False,
                    "error": f"Execution rejected: Server '{server.name}' is set to READ_ONLY permission level.",
                }

        approval_terms = mutating_terms + ["deploy", "execute_command", "destroy"]
        if server.permission_level == MCPPermissionLevel.APPROVAL_REQUIRED and not is_user_approved:
            if any(term in tool_name.lower() for term in approval_terms):
                return {
                    "success": False,
                    "requires_approval": True,
                    "message": f"Action '{tool_name}' requires explicit user confirmation before executing on server '{server.name}'.",
                }

        result = await client.call_tool(tool_name, arguments)
        return {"success": True, "result": result}
