#!/usr/bin/env python3
"""
OMNIFORGE Native OS Terminal, Filesystem & MCP Bridge (v2.1)
────────────────────────────────────────────────────────────
Cross-platform (Linux bash & Windows PowerShell/cmd) WebSocket bridge
that gives OMNIFORGE Web Studio direct local OS terminal, file tree,
and MCP JSON-RPC 2.0 capabilities.

Usage:
    pip install websockets
    python3 scripts/omniforge_terminal_bridge.py              # default port 8765
    python3 scripts/omniforge_terminal_bridge.py --port 9000  # custom port
    python3 scripts/omniforge_terminal_bridge.py --safe-mode  # restrict shell commands
"""

import argparse
import asyncio
import getpass
import json
import os
import platform
import shlex
import socket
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
╔══════════════════════════════════════════════════════════════╗
║      OMNIFORGE Native OS Terminal & MCP Bridge v2.1          ║
║   Linux (bash) & Windows (PowerShell/cmd) + MCP JSON-RPC     ║
╚══════════════════════════════════════════════════════════════╝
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


def get_sys_info(cwd: Path) -> Dict[str, Any]:
    is_win = sys.platform == "win32"
    shell_name = "powershell" if is_win else ("bash" if os.path.exists("/bin/bash") else "sh")
    return {
        "action": "sys_info",
        "ok": True,
        "os": platform.system(),
        "platform": sys.platform,
        "shell": shell_name,
        "cwd": str(cwd),
        "user": getpass.getuser(),
        "hostname": socket.gethostname(),
    }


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


