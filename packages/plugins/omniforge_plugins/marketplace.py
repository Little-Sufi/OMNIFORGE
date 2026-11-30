"""
OMNIFORGE Plugin Marketplace Catalog.
Provides search, category filtering, version resolution, and verification status for plugins.
"""

from __future__ import annotations
from typing import Any, Dict, List, Optional
from .sdk.manifest import PluginManifest, PluginType, PluginPermission


MARKETPLACE_CATALOG: List[Dict[str, Any]] = [
    # 1. Agent Plugins
    {
        "id": "code-reviewer-pro",
        "name": "Code Reviewer Pro Agent",
        "version": "1.2.0",
        "author": "OMNIFORGE Official",
        "description": "Autonomous code review agent that enforces clean architecture, identifies code smells, and checks performance regressions.",
        "plugin_type": "agent",
        "permissions": ["filesystem:read"],
        "entrypoint": "agent.py",
        "is_verified": True,
        "tags": ["review", "lint", "architecture", "agent"],
        "settings_schema": {"type": "object", "properties": {"strictness": {"type": "string", "default": "medium"}}},
    },
    {
        "id": "security-auditor-agent",
        "name": "Security Auditor Agent",
        "version": "1.0.4",
        "author": "CyberSec Labs",
        "description": "Deep security scanner checking for OWASP Top 10 vulnerabilities, leaked secrets, and insecure dependencies.",
        "plugin_type": "agent",
        "permissions": ["filesystem:read", "network:outbound"],
        "entrypoint": "auditor.py",
        "is_verified": True,
        "tags": ["security", "audit", "owasp", "secrets"],
    },

    # 2. Tool Plugins
    {
        "id": "ast-refactor-tool",
        "name": "AST Refactor Engine",
        "version": "2.1.0",
        "author": "RefactorTools Inc",
        "description": "Python and TypeScript syntax tree transformer for automated cross-file renames and dead code elimination.",
        "plugin_type": "tool",
        "permissions": ["filesystem:read", "filesystem:write"],
        "entrypoint": "refactor.py",
        "is_verified": True,
        "tags": ["ast", "refactoring", "transform"],
    },
    {
        "id": "mermaid-diagram-generator",
        "name": "Mermaid Diagram Synthesizer",
        "version": "1.0.1",
        "author": "Community Contributor",
        "description": "Generates flowcharts, sequence diagrams, and class diagrams directly from repository source code.",
        "plugin_type": "tool",
        "permissions": ["filesystem:read"],
        "entrypoint": "diagram.py",
        "is_verified": False,
        "tags": ["diagram", "mermaid", "visualization"],
    },

    # 3. Provider Plugins
    {
        "id": "anthropic-claude-enterprise",
        "name": "Claude Enterprise Gateway",
        "version": "1.1.0",
        "author": "OMNIFORGE Official",
        "description": "Direct enterprise connection to Anthropic Claude 3.5 Sonnet and Opus with dedicated throughput reservation.",
        "plugin_type": "provider",
        "permissions": ["network:outbound"],
        "entrypoint": "provider.py",
        "is_verified": True,
        "tags": ["anthropic", "claude", "enterprise", "llm"],
    },

    # 4. Connector Plugins
    {
        "id": "linear-issue-tracker",
        "name": "Linear Issue Tracker",
        "version": "1.3.0",
        "author": "Productivity Guild",
        "description": "Two-way synchronization between OMNIFORGE task DAGs and Linear issues, cycles, and projects.",
        "plugin_type": "connector",
        "permissions": ["network:outbound"],
        "entrypoint": "linear.py",
        "is_verified": True,
        "tags": ["linear", "issues", "project-management"],
    },
    {
        "id": "sentry-error-sync",
        "name": "Sentry Error Monitoring Sync",
        "version": "1.0.0",
        "author": "Observability Team",
        "description": "Pulls runtime exceptions from Sentry directly into the OMNIFORGE Autonomous Debugger.",
        "plugin_type": "connector",
        "permissions": ["network:outbound"],
        "entrypoint": "sentry.py",
        "is_verified": False,
        "tags": ["sentry", "errors", "exceptions", "debugger"],
    },

    # 5. Workflow Plugins
    {
        "id": "cicd-github-actions-builder",
        "name": "GitHub Actions CI/CD Builder",
        "version": "1.0.3",
        "author": "DevOps Experts",
        "description": "Pre-configured autonomous workflow for generating multi-stage build, test, and release YAML pipelines.",
        "plugin_type": "workflow",
        "permissions": ["filesystem:read", "filesystem:write"],
        "entrypoint": "workflow.py",
        "is_verified": True,
        "tags": ["ci/cd", "github-actions", "devops"],
    },

    # 6. UI Extensions
    {
        "id": "git-graph-visualizer",
        "name": "Git Graph Visualizer",
        "version": "1.5.0",
        "author": "UI Innovators",
        "description": "Interactive visual commit graph with branch topology, tags, and stash inspectors in the workspace.",
        "plugin_type": "ui_extension",
        "permissions": ["filesystem:read", "terminal:execute"],
        "entrypoint": "git_graph.js",
        "is_verified": True,
        "tags": ["git", "ui", "graph", "history"],
    },
]


class PluginMarketplace:
    """Marketplace catalog querying and discovery engine."""

    def __init__(self, catalog_data: Optional[List[Dict[str, Any]]] = None):
        self._catalog = catalog_data or list(MARKETPLACE_CATALOG)

    def search(
        self,
        query: Optional[str] = None,
        plugin_type: Optional[PluginType] = None,
        only_verified: bool = False,
    ) -> List[Dict[str, Any]]:
        results = self._catalog

        if plugin_type:
            results = [p for p in results if p.get("plugin_type") == plugin_type.value]

        if only_verified:
            results = [p for p in results if p.get("is_verified") is True]

        if query and query.strip():
            q = query.lower()
            results = [
                p
                for p in results
                if q in p.get("name", "").lower()
                or q in p.get("description", "").lower()
                or any(q in t.lower() for t in p.get("tags", []))
            ]

        return results

    def get_plugin_details(self, plugin_id: str) -> Optional[Dict[str, Any]]:
        for p in self._catalog:
            if p.get("id") == plugin_id:
                return p
        return None
