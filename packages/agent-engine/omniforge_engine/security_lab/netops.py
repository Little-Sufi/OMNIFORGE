"""
OMNIFORGE Unprivileged Cybersecurity, SAST & VPN Network Operations Engine.
Executes 100% locally without root/sudo privileges:
1. Real workspace static security, secret & Chrome-extension permission scanner.
2. Real VPN / tunnel interface discovery (OpenVPN tun/tap, WireGuard wg, Tailscale, PPP) & egress IP lookup.
3. Unprivileged async TCP connect port scanner + banner grab + TLS cert + HTTP header audit
   with optional local source IP binding (`local_addr=(bind_ip, 0)`) to route traffic through an allocated VPN IP.
4. VPN-bound HTTP client (`httpx.AsyncHTTPTransport(local_address=bind_ip)`).
"""

from __future__ import annotations

import asyncio
import ipaddress
import json
import os
import re
import shutil
import socket
import ssl
import subprocess
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import httpx
import psutil

IGNORE_SCAN_DIRS = {
    ".git", "node_modules", "dist", "build", "target", "__pycache__",
    ".pytest_cache", ".venv", "venv", ".next", "dist-desktop",
}

DEFAULT_SECURITY_PORTS = [
    21, 22, 25, 53, 80, 110, 143, 443, 445,
    3000, 3306, 5000, 5432, 6379, 8000, 8080, 8443, 8484, 9000, 27017,
]

SECRET_PATTERNS: List[Tuple[str, str, re.Pattern[str]]] = [
    ("Hardcoded OpenAI/Anthropic Key", "HIGH", re.compile(r"\b(sk-(?:proj-|ant-)?[A-Za-z0-9_-]{20,})\b")),
    ("Hardcoded GitHub Token", "CRITICAL", re.compile(r"\b(ghp_[A-Za-z0-9]{25,}|github_pat_[A-Za-z0-9_]{40,})\b")),
    ("Hardcoded NVIDIA NIM Key", "HIGH", re.compile(r"\b(nvapi-[A-Za-z0-9_-]{20,})\b")),
    ("Hardcoded AWS Access Key", "CRITICAL", re.compile(r"\b(AKIA[0-9A-Z]{16})\b")),
    ("Private Key Material", "CRITICAL", re.compile(r"-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----")),
]

CODE_RISK_PATTERNS: List[Tuple[str, str, re.Pattern[str], str]] = [
    (
        "Dynamic Code Execution (eval / Function)",
        "HIGH",
        re.compile(r"\b(eval\s*\(|new\s+Function\s*\()"),
        "Avoid dynamic string execution; replace with safe structured parsing.",
    ),
    (
        "Unparameterized Shell Execution",
        "MEDIUM",
        re.compile(r"subprocess\.(?:run|Popen|call)\([^)]*shell\s*=\s*True"),
        "Pass argument arrays instead of shell=True where user input may reach command arguments.",
    ),
    (
        "DOM XSS Sink (innerHTML / outerHTML / dangerouslySetInnerHTML)",
        "MEDIUM",
        re.compile(r"(\.innerHTML\s*=|\.outerHTML\s*=|dangerouslySetInnerHTML)"),
        "Use textContent or sanitize untrusted HTML before DOM injection.",
    ),
    (
        "Cleartext HTTP Endpoint",
        "LOW",
        re.compile(r"http://(?!127\.0\.0\.1|localhost|0\.0\.0\.0|tauri\.localhost|ipc\.localhost)[A-Za-z0-9.-]+"),
        "Prefer HTTPS/TLS for external transport to prevent MITM tampering.",
    ),
]

VPN_INTERFACE_HINTS = (
    "tun", "tap", "wg", "wireguard", "ppp", "tailscale", "utun", "zt", "nordlynx", "proton", "mullvad", "openvpn"
)


def _is_vpn_interface(name: str) -> bool:
    low = name.lower()
    return any(hint in low for hint in VPN_INTERFACE_HINTS)


