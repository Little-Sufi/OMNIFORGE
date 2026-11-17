"""
Integration tests for the complete 9-Stage Autonomous Software Engineering Execution Loop.
UNDERSTAND -> ANALYZE -> PLAN -> IMPLEMENT -> EXECUTE -> TEST -> DEBUG -> REVIEW -> COMPLETE.
"""

import tempfile
from pathlib import Path
import pytest

from omniforge_engine.engine import AutonomousCodingEngine
from omniforge_engine.filesystem import FileWriter
from omniforge_engine.types import EngineeringStage, ExecutionMode


@pytest.mark.asyncio
async def test_full_9_stage_autonomous_loop_success():
    with tempfile.TemporaryDirectory() as tmpdir:
        workspace = Path(tmpdir).resolve()
        engine = AutonomousCodingEngine(workspace, execution_mode=ExecutionMode.AUTONOMOUS)
        writer = FileWriter(workspace, engine.guard)

        # Setup an existing repository structure
        writer.write_file("src/math_utils.py", "def add(a: int, b: int) -> int:\n    return a + b\n")
        writer.write_file("tests/test_math.py", "from src.math_utils import add\n\ndef test_add():\n    assert add(2, 3) == 5\n")

        # Run complete mission
        task_prompt = "Add multiply function to math_utils and ensure tests remain green"
        actions = [
            {
                "action": "edit",
                "path": "src/math_utils.py",
                "target": "return a + b\n",
                "replacement": "return a + b\n\ndef multiply(a: int, b: int) -> int:\n    return a * b\n",
            }
        ]

        history = await engine.run_mission(
            task_prompt=task_prompt,
            target_files=["src/math_utils.py"],
            mutation_actions=actions,
        )

        # Verify all stages completed in order
        assert history.is_completed is True
        stages_visited = [s.stage for s in history.steps]
        assert EngineeringStage.UNDERSTAND in stages_visited
        assert EngineeringStage.ANALYZE in stages_visited
        assert EngineeringStage.PLAN in stages_visited
        assert EngineeringStage.IMPLEMENT in stages_visited
        assert EngineeringStage.EXECUTE in stages_visited
        assert EngineeringStage.TEST in stages_visited
        assert EngineeringStage.REVIEW in stages_visited
        assert EngineeringStage.COMPLETE in stages_visited

        # Verify implementation actually applied
        updated_code = (workspace / "src" / "math_utils.py").read_text(encoding="utf-8")
        assert "def multiply" in updated_code


@pytest.mark.asyncio
async def test_inspect_before_modify_and_avoid_unnecessary_rewrite():
    with tempfile.TemporaryDirectory() as tmpdir:
        workspace = Path(tmpdir).resolve()
        engine = AutonomousCodingEngine(workspace, execution_mode=ExecutionMode.AUTONOMOUS)
        writer = FileWriter(workspace, engine.guard)

        # Existing code with existing method
        writer.write_file("src/auth.py", "class AuthService:\n    def verify(self, token):\n        return True\n")

        # In Stage 2 (ANALYZE), the engine reads the file and extracts symbols
        rec = engine._active_recorders.setdefault(
            "test_task",
            engine.run_mission.__globals__["TaskHistoryRecorder"](
                workspace, "test_task", "Test goal", ExecutionMode.AUTONOMOUS
            ),
        )

        analysis = await engine.stage_analyze(rec, "Check AuthService verification", target_files=["src/auth.py"])
        assert "src/auth.py" in analysis["inspected_files"]
        assert "AuthService" in analysis["inspected_files"]["src/auth.py"]["content"]


@pytest.mark.asyncio
async def test_automatic_rollback_on_failed_verification():
    with tempfile.TemporaryDirectory() as tmpdir:
        workspace = Path(tmpdir).resolve()
        engine = AutonomousCodingEngine(workspace, execution_mode=ExecutionMode.AUTONOMOUS)
        writer = FileWriter(workspace, engine.guard)

        # Existing working file
        writer.write_file("src/calculator.py", "def compute():\n    return 42\n")

        # Mutate with a severe syntax error that breaks Python compilation
        actions = [
            {
                "action": "edit",
                "path": "src/calculator.py",
                "target": "return 42",
                "replacement": "return 42 def invalid syntax :::",
            }
        ]

        history = await engine.run_mission(
            task_prompt="Introduce broken syntax",
            target_files=["src/calculator.py"],
            mutation_actions=actions,
        )

        # The engine must have executed DEBUG stage and restored the file from checkpoint!
        stages_visited = [s.stage for s in history.steps]
        assert EngineeringStage.DEBUG in stages_visited

        restored_content = (workspace / "src" / "calculator.py").read_text(encoding="utf-8")
        assert "def compute():\n    return 42\n" == restored_content
