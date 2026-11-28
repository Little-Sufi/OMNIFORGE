#!/usr/bin/env python3
"""
OMNIFORGE Terminal Bridge
─────────────────────────
WebSocket bridge that lets the OMNIFORGE web studio execute shell commands
on your local machine safely.

Usage:
    pip install websockets
    python3 scripts/omniforge_terminal_bridge.py              # default port 8765
    python3 scripts/omniforge_terminal_bridge.py --port 9000  # custom port
    python3 scripts/omniforge_terminal_bridge.py --safe-mode  # restrict to security tools only

Protocol:
    Client → Bridge : {"command": "nmap -sV 192.168.1.1"}
    Bridge → Client : {"stdout": "...", "stderr": "...", "returncode": 0}
"""

import argparse
import asyncio
import json
import shlex
import subprocess
import sys
from pathlib import Path

try:
    import websockets
except ImportError:
    print("[ERROR] websockets library not found. Run: pip install websockets")
    sys.exit(1)

BANNER = r"""
╔══════════════════════════════════════════════════════╗
║           OMNIFORGE Terminal Bridge v1.0             ║
║   WebSocket shell relay for OMNIFORGE Web Studio     ║
╚══════════════════════════════════════════════════════╝
"""

# Commands allowed in --safe-mode
SAFE_COMMANDS = {
    "nmap", "gobuster", "sqlmap", "nuclei", "curl", "wget",
    "ls", "ll", "cat", "head", "tail", "grep", "find",
    "python3", "python", "pip3", "pip",
    "echo", "pwd", "whoami", "hostname",
    "ping", "dig", "host", "nslookup", "whois",
    "netstat", "ss", "lsof", "ps", "top",
    "ffuf", "feroxbuster", "dirb", "nikto", "wfuzz",
    "hydra", "hashcat", "john", "medusa",
    "git", "jq", "yq", "jid",
}

ORIGINS = {
    "https://little-sufi.github.io",
    "http://127.0.0.1",
    "http://localhost",
}


def origin_allowed(origin: str) -> bool:
    if not origin:
        return True  # local/CLI connections with no origin header
    for allowed in ORIGINS:
        if origin.startswith(allowed):
            return True
    return False


async def handle_client(websocket, safe_mode: bool) -> None:
    remote = websocket.remote_address
    origin = websocket.request_headers.get("Origin", "")
    if not origin_allowed(origin):
        print(f"[BLOCKED] Origin '{origin}' not in allowlist — connection rejected.")
        await websocket.close(1008, "Origin not allowed")
        return

    print(f"[CONNECTED] {remote} (origin: {origin or 'none'})")
    try:
        async for raw_msg in websocket:
            try:
                payload = json.loads(raw_msg)
            except json.JSONDecodeError:
                await websocket.send(json.dumps({
                    "stdout": "", "stderr": "Invalid JSON payload", "returncode": -1
                }))
                continue

            command = str(payload.get("command", "")).strip()
            if not command:
                await websocket.send(json.dumps({
                    "stdout": "", "stderr": "No command provided", "returncode": -1
                }))
                continue

            # Safe-mode guard
            if safe_mode:
                try:
                    first_token = shlex.split(command)[0].split("/")[-1]  # handle /usr/bin/nmap → nmap
                except (ValueError, IndexError):
                    first_token = command.split()[0] if command.split() else ""
                if first_token not in SAFE_COMMANDS:
                    await websocket.send(json.dumps({
                        "stdout": "",
                        "stderr": f"[SAFE MODE] Command '{first_token}' is not in the allowed list.",
                        "returncode": -1
                    }))
                    print(f"[SAFE MODE BLOCKED] {command}")
                    continue

            print(f"[CMD] $ {command[:160]}")
            try:
                result = subprocess.run(
                    command,
                    shell=True,
                    capture_output=True,
                    text=True,
                    timeout=120,
                    cwd=Path.home(),
                )
                resp = {
                    "stdout":     result.stdout[-8000:] if result.stdout else "",
                    "stderr":     result.stderr[-2000:] if result.stderr else "",
                    "returncode": result.returncode,
                }
            except subprocess.TimeoutExpired:
                resp = {"stdout": "", "stderr": "Command timed out (120 s)", "returncode": -1}
            except Exception as exc:
                resp = {"stdout": "", "stderr": str(exc), "returncode": -1}

            await websocket.send(json.dumps(resp))
            print(f"[DONE] rc={resp['returncode']} stdout={len(resp['stdout'])} bytes stderr={len(resp['stderr'])} bytes")

    except websockets.exceptions.ConnectionClosedOK:
        pass
    except Exception as exc:
        print(f"[ERROR] {exc}")
    finally:
        print(f"[DISCONNECTED] {remote}")


async def main_async(host: str, port: int, safe_mode: bool) -> None:
    print(BANNER)
    mode_label = "SAFE MODE (restricted commands)" if safe_mode else "UNRESTRICTED (all shell commands)"
    print(f"  Listening : ws://{host}:{port}")
    print(f"  Mode      : {mode_label}")
    print(f"  Allowed origins: {', '.join(sorted(ORIGINS))} (and localhost variants)")
    print(f"\nPress Ctrl+C to stop.\n")

    handler = lambda ws: handle_client(ws, safe_mode)
    async with websockets.serve(handler, host, port):
        await asyncio.Future()  # run forever


def main() -> None:
    parser = argparse.ArgumentParser(description="OMNIFORGE Terminal Bridge — WebSocket shell relay")
    parser.add_argument("--host",      default="127.0.0.1",  help="Host to bind (default: 127.0.0.1)")
    parser.add_argument("--port", "-p", type=int, default=8765, help="WebSocket port (default: 8765)")
    parser.add_argument("--safe-mode", action="store_true",   help="Restrict commands to security tool whitelist")
    args = parser.parse_args()
    try:
        asyncio.run(main_async(args.host, args.port, args.safe_mode))
    except KeyboardInterrupt:
        print("\n[Stopped] Terminal bridge shut down cleanly.")


if __name__ == "__main__":
    main()
