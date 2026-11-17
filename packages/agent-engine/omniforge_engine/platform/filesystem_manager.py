from __future__ import annotations
import difflib
import os
import shutil
import stat
import subprocess
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

from .permissions import SystemPermissionManager


class NativeFilesystemManager:
    """
    Manages desktop filesystem access, authorized workspaces, file browsing,
    content modification, diff computation, permission inspection, and Git tracking.
    """

    def __init__(self, permissions: Optional[SystemPermissionManager] = None):
        self.permissions = permissions or SystemPermissionManager()

    def register_workspace(self, path: str | Path) -> str:
        resolved = str(Path(path).resolve())
        self.permissions.add_authorized_workspace(resolved)
        return resolved

    def list_workspaces(self) -> List[str]:
        return [str(p) for p in self.permissions.authorized_workspaces]

    def list_directory(self, dir_path: str | Path) -> List[Dict[str, Any]]:
        """Lists directory entries with file metadata and permissions."""
        resolved = Path(dir_path).resolve()
        ok, msg = self.permissions.check_file_read(resolved)
        if not ok:
            raise PermissionError(msg)

        if not resolved.exists() or not resolved.is_dir():
            return []

        entries = []
        try:
            for item in resolved.iterdir():
                try:
                    s = item.stat()
                    is_dir = item.is_dir()
                    entries.append({
                        "name": item.name,
                        "path": str(item),
                        "is_dir": is_dir,
                        "size": s.st_size if not is_dir else 0,
                        "modified_at": datetime.fromtimestamp(s.st_mtime).isoformat(),
                        "mode": stat.filemode(s.st_mode),
                        "is_readonly": not os.access(item, os.W_OK),
                    })
                except (PermissionError, FileNotFoundError):
                    continue
        except PermissionError as e:
            raise PermissionError(f"Cannot list directory '{dir_path}': {e}")

        # Sort: directories first, then alphabetical
        entries.sort(key=lambda x: (not x["is_dir"], x["name"].lower()))
        return entries

    def read_file(self, file_path: str | Path, max_bytes: int = 1_000_000) -> str:
        """Reads text content of a file within authorized boundaries."""
        resolved = Path(file_path).resolve()
        ok, msg = self.permissions.check_file_read(resolved)
        if not ok:
            raise PermissionError(msg)

        if not resolved.exists() or not resolved.is_file():
            raise FileNotFoundError(f"File not found: '{file_path}'")

        try:
            with open(resolved, "r", encoding="utf-8", errors="replace") as f:
                return f.read(max_bytes)
        except Exception as e:
            raise IOError(f"Failed to read file '{file_path}': {e}")

    def write_file(self, file_path: str | Path, content: str) -> bool:
        """Creates or overwrites a file within authorized workspace."""
        resolved = Path(file_path).resolve()
        ok, msg = self.permissions.check_file_write(resolved, is_delete=False)
        if not ok:
            raise PermissionError(msg)

        resolved.parent.mkdir(parents=True, exist_ok=True)
        with open(resolved, "w", encoding="utf-8") as f:
            f.write(content)
        return True

    def create_directory(self, dir_path: str | Path) -> bool:
        """Creates a directory within authorized workspace."""
        resolved = Path(dir_path).resolve()
        ok, msg = self.permissions.check_file_write(resolved, is_delete=False)
        if not ok:
            raise PermissionError(msg)

        resolved.mkdir(parents=True, exist_ok=True)
        return True

    def delete_file(self, file_path: str | Path) -> bool:
        """Deletes a file or directory subject to destructive action confirmation."""
        resolved = Path(file_path).resolve()
        ok, msg = self.permissions.check_file_write(resolved, is_delete=True)
        if not ok:
            raise PermissionError(msg)

        if not resolved.exists():
            return False

        if resolved.is_dir():
            shutil.rmtree(resolved)
        else:
            resolved.unlink()
        return True

    def inspect_permissions(self, target_path: str | Path) -> Dict[str, Any]:
        """Provides detailed OS permission and attribute inspection."""
        resolved = Path(target_path).resolve()
        if not resolved.exists():
            return {"exists": False}

        s = resolved.stat()
        mode_str = stat.filemode(s.st_mode)

        return {
            "exists": True,
            "path": str(resolved),
            "is_dir": resolved.is_dir(),
            "mode": mode_str,
            "readable": os.access(resolved, os.R_OK),
            "writable": os.access(resolved, os.W_OK),
            "executable": os.access(resolved, os.X_OK),
            "size": s.st_size,
            "owner_uid": getattr(s, "st_uid", 0),
            "group_gid": getattr(s, "st_gid", 0),
            "is_symlink": resolved.is_symlink(),
        }

    def generate_diff(self, original_text: str, new_text: str, filename: str = "file") -> str:
        """Produces unified diff between two text versions."""
        orig_lines = original_text.splitlines(keepends=True)
        new_lines = new_text.splitlines(keepends=True)
        diff = difflib.unified_diff(
            orig_lines,
            new_lines,
            fromfile=f"a/{filename}",
            tofile=f"b/{filename}",
        )
        return "".join(diff)

    def get_git_status(self, workspace_path: str | Path) -> Dict[str, Any]:
        """Inspects Git repository state in workspace directory."""
        resolved = Path(workspace_path).resolve()
        git_dir = resolved / ".git"
        if not git_dir.exists():
            return {"is_git": False}

        try:
            # Get current branch
            res_branch = subprocess.run(
                ["git", "rev-parse", "--abbrev-ref", "HEAD"],
                cwd=str(resolved),
                capture_output=True,
                text=True,
                timeout=2.0
            )
            branch = res_branch.stdout.strip() if res_branch.returncode == 0 else "main"

            # Get short status
            res_status = subprocess.run(
                ["git", "status", "--porcelain"],
                cwd=str(resolved),
                capture_output=True,
                text=True,
                timeout=3.0
            )
            status_lines = res_status.stdout.splitlines() if res_status.returncode == 0 else []

            modified = []
            untracked = []
            staged = []

            for line in status_lines:
                if len(line) < 3:
                    continue
                code = line[:2]
                fpath = line[3:]
                if code.startswith("?"):
                    untracked.append(fpath)
                elif code.startswith("M") or code[1] == "M":
                    modified.append(fpath)
                elif code.startswith("A"):
                    staged.append(fpath)

            return {
                "is_git": True,
                "branch": branch,
                "modified": modified,
                "untracked": untracked,
                "staged": staged,
                "clean": len(status_lines) == 0,
            }
        except Exception as e:
            return {"is_git": True, "error": str(e)}
