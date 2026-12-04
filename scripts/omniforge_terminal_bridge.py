#!/usr/bin/env python3
"""
OMNIFORGE Always-Active Native OS Terminal, PC Control, Browser & MCP Bridge (v3.0)
──────────────────────────────────────────────────────────────────────────────────
Cross-platform (Linux bash, macOS zsh/bash, Windows PowerShell/cmd) WebSocket
daemon that connects OMNIFORGE Web & Desktop Studio directly to the local PC:
  - Always-on native OS shell (persistent cwd, scans, dev tools)
  - Optional user-authorized root / admin execution (pkexec / sudo -S / UAC / osascript)
  - Full PC filesystem listing, reading, and writing (fs_list, fs_read, fs_write)
  - Browser launch & DOM extraction (browser_open) + CORS-free web_fetch
  - System & installed-tool inventory (pc_system_info)
  - Local stdio & HTTP MCP JSON-RPC 2.0 server orchestration

Usage:
    python3 scripts/omniforge_terminal_bridge.py --port 8765
    python3 scripts/omniforge_terminal_bridge.py --install-service
"""

from __future__ import annotations

import argparse
import asyncio
import getpass
import json
import os
import platform
import shlex
import shutil
import socket
import subprocess
import sys
import tempfile
import urllib.request
import webbrowser
from pathlib import Path
from typing import Any, Dict, Optional

try:
    import websockets
except ImportError:
    print("[ERROR] websockets library not found. Run: pip install websockets")
    sys.exit(1)

