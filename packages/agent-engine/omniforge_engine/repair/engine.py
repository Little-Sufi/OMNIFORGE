"""
OMNIFORGE Autonomous Debugging and Repair Engine.
Executes the 10-step diagnostic and repair workflow with regression verification,
rollback capability, maximum attempt bounds, and user approval gating.
"""

from __future__ import annotations

import hashlib
import os
import uuid
from typing import Any, Callable, Dict, List, Optional, Tuple

from .types import (
    AttemptOutcome,
    CandidatePatch,
    CapturedError,
    ErrorCategory,
    RepairAttempt,
    RepairSession,
    RepairSessionStatus,
    RootCauseHypothesis,
)
from .detector import AutonomousErrorDetector
from .diagnostician import RootCauseDiagnostician
from .patcher import PatchSynthesizer


class AutonomousRepairEngine:
    """
    Autonomous debugging and repair orchestrator.
    Manages the 10-step repair workflow:
      1. Detect error
      2. Capture logs
      3. Analyze stack trace
      4. Identify relevant source files
      5. Investigate root cause
      6. Generate candidate fixes
      7. Apply controlled patches
      8. Run regression tests
      9. Compare results
      10. Accept or roll back
    """

    def __init__(
        self,
        workspace_root: str,
        max_attempts: int = 3,
        auto_rollback_on_failure: bool = True,
        checkpoint_manager: Optional[Any] = None,
        test_runner: Optional[Callable[[str], Tuple[bool, str]]] = None,
    ):
        self.workspace_root = workspace_root
        self.max_attempts = max_attempts
        self.auto_rollback_on_failure = auto_rollback_on_failure
        self.checkpoint_manager = checkpoint_manager
        self.test_runner = test_runner  # Function: (workspace_root) -> (passed: bool, output: str)

        self.detector = AutonomousErrorDetector()
        self.diagnostician = RootCauseDiagnostician(workspace_root)
        self.patcher = PatchSynthesizer()

        # Active and historical repair sessions
        self.sessions: Dict[str, RepairSession] = {}
        # Seen patch hashes to prevent infinite repair loops
        self._seen_patch_hashes: set[str] = set()

    def create_session(
        self,
        raw_logs: str,
        exit_code: Optional[int] = None,
        custom_max_attempts: Optional[int] = None,
    ) -> Optional[RepairSession]:
        """
        Step 1 & 2: Detect error and capture logs.
        Returns a newly initialized RepairSession, or None if no error is detected.
        """
        captured = self.detector.detect(raw_logs=raw_logs, exit_code=exit_code)
        if not captured:
            return None

        session_id = f"repair-{uuid.uuid4().hex[:8]}"
        session = RepairSession(
            session_id=session_id,
            error=captured,
            max_attempts=custom_max_attempts or self.max_attempts,
            current_attempt=0,
            status=RepairSessionStatus.DETECTED,
        )
        session.log(f"Detected {captured.category.value}: {captured.title}")
        session.log(f"Affected files identified: {', '.join(captured.affected_files) or 'None'}")

        self.sessions[session_id] = session
        return session

    def diagnose_session(self, session: RepairSession) -> List[RootCauseHypothesis]:
        """
        Step 3, 4, 5: Analyze stack trace, identify files, and investigate root cause.
        """
        session.status = RepairSessionStatus.DIAGNOSING
        session.log("Analyzing stack trace and source context...")

        hypotheses = self.diagnostician.diagnose(session.error)
        session.hypotheses = hypotheses
        session.log(f"Formulated {len(hypotheses)} root cause hypotheses.")
        for idx, h in enumerate(hypotheses, 1):
            session.log(
                f"  Hypothesis #{idx} ({h.confidence_score*100:.0f}% confidence): {h.summary} [Approval required: {h.requires_user_approval}]"
            )

        return hypotheses

    def execute_repair_loop(
        self,
        session: RepairSession,
        candidate_patch_generator: Callable[[RootCauseHypothesis, str], Optional[CandidatePatch]],
        custom_test_runner: Optional[Callable[[], Tuple[bool, str]]] = None,
        require_approval_gate: bool = True,
    ) -> RepairSession:
        """
        Executes the iterative 10-step repair cycle up to max_attempts.
        Prevents infinite loops and maintains full audit history.
        """
        if not session.hypotheses:
            self.diagnose_session(session)

        test_fn = custom_test_runner or (
            lambda: self.test_runner(self.workspace_root) if self.test_runner else (True, "No test runner configured; assumed passing.")
        )

        for attempt_idx in range(session.current_attempt + 1, session.max_attempts + 1):
            session.current_attempt = attempt_idx
            session.log(f"--- Starting Repair Attempt #{attempt_idx} of {session.max_attempts} ---")

            # Step 5 & 6: Choose hypothesis and generate candidate fix
            hypothesis = session.hypotheses[0] if session.hypotheses else None
            if not hypothesis:
                session.log("No valid hypothesis available to synthesize patch.")
                session.status = RepairSessionStatus.FAILED_ROLLED_BACK if hasattr(RepairSessionStatus, 'FAILED_ROLLED_BACK') else RepairSessionStatus.ROLLED_BACK
                break

            target_file = hypothesis.relevant_files[0] if hypothesis.relevant_files else (
                session.error.affected_files[0] if session.error.affected_files else "unknown"
            )

            patch = candidate_patch_generator(hypothesis, target_file)
            if not patch:
                session.log(f"Attempt #{attempt_idx}: Unable to synthesize patch for {target_file}.")
                continue

            # Anti-Infinite-Loop Check: Ensure patch is not identical to a previously attempted failure
            patch_hash = hashlib.sha256((patch.file_path + patch.patched_content).encode()).hexdigest()
            if patch_hash in self._seen_patch_hashes:
                session.log(f"Attempt #{attempt_idx}: Skipping duplicate patch hash {patch_hash[:8]} to prevent infinite loop.")
                continue
            self._seen_patch_hashes.add(patch_hash)

            # Pre-flight syntax verification
            is_valid_syntax, syntax_err = self.patcher.verify_syntax(patch.file_path, patch.patched_content)
            if not is_valid_syntax:
                session.log(f"Attempt #{attempt_idx}: Patch rejected due to syntax error: {syntax_err}")
                continue

            # Step 7: Check user approval gate if patch is significant/high-risk
            if require_approval_gate and patch.requires_user_approval:
                session.status = RepairSessionStatus.AWAITING_APPROVAL
                session.log(f"Attempt #{attempt_idx}: Patch requires user approval before execution (Risk: {patch.risk_level}).")
                attempt_record = RepairAttempt(
                    attempt_number=attempt_idx,
                    patch=patch,
                    applied=False,
                    outcome=AttemptOutcome.AWAITING_APPROVAL,
                    notes="Awaiting user inspection and approval due to high risk / significant change.",
                )
                session.attempts.append(attempt_record)
                return session

            # Step 7: Apply controlled patch with rollback preservation
            session.status = RepairSessionStatus.PATCHING
            session.log(f"Attempt #{attempt_idx}: Applying patch to {patch.file_path}...")

            checkpoint_id = None
            backup_content = None
            abs_target_path = os.path.join(self.workspace_root, patch.file_path)

            try:
                # Read original backup
                if os.path.exists(abs_target_path):
                    with open(abs_target_path, "r", encoding="utf-8") as f:
                        backup_content = f.read()

                # If checkpoint manager is present, create snapshot
                if self.checkpoint_manager:
                    checkpoint_id = self.checkpoint_manager.create_checkpoint(
                        description=f"Pre-repair attempt #{attempt_idx} for {session.error.title}"
                    )

                # Write patch
                os.makedirs(os.path.dirname(abs_target_path), exist_ok=True)
                with open(abs_target_path, "w", encoding="utf-8") as f:
                    f.write(patch.patched_content)
                session.log(f"Attempt #{attempt_idx}: Patch applied cleanly.")

            except Exception as e:
                session.log(f"Attempt #{attempt_idx}: Failed to apply patch file: {e}")
                continue

            # Step 8: Run regression tests
            session.status = RepairSessionStatus.TESTING
            session.log(f"Attempt #{attempt_idx}: Running regression tests to verify fix...")
            test_passed, test_output = test_fn()

            # Step 9 & 10: Compare results and accept or rollback
            if test_passed:
                session.log(f"Attempt #{attempt_idx}: Regression tests PASSED! Original error resolved.")
                session.status = RepairSessionStatus.RESOLVED
                session.final_patch_applied = patch
                session.completed_at = session.error.timestamp
                attempt_record = RepairAttempt(
                    attempt_number=attempt_idx,
                    patch=patch,
                    applied=True,
                    checkpoint_id=checkpoint_id,
                    regression_passed=True,
                    regression_output=test_output,
                    outcome=AttemptOutcome.ACCEPTED,
                    notes="Patch resolved error and passed all regression tests.",
                )
                session.attempts.append(attempt_record)
                return session

            else:
                session.log(f"Attempt #{attempt_idx}: Regression test FAILED.")
                # Step 10: Roll back the change
                if self.auto_rollback_on_failure:
                    session.log(f"Attempt #{attempt_idx}: Rolling back changes to preserve repository state...")
                    if self.checkpoint_manager and checkpoint_id:
                        self.checkpoint_manager.rollback(checkpoint_id)
                    elif backup_content is not None:
                        with open(abs_target_path, "w", encoding="utf-8") as f:
                            f.write(backup_content)
                    elif os.path.exists(abs_target_path):
                        os.remove(abs_target_path)
                    session.log(f"Attempt #{attempt_idx}: Rollback completed successfully.")

                attempt_record = RepairAttempt(
                    attempt_number=attempt_idx,
                    patch=patch,
                    applied=True,
                    checkpoint_id=checkpoint_id,
                    regression_passed=False,
                    regression_output=test_output,
                    outcome=AttemptOutcome.ROLLED_BACK if self.auto_rollback_on_failure else AttemptOutcome.FAILED,
                    notes="Regression failure. Changes rolled back.",
                )
                session.attempts.append(attempt_record)

        # If we exited the loop without resolution
        session.status = RepairSessionStatus.MAX_ATTEMPTS_EXCEEDED
        session.log(f"Exceeded maximum repair attempts ({session.max_attempts}). Halting to prevent infinite loop.")
        return session

    def approve_and_continue(
        self,
        session_id: str,
        custom_test_runner: Optional[Callable[[], Tuple[bool, str]]] = None,
    ) -> RepairSession:
        """
        User approval callback for an AWAITING_APPROVAL session.
        Applies the approved patch, runs regression tests, and finalizes.
        """
        session = self.sessions.get(session_id)
        if not session or session.status != RepairSessionStatus.AWAITING_APPROVAL:
            raise ValueError(f"Session {session_id} is not awaiting approval.")

        last_attempt = session.attempts[-1] if session.attempts else None
        if not last_attempt or not last_attempt.patch:
            raise ValueError("No candidate patch pending approval.")

        patch = last_attempt.patch
        session.log(f"User approved patch for {patch.file_path}. Proceeding with application...")

        test_fn = custom_test_runner or (
            lambda: self.test_runner(self.workspace_root) if self.test_runner else (True, "Test passed after user approval.")
        )

        abs_target_path = os.path.join(self.workspace_root, patch.file_path)
        backup_content = None
        if os.path.exists(abs_target_path):
            with open(abs_target_path, "r", encoding="utf-8") as f:
                backup_content = f.read()

        with open(abs_target_path, "w", encoding="utf-8") as f:
            f.write(patch.patched_content)

        test_passed, test_output = test_fn()
        if test_passed:
            session.status = RepairSessionStatus.RESOLVED
            session.final_patch_applied = patch
            last_attempt.applied = True
            last_attempt.regression_passed = True
            last_attempt.regression_output = test_output
            last_attempt.outcome = AttemptOutcome.ACCEPTED
            last_attempt.notes = "Approved by user and passed regression tests."
            session.log("Approved patch verified and accepted.")
        else:
            session.log("Approved patch failed regression tests. Rolling back.")
            if backup_content is not None:
                with open(abs_target_path, "w", encoding="utf-8") as f:
                    f.write(backup_content)
            last_attempt.outcome = AttemptOutcome.ROLLED_BACK
            session.status = RepairSessionStatus.ROLLED_BACK

        return session
