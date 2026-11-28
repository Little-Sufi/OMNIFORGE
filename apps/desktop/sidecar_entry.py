"""
Standalone PyInstaller entrypoint for the OMNIFORGE Desktop Sidecar binary.
Bundles omniforge_engine, omniforge_ai, omniforge_connectors, omniforge_plugins,
and omniforge_shared so end-users need zero external Python runtime installed.
"""

from __future__ import annotations

import os
import sys
from pathlib import Path


def _bootstrap_package_paths() -> None:
    if getattr(sys, "frozen", False) and hasattr(sys, "_MEIPASS"):
        base_dir = Path(sys._MEIPASS)
    else:
        base_dir = Path(__file__).resolve().parent.parent.parent

    pkg_dir = base_dir / "packages"
    for pkg in ("agent-engine", "ai-engine", "core-engine", "shared", "connectors", "plugins"):
        cand = pkg_dir / pkg
        if cand.exists() and str(cand) not in sys.path:
            sys.path.insert(0, str(cand))


def main() -> None:
    _bootstrap_package_paths()
    os.environ.setdefault("PYTHONUNBUFFERED", "1")
    from omniforge_engine.desktop.sidecar import main as sidecar_main

    sidecar_main()


if __name__ == "__main__":
    main()
