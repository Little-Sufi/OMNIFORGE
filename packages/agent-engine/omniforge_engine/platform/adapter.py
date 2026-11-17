from __future__ import annotations
import abc
import asyncio
import os
import platform
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

from .types import (
    LinuxDistribution,
    OperatingSystemType,
    ProcessInfo,
    ShellProfile,
    ShellType,
    SystemInfo,
)


class PlatformAdapter(abc.ABC):
    """
    Abstract interface for native operating system interactions.
    Enables the agent engine and studio to operate transparently across
    Windows and Linux without branching on OS in high-level logic.
    """

    @abc.abstractmethod
    def get_os_type(self) -> OperatingSystemType:
        pass

    @abc.abstractmethod
    def get_system_info(self) -> SystemInfo:
        pass

    @abc.abstractmethod
    def get_available_shells(self) -> List[ShellProfile]:
        pass

    @abc.abstractmethod
    def get_default_shell(self) -> ShellProfile:
        pass

    @abc.abstractmethod
    def list_processes(self) -> List[ProcessInfo]:
        pass

    @abc.abstractmethod
    def kill_process(self, pid: int, force: bool = True) -> bool:
        pass

    @abc.abstractmethod
    def detect_package_managers(self) -> List[str]:
        pass

    @abc.abstractmethod
    def is_elevated(self) -> bool:
        pass

    @abc.abstractmethod
    def normalize_path(self, raw_path: str) -> Path:
        pass


class WindowsPlatformAdapter(PlatformAdapter):
    """
    Native platform adapter for Microsoft Windows (Windows 10 / Windows 11).
    Supports PowerShell, Command Prompt (CMD), Windows Subsystem for Linux (WSL),
    Windows service processes, and Windows package managers (winget, choco, scoop).
    """

    def get_os_type(self) -> OperatingSystemType:
        return OperatingSystemType.WINDOWS

    def get_system_info(self) -> SystemInfo:
        ver_info = sys.getwindowsversion() if hasattr(sys, "getwindowsversion") else None
        build = ver_info.build if ver_info else 0
        is_win11 = build >= 22000
        os_release = "11" if is_win11 else "10"
        os_version = f"Windows {os_release} (Build {build})"

        shells = self.get_available_shells()
        default_shell = self.get_default_shell().name

        return SystemInfo(
            os_type=OperatingSystemType.WINDOWS,
            os_release=os_release,
            os_version=os_version,
            architecture=platform.machine(),
            distribution=LinuxDistribution.NOT_LINUX,
            default_shell=default_shell,
            available_shells=shells,
            is_elevated=self.is_elevated(),
            hostname=platform.node(),
            username=os.environ.get("USERNAME", "user"),
            workspace_roots=[],
        )

    def get_available_shells(self) -> List[ShellProfile]:
        profiles = []

        # 1. PowerShell 7 (pwsh)
        pwsh = shutil.which("pwsh") or shutil.which("pwsh.exe")
        profiles.append(
            ShellProfile(
                id="pwsh",
                name="PowerShell Core (pwsh)",
                shell_type=ShellType.POWERSHELL,
                binary_path=pwsh or "pwsh.exe",
                default_args=["-NoLogo"],
                is_available=bool(pwsh),
                is_default=bool(pwsh),
            )
        )

        # 2. Windows PowerShell 5.1
        powershell = shutil.which("powershell") or shutil.which("powershell.exe")
        profiles.append(
            ShellProfile(
                id="powershell",
                name="Windows PowerShell",
                shell_type=ShellType.POWERSHELL,
                binary_path=powershell or "powershell.exe",
                default_args=["-NoLogo"],
                is_available=bool(powershell),
                is_default=not bool(pwsh) and bool(powershell),
            )
        )

        # 3. CMD (Command Prompt)
        cmd = shutil.which("cmd") or shutil.which("cmd.exe")
        profiles.append(
            ShellProfile(
                id="cmd",
                name="Command Prompt (CMD)",
                shell_type=ShellType.CMD,
                binary_path=cmd or "cmd.exe",
                default_args=[],
                is_available=bool(cmd),
                is_default=False,
            )
        )

        # 4. WSL (Windows Subsystem for Linux)
        wsl = shutil.which("wsl") or shutil.which("wsl.exe")
        profiles.append(
            ShellProfile(
                id="wsl",
                name="WSL (Default Linux Distro)",
                shell_type=ShellType.WSL,
                binary_path=wsl or "wsl.exe",
                default_args=[],
                is_available=bool(wsl),
                is_default=False,
            )
        )

        return profiles

    def get_default_shell(self) -> ShellProfile:
        shells = self.get_available_shells()
        for s in shells:
            if s.is_default and s.is_available:
                return s
        for s in shells:
            if s.is_available:
                return s
        return shells[0]

    def list_processes(self) -> List[ProcessInfo]:
        processes: List[ProcessInfo] = []
        try:
            # Query tasklist on Windows
            res = subprocess.run(
                ["tasklist", "/FO", "CSV", "/NH"],
                capture_output=True,
                text=True,
                timeout=3.0,
                creationflags=subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0
            )
            for line in res.stdout.splitlines()[:50]:  # Limit top 50
                parts = [p.strip('"') for p in line.split('","')]
                if len(parts) >= 5:
                    name = parts[0]
                    try:
                        pid = int(parts[1])
                    except ValueError:
                        continue
                    mem_str = parts[4].replace(" K", "").replace(",", "")
                    try:
                        mem_mb = round(int(mem_str) / 1024, 1)
                    except ValueError:
                        mem_mb = 0.0

                    processes.append(
                        ProcessInfo(
                            pid=pid,
                            name=name,
                            command=name,
                            memory_mb=mem_mb,
                            status="running",
                        )
                    )
        except Exception:
            pass
        return processes

    def kill_process(self, pid: int, force: bool = True) -> bool:
        try:
            cmd = ["taskkill", "/PID", str(pid)]
            if force:
                cmd.append("/F")
            res = subprocess.run(
                cmd,
                capture_output=True,
                timeout=3.0,
                creationflags=subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0
            )
            return res.returncode == 0
        except Exception:
            return False

    def detect_package_managers(self) -> List[str]:
        pms = []
        for pm in ["winget", "choco", "scoop", "npm", "pip", "cargo"]:
            if shutil.which(pm):
                pms.append(pm)
        return pms

    def is_elevated(self) -> bool:
        try:
            import ctypes
            return ctypes.windll.shell32.IsUserAnAdmin() != 0
        except Exception:
            return False

    def normalize_path(self, raw_path: str) -> Path:
        expanded = os.path.expandvars(os.path.expanduser(raw_path))
        return Path(expanded).resolve()


