"""
OMNIFORGE Universal Connector SDK - Manifest Specification.
"""

from __future__ import annotations
from dataclasses import dataclass, field
from enum import Enum
from typing import Dict, List, Optional, Any


class ConnectorCategory(str, Enum):
    DEVELOPMENT = "development"
    PRODUCTIVITY = "productivity"
    CLOUD = "cloud"
    DATABASE = "database"
    AI = "ai"
    CUSTOM = "custom"


class ProtocolType(str, Enum):
    REST = "rest"
    GRAPHQL = "graphql"
    WEBHOOK = "webhook"
    OAUTH = "oauth"
    API_KEY = "api_key"
    LOCAL_SERVICE = "local_service"
    MCP = "mcp"


@dataclass
class ConnectorManifest:
    id: str
    name: str
    version: str
    author: str
    description: str
    category: ConnectorCategory
    supported_protocols: List[ProtocolType]
    icon: str
    documentation_url: Optional[str] = None
    default_base_url: Optional[str] = None
    requires_auth: bool = True
    tags: List[str] = field(default_factory=list)
    metadata: Dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "name": self.name,
            "version": self.version,
            "author": self.author,
            "description": self.description,
            "category": self.category.value,
            "supported_protocols": [p.value for p in self.supported_protocols],
            "icon": self.icon,
            "documentation_url": self.documentation_url,
            "default_base_url": self.default_base_url,
            "requires_auth": self.requires_auth,
            "tags": self.tags,
            "metadata": self.metadata,
        }
