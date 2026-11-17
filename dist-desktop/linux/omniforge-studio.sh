#!/usr/bin/env bash
# OMNIFORGE Studio Linux Local Launcher
set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(cd "$SCRIPT_DIR/../.." && pwd)"

echo "=== Launching OMNIFORGE Studio ==="
cd "$PROJECT_ROOT"

if command -v python3 >/dev/null 2>&1; then
    PYTHON_CMD="python3"
elif command -v python >/dev/null 2>&1; then
    PYTHON_CMD="python"
else
    echo "Error: Python 3 not found in PATH."
    exit 1
fi

exec "$PYTHON_CMD" "apps/desktop/desktop_launcher.py" "$@"
