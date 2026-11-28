#!/usr/bin/env bash
set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(cd "$SCRIPT_DIR/../../../.." && pwd)"
cd "$PROJECT_ROOT"

export PYTHONPATH="$PROJECT_ROOT/packages/agent-engine:$PROJECT_ROOT/packages/ai-engine:$PROJECT_ROOT/packages/core-engine:$PROJECT_ROOT/packages/shared:$PROJECT_ROOT/packages/connectors:$PROJECT_ROOT/packages/plugins"

if [ ! -d "$PROJECT_ROOT/.venv" ] && command -v python3 >/dev/null 2>&1; then
    python3 -m venv "$PROJECT_ROOT/.venv" || true
    if [ -x "$PROJECT_ROOT/.venv/bin/pip" ] && [ -f "$PROJECT_ROOT/requirements.txt" ]; then
        "$PROJECT_ROOT/.venv/bin/pip" install --upgrade pip --quiet || true
        "$PROJECT_ROOT/.venv/bin/pip" install -r "$PROJECT_ROOT/requirements.txt" --quiet || true
    fi
fi

PYTHON_CMD="${PROJECT_ROOT}/.venv/bin/python3"
[ -x "$PYTHON_CMD" ] || PYTHON_CMD="$(command -v python3)"
if [ ! -f "$HOME/Library/LaunchAgents/dev.omniforge.bridge.plist" ] && [ -f "$PROJECT_ROOT/scripts/install_bridge_service.py" ]; then
    "$PYTHON_CMD" "$PROJECT_ROOT/scripts/install_bridge_service.py" --port 8765 || true
fi
exec "$PYTHON_CMD" "$PROJECT_ROOT/apps/desktop/desktop_launcher.py" "$@"
