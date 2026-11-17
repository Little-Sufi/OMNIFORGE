from __future__ import annotations
import os
import shutil
import subprocess
import logging
from typing import Dict, List, Optional
from .types import SecurityToolInfo, ToolCategory

logger = logging.getLogger("omniforge.security_lab.detector")

TOOL_CATALOG: Dict[str, Dict[str, Any]] = {
    "nmap": {
        "name": "Nmap Network Scanner",
        "category": ToolCategory.NETWORK_SCANNER,
        "binaries": ["nmap", "nmap.exe"],
        "version_arg": "--version",
        "description": "Network exploration tool and security / port scanner.",
        "is_intrusive": False,
        "requires_approval": False,
        "documentation_url": "https://nmap.org/docs.html"
    },
    "burpsuite": {
        "name": "Burp Suite",
        "category": ToolCategory.WEB_PROXY,
        "binaries": ["burpsuite", "burp", "burpsuite_community.exe", "burpsuite_pro.exe"],
        "version_arg": "--version",
        "description": "Integrated platform for security testing of web applications.",
        "is_intrusive": True,
        "requires_approval": True,
        "documentation_url": "https://portswigger.net/burp/documentation"
    },
    "owasp_zap": {
        "name": "OWASP ZAP (Zed Attack Proxy)",
        "category": ToolCategory.WEB_PROXY,
        "binaries": ["zaproxy", "zap.sh", "zap.bat"],
        "version_arg": "-version",
        "description": "Open-source web application security scanner and proxy.",
        "is_intrusive": True,
        "requires_approval": True,
        "documentation_url": "https://www.zaproxy.org/docs/"
    },
    "metasploit": {
        "name": "Metasploit Framework",
        "category": ToolCategory.EXPLOIT_FRAMEWORK,
        "binaries": ["msfconsole", "msfconsole.bat", "msf"],
        "version_arg": "--version",
        "description": "Penetration testing framework and exploit development research environment.",
        "is_intrusive": True,
        "requires_approval": True,
        "documentation_url": "https://docs.metasploit.com/"
    },
    "wireshark": {
        "name": "Wireshark / TShark",
        "category": ToolCategory.PACKET_ANALYZER,
        "binaries": ["tshark", "tshark.exe", "wireshark", "wireshark.exe"],
        "version_arg": "-v",
        "description": "Network protocol analyzer and deep packet inspection utility.",
        "is_intrusive": False,
        "requires_approval": False,
        "documentation_url": "https://www.wireshark.org/docs/"
    },
    "ghidra": {
        "name": "Ghidra Software Reverse Engineering",
        "category": ToolCategory.REVERSE_ENGINEERING,
        "binaries": ["ghidraRun", "ghidraRun.bat", "ghidra"],
        "version_arg": "--version",
        "description": "Software reverse engineering (SRE) suite developed by NSA for binary disassembly.",
        "is_intrusive": False,
        "requires_approval": False,
        "documentation_url": "https://ghidra-sre.org/"
    },
    "semgrep": {
        "name": "Semgrep Static Analysis",
        "category": ToolCategory.STATIC_ANALYSIS,
        "binaries": ["semgrep", "semgrep.exe"],
        "version_arg": "--version",
        "description": "Fast, lightweight static analysis engine for finding bugs and enforcing security guardrails in code.",
        "is_intrusive": False,
        "requires_approval": False,
        "documentation_url": "https://semgrep.dev/docs/"
    },
    "trivy": {
        "name": "Trivy Container & Dependency Scanner",
        "category": ToolCategory.CONTAINER_SCANNER,
        "binaries": ["trivy", "trivy.exe"],
        "version_arg": "--version",
        "description": "Comprehensive security scanner for container images, git repositories, and filesystems.",
        "is_intrusive": False,
        "requires_approval": False,
        "documentation_url": "https://aquasecurity.github.io/trivy/"
    },
    "nuclei": {
        "name": "Nuclei Vulnerability Scanner",
        "category": ToolCategory.WEB_PROXY,
        "binaries": ["nuclei", "nuclei.exe"],
        "version_arg": "-version",
        "description": "Fast, template-based vulnerability scanner for authorized domain assessment.",
        "is_intrusive": True,
        "requires_approval": True,
        "documentation_url": "https://docs.projectdiscovery.io/tools/nuclei"
    },
    "sqlmap": {
        "name": "SQLMap Database Assessment",
        "category": ToolCategory.WEB_PROXY,
        "binaries": ["sqlmap", "sqlmap.py"],
        "version_arg": "--version",
        "description": "Automatic SQL injection and database takeover assessment tool.",
        "is_intrusive": True,
        "requires_approval": True,
        "documentation_url": "https://sqlmap.org/"
    },
    "ffuf": {
        "name": "ffuf (Fast Web Fuzzer)",
        "category": ToolCategory.FUZZER,
        "binaries": ["ffuf", "ffuf.exe"],
        "version_arg": "-V",
        "description": "Fast web fuzzer written in Go for discovering endpoints and parameters in authorized scopes.",
        "is_intrusive": True,
        "requires_approval": True,
        "documentation_url": "https://github.com/ffuf/ffuf"
    },
    "gobuster": {
        "name": "Gobuster Directory Scanner",
        "category": ToolCategory.FUZZER,
        "binaries": ["gobuster", "gobuster.exe"],
        "version_arg": "version",
        "description": "Directory, DNS, and vhost brute-force discovery tool for authorized web targets.",
        "is_intrusive": True,
        "requires_approval": True,
        "documentation_url": "https://github.com/OJ/gobuster"
    }
}


