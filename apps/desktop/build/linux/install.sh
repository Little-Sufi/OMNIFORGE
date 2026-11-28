#!/usr/bin/env bash
set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
APP_NAME="omniforge"
BIN_DIR="/usr/local/bin"
DESKTOP_DIR="/usr/share/applications"
ICON_DIR="/usr/share/icons/hicolor/512x512/apps"

if [ "$EUID" -ne 0 ]; then
  echo "Please run as root or with sudo to install system packages."
  exit 1
fi

mkdir -p "$BIN_DIR" "$DESKTOP_DIR" "$ICON_DIR"
if [ -f "$SCRIPT_DIR/$APP_NAME" ]; then
  install -m 755 "$SCRIPT_DIR/$APP_NAME" "$BIN_DIR/$APP_NAME"
elif [ -f "$SCRIPT_DIR/omniforge-studio.sh" ]; then
  install -m 755 "$SCRIPT_DIR/omniforge-studio.sh" "$BIN_DIR/$APP_NAME"
fi

if [ -f "$SCRIPT_DIR/dev.omniforge.desktop.desktop" ]; then
  install -m 644 "$SCRIPT_DIR/dev.omniforge.desktop.desktop" "$DESKTOP_DIR/dev.omniforge.desktop.desktop"
fi
if [ -f "$SCRIPT_DIR/icon.png" ]; then
  install -m 644 "$SCRIPT_DIR/icon.png" "$ICON_DIR/omniforge.png"
fi

update-desktop-database "$DESKTOP_DIR" || true
echo "Installation successful."
