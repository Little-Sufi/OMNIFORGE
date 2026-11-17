"""
Tests for OMNIFORGE Plugin Lifecycle Management: Install, remove, enable/disable, configure, version updates, scaffolding, and Git import.
"""

import os
import shutil
import tempfile
import pytest

from omniforge_plugins import (
    BasePlugin,
    PluginAlreadyInstalledError,
    PluginManager,
    PluginNotFoundError,
    PluginPermission,
    PluginType,
)


class DummyAgentPlugin(BasePlugin):
    def on_enable(self):
        super().on_enable()
        self.settings["enabled_flag"] = True

    def on_disable(self):
        super().on_disable()
        self.settings["enabled_flag"] = False


@pytest.fixture
def manager_env():
    tmp = tempfile.mkdtemp(prefix="omniforge_plugin_mgr_")
    mgr = PluginManager(plugins_dir=tmp, workspace_root=tmp)
    yield mgr, tmp
    shutil.rmtree(tmp, ignore_errors=True)


def test_full_plugin_lifecycle(manager_env):
    mgr, tmp = manager_env

    manifest_data = {
        "id": "security-scanner-pro",
        "name": "Security Scanner Pro",
        "version": "1.0.0",
        "author": "SecCorp",
        "description": "Scans workspace for security flaws",
        "plugin_type": "agent",
        "permissions": ["filesystem:read", "filesystem:write"],
        "entrypoint": "agent.py",
        "settings_schema": {"type": "object", "properties": {"api_key": {"type": "string"}}},
    }

    dummy_inst = DummyAgentPlugin(manifest=None)

    # 1. Install
    entry = mgr.install_plugin(manifest_data, plugin_instance=dummy_inst)
    assert entry.manifest.id == "security-scanner-pro"
    assert entry.is_enabled is True
    assert len(mgr.list_installed()) == 1

    # 2. Cannot install duplicate
    with pytest.raises(PluginAlreadyInstalledError):
        mgr.install_plugin(manifest_data)

    # 3. Disable & Enable
    mgr.disable_plugin("security-scanner-pro")
    assert mgr.get_plugin("security-scanner-pro").is_enabled is False
    assert dummy_inst.settings.get("enabled_flag") is False

    mgr.enable_plugin("security-scanner-pro")
    assert mgr.get_plugin("security-scanner-pro").is_enabled is True
    assert dummy_inst.settings.get("enabled_flag") is True

    # 4. Configure settings
    mgr.update_plugin_settings("security-scanner-pro", {"api_key": "sec_live_999"})
    assert mgr.get_plugin("security-scanner-pro").settings["api_key"] == "sec_live_999"

    # 5. Version update check
    has_update = mgr.check_for_updates("security-scanner-pro", "1.1.0")
    assert has_update is True
    assert mgr.get_plugin("security-scanner-pro").available_update_version == "1.1.0"

    # 6. Apply version update
    updated_manifest = dict(manifest_data)
    updated_manifest["version"] = "1.1.0"
    mgr.update_plugin_version("security-scanner-pro", updated_manifest)
    assert mgr.get_plugin("security-scanner-pro").manifest.version == "1.1.0"
    assert mgr.get_plugin("security-scanner-pro").available_update_version is None

    # 7. Inspect permissions
    perm_audit = mgr.inspect_permissions("security-scanner-pro")
    assert perm_audit["has_elevated_risk"] is True
    assert any("modify local workspace files" in r for r in perm_audit["elevated_risks"])

    # 8. Uninstall
    uninstalled = mgr.uninstall_plugin("security-scanner-pro")
    assert uninstalled is True
    assert len(mgr.list_installed()) == 0

    with pytest.raises(PluginNotFoundError):
        mgr.uninstall_plugin("security-scanner-pro")


def test_scaffold_custom_plugin(manager_env):
    mgr, tmp = manager_env

    res = mgr.scaffold_custom_plugin(
        plugin_id="my-custom-linter",
        name="My Custom Linter",
        plugin_type=PluginType.TOOL,
        author="Developer",
        description="A bespoke linting tool",
        permissions=[PluginPermission.FILESYSTEM_READ],
    )

    out_dir = res["directory"]
    assert os.path.exists(os.path.join(out_dir, "manifest.json"))
    assert os.path.exists(os.path.join(out_dir, "plugin.py"))


def test_import_from_repository(manager_env):
    mgr, tmp = manager_env

    imported = mgr.import_from_repository("https://github.com/community/ast-tools.git")
    assert imported.manifest.id == "imported-ast-tools"
    assert imported.source == "git"
    assert len(mgr.list_installed()) == 1
