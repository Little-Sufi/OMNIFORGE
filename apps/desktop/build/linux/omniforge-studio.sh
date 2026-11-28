#!/usr/bin/env bash
set -e

if [ -d "/opt/omniforge/packages" ]; then
    PROJECT_ROOT="/opt/omniforge"
else
    SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
    if [ -d "$SCRIPT_DIR/packages" ]; then
        PROJECT_ROOT="$SCRIPT_DIR"
    else
        PROJECT_ROOT="$(cd "$SCRIPT_DIR/../../.." && pwd)"
    fi
fi

cd "$PROJECT_ROOT"
export PYTHONPATH="$PROJECT_ROOT/packages/agent-engine:$PROJECT_ROOT/packages/ai-engine:$PROJECT_ROOT/packages/core-engine:$PROJECT_ROOT/packages/shared:$PROJECT_ROOT/packages/connectors:$PROJECT_ROOT/packages/plugins"

if [ -x "$PROJECT_ROOT/.venv/bin/python3" ]; then
    PYTHON_CMD="$PROJECT_ROOT/.venv/bin/python3"
elif [ -x "/opt/omniforge/.venv/bin/python3" ]; then
    PYTHON_CMD="/opt/omniforge/.venv/bin/python3"
elif command -v python3 >/dev/null 2>&1; then
    PYTHON_CMD="python3"
else
    echo "Error: Python 3 not found in PATH."
    exit 1
fi

if [ "$(id -u)" -eq 0 ]; then
    export QTWEBENGINE_DISABLE_SANDBOX=1
fi
export QT_QPA_PLATFORM="${QT_QPA_PLATFORM:-wayland;xcb}"

exec "$PYTHON_CMD" "$PROJECT_ROOT/apps/desktop/desktop_launcher.py" "$@"