class LinuxPlatformAdapter(PlatformAdapter):
    """
    Native platform adapter for Linux distributions (Debian, Ubuntu, Kali Linux, Fedora, Arch Linux).
    Supports Bash, Zsh, Fish, POSIX shells, Linux process management, and native package managers.
    """

    def get_os_type(self) -> OperatingSystemType:
        return OperatingSystemType.LINUX

    def _detect_distribution(self) -> LinuxDistribution:
        os_release_file = Path("/etc/os-release")
        if os_release_file.exists():
            try:
                content = os_release_file.read_text().lower()
                if "kali" in content:
                    return LinuxDistribution.KALI
                elif "ubuntu" in content:
                    return LinuxDistribution.UBUNTU
                elif "debian" in content:
                    return LinuxDistribution.DEBIAN
                elif "fedora" in content:
                    return LinuxDistribution.FEDORA
                elif "arch" in content:
                    return LinuxDistribution.ARCH
                elif "centos" in content or "rhel" in content:
                    return LinuxDistribution.CENTOS
                elif "alpine" in content:
                    return LinuxDistribution.ALPINE
            except Exception:
                pass
        return LinuxDistribution.GENERIC_LINUX

    def get_system_info(self) -> SystemInfo:
        distro = self._detect_distribution()
        uname = platform.uname()
        shells = self.get_available_shells()
        default_shell = self.get_default_shell().name

        return SystemInfo(
            os_type=OperatingSystemType.LINUX,
            os_release=uname.release,
            os_version=f"{distro.value} ({uname.version})",
            architecture=platform.machine(),
            distribution=distro,
            default_shell=default_shell,
            available_shells=shells,
            is_elevated=self.is_elevated(),
            hostname=platform.node(),
            username=os.environ.get("USER", "user"),
            workspace_roots=[],
        )

    def get_available_shells(self) -> List[ShellProfile]:
        profiles = []

        # 1. Bash
        bash = shutil.which("bash") or "/bin/bash"
        profiles.append(
            ShellProfile(
                id="bash",
                name="Bash",
                shell_type=ShellType.BASH,
                binary_path=bash,
                default_args=["--login"],
                is_available=bool(shutil.which("bash") or os.path.exists("/bin/bash")),
                is_default=True,
            )
        )

        # 2. Zsh
        zsh = shutil.which("zsh")
        profiles.append(
            ShellProfile(
                id="zsh",
                name="Zsh",
                shell_type=ShellType.ZSH,
                binary_path=zsh or "/bin/zsh",
                default_args=[],
                is_available=bool(zsh),
                is_default=False,
            )
        )

        # 3. Fish
        fish = shutil.which("fish")
        profiles.append(
            ShellProfile(
                id="fish",
                name="Fish Shell",
                shell_type=ShellType.FISH,
                binary_path=fish or "/usr/bin/fish",
                default_args=[],
                is_available=bool(fish),
                is_default=False,
            )
        )

        # 4. POSIX sh
        sh = shutil.which("sh") or "/bin/sh"
        profiles.append(
            ShellProfile(
                id="sh",
                name="POSIX sh",
                shell_type=ShellType.SH,
                binary_path=sh,
                default_args=[],
                is_available=bool(shutil.which("sh") or os.path.exists("/bin/sh")),
                is_default=False,
            )
        )

        return profiles

    def get_default_shell(self) -> ShellProfile:
        user_shell = os.environ.get("SHELL")
        shells = self.get_available_shells()
        if user_shell:
            for s in shells:
                if s.binary_path == user_shell:
                    return s
        for s in shells:
            if s.is_available:
                return s
        return shells[0]

    def list_processes(self) -> List[ProcessInfo]:
        processes: List[ProcessInfo] = []
        try:
            res = subprocess.run(
                ["ps", "-eo", "pid,comm,%cpu,%mem", "--sort=-%mem"],
                capture_output=True,
                text=True,
                timeout=3.0
            )
            lines = res.stdout.splitlines()
            for line in lines[1:50]:
                parts = line.strip().split(maxsplit=3)
                if len(parts) >= 4:
                    try:
                        pid = int(parts[0])
                        cpu = float(parts[2])
                        mem = float(parts[3])
                        name = parts[1]
                        processes.append(
                            ProcessInfo(
                                pid=pid,
                                name=name,
                                command=name,
                                cpu_percent=cpu,
                                memory_mb=mem * 10,  # approximate
                                status="running"
                            )
                        )
                    except ValueError:
                        continue
        except Exception:
            pass
        return processes

    def kill_process(self, pid: int, force: bool = True) -> bool:
        try:
            sig = "-9" if force else "-15"
            res = subprocess.run(["kill", sig, str(pid)], capture_output=True, timeout=2.0)
            return res.returncode == 0
        except Exception:
            return False

    def detect_package_managers(self) -> List[str]:
        pms = []
        for pm in ["apt", "apt-get", "dnf", "pacman", "yum", "apk", "snap", "flatpak", "npm", "pip", "cargo"]:
            if shutil.which(pm):
                pms.append(pm)
        return pms

    def is_elevated(self) -> bool:
        try:
            return os.geteuid() == 0
        except Exception:
            return False

    def normalize_path(self, raw_path: str) -> Path:
        expanded = os.path.expandvars(os.path.expanduser(raw_path))
        return Path(expanded).resolve()


