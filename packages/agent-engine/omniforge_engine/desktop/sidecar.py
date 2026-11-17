from __future__ import annotations
import argparse
import asyncio
import json
import logging
import secrets
import sys
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer
from typing import Any, Dict, Optional

from ..platform.adapter import OperatingSystemIntegrationEngine
from ..platform.tool_detector import NativeSystemToolDetector
from .local_ai import LocalAIServiceDetector

logger = logging.getLogger("omniforge.desktop.sidecar")


class SidecarAuthHandler(BaseHTTPRequestHandler):
    """
    HTTP Request Handler strictly requiring dynamic session token authentication.
    Binds only to 127.0.0.1 and rejects unauthenticated local network traffic.
    """

    server_instance: DesktopSidecarServer

    def _send_json(self, status: int, data: Dict[str, Any]) -> None:
        payload = json.dumps(data).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(payload)))
        self.send_header("Access-Control-Allow-Origin", "http://localhost:3000")
        self.send_header("Access-Control-Allow-Headers", "X-Omniforge-Token, Authorization, Content-Type")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.end_headers()
        self.wfile.write(payload)

    def do_OPTIONS(self) -> None:
        self.send_response(204)
        self.send_header("Access-Control-Allow-Origin", "http://localhost:3000")
        self.send_header("Access-Control-Allow-Headers", "X-Omniforge-Token, Authorization, Content-Type")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.end_headers()

    def _verify_auth(self) -> bool:
        token = self.headers.get("X-Omniforge-Token")
        if not token:
            auth_header = self.headers.get("Authorization", "")
            if auth_header.startswith("Bearer "):
                token = auth_header[7:].strip()

        expected = self.server_instance.auth_token
        return bool(token and secrets.compare_digest(token, expected))

    def do_GET(self) -> None:
        if not self._verify_auth():
            self._send_json(401, {"error": "Unauthorized: Invalid or missing X-Omniforge-Token."})
            return

        if self.path == "/health":
            self._send_json(200, {
                "status": "healthy",
                "mode": "headless" if self.server_instance.is_headless else "desktop-sidecar",
                "port": self.server_instance.port,
            })
        elif self.path == "/api/system":
            sys_info = self.server_instance.platform_engine.get_system_info()
            self._send_json(200, sys_info.to_dict())
        elif self.path == "/api/tools":
            tools = self.server_instance.tool_detector.detect_all()
            self._send_json(200, {"tools": [t.to_dict() for t in tools]})
        elif self.path == "/api/local-ai":
            ai_status = self.server_instance.local_ai_detector.get_combined_status()
            self._send_json(200, ai_status)
        else:
            self._send_json(404, {"error": f"Endpoint not found: {self.path}"})

    def do_POST(self) -> None:
        if not self._verify_auth():
            self._send_json(401, {"error": "Unauthorized: Invalid or missing X-Omniforge-Token."})
            return

        if self.path == "/api/shutdown":
            self._send_json(200, {"message": "Sidecar server shutting down gracefully."})
            threading.Thread(target=self.server_instance.stop).start()
        else:
            self._send_json(404, {"error": f"Endpoint not found: {self.path}"})

    def log_message(self, format: str, *args: Any) -> None:
        logger.debug(format % args)


class DesktopSidecarServer:
    """
    Local sidecar and headless server process for OMNIFORGE.
    Guarantees strict 127.0.0.1 binding, dynamic session authentication tokens,
    and graceful shutdown.
    """

    def __init__(
        self,
        port: int = 8484,
        auth_token: Optional[str] = None,
        is_headless: bool = False,
    ):
        self.host = "127.0.0.1"  # Never expose to 0.0.0.0 or outside interfaces
        self.port = port
        self.auth_token = auth_token or secrets.token_hex(24)
        self.is_headless = is_headless

        self.platform_engine = OperatingSystemIntegrationEngine()
        self.tool_detector = NativeSystemToolDetector()
        self.local_ai_detector = LocalAIServiceDetector()

        self._server: Optional[HTTPServer] = None
        self._thread: Optional[threading.Thread] = None
        self._is_running = False

    def start(self) -> None:
        """Starts the sidecar server in a dedicated background thread."""
        handler_class = SidecarAuthHandler
        handler_class.server_instance = self

        self._server = HTTPServer((self.host, self.port), handler_class)
        self._is_running = True
        self._thread = threading.Thread(target=self._server.serve_forever, daemon=True)
        self._thread.start()
        logger.info(f"OMNIFORGE Desktop Sidecar running on http://{self.host}:{self.port}")

    def stop(self) -> None:
        """Gracefully terminates the background server."""
        if self._server and self._is_running:
            self._is_running = False
            self._server.shutdown()
            self._server.server_close()
            logger.info("OMNIFORGE Desktop Sidecar stopped.")

    def is_running(self) -> bool:
        return self._is_running


def main() -> None:
    parser = argparse.ArgumentParser(description="OMNIFORGE Desktop Sidecar & Headless Server")
    parser.add_argument("--port", type=int, default=8484, help="Port to bind (default 8484)")
    parser.add_argument("--token", type=str, default=None, help="Custom auth token (generated if omitted)")
    parser.add_argument("--headless", action="store_true", help="Run in headless server mode")
    args = parser.parse_args()

    server = DesktopSidecarServer(port=args.port, auth_token=args.token, is_headless=args.headless)
    server.start()

    print(f"[OMNIFORGE SIDECAR] Listening on http://127.0.0.1:{args.port}")
    print(f"[OMNIFORGE SIDECAR] Auth Token: {server.auth_token}")
    print(f"[OMNIFORGE SIDECAR] Mode: {'Headless Server' if args.headless else 'Desktop Sidecar'}")

    try:
        while server.is_running():
            import time
            time.sleep(1.0)
    except KeyboardInterrupt:
        print("\n[OMNIFORGE SIDECAR] Shutting down...")
        server.stop()


if __name__ == "__main__":
    main()