def handle_action(payload: Dict[str, Any], conn_state: Dict[str, Any]) -> Dict[str, Any]:
    action = payload.get("action", "")
    cwd: Path = conn_state["cwd"]

    if action == "sys_info":
        return get_sys_info(cwd)

    if action == "fs_list":
        target = Path(payload.get("path") or cwd).expanduser().resolve()
        if not target.exists() or not target.is_dir():
            return {"action": action, "ok": False, "error": f"Directory not found: {target}"}
        entries = []
        for item in sorted(target.iterdir(), key=lambda p: (not p.is_dir(), p.name.lower()))[:200]:
            if item.name in {"node_modules", "__pycache__", ".git"}:
                continue
            entries.append({"name": item.name, "is_dir": item.is_dir(), "size": item.stat().st_size if item.is_file() else 0})
        return {"action": action, "ok": True, "path": str(target), "entries": entries}

    if action == "fs_read":
        target = Path(payload.get("path") or "").expanduser()
        if not target.is_absolute():
            target = cwd / target
        target = target.resolve()
        if not target.is_file():
            return {"action": action, "ok": False, "error": f"File not found: {target}"}
        try:
            text = target.read_text(encoding="utf-8", errors="replace")
            if len(text) > 20000:
                text = text[:20000] + f"\n\n... [truncated — {len(text)} total chars]"
            return {"action": action, "ok": True, "path": str(target), "content": text}
        except Exception as exc:
            return {"action": action, "ok": False, "error": str(exc)}

    if action == "web_fetch":
        url = str(payload.get("url") or "").strip()
        if not url.startswith(("http://", "https://")):
            return {"action": action, "ok": False, "error": "URL must start with http:// or https://"}
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "OMNIFORGE-Bridge/2.2"})
            with urllib.request.urlopen(req, timeout=12) as resp:
                raw = resp.read(30000).decode("utf-8", errors="replace")
                return {"action": action, "ok": True, "status": resp.status, "url": url, "body": raw}
        except Exception as exc:
            return {"action": action, "ok": False, "error": str(exc)}

    sid = str(payload.get("server_id") or "default")

    if action == "mcp_connect":
        transport = str(payload.get("transport", "stdio")).lower()
        if transport == "stdio":
            cmd_str = str(payload.get("command") or "").strip()
            if not cmd_str:
                return {"action": action, "server_id": sid, "ok": False, "error": "Missing command for stdio MCP."}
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
                cwd=str(cwd),
            )
            sess: Dict[str, Any] = {"transport": "stdio", "proc": proc, "command": cmd_str, "req_id": 0, "tools": []}
            try:
                _stdio_rpc_sync(sess, "initialize", {
                    "protocolVersion": "2024-11-05",
                    "capabilities": {},
                    "clientInfo": {"name": "OMNIFORGE-Web", "version": "2.1"},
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


def exec_os_command_sync(command: str, conn_state: Dict[str, Any], shell_pref: Optional[str] = None) -> Dict[str, Any]:
    cwd: Path = conn_state["cwd"]
    cmd_stripped = command.strip()

    if cmd_stripped == "cd" or cmd_stripped.startswith("cd "):
        target = cmd_stripped[2:].strip().strip('"').strip("'") if len(cmd_stripped) > 2 else str(Path.home())
        new_dir = (cwd / os.path.expanduser(target)).resolve()
        if new_dir.is_dir():
            conn_state["cwd"] = new_dir
            return {"stdout": f"{new_dir}\n", "stderr": "", "returncode": 0, "cwd": str(new_dir), "os": platform.system()}
        return {"stdout": "", "stderr": f"cd: no such directory: {target}\n", "returncode": 1, "cwd": str(cwd), "os": platform.system()}

    if sys.platform == "win32":
        if shell_pref == "cmd":
            args: Any = ["cmd.exe", "/c", command]
            use_shell = False
        else:
            args = ["powershell.exe", "-NoProfile", "-NonInteractive", "-Command", command]
            use_shell = False
    else:
        if os.path.exists("/bin/bash"):
            args = ["/bin/bash", "-lc", command]
            use_shell = False
        else:
            args = command
            use_shell = True

    result = subprocess.run(
        args,
        shell=use_shell,
        capture_output=True,
        text=True,
        timeout=120,
        cwd=str(cwd),
    )
    return {
        "stdout": result.stdout[-12000:] if result.stdout else "",
        "stderr": result.stderr[-3000:] if result.stderr else "",
        "returncode": result.returncode,
        "cwd": str(cwd),
        "os": platform.system(),
    }


async def handle_client(websocket, safe_mode: bool) -> None:
    remote = websocket.remote_address
    req_hdrs = getattr(websocket, "request_headers", None) or getattr(getattr(websocket, "request", None), "headers", {})
    origin = req_hdrs.get("Origin", "") if req_hdrs else ""
    if not origin_allowed(origin):
        print(f"[BLOCKED] Origin '{origin}' not in allowlist.")
        await websocket.close(1008, "Origin not allowed")
        return

    conn_state: Dict[str, Any] = {"cwd": Path.home()}
    print(f"[CONNECTED] {remote} (origin: {origin or 'none'})")
    await websocket.send(json.dumps(get_sys_info(conn_state["cwd"])))

    try:
        async for raw_msg in websocket:
            try:
                payload = json.loads(raw_msg)
            except json.JSONDecodeError:
                await websocket.send(json.dumps({"stdout": "", "stderr": "Invalid JSON payload", "returncode": -1}))
                continue

            req_id = payload.get("request_id")

            if "action" in payload:
                resp = await asyncio.to_thread(handle_action, payload, conn_state)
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

            print(f"[CMD @ {conn_state['cwd']}] $ {command[:140]}")
            try:
                resp = await asyncio.to_thread(exec_os_command_sync, command, conn_state, payload.get("shell"))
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
    mode_label = "SAFE MODE (restricted shell)" if safe_mode else "UNRESTRICTED (native OS shell + FS + MCP)"
    print(f"  OS/Shell  : {platform.system()} ({'PowerShell' if sys.platform == 'win32' else 'bash'})")
    print(f"  Listening : ws://{host}:{port}")
    print(f"  Mode      : {mode_label}\nPress Ctrl+C to stop.\n")
    async with websockets.serve(lambda ws: handle_client(ws, safe_mode), host, port):
        await asyncio.Future()


def main() -> None:
    parser = argparse.ArgumentParser(description="OMNIFORGE Native OS Terminal & MCP Bridge")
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