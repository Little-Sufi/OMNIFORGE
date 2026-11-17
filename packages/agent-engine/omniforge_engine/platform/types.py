from __future__ import annotations
from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Dict, List, Optional


class OperatingSystemType(str, Enum):
    WINDOWS = "Windows"
    LINUX = "Linux"
    MACOS = "macOS"
    UNKNOWN = "Unknown"


class LinuxDistribution(str, Enum):
    DEBIAN = "Debian"
    UBUNTU = "Ubuntu"
    KALI = "Kali Linux"
    FEDORA = "Fedora"
    ARCH = "Arch Linux"
    CENTOS = "CentOS"
    ALPINE = "Alpine Linux"
    GENERIC_LINUX = "Generic Linux"
    NOT_LINUX = "Not Linux"


class ShellType(str, Enum):
    POWERSHELL = "PowerShell"
    CMD = "Command Prompt (CMD)"
    WSL = "Windows Subsystem for Linux (WSL)"
    BASH = "Bash"
    ZSH = "Zsh"
    FISH = "Fish"
    SH = "POSIX sh"


class PermissionLevel(str, Enum):
    LEVEL_1_READ_ONLY = "Level 1: Read-Only"
    LEVEL_2_WORKSPACE_MODIFICATION = "Level 2: Workspace Modification"
    LEVEL_3_APPROVED_COMMANDS = "Level 3: Approved Command Execution"
    LEVEL_4_SYSTEM_OPERATIONS = "Level 4: User-Approved System Operations"
    LEVEL_5_AUTONOMOUS = "Level 5: Configurable Autonomous Execution"


@dataclass
class ShellProfile:
    id: str
    name: str
    shell_type: ShellType
    binary_path: str
    default_args: List[str] = field(default_factory=list)
    is_available: bool = False
    is_default: bool = False

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "name": self.name,
            "shell_type": self.shell_type.value,
            "binary_path": self.binary_path,
            "default_args": self.default_args,
            "is_available": self.is_available,
            "is_default": self.is_default,
        }


@dataclass
class SystemToolInfo:
    id: str
    name: str
    category: str
    is_detected: bool = False
    version: Optional[str] = None
    binary_path: Optional[str] = None
    description: str = ""
    docs_url: str = ""

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "name": self.name,
            "category": self.category,
            "is_detected": self.is_detected,
            "version": self.version,
            "binary_path": self.binary_path,
            "description": self.description,
            "docs_url": self.docs_url,
        }


@dataclass
class ProcessInfo:
    pid: int
    name: str
    command: str
    cpu_percent: float = 0.0
    memory_mb: float = 0.0
    status: str = "running"
    started_at: str = ""
    is_background: bool = False

    def to_dict(self) -> Dict[str, Any]:
        return {
            "pid": self.pid,
            "name": self.name,
            "command": self.command,
            "cpu_percent": self.cpu_percent,
            "memory_mb": self.memory_mb,
            "status": self.status,
            "started_at": self.started_at,
            "is_background": self.is_background,
        }


@dataclass
class SystemAuditEntry:
    id: str
    timestamp: str
    permission_level: PermissionLevel
    action: str
    target: str
    actor: str
    status: str  # "ALLOWED", "BLOCKED", "APPROVED_BY_USER", "REJECTED_BY_USER"
    details: Dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "timestamp": self.timestamp,
            "permission_level": self.permission_level.value,
            "action": self.action,
            "target": self.target,
            "actor": self.actor,
            "status": self.status,
            "details": self.details,
        }


@dataclass
class SystemInfo:
    os_type: OperatingSystemType
    os_release: str
    os_version: str
    architecture: str
    distribution: LinuxDistribution
    default_shell: str
    available_shells: List[ShellProfile] = field(default_factory=list)
    is_elevated: bool = False  # Administrator or root
    hostname: str = ""
    username: str = ""
    workspace_roots: List[str] = field(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "os_type": self.os_type.value,
            "os_release": self.os_release,
            "os_version": self.os_version,
            "architecture": self.architecture,
            "distribution": self.distribution.value,
            "default_shell": self.default_shell,
            "available_shells": [s.to_dict() for s in self.available_shells],
            "is_elevated": self.is_elevated,
            "hostname": self.hostname,
            "username": self.username,
            "workspace_roots": self.workspace_roots,
        }