def detect_vpn_interfaces(probe_public_ip: bool = False) -> Dict[str, Any]:
    """Enumerates real OS network interfaces, highlights VPN tunnels & allocated IPs."""
    addrs = psutil.net_if_addrs()
    stats = psutil.net_if_stats()
    interfaces: List[Dict[str, Any]] = []
    vpn_interfaces: List[Dict[str, Any]] = []

    for if_name, addr_list in addrs.items():
        st = stats.get(if_name)
        is_up = bool(st.isup) if st else False
        ipv4s: List[Dict[str, Optional[str]]] = []
        ipv6s: List[str] = []
        for a in addr_list:
            if a.family == socket.AF_INET and a.address and not a.address.startswith("127."):
                ipv4s.append({"ip": a.address, "netmask": a.netmask})
            elif a.family == socket.AF_INET6 and a.address and not a.address.startswith("::1"):
                ipv6s.append(a.address.split("%")[0])

        if not ipv4s and not _is_vpn_interface(if_name):
            continue

        is_vpn = _is_vpn_interface(if_name)
        entry = {
            "name": if_name,
            "is_vpn": is_vpn,
            "is_up": is_up,
            "mtu": st.mtu if st else None,
            "ipv4": ipv4s,
            "primary_ip": ipv4s[0]["ip"] if ipv4s else None,
            "ipv6": ipv6s,
        }
        interfaces.append(entry)
        if is_vpn:
            vpn_interfaces.append(entry)

    public_ip: Optional[str] = None
    if probe_public_ip:
        try:
            with httpx.Client(timeout=3.0) as client:
                r = client.get("https://api.ipify.org")
                if r.status_code == 200:
                    public_ip = r.text.strip()
        except Exception:
            public_ip = None

    tools = {
        "wireguard": bool(shutil.which("wg") or shutil.which("wg-quick")),
        "openvpn": bool(shutil.which("openvpn")),
        "tailscale": bool(shutil.which("tailscale")),
        "nmcli": bool(shutil.which("nmcli")),
        "nmap": bool(shutil.which("nmap")),
        "curl": bool(shutil.which("curl")),
    }

    return {
        "vpn_connected": any(v["is_up"] and v["primary_ip"] for v in vpn_interfaces),
        "vpn_interfaces": vpn_interfaces,
        "all_interfaces": interfaces,
        "public_egress_ip": public_ip,
        "net_tools": tools,
    }


def _parse_ports(ports_spec: Optional[str | List[int]]) -> List[int]:
    if isinstance(ports_spec, list):
        return sorted({int(p) for p in ports_spec if 1 <= int(p) <= 65535})[:500]
    if not ports_spec or not str(ports_spec).strip():
        return list(DEFAULT_SECURITY_PORTS)
    ports: set[int] = set()
    for part in str(ports_spec).split(","):
        part = part.strip()
        if not part:
            continue
        if "-" in part:
            try:
                lo, hi = [int(x.strip()) for x in part.split("-", 1)]
                for p in range(max(1, lo), min(65535, hi) + 1):
                    ports.add(p)
                    if len(ports) >= 500:
                        return sorted(ports)
            except ValueError:
                continue
        else:
            try:
                p = int(part)
                if 1 <= p <= 65535:
                    ports.add(p)
            except ValueError:
                continue
    return sorted(ports)[:500] or list(DEFAULT_SECURITY_PORTS)


async def _probe_tcp_port(
    host: str,
    port: int,
    bind_ip: Optional[str] = None,
    timeout: float = 1.2,
) -> Optional[Dict[str, Any]]:
    local_addr = (bind_ip, 0) if bind_ip else None
    try:
        conn = asyncio.open_connection(host, port, local_addr=local_addr)
        reader, writer = await asyncio.wait_for(conn, timeout=timeout)
        banner = ""
        try:
            if port in (80, 8080, 8000, 8484, 3000, 5000):
                writer.write(b"HEAD / HTTP/1.0\r\nHost: localhost\r\n\r\n")
                await writer.drain()
            data = await asyncio.wait_for(reader.read(256), timeout=0.45)
            banner = data.decode("utf-8", errors="ignore").strip().splitlines()[0][:120] if data else ""
        except Exception:
            banner = ""
        finally:
            writer.close()
            try:
                await writer.wait_closed()
            except Exception:
                pass
        return {"port": port, "state": "open", "banner": banner}
    except Exception:
        return None


