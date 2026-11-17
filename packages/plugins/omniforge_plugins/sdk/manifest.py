"""
OMNIFORGE Plugin SDK - Manifest Specification and Validation.
"""

from __future__ import annotations
import re
from enum import Enum
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field, field_validator
from .exceptions import ManifestValidationError


class PluginType(str, Enum):
    AGENT = "agent"
    TOOL = "tool"
    PROVIDER = "provider"
    CONNECTOR = "connector"
    WORKFLOW = "workflow"
    UI_EXTENSION = "ui_extension"


class PluginPermission(str, Enum):
    FILESYSTEM_READ = "filesystem:read"
    FILESYSTEM_WRITE = "filesystem:write"
    NETWORK_OUTBOUND = "network:outbound"
    TERMINAL_EXECUTE = "terminal:execute"
    STORAGE_PERSIST = "storage:persist"
    ENV_READ = "env:read"


SEMVER_REGEX = re.compile(r"^(0|[1-9]\d*)\.(0|[1-9]\d*)\.(0|[1-9]\d*)(?:-((?:0|[1-9]\d*|\d*[a-zA-Z-][0-9a-zA-Z-]*)(?:\.(?:0|[1-9]\d*|\d*[a-zA-Z-][0-9a-zA-Z-]*))*))?(?:\+([0-9a-zA-Z-]+(?:\.[0-9a-zA-Z-]+)*))?$")
PLUGIN_ID_REGEX = re.compile(r"^[a-z0-9][a-z0-9_\-]{2,63}$")


class PluginManifest(BaseModel):
    id: str = Field(..., description="Unique alphanumeric identifier (e.g. 'code-reviewer-pro')")
    name: str = Field(..., description="Human-readable display name")
    version: str = Field(..., description="SemVer 2.0 compliant version string (e.g. '1.0.0')")
    author: str = Field(..., description="Author name or organization")
    description: str = Field(..., description="Detailed description of plugin capabilities")
    plugin_type: PluginType = Field(..., description="Category of the plugin")
    permissions: List[PluginPermission] = Field(default_factory=list, description="Requested runtime permissions")
    entrypoint: str = Field(..., description="Relative python module or JS bundle path")
    min_omniforge_version: str = Field(default="0.1.0", description="Minimum required OMNIFORGE version")
    settings_schema: Dict[str, Any] = Field(default_factory=dict, description="JSON Schema for user configuration")
    repository_url: Optional[str] = Field(default=None, description="Source code repository URL")
    license: str = Field(default="MIT", description="SPDX License identifier")
    tags: List[str] = Field(default_factory=list, description="Keywords for marketplace discovery")
    homepage: Optional[str] = Field(default=None, description="Project homepage or documentation URL")
    is_verified: bool = Field(default=False, description="Whether the plugin is official or verified by OMNIFORGE")
    metadata: Dict[str, Any] = Field(default_factory=dict)

    @field_validator("id")
    @classmethod
    def validate_plugin_id(cls, v: str) -> str:
        if not PLUGIN_ID_REGEX.match(v):
            raise ValueError(f"Plugin ID '{v}' is invalid. Must be lowercase, 3-64 chars, starting with letter/digit.")
        return v

    @field_validator("version")
    @classmethod
    def validate_version(cls, v: str) -> str:
        if not SEMVER_REGEX.match(v):
            raise ValueError(f"Version '{v}' does not satisfy SemVer 2.0 format (e.g. '1.0.0').")
        return v


class ManifestValidator:
    """Validates raw dicts or manifests before loading or installation."""

    @classmethod
    def validate(cls, raw_manifest: Dict[str, Any]) -> PluginManifest:
        try:
            return PluginManifest(**raw_manifest)
        except Exception as e:
            raise ManifestValidationError(f"Invalid plugin manifest: {str(e)}") from e
