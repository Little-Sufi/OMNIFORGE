"""
Unit tests for Repository Analysis, Project Indexing, and Smart Context Retrieval.
"""

import json
import tempfile
from pathlib import Path

from omniforge_engine.filesystem import FileWriter
from omniforge_engine.repo import (
    ContextRetrievalEngine,
    DependencyAnalyzer,
    ProjectIndexer,
    RepoAnalyzer,
)
from omniforge_engine.security import FilesystemGuard


def test_repo_analyzer_node():
    with tempfile.TemporaryDirectory() as tmpdir:
        workspace = Path(tmpdir).resolve()
        guard = FilesystemGuard(workspace)
        writer = FileWriter(workspace, guard)

        pkg_json = {
            "name": "sample-node",
            "scripts": {"build": "vite build", "test": "vitest"},
            "dependencies": {"react": "^18.0.0", "lodash": "^4.17.21"},
            "devDependencies": {"vitest": "^1.0.0"},
            "main": "src/index.ts",
        }
        writer.write_file("package.json", json.dumps(pkg_json, indent=2))
        writer.write_file("src/index.ts", "console.log('hello');")

        analyzer = RepoAnalyzer(workspace, guard)
        outline = analyzer.analyze()

        assert outline.project_type == "node"
        assert outline.package_manager == "npm"
        assert outline.test_framework == "vitest"
        assert "react" in outline.manifest_dependencies
        assert "src/index.ts" in outline.entry_points


def test_project_indexer_and_gitignore():
    with tempfile.TemporaryDirectory() as tmpdir:
        workspace = Path(tmpdir).resolve()
        guard = FilesystemGuard(workspace)
        writer = FileWriter(workspace, guard)

        writer.write_file(".gitignore", "*.log\nbuild/\n")
        writer.write_file("src/app.py", "def run_server():\n    pass\n\nclass Config:\n    pass\n")
        writer.write_file("app.log", "secret log")
        writer.write_file("build/bundle.js", "compiled")

        indexer = ProjectIndexer(workspace, guard)
        files = indexer.index_workspace()

        # .gitignore rules respected
        assert "src/app.py" in files
        assert "app.log" not in files
        assert "build/bundle.js" not in files

        # Symbols extracted
        symbols = indexer.symbols_cache
        names = {s.name for s in symbols}
        assert "run_server" in names
        assert "Config" in names


def test_context_retrieval_engine_smart_slicing():
    with tempfile.TemporaryDirectory() as tmpdir:
        workspace = Path(tmpdir).resolve()
        guard = FilesystemGuard(workspace)
        writer = FileWriter(workspace, guard)

        writer.write_file("src/service.py", "class PaymentGateway:\n    def charge(self, amount):\n        return True\n")
        writer.write_file("package.json", json.dumps({"name": "api", "scripts": {"test": "pytest"}}))

        retriever = ContextRetrievalEngine(workspace)
        ctx = retriever.retrieve_context_for_task(
            task_prompt="Implement refund logic in PaymentGateway",
            target_files=["src/service.py"],
        )

        assert "architecture_summary" in ctx
        assert "compact_tree" in ctx
        assert "relevant_symbols" in ctx
        assert "PaymentGateway" in ctx["relevant_symbols"]
        assert "outline_src/service.py" in ctx
        assert "charge" in ctx["outline_src/service.py"]
