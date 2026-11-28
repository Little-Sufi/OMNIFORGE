#!/usr/bin/env python3
"""
OMNIFORGE Terminal & MCP Bridge
────────────────────────────────
Cross-platform (Linux & Windows) WebSocket bridge that lets OMNIFORGE Web Studio:
  1. Execute local shell commands in the Terminal / Security tabs
  2. Connect to real local stdio or remote HTTP/SSE MCP servers via JSON-RPC 2.0
  3. Discover and invoke MCP server tools from the Agentic Coding Loop

Usage:
    pip install websockets
    python3 scripts/omniforge_terminal_bridge.py              # default port 8765
    python3 scripts/omniforge_terminal_bridge.py --port 9000  # custom port
    python3 scripts/omniforge_terminal_bridge.py --safe-mode  # restrict shell commands
"""

import argparse
import asyncio
import json
import shlex
import subprocess
import sys
import urllib.request
from pathlib import Path
from typing import Any, Dict, Optional

try:
    import websockets
except ImportError:
    print("[ERROR] websockets library not found. Run: pip install websockets")
    sys.exit(1)

BANNER = r"""
╔══════════════════════════════════════════════════════╗
║       OMNIFORGE Terminal & MCP Bridge v2.0           ║
║   Shell + JSON-RPC 2.0 MCP Relay (Linux & Windows)   ║
╚══════════════════════════════════════════════════════╝
"""

SAFE_COMMANDS = {
    "nmap", "gobuster", "sqlmap", "nuclei", "curl", "wget",
    "ls", "dir", "cat", "type", "head", "tail", "grep", "find",
    "python3", "python", "pip3", "pip",
    "echo", "pwd", "cd", "whoami", "hostname",
    "ping", "dig", "host", "nslookup", "whois",
    "netstat", "ss", "lsof", "ps", "top",
    "ffuf", "feroxbuster", "dirb", "nikto", "wfuzz",
    "git", "jq", "npx", "node",
}

ORIGINS = {
    "https://little-sufi.github.io",
    "http://127.0.0.1",
    "http://localhost",
}

MCP_SESSIONS: Dict[str, Dict[str, Any]] = {}


def origin_allowed(origin: str) -> bool:
    if not origin:
        return True
    return any(origin.startswith(allowed) for allowed in ORIGINS)


def _stdio_rpc_sync(session: Dict[str, Any], method: str, params: Optional[Dict[str, Any]] = None, is_notification: bool = False) -> Dict[str, Any]:
    proc: subprocess.Popen = session["proc"]
    if proc.poll() is not None or not proc.stdin or not proc.stdout:
        raise RuntimeError("MCP stdio process is not running.")
    msg: Dict[str, Any] = {"jsonrpc": "2.0", "method": method}
    req_id = None
    if not is_notification:
        session["req_id"] = session.get("req_id", 0) + 1
        req_id = session["req_id"]
        msg["id"] = req_id
    if params is not None:
        msg["params"] = params
    proc.stdin.write(json.dumps(msg) + "\n")
    proc.stdin.flush()
    if is_notification:
        return {}
    while True:
        line = proc.stdout.readline()
        if not line:
            raise RuntimeError("MCP stdio server closed stdout unexpectedly.")
        line = line.strip()
        if not line:
            continue
        try:
            resp = json.loads(line)
        except json.JSONDecodeError:
            continue
        if resp.get("id") == req_id:
            if "error" in resp:
                raise RuntimeError(resp["error"].get("message", str(resp["error"])))
            return resp.get("result", {})


def _http_rpc_sync(url: str, method: str, params: Optional[Dict[str, Any]], auth_token: str = "", req_id: int = 1) -> Dict[str, Any]:
    headers = {"Content-Type": "application/json"}
    if auth_token:
        headers["Authorization"] = f"Bearer {auth_token}"
    body = json.dumps({"jsonrpc": "2.0", "id": req_id, "method": method, "params": params or {}}).encode("utf-8")
    req = urllib.request.Request(url, data=body, headers=headers, method="POST")
    with urllib.request.urlopen(req, timeout=20) as resp:
        data = json.loads(resp.read().decode("utf-8"))
        if "error" in data:
            raise RuntimeError(data["error"].get("message", str(data["error"])))
        return data.get("result", {})