def _inspect_tls_cert(host: str, port: int = 443, bind_ip: Optional[str] = None) -> Optional[Dict[str, Any]]:
    try:
        ctx = ssl.create_default_context()
        raw_sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        raw_sock.settimeout(3.0)
        if bind_ip:
            raw_sock.bind((bind_ip, 0))
        raw_sock.connect((host, port))
        with ctx.wrap_socket(raw_sock, server_hostname=host) as ssock:
            cert = ssock.getpeercert()
            return {
                "protocol": ssock.version(),
                "cipher": ssock.cipher()[0] if ssock.cipher() else None,
                "subject": dict(x[0] for x in cert.get("subject", [])) if cert else {},
                "issuer": dict(x[0] for x in cert.get("issuer", [])) if cert else {},
                "not_after": cert.get("notAfter") if cert else None,
            }
    except Exception as ex:
        return {"error": str(ex)}


async def run_unprivileged_network_scan(
    target: str,
    ports_spec: Optional[str | List[int]] = None,
    bind_ip: Optional[str] = None,
    do_http_audit: bool = True,
    do_tls_check: bool = True,
) -> Dict[str, Any]:
    """
    Runs an unprivileged TCP port scan, banner grab, HTTP security header check,
    and TLS probe — optionally routing all sockets from an allocated VPN IP (`bind_ip`).
    """
    clean_target = target.strip()
    if clean_target.startswith(("http://", "https://")):
        from urllib.parse import urlparse
        parsed = urlparse(clean_target)
        host = parsed.hostname or clean_target
        target_url = clean_target
    else:
        host = clean_target.split("/")[0].split(":")[0]
        target_url = f"https://{host}"

    if bind_ip:
        ipaddress.ip_address(bind_ip)

    resolved_ip = host
    try:
        resolved_ip = socket.gethostbyname(host)
    except Exception:
        pass

    ports = _parse_ports(ports_spec)
    sem = asyncio.Semaphore(48)

    async def _bounded(p: int) -> Optional[Dict[str, Any]]:
        async with sem:
            return await _probe_tcp_port(host, p, bind_ip=bind_ip)

    results = await asyncio.gather(*[_bounded(p) for p in ports])
    open_ports = [r for r in results if r is not None]

    http_audit: Optional[Dict[str, Any]] = None
    if do_http_audit:
        open_nums = {p["port"] for p in open_ports}
        probe_urls: List[str] = []
        if clean_target.startswith(("http://", "https://")):
            probe_urls.append(clean_target)
        else:
            if 443 in open_nums or 8443 in open_nums:
                probe_urls.append(f"https://{host}" + (":8443" if 8443 in open_nums and 443 not in open_nums else ""))
            if 80 in open_nums or 8080 in open_nums or 8484 in open_nums:
                port_h = 80 if 80 in open_nums else (8484 if 8484 in open_nums else 8080)
                probe_urls.append(f"http://{host}:{port_h}")

        for u in probe_urls[:1]:
            try:
                transport = httpx.AsyncHTTPTransport(local_address=bind_ip) if bind_ip else None
                async with httpx.AsyncClient(transport=transport, timeout=5.0, follow_redirects=True, verify=False) as client:
                    resp = await client.get(u)
                    sec_headers = {
                        "strict-transport-security": resp.headers.get("strict-transport-security"),
                        "content-security-policy": resp.headers.get("content-security-policy"),
                        "x-frame-options": resp.headers.get("x-frame-options"),
                        "x-content-type-options": resp.headers.get("x-content-type-options"),
                        "server": resp.headers.get("server"),
                    }
                    missing = [k for k, v in sec_headers.items() if k != "server" and not v]
                    http_audit = {
                        "url": str(resp.url),
                        "status_code": resp.status_code,
                        "headers": sec_headers,
                        "missing_security_headers": missing,
                    }
            except Exception as ex:
                http_audit = {"url": u, "error": str(ex)}

    tls_info: Optional[Dict[str, Any]] = None
    if do_tls_check and (443 in {p["port"] for p in open_ports} or clean_target.startswith("https://")):
        tls_info = await asyncio.to_thread(_inspect_tls_cert, host, 443, bind_ip)

    return {
        "target": clean_target,
        "host": host,
        "resolved_ip": resolved_ip,
        "bind_ip": bind_ip,
        "privileged_sudo_required": False,
        "ports_scanned": len(ports),
        "open_ports": open_ports,
        "http_audit": http_audit,
        "tls": tls_info,
    }


