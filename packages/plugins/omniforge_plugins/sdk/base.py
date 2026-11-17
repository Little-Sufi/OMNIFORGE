"""
OMNIFORGE Plugin SDK - Base Plugin Contracts.
"""

from __future__ import annotations
from abc import ABC, abstractmethod
from typing import Any, Dict, List, Optional
from .context import PluginContext
from .manifest import PluginManifest, PluginType


class BasePlugin(ABC):
    """
    Abstract Base Class for all OMNIFORGE plugins.
    """

    def __init__(self, manifest: PluginManifest, settings: Optional[Dict[str, Any]] = None):
        self.manifest = manifest
        self.settings = settings or {}
        self.context: Optional[PluginContext] = None
        self.is_enabled = False

    def on_load(self, context: PluginContext) -> None:
        """Called when plugin is loaded into memory with its isolated security context."""
        self.context = context

    def on_enable(self) -> None:
        """Called when plugin is toggled to ENABLED."""
        self.is_enabled = True

    def on_disable(self) -> None:
        """Called when plugin is toggled to DISABLED."""
        self.is_enabled = False

    def on_unload(self) -> None:
        """Called when plugin is uninstalled or unloaded."""
        self.is_enabled = False
        self.context = None

    def on_settings_update(self, new_settings: Dict[str, Any]) -> None:
        """Called when user updates plugin settings via UI or API."""
        self.settings = new_settings


class AgentPlugin(BasePlugin):
    """Plugin that contributes specialized autonomous agents to OMNIFORGE swarms."""

    @abstractmethod
    def get_agent_spec(self) -> Dict[str, Any]:
        """Returns agent role, system prompt, capabilities, and tool bindings."""
        pass


class ToolPlugin(BasePlugin):
    """Plugin that exposes custom tools to agents."""

    @abstractmethod
    def list_tools(self) -> List[Dict[str, Any]]:
        """Returns list of tool definitions with JSON Schemas."""
        pass

    @abstractmethod
    async def execute_tool(self, tool_name: str, arguments: Dict[str, Any]) -> Any:
        """Dispatches tool execution."""
        pass


class ProviderPlugin(BasePlugin):
    """Plugin that registers a new AI provider runtime or model family."""

    @abstractmethod
    def get_provider_adapter(self) -> Any:
        """Returns provider adapter instance."""
        pass


class ConnectorPlugin(BasePlugin):
    """Plugin that adds an external tool or cloud service connector."""

    @abstractmethod
    def get_connector(self) -> Any:
        """Returns initialized BaseConnector instance."""
        pass


class WorkflowPlugin(BasePlugin):
    """Plugin contributing pre-packaged DAG workflows."""

    @abstractmethod
    def get_workflow_graph(self) -> Dict[str, Any]:
        """Returns workflow step definitions and dependency graph."""
        pass


class UIExtensionPlugin(BasePlugin):
    """Plugin contributing custom views, panels, or status widgets to the frontend studio."""

    @abstractmethod
    def get_ui_extension_spec(self) -> Dict[str, Any]:
        """Returns panel location, route, and widget metadata."""
        pass