def handle_mcp_action(payload: Dict[str, Any]) -> Dict[str, Any]:
    action = payload.get("action", "")
    sid = str(payload.get("server_id") or "default")

    if action == "mcp_connect":
        transport = str(payload.get("transport", "stdio")).lower()
        if transport == "stdio":
            cmd_str = str(payload.get("command") or "").strip()
            if not cmd_str:
                return {"action": action, "server_id": sid, "ok": False, "error": "Missing command for stdio MCP."}
            # Terminate existing session if replacing
            if sid in MCP_SESSIONS and MCP_SESSIONS[sid].get("proc"):
                try:
                    MCP_SESSIONS[sid]["proc"].terminate()
                except Exception:
                    pass
            argv = shlex.split(cmd_str, posix=(sys.platform != "win32"))
            proc = subprocess.Popen(
                argv,
                stdin=subprocess.PIPE,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
                bufsize=1,
            )
            sess: Dict[str, Any] = {"transport": "stdio", "proc": proc, "command": cmd_str, "req_id": 0, "tools": []}
            try:
                _stdio_rpc_sync(sess, "initialize", {
                    "protocolVersion": "2024-11-05",
                    "capabilities": {},
                    "clientInfo": {"name": "OMNIFORGE-Web", "version": "2.0"},
                })
                _stdio_rpc_sync(sess, "notifications/initialized", {}, is_notification=True)
                listed = _stdio_rpc_sync(sess, "tools/list", {})
                sess["tools"] = listed.get("tools", [])
                MCP_SESSIONS[sid] = sess
                return {"action": action, "server_id": sid, "ok": True, "tools": sess["tools"]}
            except Exception as exc:
                try:
                    proc.terminate()
                except Exception:
                    pass
                return {"action": action, "server_id": sid, "ok": False, "error": str(exc)}
        else:
            url = str(payload.get("url") or "").strip()
            token = str(payload.get("auth_token") or "").strip()
            if not url:
                return {"action": action, "server_id": sid, "ok": False, "error": "Missing URL for HTTP/SSE MCP."}
            try:
                listed = _http_rpc_sync(url, "tools/list", {}, auth_token=token)
                tools = listed.get("tools", [])
                MCP_SESSIONS[sid] = {"transport": "http", "url": url, "auth_token": token, "req_id": 1, "tools": tools}
                return {"action": action, "server_id": sid, "ok": True, "tools": tools}
            except Exception as exc:
                return {"action": action, "server_id": sid, "ok": False, "error": str(exc)}

    if action == "mcp_call":
        sess = MCP_SESSIONS.get(sid)
        if not sess:
            return {"action": action, "server_id": sid, "ok": False, "error": f"MCP server '{sid}' not connected."}
        tool = str(payload.get("tool") or "")
        args = payload.get("arguments") or {}
        try:
            if sess["transport"] == "stdio":
                res = _stdio_rpc_sync(sess, "tools/call", {"name": tool, "arguments": args})
            else:
                sess["req_id"] = sess.get("req_id", 1) + 1
                res = _http_rpc_sync(sess["url"], "tools/call", {"name": tool, "arguments": args}, auth_token=sess.get("auth_token", ""), req_id=sess["req_id"])
            return {"action": action, "server_id": sid, "tool": tool, "ok": True, "result": res}
        except Exception as exc:
            return {"action": action, "server_id": sid, "tool": tool, "ok": False, "error": str(exc)}

    if action == "mcp_disconnect":
        sess = MCP_SESSIONS.pop(sid, None)
        if sess and sess.get("proc"):
            try:
                sess["proc"].terminate()
            except Exception:
                pass
        return {"action": action, "server_id": sid, "ok": True}

    if action == "mcp_list":
        return {
            "action": action,
            "ok": True,
            "servers": [
                {"server_id": k, "transport": v["transport"], "tools": v.get("tools", [])}
                for k, v in MCP_SESSIONS.items()
            ],
        }

    return {"action": action, "ok": False, "error": f"Unknown action: {action}"}


