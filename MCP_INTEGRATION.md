# OMNIFORGE — Model Context Protocol (MCP) Integration Guide

OMNIFORGE features native, first-class support for the **Model Context Protocol (MCP)**, the open standard established by Anthropic for exposing external tools, databases, and context to AI models.

---

## 1. Overview & Architectural Role

Through the MCP subsystem (`packages/connectors/omniforge_connectors/mcp`), OMNIFORGE acts as an enterprise-grade **MCP Client Host**:

- **Dynamic Tool Discovery:** Connects to any compliant MCP server, enumerates available tools and JSON schemas, and dynamically presents them to the 12 specialized agents.
- **Protocol Normalization:** Translates agent tool calls into standardized MCP JSON-RPC requests, parses responses, and injects observations into agent context.
- **Granular Permission Governance:** Enforces user-defined security policies per server and per tool (Auto-Approve, Require Confirmation, Blocked).
- **Transport Agnostic:** Native support for `stdio`, `sse`, and `websocket` transports.

```mermaid
flowchart LR
    Agent["OMNIFORGE Agent (e.g. Backend Dev)"] --> MCPHost["OMNIFORGE MCP Subsystem"]
    MCPHost --> Policy{"Permission Policy Check"}
    Policy -- Approved --> Router["Transport Multiplexer"]
    Policy -- Requires Confirmation --> Prompt["User UI Approval Prompt"]
    
    Router --> T1["stdio (Subprocess via npx/python)"]
    Router --> T2["sse (Remote HTTP Server-Sent Events)"]
    Router --> T3["websocket (Bidirectional Socket)"]

    T1 --> S1["GitHub / Filesystem / DB Server"]
    T2 --> S2["Remote Cloud / Enterprise Server"]
    T3 --> S3["Internal Microservice Server"]
```

---

## 2. Configuration & Server Management

MCP servers can be configured via the OMNIFORGE UI or by creating an `mcp_servers.json` configuration file in the project's `.omniforge/` folder:

```json
{
  "mcpServers": {
    "github": {
      "command": "npx",
      "args": ["-y", "@modelcontextprotocol/server-github"],
      "env": {
        "GITHUB_PERSONAL_ACCESS_TOKEN": "ghp_yourTokenHere"
      },
      "transport": "stdio",
      "permission_policy": "confirm_tier3"
    },
    "postgres": {
      "command": "npx",
      "args": ["-y", "@modelcontextprotocol/server-postgres", "postgresql://localhost/mydb"],
      "transport": "stdio",
      "permission_policy": "require_confirmation"
    },
    "enterprise-knowledge": {
      "url": "https://mcp.internal.company.com/sse",
      "transport": "sse",
      "headers": {
        "Authorization": "Bearer sse_token_here"
      },
      "permission_policy": "auto_approve"
    }
  }
}
```

---

## 3. Supported MCP Transports

### 3.1 `stdio` (Standard Input / Output Subprocesses)
The default transport for local developer tooling. OMNIFORGE spawns the binary or command-line process as a managed child process and communicates via JSON-RPC 2.0 over standard I/O pipes.
- Supports automatic restarts if the process terminates unexpectedly.
- Environment variables are isolated and scrubbed of platform master keys.

### 3.2 `sse` (Server-Sent Events)
Used for remote, cloud-hosted, or containerized MCP servers.
- Client initiates an HTTP connection to the remote endpoint.
- Server streams responses via `text/event-stream`.
- Outgoing agent commands are posted via standard HTTP POST to the negotiated session endpoint.

### 3.3 `websocket`
Used for high-throughput, low-latency internal network services.
- Persistent full-duplex TCP socket.
- Supports heartbeat pings and automatic reconnection with exponential backoff.

---

## 4. Popular MCP Server Integration Recipes

### 4.1 GitHub Integration
Enables agents to inspect repositories, read issues, manage pull requests, and browse commit histories.
```bash
# Configuration snippet:
"github": {
  "command": "npx",
  "args": ["-y", "@modelcontextprotocol/server-github"],
  "env": {
    "GITHUB_PERSONAL_ACCESS_TOKEN": "ghp_..."
  }
}
```
**Exposed Agent Tools:** `search_repositories`, `get_file_contents`, `create_pull_request`, `list_issues`, `create_issue`.

### 4.2 PostgreSQL Database Inspection
Enables Database Engineers and Backend Developers to introspect schemas, verify indexes, and run read-only test queries.
```bash
# Configuration snippet:
"postgres": {
  "command": "npx",
  "args": ["-y", "@modelcontextprotocol/server-postgres", "postgresql://user:password@localhost:5432/mydb"]
}
```
**Exposed Agent Tools:** `query`, `list_tables`, `describe_table`.

### 4.3 Brave Web Search
Allows the Research Agent to search the live web for technical documentation, error resolutions, and API changes.
```bash
# Configuration snippet:
"brave-search": {
  "command": "npx",
  "args": ["-y", "@modelcontextprotocol/server-brave-search"],
  "env": {
    "BRAVE_API_KEY": "BSA_..."
  }
}
```
**Exposed Agent Tools:** `brave_web_search`, `brave_local_search`.

---

## 5. Security & Permission Policies

To prevent accidental data exposure or unauthorized external mutations, OMNIFORGE enforces strict permission policies:

1. **`auto_approve`:** Safe read-only tools (e.g. `get_file_contents`, `list_tables`) execute without pausing the agent.
2. **`confirm_tier3` (Default):** Read operations are auto-approved; modifying operations (e.g. `create_pull_request`, `execute_sql_mutation`) trigger a UI approval dialog.
3. **`require_confirmation`:** Every invocation of any tool from this server requires explicit human-in-the-loop authorization.
4. **`blocked`:** The server is disabled and its tools are hidden from agent system prompts.

---

## 6. Programmatic MCP Usage in Python SDK

You can also interact with MCP servers directly via the OMNIFORGE Python SDK:

```python
import asyncio
from omniforge_connectors.mcp import MCPEngine, MCPTransport

async def main():
    engine = MCPEngine()
    
    # Connect to a server
    client = await engine.connect_stdio(
        server_id="filesystem",
        command="npx",
        args=["-y", "@modelcontextprotocol/server-filesystem", "d:/OMNIFORGE Project"],
    )
    
    # List tools
    tools = await client.list_tools()
    print(f"Discovered {len(tools)} tools.")
    
    # Call a tool
    result = await client.call_tool(
        name="list_directory",
        arguments={"path": "."},
    )
    print("Files:", result.content)

if __name__ == "__main__":
    asyncio.run(main())
```

---

## 7. Troubleshooting MCP Servers

- **Server Handshake Timeout:** If an MCP server fails to respond within 10 seconds, verify that Node.js / `npx` is present in your system `PATH` and that dependencies can be downloaded.
- **Authentication Failures:** Ensure API keys (e.g., `GITHUB_PERSONAL_ACCESS_TOKEN`, `BRAVE_API_KEY`) have correct read/write permissions.
- **Port Conflicts (SSE/WebSocket):** If connecting to a local remote server, ensure the port is not blocked by a firewall or already bound by another process.
