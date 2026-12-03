#!/usr/bin/env bash
set -euo pipefail

DEB_DIR="${1:-release-dist/linux}"
APT_DIR="${2:-release-dist/apt}"

mkdir -p "$APT_DIR/pool/main" "$APT_DIR/dists/stable/main/binary-amd64"

shopt -s nullglob
DEBS=("$DEB_DIR"/*.deb)
if [ ${#DEBS[@]} -eq 0 ]; then
  echo "No .deb packages found in $DEB_DIR"
  exit 1
fi
cp -f "${DEBS[@]}" "$APT_DIR/pool/main/"

pushd "$APT_DIR" >/dev/null

dpkg-scanpackages --multiversion pool/main > dists/stable/main/binary-amd64/Packages
gzip -9c dists/stable/main/binary-amd64/Packages > dists/stable/main/binary-amd64/Packages.gz

apt-ftparchive \
  -o APT::FTPArchive::Release::Origin="OMNIFORGE" \
  -o APT::FTPArchive::Release::Label="OMNIFORGE" \
  -o APT::FTPArchive::Release::Suite="stable" \
  -o APT::FTPArchive::Release::Codename="stable" \
  -o APT::FTPArchive::Release::Architectures="amd64" \
  -o APT::FTPArchive::Release::Components="main" \
  release dists/stable > dists/stable/Release

if [ -n "${APT_GPG_PRIVATE_KEY:-}" ]; then
  GNUPGHOME="$(mktemp -d)"
  export GNUPGHOME
  chmod 700 "$GNUPGHOME"
  printf '%s\n' "$APT_GPG_PRIVATE_KEY" | gpg --batch --import
  KEY_ID="$(gpg --list-secret-keys --with-colons | awk -F: '/^sec:/ {print $5; exit}')"
  PASSPHRASE_ARGS=()
  if [ -n "${APT_GPG_PASSPHRASE:-}" ]; then
    PASSPHRASE_ARGS=(--pinentry-mode loopback --passphrase "$APT_GPG_PASSPHRASE")
  fi
  gpg --batch --yes "${PASSPHRASE_ARGS[@]}" --default-key "$KEY_ID" -abs -o dists/stable/Release.gpg dists/stable/Release
  gpg --batch --yes "${PASSPHRASE_ARGS[@]}" --default-key "$KEY_ID" --clearsign -o dists/stable/InRelease dists/stable/Release
  gpg --batch --yes --export "$KEY_ID" > omniforge-archive-keyring.gpg
  rm -rf "$GNUPGHOME"
  echo "[OK] Signed APT repository generated in $APT_DIR"
else
  echo "[WARN] APT_GPG_PRIVATE_KEY not set; generated unsigned APT repository in $APT_DIR"
fi

popd >/dev/null
