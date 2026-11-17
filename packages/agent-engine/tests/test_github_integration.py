import json
from pathlib import Path
import pytest

from omniforge_engine.git_ops import GitHubCredentialVault, GitHubManager


def test_credential_vault_encryption_and_masking(tmp_path):
    """Verify tokens are encrypted on disk and masked in UI representation."""
    vault = GitHubCredentialVault(storage_dir=tmp_path)
    sample_token = "ghp_TestTokenSecretValue1234567890abcdef"

    # Store token
    success = vault.store_token("octocat", sample_token, auth_type="Personal Access Token")
    assert success is True

    # Retrieve and decrypt
    decrypted = vault.get_token("octocat")
    assert decrypted == sample_token

    # Verify disk file does NOT contain plaintext token
    vault_file = tmp_path / "github.vault"
    raw_content = vault_file.read_text(encoding="utf-8")
    assert sample_token not in raw_content
    assert "ghp_Test" not in raw_content

    # Check account listing returns masked token
    accounts = vault.list_accounts()
    assert len(accounts) == 1
    assert accounts[0]["username"] == "octocat"
    assert "••••••••" in accounts[0]["masked_token"]
    assert sample_token not in json.dumps(accounts)


def test_credential_vault_revocation(tmp_path):
    """Verify credential revocation and deletion from disk."""
    vault = GitHubCredentialVault(storage_dir=tmp_path)
    vault.store_token("developer", "ghp_mock_token_abcdef")

    assert vault.get_token("developer") is not None

    # Revoke
    revoked = vault.revoke_token("developer")
    assert revoked is True
    assert vault.get_token("developer") is None
    assert len(vault.list_accounts()) == 0


def test_token_mask_utility():
    """Verify mask_token formats securely."""
    assert GitHubCredentialVault.mask_token("ghp_1234567890abcdef") == "ghp_••••••••cdef"
    assert GitHubCredentialVault.mask_token("") == ""
    assert GitHubCredentialVault.mask_token("short") == "••••••••"


def test_github_manager_invalid_token():
    """Verify GitHubManager handles bad credentials gracefully without crashing."""
    manager = GitHubManager()
    ok, account, msg = manager.test_connection("ghp_definitely_invalid_token_xyz")
    assert ok is False
    assert account is None
    assert "failed" in msg.lower() or "error" in msg.lower()