async def vpn_bound_http_request(
    url: str,
    method: str = "GET",
    bind_ip: Optional[str] = None,
    headers: Optional[Dict[str, str]] = None,
    body: Optional[str] = None,
) -> Dict[str, Any]:
    """Performs an HTTP operation explicitly bound to the user's allocated VPN IP if supplied."""
    if bind_ip:
        ipaddress.ip_address(bind_ip)
    transport = httpx.AsyncHTTPTransport(local_address=bind_ip) if bind_ip else None
    async with httpx.AsyncClient(transport=transport, timeout=15.0, follow_redirects=True) as client:
        resp = await client.request(
            method.upper(),
            url,
            headers=headers or {},
            content=body.encode("utf-8") if body else None,
        )
        return {
            "success": resp.status_code < 400,
            "status_code": resp.status_code,
            "url": str(resp.url),
            "bind_ip": bind_ip,
            "headers": dict(list(resp.headers.items())[:25]),
            "body_preview": resp.text[:4000],
        }


def scan_workspace_security(target_path: Path | str) -> Dict[str, Any]:
    """Runs real static security, secret leak, and browser-extension permission analysis."""
    root = Path(target_path).resolve()
    findings: List[Dict[str, Any]] = []
    scanned_files = 0
    risk_by_severity = {"CRITICAL": 0, "HIGH": 0, "MEDIUM": 0, "LOW": 0, "INFO": 0}

    def _add(sev: str, title: str, component: str, evidence: str, remediation: str) -> None:
        risk_by_severity[sev] = risk_by_severity.get(sev, 0) + 1
        findings.append({
            "id": f"SEC-{len(findings) + 1:03d}",
            "severity": sev,
            "title": title,
            "component": component,
            "evidence": evidence[:200],
            "remediation": remediation,
        })

    if not root.exists():
        return {"target": str(root), "error": "Target path does not exist", "findings": [], "files_scanned": 0}

    code_exts = {".py", ".js", ".jsx", ".ts", ".tsx", ".json", ".sh", ".ps1", ".env", ".yaml", ".yml", ".html"}
    for r, dirs, files in os.walk(root):
        dirs[:] = [d for d in dirs if d not in IGNORE_SCAN_DIRS]
        for fn in files:
            fp = Path(r) / fn
            if fp.suffix.lower() not in code_exts and fn != ".env":
                continue
            rel = fp.relative_to(root).as_posix()
            try:
                content = fp.read_text(encoding="utf-8", errors="ignore")
            except OSError:
                continue
            scanned_files += 1

            # Special audit for browser extension manifest.json
            if fn.lower() == "manifest.json":
                try:
                    mf = json.loads(content)
                    perms = mf.get("permissions", []) + mf.get("host_permissions", [])
                    broad = [p for p in perms if any(x in str(p) for x in ("<all_urls>", "*://*/*", "webRequest", "debugger", "cookies"))]
                    if broad:
                        _add(
                            "MEDIUM",
                            "Browser Extension Broad Permissions in manifest.json",
                            rel,
                            f"Permissions: {', '.join(map(str, broad))}",
                            "Scope host_permissions strictly to required domains following least-privilege principles.",
                        )
                except Exception:
                    pass

            for title, sev, rx in SECRET_PATTERNS:
                m = rx.search(content)
                if m:
                    tok = m.group(1) if m.lastindex else m.group(0)
                    masked = f"{tok[:6]}...{tok[-4:]}" if len(tok) > 12 else "***"
                    _add(sev, title, rel, f"Matched token pattern: {masked}", "Remove hardcoded secret from source and store in OMNIFORGE Vault or env var.")

            for title, sev, rx, rem in CODE_RISK_PATTERNS:
                for line_no, line in enumerate(content.splitlines(), 1):
                    if rx.search(line):
                        _add(sev, title, f"{rel}:{line_no}", line.strip(), rem)
                        break

            if scanned_files >= 1500:
                break
        if scanned_files >= 1500:
            break

    return {
        "target": str(root),
        "files_scanned": scanned_files,
        "findings_count": len(findings),
        "severity_counts": risk_by_severity,
        "findings": findings[:200],
    }
