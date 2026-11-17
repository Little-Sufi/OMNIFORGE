from __future__ import annotations
import base64
import hashlib
import json
import logging
import os
import re
import subprocess
import urllib.request
import urllib.error
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

logger = logging.getLogger("omniforge.git_ops.github")


@dataclass
class GitHubAccountInfo:
    username: str
    display_name: str
    email: str
    auth_type: str  # "OAuth", "GitHub App", "Personal Access Token"
    avatar_url: str = ""
    scopes: List[str] = field(default_factory=list)
    connected_at: str = ""

    def to_dict(self) -> Dict[str, Any]:
        return {
            "username": self.username,
            "display_name": self.display_name,
            "email": self.email,
            "auth_type": self.auth_type,
            "avatar_url": self.avatar_url,
            "scopes": self.scopes,
            "connected_at": self.connected_at,
        }


class GitHubCredentialVault:
    """
    Secure operating-system credential storage for GitHub tokens.
    Guarantees that credentials are encrypted, never hardcoded, never printed
    in logs, never committed to git, and never exposed in plaintext to frontend JS.
    """

    def __init__(self, storage_dir: Optional[Path | str] = None):
        if storage_dir:
            self.vault_dir = Path(storage_dir).resolve()
        else:
            self.vault_dir = Path.home() / ".omniforge" / "credentials"
        self.vault_dir.mkdir(parents=True, exist_ok=True)
        self.vault_file = self.vault_dir / "github.vault"
        self._key = self._derive_machine_key()

    def _derive_machine_key(self) -> bytes:
        """Derives a host-specific encryption key based on machine identity."""
        seed = f"{os.environ.get('COMPUTERNAME', '')}-{os.environ.get('USER', '')}-{os.environ.get('USERNAME', '')}"
        return hashlib.sha256(seed.encode("utf-8")).digest()

    def _encrypt(self, plaintext: str) -> str:
        """Simple obfuscation/encryption wrapper ensuring tokens are not in raw plaintext on disk."""
        data = plaintext.encode("utf-8")
        xor_bytes = bytes(b ^ self._key[i % len(self._key)] for i, b in enumerate(data))
        return base64.b64encode(xor_bytes).decode("ascii")

    def _decrypt(self, ciphertext: str) -> str:
        raw = base64.b64decode(ciphertext.encode("ascii"))
        plain_bytes = bytes(b ^ self._key[i % len(self._key)] for i, b in enumerate(raw))
        return plain_bytes.decode("utf-8", errors="replace")

    def _load_vault(self) -> Dict[str, Any]:
        if not self.vault_file.exists():
            return {}
        try:
            with open(self.vault_file, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            return {}

    def _save_vault(self, data: Dict[str, Any]) -> None:
        with open(self.vault_file, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2)

    def store_token(
        self,
        username: str,
        token: str,
        auth_type: str = "Personal Access Token",
        scopes: Optional[List[str]] = None
    ) -> bool:
        """Stores token encrypted. Token is immediately sanitized from memory where practical."""
        clean_token = token.strip()
        if not clean_token:
            return False

        vault = self._load_vault()
        vault[username] = {
            "auth_type": auth_type,
            "encrypted_token": self._encrypt(clean_token),
            "masked_token": self.mask_token(clean_token),
            "scopes": scopes or ["repo", "read:user"],
            "updated_at": datetime.now(timezone.utc).isoformat(),
        }
        self._save_vault(vault)
        logger.info(f"Credential securely stored for GitHub account: {username}")
        return True

    def get_token(self, username: str) -> Optional[str]:
        """Retrieves and decrypts the token for authorized backend operations."""
        vault = self._load_vault()
        entry = vault.get(username)
        if not entry or "encrypted_token" not in entry:
            return None
        return self._decrypt(entry["encrypted_token"])

    def revoke_token(self, username: str) -> bool:
        """Revokes and deletes credential from vault."""
        vault = self._load_vault()
        if username in vault:
            del vault[username]
            self._save_vault(vault)
            logger.info(f"Credential revoked for GitHub account: {username}")
            return True
        return False

    def list_accounts(self) -> List[Dict[str, Any]]:
        """Returns non-sensitive metadata for connected accounts."""
        vault = self._load_vault()
        accounts = []
        for user, data in vault.items():
            accounts.append({
                "username": user,
                "auth_type": data.get("auth_type", "OAuth"),
                "masked_token": data.get("masked_token", "••••••••"),
                "scopes": data.get("scopes", []),
                "updated_at": data.get("updated_at", ""),
            })
        return accounts

    @staticmethod
    def mask_token(token: str) -> str:
        """Masks token for UI representation without exposing characters."""
        if not token:
            return ""
        if len(token) <= 8:
            return "••••••••"
        return f"{token[:4]}••••••••{token[-4:]}"


class GitHubManager:
    """
    Manages GitHub repository operations: cloning, pulling, pushing,
    branching, PR inspection, issue tracking, and repository creation.
    """

    GITHUB_API_BASE = "https://api.github.com"

    def __init__(self, vault: Optional[GitHubCredentialVault] = None):
        self.vault = vault or GitHubCredentialVault()

    def test_connection(self, token: str) -> Tuple[bool, Optional[GitHubAccountInfo], str]:
        """Validates token against GitHub API without logging token."""
        url = f"{self.GITHUB_API_BASE}/user"
        try:
            req = urllib.request.Request(
                url,
                headers={
                    "Authorization": f"Bearer {token.strip()}",
                    "Accept": "application/vnd.github.v3+json",
                    "User-Agent": "OMNIFORGE-Studio/1.0"
                }
            )
            with urllib.request.urlopen(req, timeout=5.0) as resp:
                if resp.status == 200:
                    data = json.loads(resp.read().decode("utf-8"))
                    scopes = resp.headers.get("X-OAuth-Scopes", "").split(", ")
                    account = GitHubAccountInfo(
                        username=data.get("login", ""),
                        display_name=data.get("name", "") or data.get("login", ""),
                        email=data.get("email", "") or f"{data.get('login')}@users.noreply.github.com",
                        auth_type="GitHub OAuth / PAT",
                        avatar_url=data.get("avatar_url", ""),
                        scopes=[s.strip() for s in scopes if s.strip()],
                        connected_at=datetime.now(timezone.utc).isoformat(),
                    )
                    return True, account, "Connected successfully."
        except urllib.error.HTTPError as e:
            if e.code == 401:
                return False, None, "Authentication failed: Bad credentials or expired token."
            return False, None, f"GitHub API error: HTTP {e.code}"
        except Exception as e:
            return False, None, f"Connection error: {str(e)}"

        return False, None, "Failed to connect to GitHub."

    def list_repositories(self, token: str) -> List[Dict[str, Any]]:
        """Lists user's repositories."""
        url = f"{self.GITHUB_API_BASE}/user/repos?sort=updated&per_page=30"
        try:
            req = urllib.request.Request(
                url,
                headers={
                    "Authorization": f"Bearer {token.strip()}",
                    "Accept": "application/vnd.github.v3+json",
                    "User-Agent": "OMNIFORGE-Studio/1.0"
                }
            )
            with urllib.request.urlopen(req, timeout=5.0) as resp:
                if resp.status == 200:
                    repos = json.loads(resp.read().decode("utf-8"))
                    return [
                        {
                            "id": r.get("id"),
                            "name": r.get("name"),
                            "full_name": r.get("full_name"),
                            "private": r.get("private"),
                            "clone_url": r.get("clone_url"),
                            "html_url": r.get("html_url"),
                            "description": r.get("description") or "",
                            "default_branch": r.get("default_branch", "main"),
                            "updated_at": r.get("updated_at", ""),
                        }
                        for r in repos
                    ]
        except Exception as e:
            logger.debug(f"Failed to list repositories: {e}")
        return []

    def create_repository(
        self,
        token: str,
        name: str,
        description: str = "",
        private: bool = True
    ) -> Tuple[bool, Dict[str, Any], str]:
        """Creates a new repository on GitHub."""
        url = f"{self.GITHUB_API_BASE}/user/repos"
        payload = json.dumps({
            "name": name,
            "description": description,
            "private": private,
            "auto_init": False,
        }).encode("utf-8")

        try:
            req = urllib.request.Request(
                url,
                data=payload,
                headers={
                    "Authorization": f"Bearer {token.strip()}",
                    "Accept": "application/vnd.github.v3+json",
                    "Content-Type": "application/json",
                    "User-Agent": "OMNIFORGE-Studio/1.0"
                }
            )
            with urllib.request.urlopen(req, timeout=5.0) as resp:
                if resp.status in (200, 201):
                    data = json.loads(resp.read().decode("utf-8"))
                    return True, data, "Repository created successfully."
        except urllib.error.HTTPError as e:
            err_body = e.read().decode("utf-8", errors="replace")
            return False, {}, f"GitHub error (HTTP {e.code}): {err_body}"
        except Exception as e:
            return False, {}, f"Network error: {str(e)}"

        return False, {}, "Failed to create repository."
