#!/usr/bin/env bash
# OMNIFORGE Linux Package Installer & Setup Script
# Supports: Debian, Ubuntu, Kali Linux, Fedora, Arch Linux

set -e

APP_NAME="omniforge"
BIN_DIR="/usr/local/bin"
DESKTOP_DIR="/usr/share/applications"
ICON_DIR="/usr/share/icons/hicolor/512x512/apps"

echo "=== OMNIFORGE Studio Desktop Installer ==="

# Check for root/sudo
if [ "$EUID" -ne 0 ]; then
  echo "Please run as root or with sudo to install system packages."
  exit 1
fi

echo "Installing binary to $BIN_DIR/$APP_NAME..."
mkdir -p "$BIN_DIR"
install -m 755 "$APP_NAME" "$BIN_DIR/$APP_NAME"

echo "Installing desktop entry to $DESKTOP_DIR..."
mkdir -p "$DESKTOP_DIR"
install -m 644 "dev.omniforge.desktop.desktop" "$DESKTOP_DIR/dev.omniforge.desktop.desktop"

echo "Installing application icon to $ICON_DIR..."
mkdir -p "$ICON_DIR"
if [ -f "icon.png" ]; then
  install -m 644 "icon.png" "$ICON_DIR/omniforge.png"
fi

update-desktop-database "$DESKTOP_DIR" || true

echo "=== Installation Successful! ==="
echo "You can now launch OMNIFORGE from your application menu or run 'omniforge' in terminal."
