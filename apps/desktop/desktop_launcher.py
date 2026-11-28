#!/usr/bin/env python3
"""
OMNIFORGE Desktop Application Launcher
Native Desktop Studio packaging the local loopback sidecar, SPA static server,
and Chromium desktop window (PySide6 WebEngine / Edge App Mode).
"""

from __future__ import annotations
import argparse
import http.server
import logging
import os
import socket
import socketserver
import subprocess
import sys
import threading
import time
from pathlib import Path

# Setup logging
logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger("omniforge.desktop")

# Resolve repository root
ROOT_DIR = Path(__file__).resolve().parent.parent.parent
_WEB_DIST = ROOT_DIR / "apps" / "web" / "dist"
DIST_DIR = _WEB_DIST if _WEB_DIST.exists() else (ROOT_DIR / "docs")

# Add packages to path
for _pkg in ("agent-engine", "ai-engine", "connectors", "plugins", "core-engine", "shared"):
    _p = ROOT_DIR / "packages" / _pkg
    if _p.exists():
        sys.path.insert(0, str(_p))

from omniforge_engine.desktop.sidecar import DesktopSidecarServer


class SPAHandler(http.server.SimpleHTTPRequestHandler):
    """HTTP Request Handler with SPA fallback and transparent /api sidecar proxy."""

    SIDECAR_PORT = 8484

    def __init__(self, *args, directory=None, **kwargs):
        super().__init__(*args, directory=str(DIST_DIR), **kwargs)

    def _is_api_route(self) -> bool:
        return self.path.startswith("/api/") or self.path == "/health"

    def _proxy_to_sidecar(self, method: str) -> None:
        import urllib.error
        import urllib.request
        url = f"http://127.0.0.1:{self.SIDECAR_PORT}{self.path}"
        length = int(self.headers.get("Content-Length", 0) or 0)
        body = self.rfile.read(length) if length > 0 else None
        hdrs = {}
        for k in ("Content-Type", "X-Omniforge-Token", "Authorization", "Accept"):
            if self.headers.get(k):
                hdrs[k] = self.headers.get(k)
        req = urllib.request.Request(url, data=body, headers=hdrs, method=method)
        try:
            with urllib.request.urlopen(req, timeout=120) as resp:
                data = resp.read()
                self.send_response(resp.status)
                for h, v in resp.headers.items():
                    if h.lower() not in ("transfer-encoding", "connection", "server", "date"):
                        self.send_header(h, v)
                self.end_headers()
                self.wfile.write(data)
        except urllib.error.HTTPError as err:
            data = err.read()
            self.send_response(err.code)
            self.send_header("Content-Type", err.headers.get("Content-Type", "application/json"))
            self.end_headers()
            self.wfile.write(data)
        except Exception as exc:
            err_payload = f'{{"error": "Sidecar proxy error: {exc}"}}'.encode("utf-8")
            self.send_response(502)
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            self.wfile.write(err_payload)

    def do_OPTIONS(self):
        if self._is_api_route():
            return self._proxy_to_sidecar("OPTIONS")
        self.send_response(204)
        self.end_headers()

    def do_POST(self):
        if self._is_api_route():
            return self._proxy_to_sidecar("POST")
        self.send_error(404)

    def do_PUT(self):
        if self._is_api_route():
            return self._proxy_to_sidecar("PUT")
        self.send_error(404)

    def do_DELETE(self):
        if self._is_api_route():
            return self._proxy_to_sidecar("DELETE")
        self.send_error(404)

    def do_GET(self):
        if self._is_api_route():
            return self._proxy_to_sidecar("GET")
        path = self.translate_path(self.path)
        if not os.path.exists(path) or os.path.isdir(path):
            self.path = "/index.html"
        return super().do_GET()

    def log_message(self, format, *args):
        pass


def is_port_in_use(port: int, host: str = "127.0.0.1") -> bool:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.settimeout(0.5)
        return s.connect_ex((host, port)) == 0


def start_spa_server(port: int = 3000) -> threading.Thread:
    """Starts static web server for OMNIFORGE UI."""
    if is_port_in_use(port):
        logger.info(f"Port {port} already has a running service. Reusing existing server.")
        return None

    handler = SPAHandler
    server = socketserver.TCPServer(("127.0.0.1", port), handler)
    logger.info(f"Starting OMNIFORGE Static Web Server on http://127.0.0.1:{port}")

    t = threading.Thread(target=server.serve_forever, daemon=True)
    t.start()
    return t


