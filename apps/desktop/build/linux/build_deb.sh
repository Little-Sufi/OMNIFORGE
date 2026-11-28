#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ROOT_DIR="$(cd "$SCRIPT_DIR/../../../.." && pwd)"
PKG_NAME="omniforge-studio"
VERSION="1.0.0"
ARCH="amd64"
BUILD_ROOT="/tmp/${PKG_NAME}_${VERSION}_${ARCH}"
OUT_DEB="$SCRIPT_DIR/${PKG_NAME}_${VERSION}_${ARCH}.deb"

rm -rf "$BUILD_ROOT"
mkdir -p "$BUILD_ROOT/DEBIAN"
mkdir -p "$BUILD_ROOT/opt/omniforge/apps/desktop"
mkdir -p "$BUILD_ROOT/usr/local/bin"
mkdir -p "$BUILD_ROOT/usr/share/applications"
mkdir -p "$BUILD_ROOT/usr/share/icons/hicolor/512x512/apps"

cp "$ROOT_DIR/requirements.txt" "$BUILD_ROOT/opt/omniforge/"
cp "$ROOT_DIR/LICENSE" "$BUILD_ROOT/opt/omniforge/"
cp -r "$ROOT_DIR/docs" "$BUILD_ROOT/opt/omniforge/"
cp -r "$ROOT_DIR/scripts" "$BUILD_ROOT/opt/omniforge/"
cp "$ROOT_DIR/apps/desktop/desktop_launcher.py" "$BUILD_ROOT/opt/omniforge/apps/desktop/"
cp "$ROOT_DIR/apps/desktop/sidecar_entry.py" "$BUILD_ROOT/opt/omniforge/apps/desktop/"
cp "$ROOT_DIR/apps/desktop/icon.png" "$BUILD_ROOT/opt/omniforge/apps/desktop/"
cp -r "$ROOT_DIR/packages" "$BUILD_ROOT/opt/omniforge/"

# Clean caches from staging
find "$BUILD_ROOT" -type d \( -name "__pycache__" -o -name ".pytest_cache" -o -name "*.egg-info" \) -exec rm -rf {} + 2>/dev/null || true

install -m 755 "$SCRIPT_DIR/omniforge-studio.sh" "$BUILD_ROOT/usr/local/bin/omniforge-studio"
install -m 644 "$SCRIPT_DIR/dev.omniforge.desktop.desktop" "$BUILD_ROOT/usr/share/applications/dev.omniforge.desktop.desktop"
install -m 644 "$ROOT_DIR/apps/desktop/icon.png" "$BUILD_ROOT/usr/share/icons/hicolor/512x512/apps/omniforge.png"

cat > "$BUILD_ROOT/DEBIAN/control" << EOF
Package: ${PKG_NAME}
Version: ${VERSION}
Section: devel
Priority: optional
Architecture: ${ARCH}
Depends: python3 (>= 3.10), python3-venv, python3-pip
Maintainer: Amar Sufiyan KC <assuamar7@gmail.com>
Description: OMNIFORGE Autonomous Agentic Coding Studio
 Local & Web multi-provider AI coding workbench with MCP server support,
 plugin ecosystem, terminal execution, and PDF/file tooling.
EOF

cat > "$BUILD_ROOT/DEBIAN/postinst" << 'EOF'
#!/usr/bin/env bash
set -e
if command -v python3 >/dev/null 2>&1 && [ -f /opt/omniforge/requirements.txt ]; then
    python3 -m venv /opt/omniforge/.venv || true
    if [ -x /opt/omniforge/.venv/bin/pip ]; then
        /opt/omniforge/.venv/bin/pip install --upgrade pip --quiet || true
        /opt/omniforge/.venv/bin/pip install -r /opt/omniforge/requirements.txt --quiet || true
    fi
fi
update-desktop-database /usr/share/applications >/dev/null 2>&1 || true
EOF
chmod 755 "$BUILD_ROOT/DEBIAN/postinst"

dpkg-deb --build "$BUILD_ROOT" "$OUT_DEB"
rm -rf "$BUILD_ROOT"
echo "Built: $OUT_DEB"
