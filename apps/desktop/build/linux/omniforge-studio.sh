#!/usr/bin/env bash
set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
if [ -d "$SCRIPT_DIR/packages" ]; then
    PROJECT_ROOT="$SCRIPT_DIR"
else
    PROJECT_ROOT="$(cd "$SCRIPT_DIR/../.." && pwd)"
fi

cd "$PROJECT_ROOT"
export PYTHONPATH="$PROJECT_ROOT/packages/agent-engine:$PROJECT_ROOT/packages/ai-engine:$PROJECT_ROOT/packages/core-engine:$PROJECT_ROOT/packages/shared:$PROJECT_ROOT/packages/connectors:$PROJECT_ROOT/packages/plugins"

if command -v python3 >/dev/null 2>&1; then
    PYTHON_CMD="python3"
elif command -v python >/dev/null 2>&1; then
    PYTHON_CMD="python"
else
    echo "Error: Python 3 not found in PATH."
    exit 1
fi

exec "$PYTHON_CMD" "apps/desktop/desktop_launcher.py" "$@"
