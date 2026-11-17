"""
Tests for OMNIFORGE Plugin Marketplace Catalog and Discovery.
"""

from omniforge_plugins import PluginMarketplace, PluginType


def test_marketplace_catalog_coverage():
    marketplace = PluginMarketplace()

    # Verify all 6 plugin types are present in catalog
    agents = marketplace.search(plugin_type=PluginType.AGENT)
    assert len(agents) >= 2

    tools = marketplace.search(plugin_type=PluginType.TOOL)
    assert len(tools) >= 2

    providers = marketplace.search(plugin_type=PluginType.PROVIDER)
    assert len(providers) >= 1

    connectors = marketplace.search(plugin_type=PluginType.CONNECTOR)
    assert len(connectors) >= 2

    workflows = marketplace.search(plugin_type=PluginType.WORKFLOW)
    assert len(workflows) >= 1

    ui_exts = marketplace.search(plugin_type=PluginType.UI_EXTENSION)
    assert len(ui_exts) >= 1


def test_marketplace_search_and_verified_filter():
    marketplace = PluginMarketplace()

    # Search by keyword
    results_review = marketplace.search(query="Reviewer")
    assert len(results_review) >= 1
    assert "code-reviewer-pro" in [p["id"] for p in results_review]

    # Search verified only
    verified = marketplace.search(only_verified=True)
    assert all(p["is_verified"] is True for p in verified)

    # Details lookup
    details = marketplace.get_plugin_details("code-reviewer-pro")
    assert details is not None
    assert details["name"] == "Code Reviewer Pro Agent"
    assert "filesystem:read" in details["permissions"]
