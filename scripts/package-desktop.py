#!/usr/bin/env python3
"""
OMNIFORGE Production Desktop Packaging & Release Builder v1.0.0.
Builds standalone PyInstaller sidecar binaries, native Tauri 2 desktop installers
(Windows NSIS Setup .exe & WiX .msi; Linux .AppImage, .deb, .rpm), complete
self-contained portable bundles, and SHA-256 verification manifests.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import platform
import shutil
import subprocess
import sys
import tarfile
import zipfile
from pathlib import Path
from typing import Any, Dict, List

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
if hasattr(sys.stderr, "reconfigure"):
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")


PACKAGE_PYTHONPATH_DIRS = [
    "agent-engine",
    "ai-engine",
    "core-engine",
    "shared",
    "connectors",
    "plugins",
]


def get_host_target_triple() -> str:
    machine = platform.machine().lower()
    is_arm = machine in ("arm64", "aarch64")
    if sys.platform == "win32":
        return "aarch64-pc-windows-msvc" if is_arm else "x86_64-pc-windows-msvc"
    if sys.platform == "darwin":
        return "aarch64-apple-darwin" if is_arm else "x86_64-apple-darwin"
    return "aarch64-unknown-linux-gnu" if is_arm else "x86_64-unknown-linux-gnu"


def calculate_sha256(file_path: Path) -> str:
    sha = hashlib.sha256()
    with open(file_path, "rb") as f:
        while chunk := f.read(65536):
            sha.update(chunk)
    return sha.hexdigest()


def verify_packaging_prerequisites(root_dir: Path) -> bool:
    print("[1/6] Verifying Tauri 2 & Icon Prerequisites...")
    tauri_dir = root_dir / "apps" / "desktop" / "src-tauri"
    tauri_conf = tauri_dir / "tauri.conf.json"
    cargo_toml = tauri_dir / "Cargo.toml"
    build_rs = tauri_dir / "build.rs"
    icons_dir = tauri_dir / "icons"

    required_files = [
        tauri_conf,
        cargo_toml,
        build_rs,
        icons_dir / "32x32.png",
        icons_dir / "128x128.png",
        icons_dir / "128x128@2x.png",
        icons_dir / "icon.ico",
        icons_dir / "icon.icns",
    ]
    for req in required_files:
        if not req.exists():
            print(f"Error: Missing required desktop asset {req}")
            return False

    config = json.loads(tauri_conf.read_text(encoding="utf-8"))
    assert config["productName"] == "OMNIFORGE"
    assert isinstance(config.get("version"), str) and config["version"].strip()
    print(f"  [OK] Tauri 2 configuration (v{config['version']}), build.rs, and icons verified.")

    print("[2/6] Verifying Frontend Web Bundle...")
    web_dist = root_dir / "apps" / "web" / "dist"
    if not (web_dist / "index.html").exists():
        print("  Building apps/web production bundle...")
        res = subprocess.run("npm run build", cwd=str(root_dir / "apps" / "web"), shell=True)
        if res.returncode != 0:
            print("  Error: Frontend build failed.")
            return False
    print("  [OK] Frontend web dist verified.")
    return True


def build_sidecar_binary(root_dir: Path, python_exe: str | None = None) -> Path | None:
    print("[3/6] Building Standalone PyInstaller Sidecar Binary...")
    py = python_exe or sys.executable
    chk = subprocess.run([py, "-m", "PyInstaller", "--version"], capture_output=True, text=True)
    if chk.returncode != 0:
        print(f"  ! PyInstaller not installed in {py}; skipping standalone sidecar binary.")
        return None

    target_triple = get_host_target_triple()
    ext = ".exe" if sys.platform == "win32" else ""
    out_name = f"omniforge-sidecar-{target_triple}"
    binaries_dir = root_dir / "apps" / "desktop" / "src-tauri" / "binaries"
    binaries_dir.mkdir(parents=True, exist_ok=True)
    work_dir = root_dir / "build" / "pyinstaller-sidecar"
    work_dir.mkdir(parents=True, exist_ok=True)

    entry = root_dir / "apps" / "desktop" / "sidecar_entry.py"
    cmd = [
        py,
        "-m",
        "PyInstaller",
        "--noconfirm",
        "--clean",
        "--onefile",
        *(["--noconsole"] if sys.platform == "win32" else []),
        "--name",
        out_name,
        "--distpath",
        str(binaries_dir),
        "--workpath",
        str(work_dir),
        "--specpath",
        str(work_dir),
    ]
    for pkg_dir in PACKAGE_PYTHONPATH_DIRS:
        cmd.extend(["--paths", str(root_dir / "packages" / pkg_dir)])

    for mod in (
        "omniforge_engine",
        "omniforge_ai",
        "omniforge_shared",
        "omniforge_connectors",
        "omniforge_plugins",
        "httpx",
        "pydantic",
        "cryptography",
        "psutil",
    ):
        cmd.extend(["--collect-submodules", mod])

    for excl in ("PyQt5", "PyQt6", "PySide6", "matplotlib", "tkinter", "numpy", "pandas", "scipy"):
        cmd.extend(["--exclude-module", excl])

    cmd.append(str(entry))

    print(f"  -> Running PyInstaller for {target_triple}...")
    res = subprocess.run(cmd, cwd=str(root_dir))
    binary_path = binaries_dir / f"{out_name}{ext}"
    if res.returncode != 0 or not binary_path.exists():
        print(f"  ! Sidecar binary compilation failed (exit {res.returncode}).")
        return None

    size_mb = binary_path.stat().st_size / (1024 * 1024)
    print(f"  [OK] Built standalone sidecar: {binary_path} ({size_mb:.1f} MB)")
    return binary_path


def run_tauri_build(root_dir: Path) -> List[Path]:
    print("[4/6] Building Native Tauri 2 Desktop Application & Installers...")
    tauri_dir = root_dir / "apps" / "desktop" / "src-tauri"
    env = os.environ.copy()
    env.setdefault("CI", "true")

    # Prefer cargo-tauri if installed, otherwise npx @tauri-apps/cli@2
    cargo_tauri = shutil.which("cargo-tauri")
    if cargo_tauri:
        cmd = ["cargo", "tauri", "build"]
        use_shell = False
    else:
        cmd = "npx --yes @tauri-apps/cli@^2 build"
        use_shell = True

    res = subprocess.run(cmd, cwd=str(tauri_dir), env=env, shell=use_shell)
    if res.returncode != 0:
        raise RuntimeError(f"Tauri native build failed with exit code {res.returncode}")

    bundle_dir = tauri_dir / "target" / "release" / "bundle"
    collected: List[Path] = []
    if bundle_dir.exists():
        for ext in ("*.exe", "*.msi", "*.AppImage", "*.deb", "*.rpm"):
            collected.extend(bundle_dir.rglob(ext))
    print(f"  [OK] Tauri produced {len(collected)} native installer artifact(s).")
    return collected


def _should_skip_package_file(rel: Path) -> bool:
    parts = set(rel.parts)
    if parts & {"__pycache__", ".pytest_cache", "node_modules", ".git"}:
        return True
    if rel.suffix in (".pyc", ".pyo"):
        return True
    return False


def _collect_source_files(root_dir: Path) -> List[tuple[Path, str]]:
    items: List[tuple[Path, str]] = []
    web_dist = root_dir / "apps" / "web" / "dist"
    if web_dist.exists():
        for r, _, files in os.walk(web_dist):
            for f in files:
                fp = Path(r) / f
                items.append((fp, (Path("apps/web/dist") / fp.relative_to(web_dist)).as_posix()))

    pkgs_dir = root_dir / "packages"
    for r, _, files in os.walk(pkgs_dir):
        for f in files:
            fp = Path(r) / f
            rel = fp.relative_to(pkgs_dir)
            if _should_skip_package_file(rel):
                continue
            items.append((fp, (Path("packages") / rel).as_posix()))

    for rel_str in (
        "apps/desktop/desktop_launcher.py",
        "apps/desktop/sidecar_entry.py",
        "apps/desktop/icon.png",
        "apps/desktop/app_icon.ico",
        "deploy/server/__init__.py",
        "deploy/server/main.py",
        "docs/index.html",
        "docs/.nojekyll",
        "scripts/omniforge_terminal_bridge.py",
        "scripts/install_bridge_service.py",
        "scripts/omniforge_cli.py",
    ):
        fp = root_dir / rel_str
        if fp.exists():
            items.append((fp, rel_str))

    return items


def _read_app_version(root_dir: Path) -> str:
    tauri_conf = root_dir / "apps" / "desktop" / "src-tauri" / "tauri.conf.json"
    return str(json.loads(tauri_conf.read_text(encoding="utf-8")).get("version", "1.0.0"))


def package_windows(root_dir: Path, out_dir: Path, native_artifacts: List[Path], sidecar_bin: Path | None) -> Dict[str, Any]:
    app_version = _read_app_version(root_dir)
    win_out = out_dir / "windows"
    win_out.mkdir(parents=True, exist_ok=True)
    tmpl_dir = root_dir / "apps" / "desktop" / "build" / "windows"

    copied_native: List[str] = []
    for art in native_artifacts:
        if art.suffix.lower() in (".exe", ".msi"):
            dst = win_out / art.name
            shutil.copy2(art, dst)
            copied_native.append(dst.name)

    for tmpl_name in ("OMNIFORGE_Studio.bat", "Install-OMNIFORGE.ps1", "installer.nsi"):
        src = tmpl_dir / tmpl_name
        if src.exists():
            shutil.copy2(src, win_out / tmpl_name)

    portable_zip_path = win_out / f"OMNIFORGE_Studio_v{app_version}_Windows_Portable.zip"
    with zipfile.ZipFile(portable_zip_path, "w", zipfile.ZIP_DEFLATED) as zipf:
        for fp, arc in _collect_source_files(root_dir):
            zipf.write(fp, arc)
        for script_name in ("OMNIFORGE_Studio.bat", "Install-OMNIFORGE.ps1"):
            sp = win_out / script_name
            if sp.exists():
                zipf.write(sp, script_name)
        if sidecar_bin and sidecar_bin.exists() and sys.platform == "win32":
            zipf.write(sidecar_bin, "omniforge-sidecar.exe")

    manifest = {
        "platform": "windows",
        "targets": ["NSIS (.exe)", "WiX (.msi)", "Portable (.zip)", "Direct Setup Script (.bat / .ps1)"],
        "version": app_version,
        "product_name": "OMNIFORGE Studio",
        "native_installers": copied_native,
        "portable_archive": portable_zip_path.name,
        "nsis_script": "installer.nsi",
        "launcher": "OMNIFORGE_Studio.bat",
        "installer_script": "Install-OMNIFORGE.ps1",
        "sidecar_bundled": bool(sidecar_bin and sys.platform == "win32"),
    }
    (win_out / "windows_release_manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    print(f"  [OK] Windows artifacts packaged in {win_out}")
    return manifest


def package_linux(root_dir: Path, out_dir: Path, native_artifacts: List[Path], sidecar_bin: Path | None) -> Dict[str, Any]:
    app_version = _read_app_version(root_dir)
    linux_out = out_dir / "linux"
    linux_out.mkdir(parents=True, exist_ok=True)
    tmpl_dir = root_dir / "apps" / "desktop" / "build" / "linux"

    copied_native: List[str] = []
    for art in native_artifacts:
        if art.suffix in (".AppImage", ".deb", ".rpm"):
            dst = linux_out / art.name
            shutil.copy2(art, dst)
            copied_native.append(dst.name)

    for tmpl_name in ("omniforge-studio.sh", "install.sh", "dev.omniforge.desktop.desktop"):
        src = tmpl_dir / tmpl_name
        if src.exists():
            dst = linux_out / tmpl_name
            shutil.copy2(src, dst)
            if tmpl_name.endswith(".sh"):
                os.chmod(dst, 0o755)

    tar_path = linux_out / f"omniforge-{app_version}-linux-x86_64.tar.gz"
    with tarfile.open(tar_path, "w:gz") as tar:
        for fp, arc in _collect_source_files(root_dir):
            tar.add(fp, arcname=arc)
        for script_name in ("omniforge-studio.sh", "install.sh", "dev.omniforge.desktop.desktop"):
            sp = linux_out / script_name
            if sp.exists():
                tar.add(sp, arcname=script_name)
        if sidecar_bin and sidecar_bin.exists() and sys.platform.startswith("linux"):
            tar.add(sidecar_bin, arcname="omniforge-sidecar")

    manifest = {
        "platform": "linux",
        "targets": ["AppImage", "DEB (Debian/Ubuntu/Kali)", "Flatpak", "Tarball (.tar.gz)"],
        "packages": {
            "appimage": f"OMNIFORGE-{app_version}-x86_64.AppImage",
            "deb": f"omniforge_{app_version}_amd64.deb",
            "flatpak": "dev.omniforge.desktop.flatpak",
        },
        "version": app_version,
        "product_name": "OMNIFORGE Studio",
        "native_packages": copied_native,
        "tarball": tar_path.name,
        "desktop_launcher": "omniforge-studio.sh",
        "installer_script": "install.sh",
        "sidecar_bundled": bool(sidecar_bin and sys.platform.startswith("linux")),
    }
    (linux_out / "linux_release_manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    print(f"  [OK] Linux artifacts packaged in {linux_out}")
    return manifest


def generate_checksums(out_dir: Path) -> None:
    checksum_file = out_dir / "SHA256SUMS.txt"
    entries: List[str] = []
    for r, _, files in os.walk(out_dir):
        for file in files:
            if file == "SHA256SUMS.txt":
                continue
            full_path = Path(r) / file
            rel_path = full_path.relative_to(out_dir)
            entries.append(f"{calculate_sha256(full_path)}  {rel_path.as_posix()}")

    checksum_file.write_text("\n".join(sorted(entries)) + "\n", encoding="utf-8")
    print(f"  [OK] SHA-256 Checksums written to {checksum_file}")


def main() -> None:
    parser = argparse.ArgumentParser(description="Build & package OMNIFORGE Desktop Studio")
    parser.add_argument("--platform", choices=["windows", "linux", "all"], default="all")
    parser.add_argument("--out", default="dist-desktop", help="Output distribution directory")
    parser.add_argument("--build-sidecar", action="store_true", help="Compile standalone PyInstaller sidecar")
    parser.add_argument("--sidecar-python", default=None, help="Python executable to run PyInstaller with")
    parser.add_argument("--build-tauri", action="store_true", help="Compile native Tauri 2 installer bundles")
    args = parser.parse_args()

    root_dir = Path(__file__).resolve().parent.parent
    out_dir = root_dir / args.out
    out_dir.mkdir(parents=True, exist_ok=True)

    if not verify_packaging_prerequisites(root_dir):
        sys.exit(1)

    sidecar_bin = build_sidecar_binary(root_dir, python_exe=args.sidecar_python) if args.build_sidecar else None
    native_artifacts = run_tauri_build(root_dir) if args.build_tauri else []

    print("[5/6] Generating Platform Release Packages...")
    summary: Dict[str, Any] = {"version": _read_app_version(root_dir), "platforms": {}}
    if args.platform in ("windows", "all"):
        summary["platforms"]["windows"] = package_windows(root_dir, out_dir, native_artifacts, sidecar_bin)
    if args.platform in ("linux", "all"):
        summary["platforms"]["linux"] = package_linux(root_dir, out_dir, native_artifacts, sidecar_bin)

    summary_file = out_dir / "DESKTOP_RELEASE.json"
    summary_file.write_text(json.dumps(summary, indent=2), encoding="utf-8")
    generate_checksums(out_dir)
    print(f"[6/6] Packaging completed: {summary_file}")


if __name__ == "__main__":
    main()