def launch_native_window(app_url: str, title: str = "OMNIFORGE Studio"):
    """Launches the desktop GUI window using PySide6 WebEngine or Edge App Mode."""
    try:
        from PySide6.QtCore import QUrl
        from PySide6.QtGui import QIcon
        from PySide6.QtWidgets import QApplication, QMainWindow
        from PySide6.QtWebEngineWidgets import QWebEngineView

        qt_app = QApplication(sys.argv)
        qt_app.setApplicationName("OMNIFORGE")
        qt_app.setOrganizationName("OMNIFORGE")

        window = QMainWindow()
        window.setWindowTitle(title)
        window.resize(1500, 950)

        # Set minimum size
        window.setMinimumSize(1100, 700)

        view = QWebEngineView(window)
        view.load(QUrl(app_url))
        window.setCentralWidget(view)

        window.show()
        logger.info(f"OMNIFORGE Studio GUI window launched ({app_url})")
        return qt_app.exec()
    except Exception as e:
        logger.warning(f"Could not initialize PySide6 WebEngine GUI ({e}). Falling back to browser app mode.")
        if sys.platform == "win32":
            edge_path = r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"
            if os.path.exists(edge_path):
                subprocess.Popen([edge_path, f"--app={app_url}", "--window-size=1500,950"])
                return 0
        elif sys.platform == "darwin":
            chrome_mac = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
            if os.path.exists(chrome_mac):
                subprocess.Popen([chrome_mac, f"--app={app_url}", "--window-size=1500,950"])
                return 0
        else:
            import shutil
            for br in ("google-chrome", "chromium", "chromium-browser", "microsoft-edge"):
                found = shutil.which(br)
                if found:
                    subprocess.Popen([found, f"--app={app_url}", "--window-size=1500,950"])
                    return 0
        import webbrowser
        webbrowser.open(app_url)
        return 0


def start_ws_bridge_if_needed(port: int = 8765) -> None:
    """Ensures the native OS WebSocket bridge (ws://127.0.0.1:8765) is always active."""
    if is_port_in_use(port):
        logger.info(f"OS Terminal Bridge already active on ws://127.0.0.1:{port}")
        return
    bridge_script = ROOT_DIR / "scripts" / "omniforge_terminal_bridge.py"
    if not bridge_script.exists():
        logger.warning(f"Bridge script not found at {bridge_script}")
        return
    try:
        kwargs = {"stdout": subprocess.DEVNULL, "stderr": subprocess.DEVNULL}
        if sys.platform != "win32":
            kwargs["start_new_session"] = True
        subprocess.Popen([sys.executable, str(bridge_script), "--port", str(port)], **kwargs)
        logger.info(f"Started Always-Active OS Terminal Bridge on ws://127.0.0.1:{port}")
    except Exception as exc:
        logger.warning(f"Could not start OS Terminal Bridge: {exc}")


def main():
    parser = argparse.ArgumentParser(description="OMNIFORGE Desktop Application Launcher")
    parser.add_argument("--web-port", type=int, default=3000, help="Port for web studio interface")
    parser.add_argument("--sidecar-port", type=int, default=8484, help="Port for desktop backend sidecar")
    parser.add_argument("--bridge-port", type=int, default=8765, help="Port for always-active OS WebSocket bridge")
    parser.add_argument("--workspace", type=str, default=".", help="Initial workspace folder path")
    parser.add_argument("--headless", action="store_true", help="Run without opening GUI window")
    args = parser.parse_args()

    SPAHandler.SIDECAR_PORT = args.sidecar_port

    # 1. Start Always-Active OS Terminal / Browser / Root WebSocket Bridge
    start_ws_bridge_if_needed(port=args.bridge_port)

    # 2. Start Desktop Backend Sidecar
    logger.info("Initializing OMNIFORGE Sidecar Engine...")
    sidecar = DesktopSidecarServer(
        port=args.sidecar_port,
        auth_token="web-dev-preview-token",
        is_headless=args.headless,
        workspace_root=args.workspace,
    )
    sidecar.start()

    # 3. Start SPA Web Server
    spa_thread = start_spa_server(port=args.web_port)

    app_url = f"http://127.0.0.1:{args.web_port}"
    logger.info(f"OMNIFORGE Studio is ready at {app_url}")
    logger.info(f"Sidecar API is active at http://127.0.0.1:{args.sidecar_port} (Token: {sidecar.auth_token[:8]}...)")

    if args.headless:
        print("\n========================================================")
        print("  OMNIFORGE Studio running in HEADLESS mode.")
        print(f"  Access UI at: {app_url}")
        print("  Press Ctrl+C to terminate.")
        print("========================================================\n")
        try:
            while True:
                time.sleep(1)
        except KeyboardInterrupt:
            logger.info("Stopping OMNIFORGE Headless Server...")
            sidecar.stop()
            sys.exit(0)
    else:
        # 3. Launch Native Desktop Window
        exit_code = launch_native_window(app_url)
        logger.info("OMNIFORGE Studio closed. Terminating sidecar...")
        sidecar.stop()
        sys.exit(exit_code)


if __name__ == "__main__":
    main()
