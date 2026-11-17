import os
import sys
from pathlib import Path
import pytest

from omniforge_engine.platform import (
    LinuxDistribution,
    LinuxPlatformAdapter,
    NativeFilesystemManager,
    NativeSystemToolDetector,
    NativeTerminalManager,
    OperatingSystemIntegrationEngine,
    OperatingSystemType,
    PermissionLevel,
    ShellType,
    SystemPermissionManager,
    WindowsPlatformAdapter,
)


def test_system_info_detection():
    """Verify engine detects real host OS, architecture, and available shells."""
    engine = OperatingSystemIntegrationEngine()
    info = engine.get_system_info()

    if sys.platform == "win32":
        assert info.os_type == OperatingSystemType.WINDOWS
        assert "Windows" in info.os_version
    else:
        assert info.os_type == OperatingSystemType.LINUX

    assert len(info.available_shells) > 0
    assert info.default_shell != ""
    assert isinstance(info.is_elevated, bool)


def test_windows_adapter_shells():
    """Verify Windows adapter identifies PowerShell, CMD, and WSL."""
    adapter = WindowsPlatformAdapter()
    shells = adapter.get_available_shells()
    shell_ids = [s.id for s in shells]

    assert "pwsh" in shell_ids or "powershell" in shell_ids
    assert "cmd" in shell_ids
    assert "wsl" in shell_ids


def test_linux_adapter_shells():
    """Verify Linux adapter identifies Bash, Zsh, Fish, and sh."""
    adapter = LinuxPlatformAdapter()
    shells = adapter.get_available_shells()
    shell_ids = [s.id for s in shells]

    assert "bash" in shell_ids
    assert "zsh" in shell_ids
    assert "fish" in shell_ids
    assert "sh" in shell_ids


def test_tool_detector_zero_fabrication(tmp_path):
    """Verify tool detector queries real binaries and does not fabricate missing tools."""
    detector = NativeSystemToolDetector()
    tools = detector.detect_all()
    assert len(tools) >= 14

    # Python is running this test, so python MUST be detected
    py_tool = detector.detect_tool("python")
    assert py_tool.is_detected is True
    assert py_tool.binary_path is not None
    assert "Python" in (py_tool.version or "")

    # Non-existent tool
    unknown = detector.detect_tool("non_existent_tool_xyz123")
    assert unknown.is_detected is False

    # Custom path override
    fake_cargo = tmp_path / "mock_cargo.bat"
    fake_cargo.write_text("@echo cargo 1.78.0")
    detector.set_custom_path("rust", str(fake_cargo))
    rust_tool = detector.detect_tool("rust")
    assert rust_tool.is_detected is True
    assert rust_tool.binary_path == str(fake_cargo)


def test_permission_level_1_read_only(tmp_path):
    """Verify Level 1 permits reads but strictly forbids writes and commands."""
    pm = SystemPermissionManager(
        initial_level=PermissionLevel.LEVEL_1_READ_ONLY,
        authorized_workspaces=[tmp_path]
    )

    test_file = tmp_path / "sample.txt"
    test_file.write_text("Hello World")

    # Read allowed
    ok, _ = pm.check_file_read(test_file)
    assert ok is True

    # Write blocked
    ok, msg = pm.check_file_write(test_file)
    assert ok is False
    assert "Read-Only" in msg

    # Command blocked
    ok, msg = pm.check_command_execution("echo hi")
    assert ok is False
    assert "disabled" in msg


def test_permission_level_2_workspace_mod(tmp_path):
    """Verify Level 2 allows workspace writes but blocks commands and unconfirmed deletions."""
    pm = SystemPermissionManager(
        initial_level=PermissionLevel.LEVEL_2_WORKSPACE_MODIFICATION,
        authorized_workspaces=[tmp_path]
    )

    inside_file = tmp_path / "test.py"
    outside_file = tmp_path.parent / "outside.txt"

    # Inside workspace write allowed
    ok, _ = pm.check_file_write(inside_file, is_delete=False)
    assert ok is True

    # Deletion requires approval
    ok, msg = pm.check_file_write(inside_file, is_delete=True)
    assert ok is False
    assert "requires explicit user approval" in msg

    # Outside workspace write blocked
    ok, msg = pm.check_file_write(outside_file, is_delete=False)
    assert ok is False
    assert "outside registered authorized workspaces" in msg

    # Commands still blocked at Level 2
    ok, _ = pm.check_command_execution("git status")
    assert ok is False


