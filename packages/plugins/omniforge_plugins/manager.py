"""
OMNIFORGE Plugin Manager.
Handles discovery, installation, uninstallation, enabling/disabling, versioning,
settings configuration, permission auditing, custom plugin scaffolding, and Git repo imports.
"""

from __future__ import annotations

import json
import os
import shutil
from typing import Any, Dict, List, Optional, Set

from .sdk.base import BasePlugin
from .sdk.context import PluginContext
from .sdk.exceptions import (
    ManifestValidationError,
    PermissionViolationError,
    PluginAlreadyInstalledError,
    PluginNotFoundError,
)
from .sdk.manifest import (
    ManifestValidator,
    PluginManifest,
    PluginPermission,
    PluginType,
)


class InstalledPluginEntry:
    def __init__(
        self,
        manifest: PluginManifest,
        instance: Optional[BasePlugin] = None,
        is_enabled: bool = True,
        settings: Optional[Dict[str, Any]] = None,
        granted_permissions: Optional[Set[PluginPermission]] = None,
        source: str = "local",
    ):
        self.manifest = manifest
        self.instance = instance
        self.is_enabled = is_enabled
        self.settings = settings or {}
        self.granted_permissions = (
            granted_permissions if granted_permissions is not None else set(manifest.permissions)
        )
        self.source = source  # "marketplace", "git", "custom", "local"
        self.installed_at = "2026-11-18T00:00:00Z"
        self.available_update_version: Optional[str] = None

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.manifest.id,
            "name": self.manifest.name,
            "version": self.manifest.version,
            "author": self.manifest.author,
            "description": self.manifest.description,
            "plugin_type": self.manifest.plugin_type.value,
            "is_enabled": self.is_enabled,
            "settings": self.settings,
            "declared_permissions": [p.value for p in self.manifest.permissions],
            "granted_permissions": [p.value for p in self.granted_permissions],
            "source": self.source,
            "available_update": self.available_update_version,
            "is_verified": self.manifest.is_verified,
            "repository_url": self.manifest.repository_url,
        }


