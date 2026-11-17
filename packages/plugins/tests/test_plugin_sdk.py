"""
Tests for OMNIFORGE Plugin SDK: Manifest validation, SemVer, settings schema, and plugin types.
"""

import pytest
from omniforge_plugins import (
    ManifestValidationError,
    ManifestValidator,
    PluginManifest,
    PluginPermission,
    PluginType,
)


def test_valid_manifest_creation():
    manifest_data = {
        "id": "code-reviewer-pro",
        "name": "Code Reviewer Pro",
        "version": "1.2.0",
        "author": "OMNIFORGE Team",
        "description": "Reviews code and suggests optimizations",
        "plugin_type": "agent",
        "permissions": ["filesystem:read"],
        "entrypoint": "plugin.py",
        "settings_schema": {
            "type": "object",
            "properties": {"max_diff_lines": {"type": "integer", "default": 500}},
        },
        "tags": ["review", "agent"],
    }

    manifest = ManifestValidator.validate(manifest_data)
    assert manifest.id == "code-reviewer-pro"
    assert manifest.version == "1.2.0"
    assert manifest.plugin_type == PluginType.AGENT
    assert PluginPermission.FILESYSTEM_READ in manifest.permissions


def test_invalid_manifest_id_rejected():
    # Uppercase and invalid characters
    bad_data = {
        "id": "INVALID_ID!!",
        "name": "Bad",
        "version": "1.0.0",
        "author": "Test",
        "description": "Desc",
        "plugin_type": "tool",
        "entrypoint": "main.py",
    }
    with pytest.raises(ManifestValidationError):
        ManifestValidator.validate(bad_data)


def test_invalid_semver_rejected():
    bad_ver_data = {
        "id": "good-plugin-id",
        "name": "Good Name",
        "version": "v1.0",  # Invalid SemVer (has 'v' or missing patch)
        "author": "Test",
        "description": "Desc",
        "plugin_type": "tool",
        "entrypoint": "main.py",
    }
    with pytest.raises(ManifestValidationError):
        ManifestValidator.validate(bad_ver_data)