async def handle_client(websocket, safe_mode: bool) -> None:
    remote = websocket.remote_address
    req_hdrs = getattr(websocket, "request_headers", None) or getattr(getattr(websocket, "request", None), "headers", {})
    origin = req_hdrs.get("Origin", "") if req_hdrs else ""
    if not origin_allowed(origin):
        print(f"[BLOCKED] Origin '{origin}' not in allowlist.")
        await websocket.close(1008, "Origin not allowed")
        return

    print(f"[CONNECTED] {remote} (origin: {origin or 'none'})")
    try:
        async for raw_msg in websocket:
            try:
                payload = json.loads(raw_msg)
            except json.JSONDecodeError:
                await websocket.send(json.dumps({"stdout": "", "stderr": "Invalid JSON payload", "returncode": -1}))
                continue

            req_id = payload.get("request_id")

            if "action" in payload:
                resp = await asyncio.to_thread(handle_mcp_action, payload)
                if req_id is not None:
                    resp["request_id"] = req_id
                await websocket.send(json.dumps(resp))
                continue

            command = str(payload.get("command", "")).strip()
            if not command:
                resp = {"stdout": "", "stderr": "No command provided", "returncode": -1}
                if req_id is not None:
                    resp["request_id"] = req_id
                await websocket.send(json.dumps(resp))
                continue

            if safe_mode:
                try:
                    first_token = shlex.split(command, posix=(sys.platform != "win32"))[0].split("/")[-1].split("\\")[-1]
                except (ValueError, IndexError):
                    first_token = command.split()[0] if command.split() else ""
                if first_token not in SAFE_COMMANDS:
                    resp = {"stdout": "", "stderr": f"[SAFE MODE] Command '{first_token}' not allowed.", "returncode": -1}
                    if req_id is not None:
                        resp["request_id"] = req_id
                    await websocket.send(json.dumps(resp))
                    continue

            print(f"[CMD] $ {command[:160]}")
            try:
                result = await asyncio.to_thread(
                    subprocess.run,
                    command,
                    shell=True,
                    capture_output=True,
                    text=True,
                    timeout=120,
                    cwd=Path.home(),
                )
                resp = {
                    "stdout": result.stdout[-8000:] if result.stdout else "",
                    "stderr": result.stderr[-2000:] if result.stderr else "",
                    "returncode": result.returncode,
                }
            except subprocess.TimeoutExpired:
                resp = {"stdout": "", "stderr": "Command timed out (120 s)", "returncode": -1}
            except Exception as exc:
                resp = {"stdout": "", "stderr": str(exc), "returncode": -1}

            if req_id is not None:
                resp["request_id"] = req_id
            await websocket.send(json.dumps(resp))

    except websockets.exceptions.ConnectionClosedOK:
        pass
    except Exception as exc:
        print(f"[ERROR] {exc}")
    finally:
        print(f"[DISCONNECTED] {remote}")


async def main_async(host: str, port: int, safe_mode: bool) -> None:
    print(BANNER)
    mode_label = "SAFE MODE (restricted shell)" if safe_mode else "UNRESTRICTED (shell + MCP)"
    print(f"  Listening : ws://{host}:{port}")
    print(f"  Mode      : {mode_label}")
    print("  Supports  : Shell commands + stdio/HTTP MCP JSON-RPC 2.0\nPress Ctrl+C to stop.\n")
    async with websockets.serve(lambda ws: handle_client(ws, safe_mode), host, port):
        await asyncio.Future()


def main() -> None:
    parser = argparse.ArgumentParser(description="OMNIFORGE Terminal & MCP Bridge")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", "-p", type=int, default=8765)
    parser.add_argument("--safe-mode", action="store_true")
    args = parser.parse_args()
    try:
        asyncio.run(main_async(args.host, args.port, args.safe_mode))
    except KeyboardInterrupt:
        for sess in MCP_SESSIONS.values():
            if sess.get("proc"):
                try:
                    sess["proc"].terminate()
                except Exception:
                    pass
        print("\n[Stopped] Bridge shut down cleanly.")


if __name__ == "__main__":
    main()
PYEOF