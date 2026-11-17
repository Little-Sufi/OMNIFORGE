"""
Secret Sanitizer and Credential Guard for OMNIFORGE Memory.
Prevents API keys, private keys, database passwords, and auth tokens
from ever being persisted into semantic vector stores or memory tiers.
"""

from __future__ import annotations

import re
from typing import List, Tuple

from .types import SecretRedactionResult


class SecretSanitizer:
    """
    Automated scanner and sanitizer for credentials and secrets.
    Enforces strict privacy boundaries before memory ingestion.
    """

    PATTERNS: List[Tuple[str, re.Pattern]] = [
        # Anthropic keys (more specific sk-ant- prefix)
        ("anthropic_api_key", re.compile(r"sk-ant-[a-zA-Z0-9_-]{20,}", re.IGNORECASE)),
        # OpenAI keys
        ("openai_api_key", re.compile(r"sk-(?!ant-)(proj-)?[a-zA-Z0-9_-]{20,}", re.IGNORECASE)),
        # Google Gemini keys
        ("google_api_key", re.compile(r"AIzaSy[a-zA-Z0-9_-]{33}")),
        # GitHub Personal Access Tokens
        ("github_token", re.compile(r"(ghp_[a-zA-Z0-9]{30,}|github_pat_[a-zA-Z0-9_]{60,})")),
        # AWS Access Keys
        ("aws_access_key", re.compile(r"(AKIA|ABIA|ACCA)[0-9A-Z]{16}")),
        # RSA / EC / OpenSSH Private Keys
        ("private_key", re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----[\s\S]*?-----END [A-Z ]*PRIVATE KEY-----")),
        # JWT Tokens
        ("jwt_token", re.compile(r"eyJ[a-zA-Z0-9_-]{10,}\.eyJ[a-zA-Z0-9_-]{10,}\.[a-zA-Z0-9_-]{10,}")),
        # Database connection strings with embedded passwords
        ("database_uri_password", re.compile(r"(postgres(?:ql)?|mysql|mongodb(?:\+srv)?|redis)://([^:\s@]+):(.*)@([a-zA-Z0-9_\-\.]+)(:\d+)?(/[^\s]*)?")),
        # Generic Authorization Bearer tokens
        ("bearer_token", re.compile(r"Bearer\s+([a-zA-Z0-9_\-\.]{25,})", re.IGNORECASE)),
        # Key-Value password / secret declarations
        (
            "env_credential",
            re.compile(
                r"(?i)\b(api_key|apikey|secret_key|secret|password|passwd|auth_token|access_token)\b\s*[:=]\s*[\"']?([a-zA-Z0-9_\-!@#$%^&*]{8,})[\"']?"
            ),
        ),
    ]

    @classmethod
    def sanitize(cls, text: str) -> SecretRedactionResult:
        """
        Scans text for all known secret patterns, replaces them with
        redaction markers, and returns the sanitized result.
        """
        if not text or not isinstance(text, str):
            return SecretRedactionResult(sanitized_text="", redactions_count=0)

        sanitized = text
        detected: List[str] = []
        count = 0

        # Special handling for database URIs to preserve user/host while redacting password
        def db_sub(match: re.Match) -> str:
            nonlocal count
            count += 1
            detected.append("database_uri_password")
            proto, user, _, host = match.group(1), match.group(2), match.group(3), match.group(4)
            port = match.group(5) or ""
            path = match.group(6) or ""
            return f"{proto}://{user}:[REDACTED_PASSWORD]@{host}{port}{path}"

        db_pattern = next(p for n, p in cls.PATTERNS if n == "database_uri_password")
        sanitized = db_pattern.sub(db_sub, sanitized)

        # Handle env credential assignments
        def env_sub(match: re.Match) -> str:
            nonlocal count
            count += 1
            key = match.group(1)
            detected.append("env_credential")
            return f"{key}=[REDACTED_SECRET]"

        env_pattern = next(p for n, p in cls.PATTERNS if n == "env_credential")
        sanitized = env_pattern.sub(env_sub, sanitized)

        # Standard pattern sanitization
        for name, pattern in cls.PATTERNS:
            if name in ("database_uri_password", "env_credential"):
                continue

            matches = list(pattern.finditer(sanitized))
            if matches:
                count += len(matches)
                detected.append(name)
                sanitized = pattern.sub(f"[REDACTED_{name.upper()}]", sanitized)

        return SecretRedactionResult(
            sanitized_text=sanitized,
            redactions_count=count,
            detected_types=list(set(detected)),
        )
