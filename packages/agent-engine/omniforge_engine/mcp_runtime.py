"""
OMNIFORGE Real MCP (Model Context Protocol) Runtime Manager.
Persists servers in ~/.omniforge/mcp_servers.json and executes genuine
JSON-RPC 2.0 `initialize`, `tools/list`, and `tools/call` over stdio or HTTP/SSE.
"""

from __future__ import annotations

import asyncio
import json
import os
import shutil
import time
from pathlib import Path
from typing import Any, Dict, List, Optional

import httpx


def _default_mcp_templates(workspace_root: Path) -> List[Dict[str, Any]]:
    return [
        {
            "id": "mcp-filesystem",
            "name": "Official Filesystem MCP",
            "transport": "stdio",
            "command": "npx",
            "args": ["-y", "@modelcontextprotocol/server-filesystem", str(workspace_root)],
            "url": "",
            "env": {},
            "description": "Anthropic reference filesystem MCP scoped to active workspace.",
            "status": "configured",
            "tools": [],
            "last_ping_ms": 0.0,
            "last_error": None,
        },
        {
            "id": "mcp-git",
            "name": "Git Repository MCP",
            "transport": "stdio",
            "command": "uvx",
            "args": ["mcp-server-git", "--repository", str(workspace_root)],
            "url": "",
            "env": {},
            "description": "Git log, diff, status, blame, and branch MCP server.",
            "status": "configured",
            "tools": [],
            "last_ping_ms": 0.0,
            "last_error": None,
        },
        {
            "id": "mcp-fetch",
            "name": "Web Fetch MCP",
            "transport": "stdio",
            "command": "uvx",
            "args": ["mcp-server-fetch"],
            "url": "",
            "env": {},
            "description": "Fetches and converts external documentation/web pages to Markdown.",
            "status": "configured",
            "tools": [],
            "last_ping_ms": 0.0,
            "last_error": None,
        },
        {
            "id": "mcp-memory",
            "name": "Knowledge Graph Memory MCP",
            "transport": "stdio",
            "command": "npx",
            "args": ["-y", "@modelcontextprotocol/server-memory"],
            "url": "",
            "env": {},
            "description": "Persistent cross-session entity & relation memory graph.",
            "status": "configured",
            "tools": [],
            "last_ping_ms": 0.0,
            "last_error": None,
        },
        {
            "id": "mcp-sequential-thinking",
            "name": "Sequential Thinking MCP",
            "transport": "stdio",
            "command": "npx",
            "args": ["-y", "@modelcontextprotocol/server-sequential-thinking"],
            "url": "",
            "env": {},
            "description": "Structured multi-step architectural reasoning & hypothesis verification.",
            "status": "configured",
            "tools": [],
            "last_ping_ms": 0.0,
            "last_error": None,
        },
        {
            "id": "mcp-playwright",
            "name": "Playwright Browser MCP",
            "transport": "stdio",
            "command": "npx",
            "args": ["-y", "@playwright/mcp@latest"],
            "url": "",
            "env": {},
            "description": "Live headless/headed Chromium DOM navigation, testing & screenshot inspection.",
            "status": "configured",
            "tools": [],
            "last_ping_ms": 0.0,
            "last_error": None,
        },
    ]


