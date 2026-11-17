"""
OMNIFORGE Git Operations and GitHub Integration Engine.
Provides repository tracking, branch management, checkpoints, rollback,
secure OS-level credential vault, and GitHub API integration.
"""

from .git_client import GitClient
from .checkpoints import CheckpointManager
from .rollback import RollbackEngine
from .github_client import GitHubCredentialVault, GitHubManager, GitHubAccountInfo

__all__ = [
    "GitClient",
    "CheckpointManager",
    "RollbackEngine",
    "GitHubCredentialVault",
    "GitHubManager",
    "GitHubAccountInfo",
]
