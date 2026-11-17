# OMNIFORGE — Plugin Developer Guide & SDK Reference

The **OMNIFORGE Plugin System** enables third-party developers, enterprise teams, and the open-source community to extend OMNIFORGE with custom capabilities without modifying core engine source code.

---

## 1. Supported Plugin Archetypes

OMNIFORGE supports six distinct plugin archetypes:

| Archetype | Key Identifier | Description |
|-----------|----------------|-------------|
| **Agent Plugin** | `agent` | Introduces new specialized agent personas with custom prompts, tools, and behaviors. |
| **Tool Plugin** | `tool` | Provides standalone tools (e.g. database analyzers, AST parsers, linters) callable by any agent. |
| **Provider Plugin** | `provider` | Adds support for proprietary or specialized LLM inference engines and private endpoints. |
| **Connector Plugin** | `connector` | Connects OMNIFORGE to external APIs, issue trackers, CI/CD runners, and services. |
| **Workflow Plugin** | `workflow` | Registers novel node types for the Visual Workflow Automation Engine. |
| **UI Extension** | `ui_extension` | Injects custom panels, canvas widgets, or status bar monitors into the Developer Studio. |

---

## 2. Plugin Architecture & The Manifest

Every plugin resides in its own directory and must contain a valid `plugin.json` (or `omniforge-plugin.yaml`) manifest at its root:

```json
{
  "id": "omniforge.security.trivy-scanner",
  "name": "Trivy Container & Dependency Scanner",
  "version": "1.0.0",
  "author": "Security Engineering Team <security@example.com>",
  "description": "Scans workspace dependencies, Dockerfiles, and container images for CVEs using Trivy.",
  "type": "tool",
  "entry_point": "scanner.py:TrivyPlugin",
  "capabilities": [
    "terminal:execute",
    "filesystem:read"
  ],
  "settings": {
    "severity_threshold": {
      "type": "string",
      "enum": ["LOW", "MEDIUM", "HIGH", "CRITICAL"],
      "default": "HIGH",
      "description": "Minimum vulnerability severity to report."
    }
  }
}
```

### Manifest Fields:
- `id`: Globally unique reverse-DNS identifier.
- `entry_point`: Path to the Python file and entry class implementing `BasePlugin`.
- `capabilities`: Explicit permission grants required by the plugin.
- `settings`: JSON Schema defining user-configurable options rendered in the Studio UI.

---

## 3. Developing a Custom Tool Plugin (Step-by-Step)

Let's author a custom tool plugin that runs an AST complexity analysis:

### 3.1 Directory Structure
```
my-complexity-plugin/
├── plugin.json
├── complexity_analyzer.py
└── README.md
```

### 3.2 Manifest (`plugin.json`)
```json
{
  "id": "org.devtools.complexity-analyzer",
  "name": "AST Complexity Analyzer",
  "version": "0.1.0",
  "author": "DevTools Team",
  "description": "Calculates cyclomatic complexity across Python and TypeScript files.",
  "type": "tool",
  "entry_point": "complexity_analyzer.py:ComplexityPlugin",
  "capabilities": ["filesystem:read"]
}
```

### 3.3 Implementation (`complexity_analyzer.py`)
```python
from typing import Dict, Any
from omniforge_plugins import BasePlugin, PluginContext, ToolDefinition

class ComplexityPlugin(BasePlugin):
    async def on_load(self, context: PluginContext) -> None:
        self.context = context
        self.logger.info("AST Complexity Analyzer loaded.")

    def get_tools(self) -> list[ToolDefinition]:
        return [
            ToolDefinition(
                name="analyze_complexity",
                description="Analyzes the cyclomatic complexity of functions in a given source file.",
                parameters={
                    "type": "object",
                    "properties": {
                        "file_path": {
                            "type": "string",
                            "description": "Relative path to the source file within the workspace."
                        }
                    },
                    "required": ["file_path"],
                },
                handler=self.handle_analyze_complexity,
            )
        ]

    async def handle_analyze_complexity(self, args: Dict[str, Any]) -> Dict[str, Any]:
        file_path = args["file_path"]
        # Read file through the jailed plugin filesystem context
        content = await self.context.read_workspace_file(file_path)
        
        # Calculate complexity (simplified AST example)
        lines = content.splitlines()
        branch_count = sum(1 for line in lines if any(k in line for k in ["if ", "for ", "while ", "case "]))
        
        return {
            "file": file_path,
            "estimated_complexity": branch_count + 1,
            "status": "PASS" if branch_count < 15 else "WARN_HIGH_COMPLEXITY"
        }
```

---

## 4. Developing a Custom Agent Plugin

Custom agents define their own role prompts, tool whitelists, and event subscriptions:

```python
from omniforge_plugins import BasePlugin, PluginContext, AgentDefinition

class PerformanceAuditorPlugin(BasePlugin):
    def get_agents(self) -> list[AgentDefinition]:
        return [
            AgentDefinition(
                role_id="performance_auditor",
                display_name="Performance Auditor",
                system_instruction=(
                    "You are an expert systems performance auditor. Your goal is to identify "
                    "N+1 database queries, unindexed joins, redundant re-renders, and memory leaks. "
                    "Always suggest benchmark tests to prove performance improvements."
                ),
                allowed_tools=["read_file", "search_codebase", "run_terminal_command"],
                preferred_topology="competitive",
            )
        ]
```

---

## 5. Security & Sandbox Boundary (`PluginContext`)

To protect user systems against rogue code, plugins are executed inside a bounded `PluginContext`:

1. **Jailed Filesystem Access:** Plugins cannot use standard `open()` on arbitrary operating system paths. They must interact via `context.read_workspace_file()` and `context.write_workspace_file()`, which are enforced by `FilesystemGuard`.
2. **Permission Verification:** If a plugin attempts to invoke `context.execute_command()` without declaring the `terminal:execute` capability in its manifest, execution is immediately aborted with a `PermissionDeniedError`.
3. **Secret Isolation:** Plugins do not have access to the master API keys stored in `MultiKeyVault`. Requests to LLM inference are routed through `context.request_completion()`.

---

## 6. Testing & Publishing

### 6.1 Testing with `PluginTestHarness`
```python
import pytest
from omniforge_plugins.testing import PluginTestHarness
from complexity_analyzer import ComplexityPlugin

@pytest.mark.asyncio
async def test_complexity_plugin():
    harness = PluginTestHarness(workspace_root="tests/fixtures")
    plugin = ComplexityPlugin()
    await harness.load_plugin(plugin)

    tools = plugin.get_tools()
    assert len(tools) == 1
    assert tools[0].name == "analyze_complexity"

    result = await harness.invoke_tool("analyze_complexity", {"file_path": "sample.py"})
    assert "estimated_complexity" in result
```

### 6.2 Installing Plugins
Plugins can be installed directly from the OMNIFORGE UI or via the CLI:
```bash
# Install from local folder
omniforge plugin install ./my-complexity-plugin

# Install from Git repository
omniforge plugin install https://github.com/example/omniforge-docker-scanner.git
```
