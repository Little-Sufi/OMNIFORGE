"""
OMNIFORGE Test Runner Engine - Executes tests and parses results across test frameworks.
"""

from __future__ import annotations

import re
from pathlib import Path
from typing import Dict, List, Optional
from ..repo.analyzer import RepoAnalyzer
from ..types import CommandExecutionResult, DiagnosticError, TestExecutionResult
from .executor import TerminalExecutor


class TestRunner:
    """
    Executes project test suites and parses pass/fail counts and failure traces.
    """
    __test__ = False

    def __init__(
        self,
        workspace_root: Path | str,
        executor: Optional[TerminalExecutor] = None,
        analyzer: Optional[RepoAnalyzer] = None,
    ):
        self.workspace_root = Path(workspace_root).resolve()
        self.executor = executor or TerminalExecutor(self.workspace_root)
        self.analyzer = analyzer or RepoAnalyzer(self.workspace_root)

    def resolve_test_command(self, target_filter: Optional[str] = None) -> Tuple[str, str]:
        """Returns (command, framework_name)."""
        outline = self.analyzer.analyze()

        if outline.test_framework == "pytest" or outline.project_type == "python":
            cmd = "python -m pytest"
            if target_filter:
                cmd += f" {target_filter}"
            return cmd, "pytest"

        if outline.project_type == "rust":
            cmd = "cargo test"
            if target_filter:
                cmd += f" --test {target_filter}"
            return cmd, "cargo-test"

        if outline.project_type == "go":
            cmd = "go test ./..."
            if target_filter:
                cmd = f"go test -run {target_filter}"
            return cmd, "go-test"

        if "test" in outline.build_scripts:
            pm = outline.package_manager or "npm"
            cmd = f"{pm} test"
            if target_filter:
                cmd += f" -- {target_filter}"
            return cmd, outline.test_framework or "npm-test"

        return "echo 'No test runner configured.'", "none"

    async def run_tests(
        self,
        target_filter: Optional[str] = None,
        custom_command: Optional[str] = None,
        timeout_seconds: int = 180,
    ) -> TestExecutionResult:
        """
        Runs tests and parses the outcome.
        """
        if custom_command:
            cmd = custom_command
            framework = "custom"
        else:
            cmd, framework = self.resolve_test_command(target_filter)

        res = await self.executor.execute_command(cmd, timeout_seconds=timeout_seconds)
        combined_output = f"{res.stdout}\n{res.stderr}"

        # Parse test outcomes
        passed, failed, skipped, errors = self._parse_test_output(combined_output, framework)

        total = passed + failed + skipped
        if total == 0 and res.exit_code == 0:
            total = 1
            passed = 1

        return TestExecutionResult(
            framework=framework,
            total_tests=total,
            passed_tests=passed,
            failed_tests=failed,
            skipped_tests=skipped,
            failures=errors,
            duration_ms=res.execution_time_ms,
            raw_output=combined_output,
        )

    def _parse_test_output(
        self, output: str, framework: str
    ) -> Tuple[int, int, int, List[DiagnosticError]]:
        passed = 0
        failed = 0
        skipped = 0
        errors: List[DiagnosticError] = []

        # Pytest parser
        # Example: "= 5 passed, 1 failed, 2 skipped in 0.42s ="
        pytest_match = re.search(
            r"=+ (?:(\d+) passed,?)?\s*(?:(\d+) failed,?)?\s*(?:(\d+) skipped,?)?", output
        )
        if pytest_match:
            p = pytest_match.group(1)
            f = pytest_match.group(2)
            s = pytest_match.group(3)
            if p:
                passed = int(p)
            if f:
                failed = int(f)
            if s:
                skipped = int(s)

        # Vitest / Jest parser
        # Example: "Tests:  2 failed, 10 passed, 12 total"
        jest_match = re.search(
            r"Tests:\s*(?:(\d+) failed,)?\s*(?:(\d+) passed,)?\s*(\d+) total", output
        )
        if jest_match:
            f = jest_match.group(1)
            p = jest_match.group(2)
            if f:
                failed = int(f)
            if p:
                passed = int(p)

        # Cargo test parser
        # Example: "test result: FAILED. 8 passed; 1 failed; 0 ignored"
        cargo_match = re.search(
            r"test result: \w+\. (\d+) passed; (\d+) failed; (\d+) ignored", output
        )
        if cargo_match:
            passed = int(cargo_match.group(1))
            failed = int(cargo_match.group(2))
            skipped = int(cargo_match.group(3))

        # Check for FAILED test markers
        if failed > 0 or "FAILED" in output or "FAIL" in output:
            for line in output.splitlines():
                if "FAILED " in line or "FAIL " in line or "Error: " in line:
                    errors.append(
                        DiagnosticError(
                            error_type="TestFailure",
                            message=line.strip(),
                            raw_traceback=line.strip(),
                        )
                    )
                    if len(errors) >= 10:
                        break

        return passed, failed, skipped, errors