class PluginManager:
    """
    Central manager for the OMNIFORGE extensible plugin ecosystem.
    """

    def __init__(self, plugins_dir: Optional[str] = None, workspace_root: str = "."):
        self.plugins_dir = plugins_dir or os.path.abspath("./.omniforge/plugins")
        self.workspace_root = workspace_root
        self._installed: Dict[str, InstalledPluginEntry] = {}

    # --- 1. DISCOVERY & LISTING ---

    def list_installed(self, plugin_type: Optional[PluginType] = None) -> List[InstalledPluginEntry]:
        items = list(self._installed.values())
        if plugin_type:
            items = [i for i in items if i.manifest.plugin_type == plugin_type]
        return items

    def get_plugin(self, plugin_id: str) -> Optional[InstalledPluginEntry]:
        return self._installed.get(plugin_id)

    # --- 2. INSTALLATION ---

    def install_plugin(
        self,
        manifest_data: Dict[str, Any],
        plugin_instance: Optional[BasePlugin] = None,
        granted_permissions: Optional[Set[PluginPermission]] = None,
        source: str = "local",
    ) -> InstalledPluginEntry:
        """Installs and validates a new plugin into the ecosystem."""
        manifest = ManifestValidator.validate(manifest_data)

        if manifest.id in self._installed:
            raise PluginAlreadyInstalledError(f"Plugin '{manifest.id}' is already installed.", manifest.id)

        entry = InstalledPluginEntry(
            manifest=manifest,
            instance=plugin_instance,
            is_enabled=True,
            granted_permissions=granted_permissions,
            source=source,
        )

        if plugin_instance:
            ctx = PluginContext(
                manifest=manifest,
                granted_permissions=entry.granted_permissions,
                workspace_root=self.workspace_root,
            )
            plugin_instance.on_load(ctx)
            plugin_instance.on_enable()

        self._installed[manifest.id] = entry
        return entry

    # --- 3. REMOVAL / UNINSTALLATION ---

    def uninstall_plugin(self, plugin_id: str) -> bool:
        """Uninstalls and cleans up a plugin."""
        entry = self._installed.get(plugin_id)
        if not entry:
            raise PluginNotFoundError(f"Cannot uninstall plugin '{plugin_id}': not found.", plugin_id)

        if entry.instance:
            entry.instance.on_disable()
            entry.instance.on_unload()

        del self._installed[plugin_id]
        return True

    # --- 4. ENABLE & DISABLE ---

    def enable_plugin(self, plugin_id: str) -> None:
        entry = self._installed.get(plugin_id)
        if not entry:
            raise PluginNotFoundError(f"Plugin '{plugin_id}' not found.", plugin_id)

        entry.is_enabled = True
        if entry.instance:
            entry.instance.on_enable()

    def disable_plugin(self, plugin_id: str) -> None:
        entry = self._installed.get(plugin_id)
        if not entry:
            raise PluginNotFoundError(f"Plugin '{plugin_id}' not found.", plugin_id)

        entry.is_enabled = False
        if entry.instance:
            entry.instance.on_disable()

    # --- 5. CONFIGURE SETTINGS ---

    def update_plugin_settings(self, plugin_id: str, new_settings: Dict[str, Any]) -> None:
        entry = self._installed.get(plugin_id)
        if not entry:
            raise PluginNotFoundError(f"Plugin '{plugin_id}' not found.", plugin_id)

        entry.settings.update(new_settings)
        if entry.instance:
            entry.instance.on_settings_update(entry.settings)

    # --- 6 & 7. VERSION MANAGEMENT & UPDATES ---

    def check_for_updates(self, plugin_id: str, available_version: str) -> bool:
        entry = self._installed.get(plugin_id)
        if not entry:
            raise PluginNotFoundError(f"Plugin '{plugin_id}' not found.", plugin_id)

        if available_version > entry.manifest.version:
            entry.available_update_version = available_version
            return True
        return False

    def update_plugin_version(self, plugin_id: str, updated_manifest: Dict[str, Any]) -> InstalledPluginEntry:
        """Upgrades an installed plugin to a new manifest version."""
        entry = self._installed.get(plugin_id)
        if not entry:
            raise PluginNotFoundError(f"Plugin '{plugin_id}' not found.", plugin_id)

        new_manifest = ManifestValidator.validate(updated_manifest)
        entry.manifest = new_manifest
        entry.available_update_version = None
        return entry

    # --- 8. PERMISSIONS AUDITING ---

    def inspect_permissions(self, plugin_id: str) -> Dict[str, Any]:
        entry = self._installed.get(plugin_id)
        if not entry:
            raise PluginNotFoundError(f"Plugin '{plugin_id}' not found.", plugin_id)

        declared = [p.value for p in entry.manifest.permissions]
        granted = [p.value for p in entry.granted_permissions]

        elevated = []
        if PluginPermission.FILESYSTEM_WRITE in entry.granted_permissions:
            elevated.append("Can modify local workspace files")
        if PluginPermission.TERMINAL_EXECUTE in entry.granted_permissions:
            elevated.append("Can execute shell terminal commands")
        if PluginPermission.NETWORK_OUTBOUND in entry.granted_permissions:
            elevated.append("Can make external outbound HTTP requests")

        return {
            "plugin_id": plugin_id,
            "declared_permissions": declared,
            "granted_permissions": granted,
            "has_elevated_risk": len(elevated) > 0,
            "elevated_risks": elevated,
        }

    def set_granted_permissions(self, plugin_id: str, granted: Set[PluginPermission]) -> None:
        entry = self._installed.get(plugin_id)
        if not entry:
            raise PluginNotFoundError(f"Plugin '{plugin_id}' not found.", plugin_id)

        entry.granted_permissions = granted
        if entry.instance and entry.instance.context:
            entry.instance.context.granted_permissions = granted

    # --- 9. CUSTOM PLUGIN CREATION / SCAFFOLDING ---

    def scaffold_custom_plugin(
        self,
        plugin_id: str,
        name: str,
        plugin_type: PluginType,
        author: str,
        description: str,
        permissions: Optional[List[PluginPermission]] = None,
        target_dir: Optional[str] = None,
    ) -> Dict[str, Any]:
        """
        Creates a custom plugin scaffold with manifest.json and boilerplate python entrypoint.
        """
        out_dir = target_dir or os.path.join(self.plugins_dir, plugin_id)
        os.makedirs(out_dir, exist_ok=True)

        manifest = PluginManifest(
            id=plugin_id,
            name=name,
            version="0.1.0",
            author=author,
            description=description,
            plugin_type=plugin_type,
            permissions=permissions or [PluginPermission.FILESYSTEM_READ],
            entrypoint="plugin.py",
            settings_schema={"type": "object", "properties": {"api_key": {"type": "string"}}},
            tags=["custom", plugin_type.value],
        )

        manifest_path = os.path.join(out_dir, "manifest.json")
        with open(manifest_path, "w", encoding="utf-8") as f:
            f.write(manifest.model_dump_json(indent=2))

        entry_path = os.path.join(out_dir, "plugin.py")
        with open(entry_path, "w", encoding="utf-8") as f:
            f.write(
                f'"""Custom {name} Plugin for OMNIFORGE."""\n'
                f"from omniforge_plugins.sdk import BasePlugin\n\n"
                f"class CustomPlugin(BasePlugin):\n"
                f"    def on_enable(self):\n"
                f'        print("Plugin {name} enabled.")\n'
            )

        return {"directory": out_dir, "manifest": manifest.model_dump()}

    # --- 10. IMPORT FROM REPOSITORY ---

    def import_from_repository(
        self,
        repository_url: str,
        simulated_manifest: Optional[Dict[str, Any]] = None,
    ) -> InstalledPluginEntry:
        """
        Imports and installs a community plugin from a Git repository.
        """
        # In actual deployment, clones Git repo into self.plugins_dir and parses manifest.json
        if not simulated_manifest:
            repo_name = repository_url.rstrip("/").split("/")[-1].replace(".git", "").lower()
            simulated_manifest = {
                "id": f"imported-{repo_name}",
                "name": repo_name.replace("-", " ").title(),
                "version": "1.0.0",
                "author": "Community Contributor",
                "description": f"Imported plugin from {repository_url}",
                "plugin_type": "tool",
                "permissions": ["filesystem:read"],
                "entrypoint": "plugin.py",
                "repository_url": repository_url,
                "is_verified": False,
            }

        return self.install_plugin(simulated_manifest, source="git")
