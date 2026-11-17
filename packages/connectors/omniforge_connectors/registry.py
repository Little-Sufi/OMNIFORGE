"""
OMNIFORGE Universal Connector Registry.
Central catalog and lifecycle manager for all OMNIFORGE integrations.
"""

from __future__ import annotations

from typing import Dict, List, Optional, Type
from .sdk.base import BaseConnector
from .sdk.manifest import ConnectorCategory, ConnectorManifest
from .catalog import (
    AWSConnector,
    AzureConnector,
    BitbucketConnector,
    CloudflareConnector,
    ComfyUIConnector,
    DiscordConnector,
    DockerConnector,
    FirebaseConnector,
    GitHubConnector,
    GitLabConnector,
    GoogleCloudConnector,
    GoogleDriveConnector,
    HuggingFaceConnector,
    KubernetesConnector,
    MongoDBConnector,
    MySQLConnector,
    NotionConnector,
    OllamaServiceConnector,
    OpenRouterConnector,
    PostgreSQLConnector,
    RedisConnector,
    SlackConnector,
    SupabaseConnector,
    VercelConnector,
)


class ConnectorRegistry:
    """
    Registry for managing and instantiating all connectors in OMNIFORGE.
    """

    def __init__(self):
        self._classes: Dict[str, Type[BaseConnector]] = {}
        self._instances: Dict[str, BaseConnector] = {}

        # Register standard catalog
        self.register_connector_class(GitHubConnector)
        self.register_connector_class(GitLabConnector)
        self.register_connector_class(BitbucketConnector)
        self.register_connector_class(DockerConnector)
        self.register_connector_class(KubernetesConnector)

        self.register_connector_class(NotionConnector)
        self.register_connector_class(SlackConnector)
        self.register_connector_class(DiscordConnector)
        self.register_connector_class(GoogleDriveConnector)

        self.register_connector_class(AWSConnector)
        self.register_connector_class(AzureConnector)
        self.register_connector_class(GoogleCloudConnector)
        self.register_connector_class(CloudflareConnector)
        self.register_connector_class(VercelConnector)

        self.register_connector_class(PostgreSQLConnector)
        self.register_connector_class(MySQLConnector)
        self.register_connector_class(MongoDBConnector)
        self.register_connector_class(RedisConnector)
        self.register_connector_class(SupabaseConnector)
        self.register_connector_class(FirebaseConnector)

        self.register_connector_class(HuggingFaceConnector)
        self.register_connector_class(OpenRouterConnector)
        self.register_connector_class(OllamaServiceConnector)
        self.register_connector_class(ComfyUIConnector)

    def register_connector_class(self, cls: Type[BaseConnector]) -> None:
        # Instantiate temporarily to get manifest ID
        dummy = cls()
        self._classes[dummy.manifest.id] = cls
        self._instances[dummy.manifest.id] = dummy

    def get_connector(self, connector_id: str) -> Optional[BaseConnector]:
        return self._instances.get(connector_id)

    def list_manifests(self, category: Optional[ConnectorCategory] = None) -> List[ConnectorManifest]:
        manifests = [inst.manifest for inst in self._instances.values()]
        if category:
            manifests = [m for m in manifests if m.category == category]
        return manifests

    def count(self) -> int:
        return len(self._instances)
