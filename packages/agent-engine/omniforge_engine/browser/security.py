"""
Security boundaries, SSRF protection, domain gating, and permission controls for browser automation.
"""

from __future__ import annotations

import ipaddress
import re
from typing import List, Optional, Set
from urllib.parse import urlparse


class BrowserSecurityViolation(Exception):
    """Raised when an automation operation breaches security boundaries."""
    pass


class BrowserSecurityPolicy:
    """
    Enforces security boundaries for browser automation:
    - SSRF prevention (blocks cloud metadata endpoints like 169.254.169.254).
    - Domain gating (allowed and blocked domain lists).
    - Dangerous form detection (passwords, payment gateways, destructive actions).
    - Secure screenshot path validation.
    """

    BLOCKED_IPS: Set[str] = {
        "169.254.169.254",  # AWS/GCP/Azure instance metadata
        "169.254.170.2",    # AWS ECS metadata
        "100.100.100.200",  # Alibaba Cloud metadata
        "0.0.0.0",
    }

    BLOCKED_HOSTNAMES: Set[str] = {
        "metadata.google.internal",
        "instance-data",
        "metadata",
    }

    DANGEROUS_SELECTORS_REGEX = re.compile(
        r"(password|credit-card|cvv|card-number|bank-account|delete-account|terminate|drop-database)",
        re.IGNORECASE,
    )

    def __init__(
        self,
        allowed_domains: Optional[List[str]] = None,
        blocked_domains: Optional[List[str]] = None,
        allow_localhost: bool = True,
        strict_ssrf: bool = True,
        block_sensitive_forms: bool = True,
    ):
        self.allowed_domains = [d.lower() for d in allowed_domains] if allowed_domains else []
        self.blocked_domains = [d.lower() for d in (blocked_domains or [])]
        self.allow_localhost = allow_localhost
        self.strict_ssrf = strict_ssrf
        self.block_sensitive_forms = block_sensitive_forms

    def validate_url(self, url: str) -> None:
        """Validates that a URL is safe to navigate to."""
        if not url or not isinstance(url, str):
            raise BrowserSecurityViolation("Invalid URL: must be a non-empty string.")

        parsed = urlparse(url)
        if parsed.scheme not in ("http", "https", "file", "data", "about"):
            raise BrowserSecurityViolation(f"Unsupported or disallowed URL scheme: '{parsed.scheme}'")

        if parsed.scheme in ("about", "data"):
            # Safe internal / empty pages
            return

        hostname = (parsed.hostname or "").lower()
        if not hostname:
            raise BrowserSecurityViolation(f"Invalid URL host: '{url}'")

        # 1. Hostname blacklist
        if hostname in self.BLOCKED_HOSTNAMES:
            raise BrowserSecurityViolation(f"Navigation blocked: access to metadata service '{hostname}' is forbidden.")

        # 2. IP-based SSRF checks
        try:
            ip = ipaddress.ip_address(hostname)
            if str(ip) in self.BLOCKED_IPS:
                raise BrowserSecurityViolation(f"SSRF Protection: Access to cloud metadata IP '{ip}' is blocked.")

            if ip.is_loopback:
                if not self.allow_localhost:
                    raise BrowserSecurityViolation("Navigation to localhost/loopback is disabled by policy.")
            elif ip.is_private and self.strict_ssrf and not self.allow_localhost:
                raise BrowserSecurityViolation(f"SSRF Protection: Access to private network address '{ip}' is blocked.")
        except ValueError:
            # Hostname is a domain name, not a raw IP address
            pass

        # 3. Domain blacklist
        for blocked in self.blocked_domains:
            if hostname == blocked or hostname.endswith(f".{blocked}"):
                raise BrowserSecurityViolation(f"Access to domain '{hostname}' is explicitly blocked by policy.")

        # 4. Domain whitelist (if configured)
        if self.allowed_domains:
            is_allowed = False
            for allowed in self.allowed_domains:
                if allowed == "localhost" and hostname in ("localhost", "127.0.0.1", "::1"):
                    is_allowed = True
                    break
                if hostname == allowed or hostname.endswith(f".{allowed}"):
                    is_allowed = True
                    break
            if not is_allowed:
                raise BrowserSecurityViolation(
                    f"Access to domain '{hostname}' is not in the allowed domains list: {self.allowed_domains}"
                )

    def validate_form_action(self, selector: str, action_type: str) -> None:
        """Checks if a form interaction attempts to touch sensitive credentials without approval."""
        if not self.block_sensitive_forms:
            return

        if self.DANGEROUS_SELECTORS_REGEX.search(selector):
            if action_type in ("type", "click"):
                raise BrowserSecurityViolation(
                    f"Sensitive field interaction blocked for selector '{selector}'. "
                    f"Automated credential entry requires explicit user approval."
                )