class SecurityToolDetector:
    """Detects, inspects, and manages local cybersecurity tools on host systems."""

    def __init__(self, custom_paths: Optional[Dict[str, str]] = None):
        self._custom_paths: Dict[str, str] = custom_paths or {}
        self._tools_cache: Dict[str, SecurityToolInfo] = {}

    def set_custom_path(self, tool_id: str, path: str) -> None:
        self._custom_paths[tool_id] = path

    def detect_all(self) -> List[SecurityToolInfo]:
        results = []
        for tool_id, meta in TOOL_CATALOG.items():
            info = self.detect_tool(tool_id)
            results.append(info)
        return results

    def detect_tool(self, tool_id: str) -> SecurityToolInfo:
        meta = TOOL_CATALOG.get(tool_id)
        if not meta:
            return SecurityToolInfo(
                id=tool_id,
                name="Unknown Tool",
                category=ToolCategory.STATIC_ANALYSIS,
                is_detected=False
            )

        # 1. Check custom path if configured
        executable_path = self._custom_paths.get(tool_id)
        if executable_path and not os.path.exists(executable_path):
            executable_path = None

        # 2. Search system PATH for valid binary names
        if not executable_path:
            for b in meta["binaries"]:
                found = shutil.which(b)
                if found:
                    executable_path = found
                    break

        if not executable_path:
            # Tool not installed - strictly return uninstalled without fabricating
            info = SecurityToolInfo(
                id=tool_id,
                name=meta["name"],
                category=meta["category"],
                is_detected=False,
                version=None,
                executable_path=None,
                description=meta["description"],
                is_intrusive=meta["is_intrusive"],
                requires_approval=meta["requires_approval"],
                documentation_url=meta["documentation_url"]
            )
            self._tools_cache[tool_id] = info
            return info

        # 3. Extract real version by executing version argument
        version_str = self._probe_version(executable_path, meta["version_arg"])
        info = SecurityToolInfo(
            id=tool_id,
            name=meta["name"],
            category=meta["category"],
            is_detected=True,
            version=version_str,
            executable_path=executable_path,
            description=meta["description"],
            is_intrusive=meta["is_intrusive"],
            requires_approval=meta["requires_approval"],
            documentation_url=meta["documentation_url"]
        )
        self._tools_cache[tool_id] = info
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
            # Extract first line of version output
            first_line = output.splitlines()[0] if output else "Installed"
            # Truncate if long
            return first_line[:60]
        except Exception as e:
            logger.debug(f"Failed to probe version for {executable}: {e}")
            return "Detected"
