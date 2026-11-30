#!/usr/bin/env python3
"""
OMNIFORGE Always-Active Bridge Service Installer (Linux, macOS, Windows)
Registers and starts the local WebSocket Terminal/PC/Browser/Root bridge daemon
so OMNIFORGE Web & Desktop Studio always connect automatically at boot/login.
"""

from __future__ import annotations

import argparse
import os
import platform
import shutil
import subprocess
import sys
from pathlib import Path

BRIDGE_SCRIPT = Path(__file__).resolve().parent / "omniforge_terminal_bridge.py"


def _ensure_websockets() -> None:
    try:
        import websockets  # noqa: F401
    except ImportError:
        subprocess.check_call([sys.executable, "-m", "pip", "install", "--quiet", "websockets"])


def install_linux(port: int) -> None:
    service_dir = Path.home() / ".config" / "systemd" / "user"
    service_dir.mkdir(parents=True, exist_ok=True)
    unit_path = service_dir / "omniforge-bridge.service"
    unit_path.write_text(
        "[Unit]\n"
        "Description=OMNIFORGE Always-Active OS Terminal & Root Bridge\n"
        "After=network.target\n\n"
        "[Service]\n"
        f"ExecStart={sys.executable} {BRIDGE_SCRIPT} --port {port}\n"
        "Restart=always\n"
        "RestartSec=2\n"
        f"Environment=PATH={os.environ.get('PATH', '/usr/local/bin:/usr/bin:/bin')}\n\n"
        "[Install]\n"
        "WantedBy=default.target\n",
        encoding="utf-8",
    )

    autostart_dir = Path.home() / ".config" / "autostart"
    autostart_dir.mkdir(parents=True, exist_ok=True)
    (autostart_dir / "omniforge-bridge.desktop").write_text(
        "[Desktop Entry]\n"
        "Type=Application\n"
        "Name=OMNIFORGE Terminal Bridge\n"
        f"Exec={sys.executable} {BRIDGE_SCRIPT} --port {port}\n"
        "Hidden=false\n"
        "NoDisplay=true\n"
        "X-GNOME-Autostart-enabled=true\n",
        encoding="utf-8",
    )

    if shutil.which("systemctl"):
        try:
            subprocess.run(["systemctl", "--user", "daemon-reload"], check=True)
            subprocess.run(["systemctl", "--user", "enable", "--now", "omniforge-bridge.service"], check=True)
            subprocess.run(["systemctl", "--user", "restart", "omniforge-bridge.service"], check=True)
            print(f"[OK] Systemd user service active: {unit_path}")
            return
        except Exception as exc:
            print(f"[WARN] systemd --user fallback to background launch ({exc})")

    subprocess.Popen([sys.executable, str(BRIDGE_SCRIPT), "--port", str(port)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)
    print(f"[OK] Started OMNIFORGE bridge in background on port {port}.")


def install_macos(port: int) -> None:
    agents_dir = Path.home() / "Library" / "LaunchAgents"
    agents_dir.mkdir(parents=True, exist_ok=True)
    plist_path = agents_dir / "dev.omniforge.bridge.plist"
    plist_path.write_text(
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">\n'
        '<plist version="1.0"><dict>\n'
        '  <key>Label</key><string>dev.omniforge.bridge</string>\n'
        '  <key>ProgramArguments</key><array>\n'
        f'    <string>{sys.executable}</string>\n'
        f'    <string>{BRIDGE_SCRIPT}</string>\n'
        f'    <string>--port</string><string>{port}</string>\n'
        '  </array>\n'
        '  <key>RunAtLoad</key><true/>\n'
        '  <key>KeepAlive</key><true/>\n'
        '</dict></plist>\n',
        encoding="utf-8",
    )
    subprocess.run(["launchctl", "unload", str(plist_path)], capture_output=True)
    subprocess.run(["launchctl", "load", "-w", str(plist_path)], check=True)
    print(f"[OK] macOS LaunchAgent loaded & active: {plist_path}")


def install_windows(port: int) -> None:
    pyw = str(Path(sys.executable).with_name("pythonw.exe"))
    py_bin = pyw if os.path.exists(pyw) else sys.executable
    startup_dir = Path(os.environ.get("APPDATA", str(Path.home()))) / "Microsoft" / "Windows" / "Start Menu" / "Programs" / "Startup"
    startup_dir.mkdir(parents=True, exist_ok=True)
    vbs_path = startup_dir / "OMNIFORGE-Bridge.vbs"
    vbs_path.write_text(
        f'CreateObject("WScript.Shell").Run """{py_bin}"" ""{BRIDGE_SCRIPT}"" --port {port}", 0, False\r\n',
        encoding="utf-8",
    )
    subprocess.run(["wscript.exe", str(vbs_path)], capture_output=True)
    print(f"[OK] Windows Startup service installed & launched: {vbs_path}")


def main() -> None:
    parser = argparse.ArgumentParser(description="Install always-active OMNIFORGE OS Terminal Bridge")
    parser.add_argument("--port", type=int, default=8765)
    args = parser.parse_args()
    _ensure_websockets()
    sys_name = platform.system().lower()
    if sys_name == "linux":
        install_linux(args.port)
    elif sys_name == "darwin":
        install_macos(args.port)
    elif sys_name == "windows":
        install_windows(args.port)
    else:
        raise RuntimeError(f"Unsupported OS: {platform.system()}")


if __name__ == "__main__":
    main()
