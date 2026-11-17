"""
Unit tests for OMNIFORGE Filesystem Tools (FileReader, FileWriter, FileEditor, FileDeleter, Searcher).
"""

import tempfile
from pathlib import Path
import pytest

from omniforge_engine.filesystem import (
    CodeSearcher,
    DirectoryManager,
    FileDeleter,
    FileEditor,
    FileReader,
    FileWriter,
)
from omniforge_engine.security import FilesystemGuard, PermissionManager
from omniforge_engine.security.permissions import PermissionDeniedError
from omniforge_engine.types import ExecutionMode


def test_file_writer_and_reader():
    with tempfile.TemporaryDirectory() as tmpdir:
        workspace = Path(tmpdir).resolve()
        guard = FilesystemGuard(workspace)
        writer = FileWriter(workspace, guard)
        reader = FileReader(workspace, guard)

        # 1. Create file with auto-mkdir
        content = "line 1\nline 2\nline 3\nline 4\nline 5\n"
        res = writer.write_file("src/nested/test.txt", content)
        assert res["lines_written"] == 5
        assert (workspace / "src" / "nested" / "test.txt").is_file()

        # 2. Read full file with line numbers
        read_res = reader.read_file("src/nested/test.txt")
        assert read_res["total_lines"] == 5
        assert "   1 | line 1" in read_res["content"]

        # 3. Read slice
        slice_res = reader.read_file("src/nested/test.txt", start_line=2, end_line=4)
        assert slice_res["start_line"] == 2
        assert slice_res["end_line"] == 4
        assert "line 1" not in slice_res["content"]
        assert "line 2" in slice_res["content"]


def test_file_editor_and_diff():
    with tempfile.TemporaryDirectory() as tmpdir:
        workspace = Path(tmpdir).resolve()
        guard = FilesystemGuard(workspace)
        writer = FileWriter(workspace, guard)
        editor = FileEditor(workspace, guard)

        writer.write_file("src/calc.py", "def add(a, b):\n    return a - b\n")

        # Edit fix: replace minus with plus
        edit_res = editor.edit_file(
            target_path="src/calc.py",
            target_text="return a - b",
            replacement_text="return a + b",
        )
        assert edit_res["replacements_count"] == 1
        assert "-    return a - b" in edit_res["diff"]
        assert "+    return a + b" in edit_res["diff"]

        # Verify updated content
        updated = (workspace / "src" / "calc.py").read_text(encoding="utf-8")
        assert "return a + b" in updated


def test_file_deleter_approval_gating():
    with tempfile.TemporaryDirectory() as tmpdir:
        workspace = Path(tmpdir).resolve()
        guard = FilesystemGuard(workspace)
        pm = PermissionManager(mode=ExecutionMode.AUTONOMOUS)
        writer = FileWriter(workspace, guard)
        deleter = FileDeleter(workspace, guard, pm)

        writer.write_file("temp.log", "debug logs")

        # Deleting in autonomous mode requires approval
        with pytest.raises(PermissionDeniedError):
            deleter.delete_file("temp.log")

        # Find pending request and approve it
        assert len(pm.pending_requests) == 1
        req_id = list(pm.pending_requests.keys())[0]
        pm.grant_approval(req_id)

        # Deletion now succeeds with approved token
        del_res = deleter.delete_file("temp.log", approval_token=req_id)
        assert del_res["status"] == "deleted"
        assert not (workspace / "temp.log").exists()


def test_code_searcher():
    with tempfile.TemporaryDirectory() as tmpdir:
        workspace = Path(tmpdir).resolve()
        guard = FilesystemGuard(workspace)
        writer = FileWriter(workspace, guard)

        writer.write_file("src/auth.py", "def authenticate_user(token):\n    return True\n")
        writer.write_file("src/routes.py", "from auth import authenticate_user\n")

        searcher = CodeSearcher(workspace, guard)
        matches = searcher.search("authenticate_user")
        assert len(matches) == 2
        files = {m["file"].replace("\\", "/") for m in matches}
        assert "src/auth.py" in files
        assert "src/routes.py" in files
