"""
OMNIFORGE Extensible Plugin Ecosystem.
"""

from .sdk import (
    AgentPlugin,
    BasePlugin,
    ConnectorPlugin,
    IncompatibleVersionError,
    ManifestValidationError,
    ManifestValidator,
    PermissionViolationError,
    PluginAlreadyInstalledError,
    PluginContext,
    PluginError,
    PluginManifest,
    PluginNotFoundError,
    PluginPermission,
    PluginType,
    ProviderPlugin,
    ToolPlugin,
    UIExtensionPlugin,
    WorkflowPlugin,
)
from .manager import InstalledPluginEntry, PluginManager
from .marketplace import MARKETPLACE_CATALOG, PluginMarketplace

__version__ = "0.1.0"

__all__ = [
    # SDK
    "PluginType",
    "PluginPermission",
    "PluginManifest",
    "ManifestValidator",
    "PluginError",
    "ManifestValidationError",
    "PermissionViolationError",
    "PluginNotFoundError",
    "PluginAlreadyInstalledError",
    "IncompatibleVersionError",
    "PluginContext",
    "BasePlugin",
    "AgentPlugin",
    "ToolPlugin",
    "ProviderPlugin",
    "ConnectorPlugin",
    "WorkflowPlugin",
    "UIExtensionPlugin",
    # Manager & Marketplace
    "PluginManager",
    "InstalledPluginEntry",
    "PluginMarketplace",
    "MARKETPLACE_CATALOG",
]