BANNER = r"""
╔══════════════════════════════════════════════════════════════╗
║   OMNIFORGE Always-Active OS, Browser & Root Bridge v3.0     ║
║   Linux (bash) · Windows (PowerShell/cmd) · macOS (zsh/bash) ║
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
    "file://",
    "null",
}

MCP_SESSIONS: Dict[str, Dict[str, Any]] = {}


def origin_allowed(origin: str) -> bool:
    if not origin:
        return True
    return any(origin.startswith(allowed) for allowed in ORIGINS)


def is_process_privileged() -> bool:
    if sys.platform == "win32":
        try:
            import ctypes
            return bool(ctypes.windll.shell32.IsUserAnAdmin())
        except Exception:
            return False
    return os.geteuid() == 0


def _can_sudo_nopasswd() -> bool:
    if sys.platform == "win32" or not shutil.which("sudo"):
        return False
    try:
        r = subprocess.run(["sudo", "-n", "true"], capture_output=True, text=True, timeout=3)
        return r.returncode == 0
    except Exception:
        return False


def get_privilege_status(conn_state: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    state = conn_state or {}
    return {
        "is_root": is_process_privileged(),
        "root_granted": bool(state.get("root_granted", False)) or is_process_privileged(),
        "has_cached_sudo": bool(state.get("sudo_password")),
        "sudo_nopasswd": _can_sudo_nopasswd(),
        "pkexec_available": bool(shutil.which("pkexec")),
        "sudo_available": bool(shutil.which("sudo")),
        "os": platform.system(),
        "platform": sys.platform,
    }


def get_sys_info(cwd: Path, conn_state: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    is_win = sys.platform == "win32"
    shell_name = "powershell" if is_win else ("bash" if os.path.exists("/bin/bash") else "sh")
    priv = get_privilege_status(conn_state)
    return {
        "action": "sys_info",
        "ok": True,
        "bridge_version": "3.0",
        "os": platform.system(),
        "release": platform.release(),
        "platform": sys.platform,
        "shell": shell_name,
        "cwd": str(cwd),
        "user": getpass.getuser(),
        "hostname": socket.gethostname(),
        **priv,
    }


def collect_pc_system_info(cwd: Path, conn_state: Dict[str, Any]) -> Dict[str, Any]:
    info = get_sys_info(cwd, conn_state)
    disk = shutil.disk_usage(str(cwd if cwd.exists() else Path.home()))
    bins = [
        "python3", "python", "node", "npm", "git", "docker", "curl", "wget",
        "nmap", "gobuster", "sqlmap", "nuclei", "nikto", "ffuf", "hydra",
        "google-chrome", "chromium", "chromium-browser", "msedge", "firefox",
    ]
    available_tools = {b: shutil.which(b) for b in bins if shutil.which(b)}
    mem_total_gb = None
    try:
        if sys.platform.startswith("linux") and os.path.exists("/proc/meminfo"):
            for ln in Path("/proc/meminfo").read_text().splitlines():
                if ln.startswith("MemTotal:"):
                    kb = int(ln.split()[1])
                    mem_total_gb = round(kb / (1024 * 1024), 2)
                    break
    except Exception:
        pass
    info.update({
        "action": "pc_system_info",
        "cpu_count": os.cpu_count(),
        "mem_total_gb": mem_total_gb,
        "disk_free_gb": round(disk.free / (1024 ** 3), 2),
        "disk_total_gb": round(disk.total / (1024 ** 3), 2),
        "home": str(Path.home()),
        "available_tools": available_tools,
    })
    return info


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


def _find_headless_browser() -> Optional[str]:
    if sys.platform == "win32":
        candidates = [
            r"C:\Program Files\Google\Chrome\Application\chrome.exe",
            r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
            r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
        ]
        for c in candidates:
            if os.path.exists(c):
                return c
    elif sys.platform == "darwin":
        candidates = [
            "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
            "/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge",
        ]
        for c in candidates:
            if os.path.exists(c):
                return c
    for b in ("google-chrome", "chromium", "chromium-browser", "microsoft-edge"):
        p = shutil.which(b)
        if p:
            return p
    return None


def handle_browser_open(url: str, mode: str = "open") -> Dict[str, Any]:
    if not url.startswith(("http://", "https://")):
        return {"action": "browser_open", "ok": False, "error": "URL must start with http:// or https://"}
    if mode == "read_dom":
        browser = _find_headless_browser()
        if browser:
            try:
                proc = subprocess.run(
                    [browser, "--headless", "--disable-gpu", "--no-sandbox", "--dump-dom", url],
                    capture_output=True,
                    text=True,
                    timeout=20,
                )
                if proc.stdout:
                    return {
                        "action": "browser_open",
                        "ok": True,
                        "mode": "read_dom",
                        "browser": browser,
                        "url": url,
                        "dom": proc.stdout[:30000],
                    }
            except Exception:
                pass
        # HTTP fetch fallback if headless browser binary unavailable or empty
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "OMNIFORGE-Browser/3.0"})
            with urllib.request.urlopen(req, timeout=12) as resp:
                raw = resp.read(30000).decode("utf-8", errors="replace")
                return {"action": "browser_open", "ok": True, "mode": "http_fallback", "url": url, "dom": raw}
        except Exception as exc:
            return {"action": "browser_open", "ok": False, "error": str(exc)}

    try:
        opened = webbrowser.open(url, new=2)
        if not opened:
            if sys.platform.startswith("linux") and shutil.which("xdg-open"):
                subprocess.Popen(["xdg-open", url], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                opened = True
            elif sys.platform == "darwin":
                subprocess.Popen(["open", url], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                opened = True
        return {"action": "browser_open", "ok": bool(opened), "mode": "open", "url": url}
    except Exception as exc:
        return {"action": "browser_open", "ok": False, "error": str(exc)}


def handle_action(payload: Dict[str, Any], conn_state: Dict[str, Any]) -> Dict[str, Any]:
    action = payload.get("action", "")
    cwd: Path = conn_state["cwd"]

    if action == "sys_info":
        return get_sys_info(cwd, conn_state)

    if action == "privilege_status":
        return {"action": action, "ok": True, **get_privilege_status(conn_state)}

    if action == "pc_system_info":
        return collect_pc_system_info(cwd, conn_state)

    if action == "grant_root":
        method = str(payload.get("method") or "auto").lower()
        pw = payload.get("password")
        if is_process_privileged():
            conn_state["root_granted"] = True
            return {"action": action, "ok": True, "mode": "native_root", **get_privilege_status(conn_state)}
        if sys.platform == "win32":
            # Windows elevates per-command via UAC RunAs or runs elevated when launched as Administrator
            conn_state["root_granted"] = True
            return {"action": action, "ok": True, "mode": "uac_runas", "note": "Windows UAC prompt will authorize elevated commands.", **get_privilege_status(conn_state)}
        if _can_sudo_nopasswd():
            conn_state["root_granted"] = True
            conn_state["root_method"] = "sudo_nopasswd"
            return {"action": action, "ok": True, "mode": "sudo_nopasswd", **get_privilege_status(conn_state)}
        if pw and shutil.which("sudo"):
            try:
                proc = subprocess.run(
                    ["sudo", "-S", "-k", "id", "-u"],
                    input=str(pw) + "\n",
                    capture_output=True,
                    text=True,
                    timeout=10,
                )
                if proc.returncode == 0 and proc.stdout.strip() == "0":
                    conn_state["root_granted"] = True
                    conn_state["sudo_password"] = str(pw)
                    conn_state["root_method"] = "sudo_session"
                    return {"action": action, "ok": True, "mode": "sudo_session", **get_privilege_status(conn_state)}
                return {"action": action, "ok": False, "error": (proc.stderr or "Invalid sudo password").strip()}
            except Exception as exc:
                return {"action": action, "ok": False, "error": str(exc)}
        if method in ("gui", "auto") and (shutil.which("pkexec") or sys.platform == "darwin"):
            conn_state["root_granted"] = True
            conn_state["root_method"] = "os_prompt"
            return {
                "action": action,
                "ok": True,
                "mode": "os_prompt",
                "note": "OS administrator authorization dialog (pkexec/osascript) enabled for root commands.",
                **get_privilege_status(conn_state),
            }
        return {"action": action, "ok": False, "error": "Provide sudo password or ensure pkexec/sudo is installed."}

    if action == "revoke_root":
        conn_state["root_granted"] = False
        conn_state["sudo_password"] = ""
        conn_state["root_method"] = ""
        if shutil.which("sudo") and sys.platform != "win32":
            try:
                subprocess.run(["sudo", "-k"], capture_output=True, timeout=3)
            except Exception:
                pass
        return {"action": action, "ok": True, **get_privilege_status(conn_state)}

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

    if action == "fs_write":
        raw_p = str(payload.get("path") or "").strip()
        if not raw_p:
            return {"action": action, "ok": False, "error": "Missing path"}
        target = Path(raw_p).expanduser()
        if not target.is_absolute():
            target = cwd / target
        target = target.resolve()
        try:
            target.parent.mkdir(parents=True, exist_ok=True)
            if payload.get("is_base64"):
                import base64 as _b64
                raw_bytes = _b64.b64decode(str(payload.get("content") or ""))
                target.write_bytes(raw_bytes)
                return {"action": action, "ok": True, "path": str(target), "bytes": len(raw_bytes)}
            content = str(payload.get("content") or "")
            target.write_text(content, encoding="utf-8")
            return {"action": action, "ok": True, "path": str(target), "bytes": len(content.encode("utf-8"))}
        except Exception as exc:
            return {"action": action, "ok": False, "error": str(exc)}

    if action == "fs_replace":
        raw_p = str(payload.get("path") or "").strip()
        s_txt = str(payload.get("search_text") or "")
        r_txt = str(payload.get("replace_text") or "")
        if not raw_p or not s_txt:
            return {"action": action, "ok": False, "error": "Missing path or search_text"}
        target = Path(raw_p).expanduser()
        if not target.is_absolute():
            target = cwd / target
        target = target.resolve()
        if not target.is_file():
            return {"action": action, "ok": False, "error": f"File not found: {target}"}
        try:
            old = target.read_text(encoding="utf-8", errors="replace")
            if s_txt not in old:
                return {"action": action, "ok": False, "error": f"Target text not found in {target}"}
            target.write_text(old.replace(s_txt, r_txt, 1), encoding="utf-8")
            return {"action": action, "ok": True, "path": str(target)}
        except Exception as exc:
            return {"action": action, "ok": False, "error": str(exc)}

    if action == "fs_batch_replace":
        import fnmatch
        folder = Path(payload.get("path") or cwd).expanduser()
        if not folder.is_absolute():
            folder = cwd / folder
        folder = folder.resolve()
        s_txt = str(payload.get("search_text") or "")
        r_txt = str(payload.get("replace_text") or "")
        glob_pat = str(payload.get("file_glob") or "*").strip() or "*"
        if not folder.is_dir() or not s_txt:
            return {"action": action, "ok": False, "error": f"Invalid folder or missing search_text: {folder}"}
        edited = []
        for root, dirs, files in os.walk(folder):
            dirs[:] = [d for d in dirs if d not in {"node_modules", "__pycache__", ".git", ".venv", "target", "dist"}]
            for fname in files:
                if not fnmatch.fnmatch(fname, glob_pat):
                    continue
                fp = Path(root) / fname
                try:
                    if fp.stat().st_size > 1_000_000:
                        continue
                    txt = fp.read_text(encoding="utf-8", errors="ignore")
                    if s_txt in txt:
                        fp.write_text(txt.replace(s_txt, r_txt), encoding="utf-8")
                        edited.append(str(fp))
                except Exception:
                    continue
        return {"action": action, "ok": True, "path": str(folder), "files_modified": edited}

    if action == "fs_search":
        folder = Path(payload.get("path") or cwd).expanduser()
        if not folder.is_absolute():
            folder = cwd / folder
        folder = folder.resolve()
        pat = str(payload.get("pattern") or "").lower()
        if not folder.is_dir() or not pat:
            return {"action": action, "ok": False, "error": f"Invalid folder or missing pattern: {folder}"}
        hits = []
        for root, dirs, files in os.walk(folder):
            dirs[:] = [d for d in dirs if d not in {"node_modules", "__pycache__", ".git", ".venv", "target", "dist"}]
            for fname in files:
                fp = Path(root) / fname
                try:
                    if fp.stat().st_size > 512_000:
                        continue
                    for idx, ln in enumerate(fp.read_text(encoding="utf-8", errors="ignore").splitlines(), 1):
                        if pat in ln.lower():
                            hits.append(f"{fp}:{idx}: {ln.strip()[:140]}")
                            if len(hits) >= 80:
                                return {"action": action, "ok": True, "matches": hits}
                except Exception:
                    continue
        return {"action": action, "ok": True, "matches": hits}

    if action == "fs_delete":
        import shutil as _shutil
        raw_p = str(payload.get("path") or "").strip()
        if not raw_p:
            return {"action": action, "ok": False, "error": "Missing path"}
        target = Path(raw_p).expanduser()
        if not target.is_absolute():
            target = cwd / target
        target = target.resolve()
        if not target.exists():
            return {"action": action, "ok": False, "error": f"Path not found: {target}"}
        try:
            if target.is_dir():
                if payload.get("recursive"):
                    _shutil.rmtree(target)
                else:
                    target.rmdir()
            else:
                target.unlink()
            return {"action": action, "ok": True, "path": str(target)}
        except Exception as exc:
            return {"action": action, "ok": False, "error": str(exc)}

    if action == "browser_open":
        return handle_browser_open(str(payload.get("url") or "").strip(), str(payload.get("mode") or "open").strip())

    if action == "web_fetch":
        url = str(payload.get("url") or "").strip()
        if not url.startswith(("http://", "https://")):
            return {"action": action, "ok": False, "error": "URL must start with http:// or https://"}
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "OMNIFORGE-Bridge/3.0"})
            with urllib.request.urlopen(req, timeout=12) as resp:
                raw = resp.read(250000).decode("utf-8", errors="replace")
                if "<html" in raw.lower() or "<!doctype" in raw.lower():
                    import re as _re
                    is_ttyd = "ttyd - Terminal" in raw or "xterm" in raw.lower()
                    cleaned = _re.sub(r"<(script|style)[^>]*>[\s\S]*?</\1>", " ", raw, flags=_re.IGNORECASE)
                    cleaned = _re.sub(r"\s+", " ", cleaned).strip()
                    if is_ttyd:
                        cleaned = f"[TTYD_WEB_TERMINAL_DETECTED] {cleaned}"
                    raw = cleaned[:30000]
                else:
                    raw = raw[:30000]
                return {"action": action, "ok": True, "status": resp.status, "url": url, "content": raw, "body": raw}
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
                    "clientInfo": {"name": "OMNIFORGE-Web", "version": "3.0"},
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

    if action == "http_proxy":
        import urllib.request
        import urllib.error
        url = str(payload.get("url") or "").strip()
        method = str(payload.get("method") or "GET").upper()
        headers = payload.get("headers") or {}
        body = payload.get("body")
        if not url.startswith(("https://", "http://")):
            return {"action": action, "ok": False, "status": 400, "error": "Invalid URL"}
        data_bytes = None
        if body is not None:
            data_bytes = body.encode("utf-8") if isinstance(body, str) else json.dumps(body).encode("utf-8")
        req_hdrs = {str(k): str(v) for k, v in headers.items()}
        req_hdrs.setdefault("User-Agent", "OMNIFORGE-Bridge/3.0")
        try:
            req = urllib.request.Request(url, data=data_bytes, method=method, headers=req_hdrs)
            with urllib.request.urlopen(req, timeout=90) as r:
                raw_txt = r.read().decode("utf-8", errors="replace")
                return {"action": action, "ok": True, "status": r.status, "body": raw_txt}
        except urllib.error.HTTPError as exc:
            err_txt = exc.read().decode("utf-8", errors="replace")
            return {"action": action, "ok": False, "status": exc.code, "body": err_txt, "error": f"HTTP {exc.code}: {err_txt[:300]}"}
        except Exception as exc:
            return {"action": action, "ok": False, "status": 0, "body": "", "error": str(exc)}

    return {"action": action, "ok": False, "error": f"Unknown action: {action}"}


def _exec_elevated_sync(command: str, cwd: Path, conn_state: Dict[str, Any]) -> Dict[str, Any]:
    if not conn_state.get("root_granted") and not is_process_privileged():
        return {
            "stdout": "",
            "stderr": "Root/Admin access has not been granted yet. Click 'Grant Root Access' in OMNIFORGE Terminal tab first.",
            "returncode": 1,
            "cwd": str(cwd),
            "os": platform.system(),
            "privileged": False,
        }

    if is_process_privileged():
        return exec_os_command_sync(command, conn_state, as_root=False)

    if sys.platform == "win32":
        with tempfile.NamedTemporaryFile(suffix=".txt", delete=False) as tf:
            out_path = tf.name
        try:
            ps_inner = f"{command} *>&1 | Out-File -FilePath '{out_path}' -Encoding utf8"
            ps_wrap = f"Start-Process powershell.exe -Verb RunAs -Wait -ArgumentList '-NoProfile -ExecutionPolicy Bypass -Command {ps_inner.replace(chr(39), chr(39)*2)}'"
            proc = subprocess.run(["powershell.exe", "-NoProfile", "-Command", ps_wrap], capture_output=True, text=True, timeout=120, cwd=str(cwd))
            out_txt = Path(out_path).read_text(encoding="utf-8", errors="replace") if os.path.exists(out_path) else ""
            return {"stdout": out_txt[-12000:], "stderr": proc.stderr[-3000:], "returncode": proc.returncode, "cwd": str(cwd), "os": platform.system(), "privileged": True}
        finally:
            try:
                os.remove(out_path)
            except OSError:
                pass

    if sys.platform == "darwin":
        escaped = command.replace("\\", "\\\\").replace('"', '\\"')
        proc = subprocess.run(
            ["osascript", "-e", f'do shell script "cd {shlex.quote(str(cwd))} && {escaped}" with administrator privileges'],
            capture_output=True,
            text=True,
            timeout=120,
        )
        return {"stdout": proc.stdout[-12000:], "stderr": proc.stderr[-3000:], "returncode": proc.returncode, "cwd": str(cwd), "os": platform.system(), "privileged": proc.returncode == 0}

    # Linux elevation
    pw = conn_state.get("sudo_password") or ""
    if _can_sudo_nopasswd():
        proc = subprocess.run(["sudo", "-n", "/bin/bash", "-lc", f"cd {shlex.quote(str(cwd))} && {command}"], capture_output=True, text=True, timeout=120)
        return {"stdout": proc.stdout[-12000:], "stderr": proc.stderr[-3000:], "returncode": proc.returncode, "cwd": str(cwd), "os": platform.system(), "privileged": proc.returncode == 0}
    if pw and shutil.which("sudo"):
        proc = subprocess.run(
            ["sudo", "-S", "/bin/bash", "-lc", f"cd {shlex.quote(str(cwd))} && {command}"],
            input=str(pw) + "\n",
            capture_output=True,
            text=True,
            timeout=120,
        )
        clean_err = "\n".join(ln for ln in (proc.stderr or "").splitlines() if "[sudo] password" not in ln.lower())
        return {"stdout": proc.stdout[-12000:], "stderr": clean_err[-3000:], "returncode": proc.returncode, "cwd": str(cwd), "os": platform.system(), "privileged": proc.returncode == 0}
    if shutil.which("pkexec"):
        proc = subprocess.run(["pkexec", "/bin/bash", "-lc", f"cd {shlex.quote(str(cwd))} && {command}"], capture_output=True, text=True, timeout=120)
        return {"stdout": proc.stdout[-12000:], "stderr": proc.stderr[-3000:], "returncode": proc.returncode, "cwd": str(cwd), "os": platform.system(), "privileged": proc.returncode == 0}
    return {"stdout": "", "stderr": "No elevation helper (sudo/pkexec) available.", "returncode": 1, "cwd": str(cwd), "os": platform.system(), "privileged": False}


def exec_os_command_sync(command: str, conn_state: Dict[str, Any], shell_pref: Optional[str] = None, as_root: bool = False) -> Dict[str, Any]:
    cwd: Path = conn_state["cwd"]
    cmd_stripped = command.strip()

    if cmd_stripped == "cd" or cmd_stripped.startswith("cd "):
        target = cmd_stripped[2:].strip().strip('"').strip("'") if len(cmd_stripped) > 2 else str(Path.home())
        new_dir = (cwd / os.path.expanduser(target)).resolve()
        if new_dir.is_dir():
            conn_state["cwd"] = new_dir
            return {"stdout": f"{new_dir}\n", "stderr": "", "returncode": 0, "cwd": str(new_dir), "os": platform.system(), "privileged": is_process_privileged()}
        return {"stdout": "", "stderr": f"cd: no such directory: {target}\n", "returncode": 1, "cwd": str(cwd), "os": platform.system(), "privileged": is_process_privileged()}

    if as_root or cmd_stripped.startswith("sudo "):
        inner = cmd_stripped[5:].strip() if (cmd_stripped.startswith("sudo ") and not _can_sudo_nopasswd() and conn_state.get("sudo_password")) else command
        if as_root or inner != command:
            return _exec_elevated_sync(inner, cwd, conn_state)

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
        "privileged": is_process_privileged(),
    }


async def handle_client(websocket, safe_mode: bool) -> None:
    remote = websocket.remote_address
    req_hdrs = getattr(websocket, "request_headers", None) or getattr(getattr(websocket, "request", None), "headers", {})
    origin = req_hdrs.get("Origin", "") if req_hdrs else ""
    if not origin_allowed(origin):
        print(f"[BLOCKED] Origin '{origin}' not in allowlist.")
        await websocket.close(1008, "Origin not allowed")
        return

    conn_state: Dict[str, Any] = {"cwd": Path.home(), "root_granted": is_process_privileged(), "sudo_password": "", "root_method": ""}
    print(f"[CONNECTED] {remote} (origin: {origin or 'none'})")
    await websocket.send(json.dumps(get_sys_info(conn_state["cwd"], conn_state)))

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
            as_root = bool(payload.get("as_root", False))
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

            print(f"[CMD {'#ROOT' if as_root else '$USER'} @ {conn_state['cwd']}] {command[:140]}")
            try:
                resp = await asyncio.to_thread(exec_os_command_sync, command, conn_state, payload.get("shell"), as_root)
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
        conn_state["sudo_password"] = ""
        print(f"[DISCONNECTED] {remote}")


async def main_async(host: str, port: int, safe_mode: bool) -> None:
    print(BANNER)
    mode_label = "SAFE MODE (restricted shell)" if safe_mode else "UNRESTRICTED (OS shell + FS + Browser + Root Ready + MCP)"
    print(f"  OS/Shell  : {platform.system()} ({'PowerShell' if sys.platform == 'win32' else 'bash'})")
    print(f"  Listening : ws://{host}:{port}")
    print(f"  Mode      : {mode_label}\nPress Ctrl+C to stop.\n")
    async with websockets.serve(lambda ws: handle_client(ws, safe_mode), host, port, ping_interval=20, ping_timeout=20):
        await asyncio.Future()


def main() -> None:
    parser = argparse.ArgumentParser(description="OMNIFORGE Always-Active OS, Browser & Root Bridge")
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
