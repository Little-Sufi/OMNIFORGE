"""
OMNIFORGE Connector Catalog.
"""

from .development import (
    GitHubConnector,
    GitLabConnector,
    BitbucketConnector,
    DockerConnector,
    KubernetesConnector,
)
from .productivity import (
    NotionConnector,
    SlackConnector,
    DiscordConnector,
    GoogleDriveConnector,
)
from .cloud import (
    AWSConnector,
    AzureConnector,
    GoogleCloudConnector,
    CloudflareConnector,
    VercelConnector,
)
from .database import (
    PostgreSQLConnector,
    MySQLConnector,
    MongoDBConnector,
    RedisConnector,
    SupabaseConnector,
    FirebaseConnector,
)
from .ai import (
    HuggingFaceConnector,
    OpenRouterConnector,
    OllamaServiceConnector,
    ComfyUIConnector,
)

__all__ = [
    # Development
    "GitHubConnector",
    "GitLabConnector",
    "BitbucketConnector",
    "DockerConnector",
    "KubernetesConnector",
    # Productivity
    "NotionConnector",
    "SlackConnector",
    "DiscordConnector",
    "GoogleDriveConnector",
    # Cloud
    "AWSConnector",
    "AzureConnector",
    "GoogleCloudConnector",
    "CloudflareConnector",
    "VercelConnector",
    # Database
    "PostgreSQLConnector",
    "MySQLConnector",
    "MongoDBConnector",
    "RedisConnector",
    "SupabaseConnector",
    "FirebaseConnector",
    # AI
    "HuggingFaceConnector",
    "OpenRouterConnector",
    "OllamaServiceConnector",
    "ComfyUIConnector",
]