class MCPRuntimeManager:
    def __init__(self, workspace_root: Path, config_path: Optional[Path] = None):
        self.workspace_root = Path(workspace_root).resolve()
        self.config_path = config_path or (Path.home() / ".omniforge" / "mcp_servers.json")
        self.config_path.parent.mkdir(parents=True, exist_ok=True)
        self._servers: Dict[str, Dict[str, Any]] = {}
        self._load()

    def _load(self) -> None:
        if self.config_path.exists():
            try:
                raw = json.loads(self.config_path.read_text(encoding="utf-8"))
                for item in raw.get("servers", []):
                    if isinstance(item, dict) and item.get("id"):
                        self._servers[item["id"]] = item
            except Exception:
                self._servers = {}
        if not self._servers:
            for tmpl in _default_mcp_templates(self.workspace_root):
                self._servers[tmpl["id"]] = tmpl
            self._save()

    def _save(self) -> None:
        self.config_path.write_text(
            json.dumps({"servers": list(self._servers.values())}, indent=2),
            encoding="utf-8",
        )

    def list_servers(self) -> List[Dict[str, Any]]:
        return list(self._servers.values())

    def upsert_server(self, spec: Dict[str, Any]) -> Dict[str, Any]:
        s_id = (spec.get("id") or f"mcp-{int(time.time())}").strip()
        entry = {
            "id": s_id,
            "name": spec.get("name") or s_id,
            "transport": spec.get("transport", "stdio"),
            "command": spec.get("command", ""),
            "args": spec.get("args", []),
            "url": spec.get("url", ""),
            "env": spec.get("env", {}),
            "description": spec.get("description", "Custom MCP server"),
            "status": "configured",
            "tools": spec.get("tools", []),
            "last_ping_ms": 0.0,
            "last_error": None,
        }
        self._servers[s_id] = entry
        self._save()
        return entry

    def delete_server(self, server_id: str) -> bool:
        if server_id in self._servers:
            del self._servers[server_id]
            self._save()
            return True
        return False

    async def _stdio_rpc(
        self,
        server: Dict[str, Any],
        requests: List[Dict[str, Any]],
        timeout: float = 20.0,
    ) -> List[Dict[str, Any]]:
        cmd = (server.get("command") or "").strip()
        if not cmd:
            raise ValueError("Missing stdio command")
        exe = shutil.which(cmd) or cmd
        if not shutil.which(cmd) and not Path(cmd).exists():
            raise FileNotFoundError(f"Executable '{cmd}' not found in PATH.")

        args = [str(a) for a in (server.get("args") or [])]
        env = os.environ.copy()
        for k, v in (server.get("env") or {}).items():
            env[str(k)] = str(v)

        proc = await asyncio.create_subprocess_exec(
            exe,
            *args,
            stdin=asyncio.subprocess.PIPE,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
            cwd=str(self.workspace_root),
            env=env,
        )
        responses: List[Dict[str, Any]] = []
        try:
            assert proc.stdin and proc.stdout
            for req in requests:
                payload = (json.dumps(req) + "\n").encode("utf-8")
                proc.stdin.write(payload)
            await proc.stdin.drain()
            proc.stdin.close()

            target_ids = {r["id"] for r in requests if "id" in r}
            deadline = time.monotonic() + timeout
            while target_ids and time.monotonic() < deadline:
                rem = max(0.1, deadline - time.monotonic())
                try:
                    line = await asyncio.wait_for(proc.stdout.readline(), timeout=rem)
                except asyncio.TimeoutError:
                    break
                if not line:
                    break
                text = line.decode("utf-8", errors="ignore").strip()
                if not text:
                    continue
                try:
                    msg = json.loads(text)
                    if isinstance(msg, dict):
                        responses.append(msg)
                        if msg.get("id") in target_ids:
                            target_ids.discard(msg["id"])
                except json.JSONDecodeError:
                    continue
            return responses
        finally:
            if proc.returncode is None:
                proc.terminate()
                try:
                    await asyncio.wait_for(proc.wait(), timeout=2.0)
                except Exception:
                    proc.kill()

    async def probe_server(self, server_id: str) -> Dict[str, Any]:
        server = self._servers.get(server_id)
        if not server:
            return {"success": False, "error": f"Unknown MCP server '{server_id}'"}

        t0 = time.perf_counter()
        transport = server.get("transport", "stdio")

        try:
            if transport == "stdio":
                resps = await self._stdio_rpc(
                    server,
                    [
                        {
                            "jsonrpc": "2.0",
                            "id": 1,
                            "method": "initialize",
                            "params": {
                                "protocolVersion": "2024-11-05",
                                "capabilities": {},
                                "clientInfo": {"name": "OMNIFORGE", "version": "1.0.1"},
                            },
                        },
                        {"jsonrpc": "2.0", "method": "notifications/initialized"},
                        {"jsonrpc": "2.0", "id": 2, "method": "tools/list", "params": {}},
                    ],
                )
                tools_resp = next((r for r in resps if r.get("id") == 2), None)
                if not tools_resp or "error" in tools_resp:
                    err_msg = tools_resp.get("error", {}).get("message") if tools_resp else "MCP stdio server returned no tools/list response."
                    raise RuntimeError(err_msg)
                tools = tools_resp.get("result", {}).get("tools", [])
            else:
                url = (server.get("url") or "").strip()
                if not url:
                    raise ValueError("Missing HTTP/SSE URL")
                async with httpx.AsyncClient(timeout=10.0) as client:
                    r = await client.post(
                        url,
                        json={"jsonrpc": "2.0", "id": 1, "method": "tools/list", "params": {}},
                    )
                    if r.status_code >= 400:
                        raise RuntimeError(f"HTTP {r.status_code}: {r.text[:200]}")
                    data = r.json()
                    tools = data.get("result", {}).get("tools", [])

            elapsed = round((time.perf_counter() - t0) * 1000.0, 1)
            server["status"] = "connected"
            server["tools"] = [
                {
                    "name": t.get("name", ""),
                    "description": t.get("description", ""),
                    "inputSchema": t.get("inputSchema", {}),
                }
                for t in tools
            ]
            server["last_ping_ms"] = elapsed
            server["last_error"] = None
            self._save()
            return {"success": True, "server": server}
        except Exception as ex:
            elapsed = round((time.perf_counter() - t0) * 1000.0, 1)
            server["status"] = "error"
            server["last_ping_ms"] = elapsed
            server["last_error"] = str(ex)
            self._save()
            return {"success": False, "error": str(ex), "server": server}

    async def call_tool(self, server_id: str, tool_name: str, arguments: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        server = self._servers.get(server_id)
        if not server:
            return {"success": False, "error": f"Unknown MCP server '{server_id}'"}

        args = arguments or {}
        try:
            if server.get("transport", "stdio") == "stdio":
                resps = await self._stdio_rpc(
                    server,
                    [
                        {
                            "jsonrpc": "2.0",
                            "id": 1,
                            "method": "initialize",
                            "params": {
                                "protocolVersion": "2024-11-05",
                                "capabilities": {},
                                "clientInfo": {"name": "OMNIFORGE", "version": "1.0.1"},
                            },
                        },
                        {"jsonrpc": "2.0", "method": "notifications/initialized"},
                        {
                            "jsonrpc": "2.0",
                            "id": 2,
                            "method": "tools/call",
                            "params": {"name": tool_name, "arguments": args},
                        },
                    ],
                )
                call_resp = next((r for r in resps if r.get("id") == 2), None)
                if not call_resp:
                    raise RuntimeError("No response from MCP tool call.")
                if "error" in call_resp:
                    raise RuntimeError(str(call_resp["error"]))
                return {"success": True, "result": call_resp.get("result", {})}

            url = (server.get("url") or "").strip()
            async with httpx.AsyncClient(timeout=15.0) as client:
                r = await client.post(
                    url,
                    json={"jsonrpc": "2.0", "id": 2, "method": "tools/call", "params": {"name": tool_name, "arguments": args}},
                )
                data = r.json()
                return {"success": r.status_code < 400 and "error" not in data, "result": data.get("result", data)}
        except Exception as ex:
            return {"success": False, "error": str(ex)}
