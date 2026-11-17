"""
Unit tests for Checkpoints and Rollback Engine.
"""

import tempfile
from pathlib import Path

from omniforge_engine.filesystem import FileWriter
from omniforge_engine.git_ops import CheckpointManager, RollbackEngine
from omniforge_engine.security import FilesystemGuard


def test_checkpoint_creation_and_rollback():
    with tempfile.TemporaryDirectory() as tmpdir:
        workspace = Path(tmpdir).resolve()
        guard = FilesystemGuard(workspace)
        writer = FileWriter(workspace, guard)
        chk_mgr = CheckpointManager(workspace, guard)
        rollback = RollbackEngine(workspace, chk_mgr, guard)

        # 1. Existing file
        writer.write_file("src/math.py", "def multiply(a, b):\n    return a * b\n")

        # 2. Create checkpoint before modifying existing file and creating new file
        snapshot = chk_mgr.create_checkpoint(
            files=["src/math.py", "src/new_helper.py"],
            description="Before adding experimental helper",
        )
        assert snapshot.files["src/math.py"] == "def multiply(a, b):\n    return a * b\n"
        assert snapshot.files["src/new_helper.py"] == "__OMNIFORGE_NOT_EXIST__"

        # 3. Apply mutations (corrupt existing file and create new file)
        writer.write_file("src/math.py", "corrupted syntax !!!")
        writer.write_file("src/new_helper.py", "def helper(): pass")

        assert "corrupted" in (workspace / "src" / "math.py").read_text(encoding="utf-8")
        assert (workspace / "src" / "new_helper.py").is_file()

        # 4. Trigger Rollback
        rollback_res = rollback.rollback_to_checkpoint(snapshot.checkpoint_id)
        assert rollback_res["status"] == "success"
        assert "src/math.py" in rollback_res["restored_files"]
        assert "src/new_helper.py" in rollback_res["deleted_files"]

        # 5. Verify restored state
        restored_math = (workspace / "src" / "math.py").read_text(encoding="utf-8")
        assert "def multiply(a, b):" in restored_math
        assert not (workspace / "src" / "new_helper.py").exists()
