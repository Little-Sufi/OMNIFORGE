from __future__ import annotations
import os
import shutil
import subprocess
import logging
from typing import Any, Dict, List, Optional
from .types import SystemToolInfo

logger = logging.getLogger("omniforge.platform.tool_detector")

SYSTEM_TOOL_SPECS: Dict[str, Dict[str, Any]] = {
    "python": {
        "name": "Python Runtime",
        "category": "Programming Languages",
        "binaries": ["python", "python3", "py"],
        "version_arg": "--version",
        "description": "Python interpreter and environment.",
        "docs_url": "https://www.python.org/"
    },
    "node": {
        "name": "Node.js JavaScript Runtime",
        "category": "Programming Languages",
        "binaries": ["node", "nodejs"],
        "version_arg": "--version",
        "description": "Event-driven asynchronous JavaScript runtime engine.",
        "docs_url": "https://nodejs.org/"
    },
    "git": {
        "name": "Git Version Control",
        "category": "Development Tools",
        "binaries": ["git", "git.exe"],
        "version_arg": "--version",
        "description": "Distributed version control system.",
        "docs_url": "https://git-scm.com/"
    },
    "docker": {
        "name": "Docker Engine & CLI",
        "category": "Virtualization & Containers",
        "binaries": ["docker", "docker.exe"],
        "version_arg": "--version",
        "description": "Container runtime and management platform.",
        "docs_url": "https://docs.docker.com/"
    },
    "rust": {
        "name": "Rust Toolchain (rustc / cargo)",
        "category": "Programming Languages",
        "binaries": ["rustc", "rustc.exe", "cargo"],
        "version_arg": "--version",
        "description": "Rust compiler and cargo package manager.",
        "docs_url": "https://www.rust-lang.org/"
    },
    "java": {
        "name": "Java Development Kit (JDK)",
        "category": "Programming Languages",
        "binaries": ["javac", "javac.exe", "java", "java.exe"],
        "version_arg": "-version",
        "description": "Java language compiler and runtime.",
        "docs_url": "https://www.oracle.com/java/"
    },
    "go": {
        "name": "Go Programming Language",
        "category": "Programming Languages",
        "binaries": ["go", "go.exe"],
        "version_arg": "version",
        "description": "Go compiler and module management utility.",
        "docs_url": "https://go.dev/"
    },
    "gcc": {
        "name": "GCC (GNU Compiler Collection)",
        "category": "Compilers & Build Tools",
        "binaries": ["gcc", "gcc.exe", "x86_64-w64-mingw32-gcc"],
        "version_arg": "--version",
        "description": "C/C++ compiler toolchain.",
        "docs_url": "https://gcc.gnu.org/"
    },
    "clang": {
        "name": "LLVM Clang Compiler",
        "category": "Compilers & Build Tools",
        "binaries": ["clang", "clang.exe"],
        "version_arg": "--version",
        "description": "High-performance C/C++/Objective-C compiler using LLVM.",
        "docs_url": "https://clang.llvm.org/"
    },
    "powershell": {
        "name": "PowerShell",
        "category": "Shells & Command Line",
        "binaries": ["pwsh", "pwsh.exe", "powershell.exe", "powershell"],
        "version_arg": "--version",
        "description": "Cross-platform task automation solution and scripting language.",
        "docs_url": "https://learn.microsoft.com/powershell/"
    },
    "wsl": {
        "name": "Windows Subsystem for Linux (WSL)",
        "category": "Virtualization & Containers",
        "binaries": ["wsl", "wsl.exe"],
        "version_arg": "--status",
        "description": "Run native GNU/Linux environments directly on Windows.",
        "docs_url": "https://learn.microsoft.com/windows/wsl/"
    },
    "ollama": {
        "name": "Ollama Local LLM Runner",
        "category": "AI & Local Models",
        "binaries": ["ollama", "ollama.exe"],
        "version_arg": "--version",
        "description": "Run and manage local open-weight large language models.",
        "docs_url": "https://ollama.com/"
    },
    "lm_studio": {
        "name": "LM Studio Local Inference",
        "category": "AI & Local Models",
        "binaries": ["lms", "lms.exe", "lmstudio"],
        "version_arg": "version",
        "description": "Local LLM desktop runtime with OpenAI-compatible server.",
        "docs_url": "https://lmstudio.ai/"
    },
    "semgrep": {
        "name": "Semgrep Security SAST",
        "category": "Security Testing Utilities",
        "binaries": ["semgrep", "semgrep.exe"],
        "version_arg": "--version",
        "description": "Static application security testing and code auditing.",
        "docs_url": "https://semgrep.dev/"
    },
    "nmap": {
        "name": "Nmap Network Scanner",
        "category": "Security Testing Utilities",
        "binaries": ["nmap", "nmap.exe"],
        "version_arg": "--version",
        "description": "Network discovery and port scanner utility.",
        "docs_url": "https://nmap.org/"
    },
    "trivy": {
        "name": "Trivy Vulnerability Scanner",
        "category": "Security Testing Utilities",
        "binaries": ["trivy", "trivy.exe"],
        "version_arg": "--version",
        "description": "Vulnerability and misconfiguration scanner for containers and repos.",
        "docs_url": "https://aquasecurity.github.io/trivy/"
    }
}