def test_permission_level_3_safe_commands(tmp_path):
    """Verify Level 3 permits whitelisted dev commands but gates unknown ones."""
    pm = SystemPermissionManager(
        initial_level=PermissionLevel.LEVEL_3_APPROVED_COMMANDS,
        authorized_workspaces=[tmp_path]
    )

    # Safe dev commands allowed
    ok, _ = pm.check_command_execution("git status")
    assert ok is True

    ok, _ = pm.check_command_execution("npm test")
    assert ok is True

    ok, _ = pm.check_command_execution("pytest tests/")
    assert ok is True

    # Non-whitelisted command requires approval
    ok, msg = pm.check_command_execution("curl http://malicious.example")
    assert ok is False
    assert "Approval Required" in msg


def test_permission_critical_system_paths_protection():
    """Verify critical Windows and Linux directories are protected at all levels."""
    pm = SystemPermissionManager(initial_level=PermissionLevel.LEVEL_5_AUTONOMOUS)

    if sys.platform == "win32":
        assert pm.is_critical_system_path("C:\\Windows\\System32\\calc.exe") is True
        assert pm.is_critical_system_path("C:\\Program Files\\app") is True
        ok, msg = pm.check_file_write("C:\\Windows\\cmd.exe")
        assert ok is False
        assert "strictly prohibited" in msg
    else:
        assert pm.is_critical_system_path("/etc/passwd") is True
        assert pm.is_critical_system_path("/usr/bin/python3") is True
        ok, msg = pm.check_file_write("/etc/shadow")
        assert ok is False
        assert "strictly prohibited" in msg


def test_permission_catastrophic_command_blocked():
    """Verify catastrophic destructive commands are blocked even at Level 5."""
    pm = SystemPermissionManager(initial_level=PermissionLevel.LEVEL_5_AUTONOMOUS)

    ok, msg = pm.check_command_execution("rm -rf /")
    assert ok is False
    assert "catastrophic system destruction pattern" in msg

    ok, msg = pm.check_command_execution("del /s /q C:\\Windows")
    assert ok is False
    assert "catastrophic system destruction pattern" in msg

    ok, msg = pm.check_command_execution("format C:")
    assert ok is False
    assert "catastrophic system destruction pattern" in msg


def test_permission_silent_elevation_blocked():
    """Verify silent privilege escalation attempts are strictly rejected."""
    pm = SystemPermissionManager(initial_level=PermissionLevel.LEVEL_5_AUTONOMOUS)

    ok, msg = pm.check_command_execution("echo secret | sudo -S rm test")
    assert ok is False
    assert "Silent privilege escalation is forbidden" in msg


def test_native_terminal_manager(tmp_path):
    """Verify multi-tab management and command execution lifecycle."""
    pm = SystemPermissionManager(
        initial_level=PermissionLevel.LEVEL_3_APPROVED_COMMANDS,
        authorized_workspaces=[tmp_path]
    )
    tm = NativeTerminalManager(permissions=pm, default_cwd=tmp_path)

    # Initial tab created
    tabs = tm.list_tabs()
    assert len(tabs) >= 1
    tab1 = tabs[0]

    # Create new tab
    tab2 = tm.create_tab(title="Build Terminal", cwd=str(tmp_path))
    assert tab2.title == "Build Terminal"
    assert len(tm.list_tabs()) == 2

    # Close tab
    closed = tm.close_tab(tab2.id)
    assert closed is True
    assert len(tm.list_tabs()) == 1


def test_native_filesystem_manager(tmp_path):
    """Verify workspace browsing, file creation, diff generation, and permission inspection."""
    pm = SystemPermissionManager(
        initial_level=PermissionLevel.LEVEL_2_WORKSPACE_MODIFICATION,
        authorized_workspaces=[tmp_path]
    )
    fs = NativeFilesystemManager(permissions=pm)

    # Write file
    file_a = tmp_path / "hello.py"
    success = fs.write_file(file_a, "print('hello')\n")
    assert success is True

    # Read file
    content = fs.read_file(file_a)
    assert "print('hello')" in content

    # Directory listing
    entries = fs.list_directory(tmp_path)
    assert len(entries) == 1
    assert entries[0]["name"] == "hello.py"
    assert entries[0]["is_dir"] is False

    # Permission inspection
    perm_info = fs.inspect_permissions(file_a)
    assert perm_info["exists"] is True
    assert perm_info["readable"] is True

    # Diff generation
    diff = fs.generate_diff("line1\n", "line1\nline2\n", filename="test.txt")
    assert "+line2" in diff
