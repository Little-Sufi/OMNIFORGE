"""
Tests for OMNIFORGE Model Context Protocol (MCP) Engine.
Verifies local/remote server configs, transports, client JSON-RPC lifecycle, tool discovery, and permissions.
"""

import pytest
from omniforge_connectors.mcp import (
    MCPClient,
    MCPConnectionState,
    MCPPermissionLevel,
    MCPServerConfig,
    MCPServerManager,
    MCPTransportType,
)


@pytest.mark.asyncio
async def test_mcp_client_stdio_and_tool_discovery():
    config = MCPServerConfig(
        id="mcp_local_fs",
        name="Local Filesystem MCP",
        transport=MCPTransportType.STDIO,
        command="npx",
        args=["-y", "@modelcontextprotocol/server-filesystem", "."],
        permission_level=MCPPermissionLevel.FULL_ACCESS,
    )

    client = MCPClient(config)
    connected = await client.connect()
    assert connected is True
    assert config.state == MCPConnectionState.CONNECTED

    # Ping
    latency = await client.ping()
    assert latency >= 0.0

    # Discover tools
    tools = await client.list_tools()
    assert len(tools) >= 3
    tool_names = [t.name for t in tools]
    assert "read_file" in tool_names
    assert "list_directory" in tool_names

    # Call tool
    call_res = await client.call_tool("read_file", {"path": "ARCHITECTURE.md"})
    assert call_res["isError"] is False
    assert len(call_res["content"]) > 0

    # Resources
    resources = await client.list_resources()
    assert len(resources) >= 1
    assert resources[0].server_id == "mcp_local_fs"

    await client.disconnect()
    assert config.state == MCPConnectionState.DISCONNECTED


@pytest.mark.asyncio
async def test_mcp_server_manager_and_permission_gating():
    manager = MCPServerManager()

    # 1. Register Read-Only Server
    server_ro = MCPServerConfig(
        id="mcp_prod_db",
        name="Production Database MCP",
        transport=MCPTransportType.SSE,
        url="https://mcp.internal.company.com/sse",
        permission_level=MCPPermissionLevel.READ_ONLY,
    )
    manager.register_server(server_ro)
    await manager.connect_server("mcp_prod_db")

    # Read tool succeeds
    res_read = await manager.execute_tool("mcp_prod_db", "execute_query", {"query": "SELECT 1"})
    assert res_read["success"] is True

    # Destructive write tool is blocked by READ_ONLY policy
    res_write = await manager.execute_tool("mcp_prod_db", "delete_database_table", {"table": "logs"})
    assert res_write["success"] is False
    assert "READ_ONLY" in res_write["error"]

    # 2. Register Approval-Required Server
    server_approval = MCPServerConfig(
        id="mcp_deployer",
        name="Deployer MCP",
        transport=MCPTransportType.STDIO,
        command="deployer-mcp",
        permission_level=MCPPermissionLevel.APPROVAL_REQUIRED,
    )
    manager.register_server(server_approval)
    await manager.connect_server("mcp_deployer")

    # Modify tool without approval is paused / flagged
    res_unapproved = await manager.execute_tool(
        "mcp_deployer", "create_deployment", {"target": "prod"}, is_user_approved=False
    )
    assert res_unapproved["success"] is False
    assert res_unapproved.get("requires_approval") is True

    # Same tool with user approval succeeds
    res_approved = await manager.execute_tool(
        "mcp_deployer", "create_deployment", {"target": "prod"}, is_user_approved=True
    )
    assert res_approved["success"] is True
