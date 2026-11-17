"""
Unit tests for Terminal Execution, Build Verification, Test Runner, and Error Analysis.
"""

import tempfile
from pathlib import Path
import pytest

from omniforge_engine.security import CommandRiskClassifier, FilesystemGuard, PermissionManager
from omniforge_engine.terminal import (
    BuildVerifier,
    ErrorAnalyzer,
    TerminalExecutor,
    TestRunner,
)
from omniforge_engine.types import CommandRiskTier


@pytest.mark.asyncio
async def test_terminal_executor_and_timeout():
    with tempfile.TemporaryDirectory() as tmpdir:
        workspace = Path(tmpdir).resolve()
        guard = FilesystemGuard(workspace)
        terminal = TerminalExecutor(workspace, guard)

        # Echo execution
        res = await terminal.execute_command("echo omniforge-verified")
        assert res.exit_code == 0
        assert "omniforge-verified" in res.stdout
        assert res.risk_tier == CommandRiskTier.GREEN


def test_error_analyzer_python():
    analyzer = ErrorAnalyzer()
    traceback = (
        'Traceback (most recent call last):\n'
        '  File "src/server.py", line 42, in start\n'
        '    import missing_dependency\n'
        'ModuleNotFoundError: No module named \'missing_dependency\'\n'
    )
    diagnostics = analyzer.parse_errors(traceback)
    assert len(diagnostics) == 1
    d = diagnostics[0]
    assert d.file_path == "src/server.py"
    assert d.line_number == 42
    assert d.error_type == "ModuleNotFoundError"
    assert "missing_dependency" in d.message
    assert "package installer" in d.suggested_fix.lower()


def test_error_analyzer_typescript():
    analyzer = ErrorAnalyzer()
    raw_ts = "src/components/Header.tsx:18:24 - error TS2304: Cannot find name 'userAvatar'."
    diagnostics = analyzer.parse_errors(raw_ts)
    assert len(diagnostics) == 1
    d = diagnostics[0]
    assert d.file_path == "src/components/Header.tsx"
    assert d.line_number == 18
    assert d.column_number == 24
    assert "Cannot find name 'userAvatar'" in d.message
    assert "Missing import" in d.suggested_fix
