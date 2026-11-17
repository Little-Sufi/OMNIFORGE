"""
OMNIFORGE Autonomous Coding Engine - Persistent Task History and Step Logging.
"""

from __future__ import annotations

import json
import time
from pathlib import Path
from typing import Dict, List, Optional
from ..types import (
    EngineStepRecord,
    EngineeringStage,
    ExecutionMode,
    ImplementationPlan,
    TaskHistory,
)


class TaskHistoryRecorder:
    """
    Maintains persistent audit logs for autonomous engineering tasks.
    """

    def __init__(self, workspace_root: Path | str, task_id: str, prompt: str, mode: ExecutionMode):
        self.workspace_root = Path(workspace_root).resolve()
        self.history_dir = self.workspace_root / ".omniforge" / "history"
        self.task_history = TaskHistory(
            task_id=task_id,
            task_prompt=prompt,
            execution_mode=mode,
            current_stage=EngineeringStage.UNDERSTAND,
        )

    def record_step(
        self,
        stage: EngineeringStage,
        action: str,
        observations: str,
        tools: Optional[List[str]] = None,
        diff: Optional[str] = None,
        tokens: int = 0,
        error: Optional[str] = None,
    ) -> EngineStepRecord:
        """
        Records a step in the execution history and updates task state.
        """
        step_idx = len(self.task_history.steps) + 1
        record = EngineStepRecord(
            step_index=step_idx,
            stage=stage,
            action_description=action,
            tools_invoked=tools or [],
            observations=observations,
            diff_produced=diff,
            tokens_consumed=tokens,
            timestamp=time.time(),
            error=error,
        )
        self.task_history.steps.append(record)
        self.task_history.current_stage = stage
        self.task_history.total_tokens += tokens

        self._persist()
        return record

    def set_plan(self, plan: ImplementationPlan) -> None:
        self.task_history.plan = plan
        self._persist()

    def add_checkpoint(self, checkpoint_id: str) -> None:
        self.task_history.checkpoints.append(checkpoint_id)
        self._persist()

    def mark_completed(self, summary: str) -> None:
        self.task_history.is_completed = True
        self.task_history.final_summary = summary
        self.task_history.current_stage = EngineeringStage.COMPLETE
        self._persist()

    def mark_cancelled(self, reason: str = "User requested cancellation") -> None:
        self.task_history.is_cancelled = True
        self.task_history.final_summary = f"Cancelled: {reason}"
        self._persist()

    def _persist(self) -> None:
        """Saves current state to JSON on disk."""
        try:
            self.history_dir.mkdir(parents=True, exist_ok=True)
            task_file = self.history_dir / f"{self.task_history.task_id}.json"
            with open(task_file, "w", encoding="utf-8") as f:
                json.dump(self.task_history.model_dump(), f, indent=2)
        except Exception:
            pass