class OperatingSystemIntegrationEngine:
    """
    Unified cross-platform operating system integration engine.
    Delegates to WindowsPlatformAdapter or LinuxPlatformAdapter based on runtime host,
    providing a transparent, platform-agnostic facade for OMNIFORGE.
    """

    def __init__(self, forced_os: Optional[OperatingSystemType] = None):
        if forced_os == OperatingSystemType.WINDOWS:
            self._adapter: PlatformAdapter = WindowsPlatformAdapter()
        elif forced_os == OperatingSystemType.LINUX:
            self._adapter = LinuxPlatformAdapter()
        else:
            if sys.platform == "win32":
                self._adapter = WindowsPlatformAdapter()
            else:
                self._adapter = LinuxPlatformAdapter()

    @property
    def adapter(self) -> PlatformAdapter:
        return self._adapter

    def get_system_info(self) -> SystemInfo:
        return self._adapter.get_system_info()

    def get_available_shells(self) -> List[ShellProfile]:
        return self._adapter.get_available_shells()

    def get_default_shell(self) -> ShellProfile:
        return self._adapter.get_default_shell()

    def list_processes(self) -> List[ProcessInfo]:
        return self._adapter.list_processes()

    def kill_process(self, pid: int, force: bool = True) -> bool:
        return self._adapter.kill_process(pid, force=force)

    def detect_package_managers(self) -> List[str]:
        return self._adapter.detect_package_managers()

    def is_elevated(self) -> bool:
        return self._adapter.is_elevated()

    def normalize_path(self, path: str) -> Path:
        return self._adapter.normalize_path(path)