class NativeSystemToolDetector:
    """
    Detects development tools, compilers, runtimes, package managers,
    and local AI frameworks on Windows and Linux hosts with zero fabrication.
    """

    def __init__(self, custom_paths: Optional[Dict[str, str]] = None):
        self._custom_paths: Dict[str, str] = custom_paths or {}
        self._cache: Dict[str, SystemToolInfo] = {}

    def set_custom_path(self, tool_id: str, path: str) -> None:
        self._custom_paths[tool_id] = path

    def detect_all(self) -> List[SystemToolInfo]:
        results = []
        for tool_id in SYSTEM_TOOL_SPECS.keys():
            info = self.detect_tool(tool_id)
            results.append(info)
        return results

    def detect_tool(self, tool_id: str) -> SystemToolInfo:
        meta = SYSTEM_TOOL_SPECS.get(tool_id)
        if not meta:
            return SystemToolInfo(
                id=tool_id,
                name="Unknown Tool",
                category="General",
                is_detected=False
            )

        # 1. Custom path override check
        binary_path = self._custom_paths.get(tool_id)
        if binary_path and not os.path.exists(binary_path):
            binary_path = None

        # 2. System PATH lookup
        if not binary_path:
            for b in meta["binaries"]:
                found = shutil.which(b)
                if found:
                    binary_path = found
                    break

        if not binary_path:
            info = SystemToolInfo(
                id=tool_id,
                name=meta["name"],
                category=meta["category"],
                is_detected=False,
                version=None,
                binary_path=None,
                description=meta["description"],
                docs_url=meta["docs_url"],
            )
            self._cache[tool_id] = info
            return info

        # 3. Probe real version
        version_str = self._probe_version(binary_path, meta["version_arg"])
        info = SystemToolInfo(
            id=tool_id,
            name=meta["name"],
            category=meta["category"],
            is_detected=True,
            version=version_str,
            binary_path=binary_path,
            description=meta["description"],
            docs_url=meta["docs_url"],
        )
        self._cache[tool_id] = info
        return info

    def _probe_version(self, executable: str, arg: str) -> Optional[str]:
        try:
            cmd = [executable] if not arg else [executable, arg]
            res = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                timeout=2.5,
                creationflags=subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0
            )
            output = res.stdout.strip() or res.stderr.strip()
            if not output:
                return "Installed"
            # Extract first non-empty line
            for line in output.splitlines():
                clean = line.strip()
                if clean:
                    return clean[:60]
            return "Installed"
        except Exception as e:
            logger.debug(f"Failed to probe version for {executable}: {e}")
            return "Installed"
