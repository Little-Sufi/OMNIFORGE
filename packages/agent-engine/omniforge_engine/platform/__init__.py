"""
OMNIFORGE Native Operating System Integration Engine.
Provides transparent Windows and Linux system integration, native multi-tab terminals,
shell profiles (PowerShell, CMD, WSL, Bash, Zsh, Fish), system tool detection,
5-tier permission architecture, and workspace filesystem management.
"""

from .types import (
    LinuxDistribution,
    OperatingSystemType,
    PermissionLevel,
    ProcessInfo,
    ShellProfile,
    ShellType,
    SystemAuditEntry,
    SystemInfo,
    SystemToolInfo,
)
from .adapter import (
    LinuxPlatformAdapter,
    OperatingSystemIntegrationEngine,
    PlatformAdapter,
    WindowsPlatformAdapter,
)
from .tool_detector import NativeSystemToolDetector, SYSTEM_TOOL_SPECS
from .permissions import SystemPermissionDeniedError, SystemPermissionManager
from .terminal_manager import NativeTerminalManager, TerminalTab
from .filesystem_manager import NativeFilesystemManager

__all__ = [
    "LinuxDistribution",
    "OperatingSystemType",
    "PermissionLevel",
    "ProcessInfo",
    "ShellProfile",
    "ShellType",
    "SystemAuditEntry",
    "SystemInfo",
    "SystemToolInfo",
    "PlatformAdapter",
    "WindowsPlatformAdapter",
    "LinuxPlatformAdapter",
    "OperatingSystemIntegrationEngine",
    "NativeSystemToolDetector",
    "SYSTEM_TOOL_SPECS",
    "SystemPermissionDeniedError",
    "SystemPermissionManager",
    "NativeTerminalManager",
    "TerminalTab",
    "NativeFilesystemManager",
]
