"""
OMNIFORGE Repository Analysis Engine - Detects frameworks, manifests, and project architecture.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Dict, List, Optional
from ..types import ProjectOutline
from ..security.filesystem_guard import FilesystemGuard


class RepoAnalyzer:
    """
    Analyzes project root to determine ecosystem, package manager,
    entry points, build commands, and testing framework.
    """

    def __init__(self, workspace_root: Path | str, guard: Optional[FilesystemGuard] = None):
        self.workspace_root = Path(workspace_root).resolve()
        self.guard = guard or FilesystemGuard(self.workspace_root)

    def analyze(self) -> ProjectOutline:
        """Runs complete inspection of the repository manifest files."""
        outline = ProjectOutline(
            project_type="unknown",
            package_manager=None,
            entry_points=[],
            build_scripts={},
            test_framework=None,
            manifest_dependencies=[],
        )

        # Check Node.js / JavaScript / TypeScript
        pkg_json = self.workspace_root / "package.json"
        if pkg_json.is_file():
            self._analyze_node_project(pkg_json, outline)

        # Check Python
        pyproject = self.workspace_root / "pyproject.toml"
        reqs = self.workspace_root / "requirements.txt"
        setup_py = self.workspace_root / "setup.py"
        if pyproject.is_file() or reqs.is_file() or setup_py.is_file():
            self._analyze_python_project(pyproject, reqs, outline)

        # Check Rust
        cargo_toml = self.workspace_root / "Cargo.toml"
        if cargo_toml.is_file():
            self._analyze_rust_project(cargo_toml, outline)

        # Check Go
        go_mod = self.workspace_root / "go.mod"
        if go_mod.is_file():
            self._analyze_go_project(go_mod, outline)

        # Detect primary entry points if not yet discovered
        self._detect_entry_points(outline)

        # Fallback inspection by file extensions if no manifest found
        if outline.project_type == "unknown":
            if any(self.workspace_root.rglob("*.py")):
                outline.project_type = "python"
            elif any(self.workspace_root.rglob("*.ts")) or any(self.workspace_root.rglob("*.js")):
                outline.project_type = "node"
            elif any(self.workspace_root.rglob("*.rs")):
                outline.project_type = "rust"
            elif any(self.workspace_root.rglob("*.go")):
                outline.project_type = "go"

        return outline

    def _analyze_node_project(self, pkg_json: Path, outline: ProjectOutline) -> None:
        try:
            with open(pkg_json, "r", encoding="utf-8") as f:
                data = json.load(f)
            
            outline.project_type = "node"
            scripts = data.get("scripts", {})
            outline.build_scripts = scripts

            # Detect package manager
            if (self.workspace_root / "pnpm-lock.yaml").is_file():
                outline.package_manager = "pnpm"
            elif (self.workspace_root / "yarn.lock").is_file():
                outline.package_manager = "yarn"
            elif (self.workspace_root / "package-lock.json").is_file():
                outline.package_manager = "npm"
            else:
                outline.package_manager = "npm"

            # Detect test framework
            deps = {**data.get("dependencies", {}), **data.get("devDependencies", {})}
            outline.manifest_dependencies.extend(list(deps.keys()))

            if "vitest" in deps:
                outline.test_framework = "vitest"
            elif "jest" in deps:
                outline.test_framework = "jest"
            elif "mocha" in deps:
                outline.test_framework = "mocha"

            main_file = data.get("main")
            if main_file:
                outline.entry_points.append(main_file)

        except Exception:
            outline.project_type = "node"

    def _analyze_python_project(
        self, pyproject: Path, reqs: Path, outline: ProjectOutline
    ) -> None:
        if outline.project_type == "node":
            outline.project_type = "polyglot"
        else:
            outline.project_type = "python"

        if (self.workspace_root / "poetry.lock").is_file():
            outline.package_manager = "poetry"
        elif (self.workspace_root / "Pipfile").is_file():
            outline.package_manager = "pipenv"
        else:
            outline.package_manager = "pip"

        # Check requirements.txt
        if reqs.is_file():
            try:
                with open(reqs, "r", encoding="utf-8") as f:
                    for line in f:
                        line = line.strip()
                        if line and not line.startswith("#"):
                            pkg_name = line.split("==")[0].split(">=")[0].split("<=")[0].strip()
                            outline.manifest_dependencies.append(pkg_name)
            except Exception:
                pass

        # Check pyproject.toml
        if pyproject.is_file():
            try:
                content = pyproject.read_text(encoding="utf-8")
                if "pytest" in content:
                    outline.test_framework = "pytest"
            except Exception:
                pass

        if not outline.test_framework and (self.workspace_root / "pytest.ini").is_file():
            outline.test_framework = "pytest"

    def _analyze_rust_project(self, cargo_toml: Path, outline: ProjectOutline) -> None:
        if outline.project_type in {"node", "python"}:
            outline.project_type = "polyglot"
        else:
            outline.project_type = "rust"
        outline.package_manager = "cargo"
        outline.test_framework = "cargo test"
        outline.build_scripts["build"] = "cargo build"
        outline.build_scripts["test"] = "cargo test"
        if (self.workspace_root / "src" / "main.rs").is_file():
            outline.entry_points.append("src/main.rs")
        elif (self.workspace_root / "src" / "lib.rs").is_file():
            outline.entry_points.append("src/lib.rs")

    def _analyze_go_project(self, go_mod: Path, outline: ProjectOutline) -> None:
        if outline.project_type in {"node", "python", "rust"}:
            outline.project_type = "polyglot"
        else:
            outline.project_type = "go"
        outline.package_manager = "go"
        outline.test_framework = "go test"
        if (self.workspace_root / "main.go").is_file():
            outline.entry_points.append("main.go")

    def _detect_entry_points(self, outline: ProjectOutline) -> None:
        common_candidates = [
            "src/index.ts", "src/index.tsx", "src/main.tsx", "src/main.ts",
            "src/index.js", "src/main.js", "index.js", "main.py", "app.py",
            "src/main.py", "src/app.py", "src/lib.rs", "src/main.rs", "main.go"
        ]
        for candidate in common_candidates:
            if candidate not in outline.entry_points:
                candidate_path = self.workspace_root / candidate
                if candidate_path.is_file():
                    outline.entry_points.append(candidate)
