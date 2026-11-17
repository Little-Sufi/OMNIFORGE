"""
OMNIFORGE Patch Synthesizer.
Generates controlled, syntax-verified candidate patches with unified diffs and risk assessment.
"""

from __future__ import annotations

import ast
import difflib
import uuid
from typing import Optional, Tuple
from .types import CandidatePatch, RootCauseHypothesis


class PatchSynthesizer:
    """
    Creates candidate patches, generates unified diffs, verifies syntax, and evaluates patch safety.
    """

    def create_patch(
        self,
        hypothesis: RootCauseHypothesis,
        file_path: str,
        original_content: str,
        replacement_content: str,
        rationale: str,
        risk_level: Optional[str] = None,
        requires_user_approval: Optional[bool] = None,
    ) -> CandidatePatch:
        """
        Creates a CandidatePatch with unified diff and validation.
        """
        diff_lines = difflib.unified_diff(
            original_content.splitlines(keepends=True),
            replacement_content.splitlines(keepends=True),
            fromfile=f"a/{file_path}",
            tofile=f"b/{file_path}",
            lineterm="",
        )
        unified_diff = "".join(diff_lines)

        # Risk level determination
        actual_risk = risk_level or hypothesis.risk_level
        approval_needed = (
            requires_user_approval
            if requires_user_approval is not None
            else hypothesis.requires_user_approval
        )

        # High risk triggers if more than 60 lines changed or database/migration touched
        lines_changed = abs(len(replacement_content.splitlines()) - len(original_content.splitlines()))
        if lines_changed > 60 or "migration" in file_path.lower() or "schema" in file_path.lower():
            actual_risk = "high"
            approval_needed = True

        return CandidatePatch(
            patch_id=f"patch-{uuid.uuid4().hex[:6]}",
            hypothesis_id=hypothesis.hypothesis_id,
            file_path=file_path,
            original_content=original_content,
            patched_content=replacement_content,
            unified_diff=unified_diff,
            rationale=rationale,
            risk_level=actual_risk,
            requires_user_approval=approval_needed,
        )

    def verify_syntax(self, file_path: str, content: str) -> Tuple[bool, Optional[str]]:
        """
        Performs static pre-flight syntax check before applying patch.
        Returns (is_valid, error_message).
        """
        if file_path.endswith(".py"):
            try:
                ast.parse(content, filename=file_path)
                return True, None
            except SyntaxError as e:
                return False, f"Python SyntaxError in generated patch: {e.msg} at line {e.lineno}"

        if file_path.endswith(".json"):
            import json
            try:
                json.loads(content)
                return True, None
            except Exception as e:
                return False, f"JSON SyntaxError in generated patch: {str(e)}"

        return True, None
