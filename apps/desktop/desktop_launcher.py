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
        clean_path = self.path.split("?", 1)[0]
        self.path = clean_path or "/index.html"
        path = self.translate_path(self.path)
        if not os.path.exists(path) or os.path.isdir(path):
            self.path = "/index.html"
        return super().do_GET()

    def log_message(self, format, *args):
        pass


class _ReusableTCPServer(socketserver.ThreadingMixIn, socketserver.TCPServer):
    allow_reuse_address = True
    daemon_threads = True


def is_port_in_use(port: int, host: str = "127.0.0.1") -> bool:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.settimeout(0.5)
        return s.connect_ex((host, port)) == 0


def find_free_port(preferred: int, max_tries: int = 30) -> int:
    for p in range(preferred, preferred + max_tries):
        if not is_port_in_use(p):
            return p
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind(("127.0.0.1", 0))
        return int(s.getsockname()[1])


def start_spa_server(port: int = 3000) -> tuple[int, threading.Thread | None]:
    """Starts reusable static web server for OMNIFORGE UI on an available port."""
    bind_port = port if not is_port_in_use(port) else find_free_port(port + 1)
    server = _ReusableTCPServer(("127.0.0.1", bind_port), SPAHandler)
    logger.info(f"Starting OMNIFORGE Static Web Server on http://127.0.0.1:{bind_port}")

    t = threading.Thread(target=server.serve_forever, daemon=True)
    t.start()
    return bind_port, t


def launch_native_window(app_url: str, title: str = "OMNIFORGE Studio", open_browser: bool = False):
    """Launches OMNIFORGE as its own standalone native Qt Desktop Application window (never Chrome)."""
    if not open_browser:
        # Ensure Qt WebEngine initializes cleanly on root/Kali Linux & Wayland/X11
        if sys.platform != "win32":
            if hasattr(os, "geteuid") and os.geteuid() == 0:
                os.environ.setdefault("QTWEBENGINE_DISABLE_SANDBOX", "1")
            os.environ.setdefault("QT_QPA_PLATFORM", "wayland;xcb")

        try:
            from PySide6.QtCore import QUrl
            from PySide6.QtGui import QAction, QIcon
            from PySide6.QtWidgets import QApplication, QMainWindow
            from PySide6.QtWebEngineWidgets import QWebEngineView
            from PySide6.QtWebEngineCore import QWebEngineSettings

            qt_app = QApplication(sys.argv)
            qt_app.setApplicationName("OMNIFORGE Studio")
            qt_app.setApplicationDisplayName("OMNIFORGE Studio")
            qt_app.setOrganizationName("OMNIFORGE")
            if hasattr(qt_app, "setDesktopFileName"):
                qt_app.setDesktopFileName("dev.omniforge.desktop")

            window = QMainWindow()
            window.setWindowTitle(title)
            window.resize(1500, 950)
            window.setMinimumSize(1024, 660)
            icon_file = ROOT_DIR / "apps" / "desktop" / "icon.png"
            if icon_file.exists():
                window.setWindowIcon(QIcon(str(icon_file)))

            view = QWebEngineView(window)
            s = view.settings()
            s.setAttribute(QWebEngineSettings.WebAttribute.LocalStorageEnabled, True)
            s.setAttribute(QWebEngineSettings.WebAttribute.LocalContentCanAccessRemoteUrls, True)
            s.setAttribute(QWebEngineSettings.WebAttribute.JavascriptCanAccessClipboard, True)

            # Native Desktop Menu Bar
            menubar = window.menuBar()
            file_menu = menubar.addMenu("Studio")
            reload_act = QAction("Reload Studio", window)
            reload_act.triggered.connect(view.reload)
            file_menu.addAction(reload_act)

            fs_act = QAction("Toggle Fullscreen", window)
            fs_act.triggered.connect(lambda: window.showNormal() if window.isFullScreen() else window.showFullScreen())
            file_menu.addAction(fs_act)

            file_menu.addSeparator()
            quit_act = QAction("Quit OMNIFORGE", window)
            quit_act.triggered.connect(qt_app.quit)
            file_menu.addAction(quit_act)

            view.load(QUrl(app_url))
            window.setCentralWidget(view)

            window.show()
            logger.info(f"OMNIFORGE Native Desktop Window launched ({app_url})")
            return qt_app.exec()
        except Exception as e:
            # If accidentally invoked outside the packaged PySide6 venv, re-exec using /opt/omniforge/.venv
            opt_py = Path("/opt/omniforge/.venv/bin/python3")
            if opt_py.is_file() and Path(sys.executable).resolve() != opt_py.resolve():
                logger.info(f"Re-launching inside PySide6 Desktop runtime ({opt_py})...")
                os.execv(str(opt_py), [str(opt_py), str(Path(__file__).resolve()), *sys.argv[1:]])
            logger.error(f"Native Desktop UI runtime (PySide6 + QtWebEngine) unavailable: {e}")
            logger.error("Install dependencies cleanly via: sudo dpkg -i OMNIFORGE_1.0.1_amd64.deb  (or pass --browser to open manually).")
            return 1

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
    parser.add_argument("--browser", action="store_true", help="Open in external web browser instead of native desktop window")
    args, _unknown = parser.parse_known_args()

    # 1. Start Always-Active OS Terminal / Browser / Root WebSocket Bridge
    start_ws_bridge_if_needed(port=args.bridge_port)

    # 2. Start Desktop Backend Sidecar on guaranteed free port
    sidecar_port = find_free_port(args.sidecar_port)
    SPAHandler.SIDECAR_PORT = sidecar_port
    logger.info("Initializing OMNIFORGE Sidecar Engine...")
    ws_init = args.workspace
    if ws_init == "." and ROOT_DIR == Path("/opt/omniforge"):
        ws_init = str(Path.home())
    sidecar = DesktopSidecarServer(
        port=sidecar_port,
        auth_token="web-dev-preview-token",
        is_headless=args.headless,
        workspace_root=ws_init,
    )
    sidecar.start()

    # 3. Start SPA Web Server on guaranteed free port
    actual_web_port, _spa_thread = start_spa_server(port=args.web_port)

    app_url = f"http://127.0.0.1:{actual_web_port}/?sidecarPort={sidecar_port}&sidecarToken={sidecar.auth_token}"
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
        # 4. Launch Standalone Native Desktop Window
        exit_code = launch_native_window(app_url, open_browser=bool(args.browser))
        logger.info("OMNIFORGE Studio closed. Terminating sidecar...")
        sidecar.stop()
        sys.exit(exit_code)


if __name__ == "__main__":
    main()
