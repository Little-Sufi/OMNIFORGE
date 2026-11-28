#!/usr/bin/env python3
"""
OMNIFORGE Terminal Bridge
=========================
A local WebSocket server that lets the OMNIFORGE browser studio execute
shell commands on your machine and stream results back.

Usage:
    python3 scripts/omniforge_terminal_bridge.py
    python3 scripts/omniforge_terminal_bridge.py --port 8765
    python3 scripts/omniforge_terminal_bridge.py --port 8765 --safe-mode

Requirements:
    pip3 install websockets
"""

import argparse
import asyncio
import json
import subprocess
import sys

BANNER = r"""
  ___  __  __ _   _ ___ ___  ___  ____   ____ _____
 / _ \|  \/  | \ | |_ _|  \/  | |  _ \ / ___| ____|
| | | | |\/| |  \| || || |\/| | | |_) | |  _|  _|
| |_| | |  | | |\  || || |  | | |  __/| |_| | |___
 \___/|_|  |_|_| \_|___|_|  |_| |_|    \____|_____|

OMNIFORGE Terminal Bridge
  Listening on ws://127.0.0.1:{port}
  Safe mode: {safe}
  Allowed origins: https://little-sufi.github.io, http://127.0.0.1:*, http://localhost:*

Press Ctrl+C to stop.
"""

SAFE_MODE_WHITELIST = {
    "nmap", "gobuster", "sqlmap", "nuclei", "curl", "wget",
    "ls", "cat", "python3", "pip3", "echo", "pwd", "whoami",
    "ping", "dig", "host", "whois", "netstat", "ss"
}

ALLOWED_ORIGINS = [
    "https://little-sufi.github.io",
    "http://127.0.0.1",
    "http://localhost",
]


def origin_allowed(origin: str) -> bool:
    if origin is None:
        return True
    for allowed in ALLOWED_ORIGINS:
        if origin.startswith(allowed):
            return True
    return False


def command_allowed_safe(command: str) -> bool:
    """Check whether the first token of the command is in the whitelist."""
    first_token = command.strip().split()[0] if command.strip() else ""
    base = first_token.split("/")[-1]  # strip path prefix like /usr/bin/nmap -> nmap
    return base in SAFE_MODE_WHITELIST


async def handle_client(websocket, safe_mode: bool):
    """Handle a single WebSocket client connection."""
    remote = getattr(websocket, "remote_address", ("unknown", 0))
    print(f"[+] Client connected: {remote[0]}:{remote[1]}")
    try:
        async for raw_message in websocket:
            try:
                payload = json.loads(raw_message)
            except json.JSONDecodeError:
                await websocket.send(json.dumps({
                    "stdout": "",
                    "stderr": "Invalid JSON payload.",
                    "returncode": -1
                }))
                continue

            command = payload.get("command", "").strip()
            if not command:
                await websocket.send(json.dumps({
                    "stdout": "",
                    "stderr": "No command provided.",
                    "returncode": -1
                }))
                continue

            if safe_mode and not command_allowed_safe(command):
                first_token = command.split()[0]
                await websocket.send(json.dumps({
                    "stdout": "",
                    "stderr": (
                        f"Safe mode is ON. Command '{first_token}' is not in the whitelist. "
                        f"Allowed: {', '.join(sorted(SAFE_MODE_WHITELIST))}"
                    ),
                    "returncode": -1
                }))
                continue

            print(f"[>] Running: {command}")
            try:
                result = subprocess.run(
                    command,
                    shell=True,
                    capture_output=True,
                    text=True,
                    timeout=60
                )
                response = {
                    "stdout": result.stdout,
                    "stderr": result.stderr,
                    "returncode": result.returncode
                }
            except subprocess.TimeoutExpired:
                response = {
                    "stdout": "",
                    "stderr": "Command timed out after 60 seconds.",
                    "returncode": -1
                }
            except Exception as exc:
                response = {
                    "stdout": "",
                    "stderr": f"Execution error: {exc}",
                    "returncode": -1
                }

            print(f"[<] Exit {response['returncode']}")
            await websocket.send(json.dumps(response))

    except Exception as exc:
        print(f"[-] Client error: {exc}")
    finally:
        print(f"[-] Client disconnected: {remote[0]}:{remote[1]}")


async def main():
    parser = argparse.ArgumentParser(
        description="OMNIFORGE Terminal Bridge — WebSocket shell executor."
    )
    parser.add_argument(
        "--port",
        type=int,
        default=8765,
        help="Port to listen on (default: 8765)."
    )
    parser.add_argument(
        "--safe-mode",
        action="store_true",
        default=False,
        help="Restrict commands to a safe whitelist (nmap, gobuster, sqlmap, nuclei, curl, wget, ls, cat, python3, pip3, ...)."
    )
    args = parser.parse_args()

    print(BANNER.format(port=args.port, safe="ON" if args.safe_mode else "OFF"))

    try:
        import websockets
    except ImportError:
        print("ERROR: 'websockets' library not found.")
        print("Install it with:  pip3 install websockets")
        sys.exit(1)

    async def handler(websocket):
        origin = None
        if hasattr(websocket, "request_headers"):
            origin = websocket.request_headers.get("Origin", None)
        elif hasattr(websocket, "origin"):
            origin = websocket.origin

        if not origin_allowed(origin):
            print(f"[!] Rejected connection from disallowed origin: {origin}")
            await websocket.close(1008, "Origin not allowed")
            return

        await handle_client(websocket, safe_mode=args.safe_mode)

    async with websockets.serve(handler, "127.0.0.1", args.port):
        await asyncio.Future()  # run forever


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("\n[OMNIFORGE Bridge] Stopped.")
