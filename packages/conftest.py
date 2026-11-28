"""Root pytest path setup for cross-platform monorepo test discovery (Linux & Windows)."""

import sys
from pathlib import Path

_PACKAGES_DIR = Path(__file__).resolve().parent
for _pkg in ("agent-engine", "ai-engine", "core-engine", "shared", "connectors", "plugins"):
    _cand = str(_PACKAGES_DIR / _pkg)
    if _cand not in sys.path:
        sys.path.insert(0, _cand)
