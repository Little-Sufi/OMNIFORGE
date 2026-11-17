"""
OMNIFORGE Autonomous Coding Engine - Implementation Plan Synthesis and Validation.
"""

from __future__ import annotations

import time
import uuid
from typing import List, Optional
from ..types import ImplementationPlan, PlanStep


class PlanManager:
    """
    Manages structured implementation plans for software engineering missions.
    """

    @staticmethod
    def create_plan(
        task_goal: str,
        rationale: str,
        steps_data: List[dict],
        verification_strategy: str,
        files_affected: Optional[List[str]] = None,
    ) -> ImplementationPlan:
        """
        Creates and validates an ImplementationPlan.
        """
        plan_id = f"plan_{uuid.uuid4().hex[:10]}"
        steps: List[PlanStep] = []

        for idx, s in enumerate(steps_data, start=1):
            steps.append(
                PlanStep(
                    step_id=idx,
                    title=s.get("title", f"Step {idx}"),
                    description=s.get("description", ""),
                    files_to_inspect=s.get("files_to_inspect", []),
                    files_to_modify=s.get("files_to_modify", []),
                    verification_command=s.get("verification_command"),
                    is_completed=False,
                )
            )

        return ImplementationPlan(
            plan_id=plan_id,
            task_goal=task_goal,
            rationale=rationale,
            steps=steps,
            estimated_files_affected=files_affected or [],
            verification_strategy=verification_strategy,
            created_at=time.time(),
        )
