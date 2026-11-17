"""
Tests for OMNIFORGE Autonomous Debugging and Repair Engine.
Verifies detection across 10 categories, stack parsing, root cause analysis,
patch synthesis, regression testing, rollback, anti-infinite loop bounds, and approval gating.
"""

import os
import shutil
import tempfile
import pytest

from omniforge_engine.repair import (
    AutonomousErrorDetector,
    AutonomousRepairEngine,
    CandidatePatch,
    ErrorCategory,
    PatchSynthesizer,
    RepairSessionStatus,
    RootCauseDiagnostician,
    RootCauseHypothesis,
)
from omniforge_engine.repair.types import AttemptOutcome


@pytest.fixture
def temp_workspace():
    tmp = tempfile.mkdtemp(prefix="omniforge_repair_test_")
    yield tmp
    shutil.rmtree(tmp, ignore_errors=True)


def test_error_detector_classifies_all_10_categories():
    detector = AutonomousErrorDetector()

    # 1. Syntax error
    e1 = detector.detect('File "src/main.py", line 12\n    def broken(\n               ^\nSyntaxError: invalid syntax')
    assert e1 is not None
    assert e1.category == ErrorCategory.SYNTAX_ERROR

    # 2. Runtime exception
    e2 = detector.detect('File "app/service.py", line 45, in process\n    res = data["missing_key"]\nKeyError: \'missing_key\'')
    assert e2 is not None
    assert e2.category == ErrorCategory.RUNTIME_EXCEPTION

    # 3. Dependency conflict
    e3 = detector.detect('npm ERR! code ERESOLVE\nnpm ERR! Could not resolve dependency:\nnpm ERR! peer react@"^18.0.0" from react-dom')
    assert e3 is not None
    assert e3.category == ErrorCategory.DEPENDENCY_CONFLICT

    # 4. Type error
    e4 = detector.detect("src/models.ts(32,5): error TS2322: Type 'string' is not assignable to type 'number'.")
    assert e4 is not None
    assert e4.category == ErrorCategory.TYPE_ERROR

    # 5. Build failure
    e5 = detector.detect("[vite] Internal server error: Failed to resolve import 'nonexistent' from 'src/App.tsx'")
    assert e5 is not None
    assert e5.category == ErrorCategory.BUILD_FAILURE

    # 6. Database error
    e6 = detector.detect("sqlite3.OperationalError: no such table: users_account")
    assert e6 is not None
    assert e6.category == ErrorCategory.DATABASE_ERROR

    # 7. API error
    e7 = detector.detect("AxiosError: Request failed with status code 500\nconnect ECONNREFUSED 127.0.0.1:8080")
    assert e7 is not None
    assert e7.category == ErrorCategory.API_ERROR

    # 8. Configuration error
    e8 = detector.detect("json.decoder.JSONDecodeError: Expecting property name enclosed in double quotes: line 4 column 1")
    assert e8 is not None
    assert e8.category == ErrorCategory.CONFIGURATION_ERROR

    # 9. Frontend rendering error
    e9 = detector.detect("Error: Hydration failed because the initial UI does not match what was rendered on the server.")
    assert e9 is not None
    assert e9.category == ErrorCategory.FRONTEND_RENDERING_ERROR

    # 10. Test failure
    e10 = detector.detect("FAILED tests/test_calc.py::test_division - ZeroDivisionError: division by zero")
    assert e10 is not None
    assert e10.category == ErrorCategory.TEST_FAILURE


def test_stack_frame_and_source_file_extraction():
    detector = AutonomousErrorDetector()
    trace = """
Traceback (most recent call last):
  File "C:/Python310/lib/site-packages/flask/app.py", line 1500, in wsgi_app
    response = self.handle_exception(e)
  File "d:/project/src/auth/jwt.py", line 88, in verify_token
    payload = decode(token, key)
  File "d:/project/src/controllers/login.py", line 42, in authenticate
    user = verify_token(raw_jwt)
TypeError: verify_token() missing 1 required positional argument: 'key'
"""
    error = detector.detect(trace)
    assert error is not None
    assert error.category == ErrorCategory.RUNTIME_EXCEPTION
    # Flask in site-packages should be filtered from affected user files
    assert "d:/project/src/auth/jwt.py" in error.affected_files or "d:/project/src/controllers/login.py" in error.affected_files
    assert not any("site-packages" in f for f in error.affected_files)


def test_root_cause_diagnostician_hypotheses_and_risk_scoring():
    diagnostician = RootCauseDiagnostician()

    # Normal syntax error -> low risk, no approval required
    err_syntax = AutonomousErrorDetector().detect('File "app.py", line 5\n    return x +\n             ^\nSyntaxError: invalid syntax')
    hyps_syntax = diagnostician.diagnose(err_syntax)
    assert len(hyps_syntax) > 0
    assert hyps_syntax[0].confidence_score >= 0.8
    assert hyps_syntax[0].requires_user_approval is False

    # Database schema error -> high risk, mandatory approval required
    err_db = AutonomousErrorDetector().detect("sqlite3.OperationalError: no such table: user_profiles")
    hyps_db = diagnostician.diagnose(err_db)
    assert len(hyps_db) > 0
    assert hyps_db[0].risk_level == "high"
    assert hyps_db[0].requires_user_approval is True


def test_patch_synthesizer_unified_diff_and_syntax_validation():
    synthesizer = PatchSynthesizer()
    hyp = RootCauseHypothesis(
        hypothesis_id="hyp-1",
        category=ErrorCategory.SYNTAX_ERROR,
        summary="Fix missing colon",
        detailed_analysis="Add missing colon to if statement",
        confidence_score=0.9,
    )

    original = "def check(x):\n    if x > 0\n        return True\n"
    valid_fix = "def check(x):\n    if x > 0:\n        return True\n"
    invalid_fix = "def check(x):\n    if x > 0:::\n        return True\n"

    # Create patch
    patch = synthesizer.create_patch(
        hypothesis=hyp,
        file_path="src/check.py",
        original_content=original,
        replacement_content=valid_fix,
        rationale="Added missing colon",
    )
    assert "+    if x > 0:" in patch.unified_diff
    assert "-    if x > 0" in patch.unified_diff

    # Verify syntax check
    is_valid, err = synthesizer.verify_syntax("src/check.py", valid_fix)
    assert is_valid is True
    assert err is None

    is_valid_inv, err_inv = synthesizer.verify_syntax("src/check.py", invalid_fix)
    assert is_valid_inv is False
    assert err_inv is not None


def test_full_10_step_autonomous_repair_workflow_success(temp_workspace):
    # Setup buggy file
    math_file = os.path.join(temp_workspace, "math_utils.py")
    with open(math_file, "w", encoding="utf-8") as f:
        f.write("def safe_divide(a, b):\n    return a / b  # Bug: crashes if b == 0\n")

    # Initial execution fails
    bug_logs = 'File "math_utils.py", line 2, in safe_divide\n    return a / b\nZeroDivisionError: division by zero'

    engine = AutonomousRepairEngine(workspace_root=temp_workspace, max_attempts=3)

    # 1. Detect & create session
    session = engine.create_session(raw_logs=bug_logs)
    assert session is not None
    assert session.error.category == ErrorCategory.RUNTIME_EXCEPTION

    # 2. Diagnose
    engine.diagnose_session(session)
    assert len(session.hypotheses) > 0

    # 3. Candidate patch generator
    def patch_gen(hyp, file_path):
        return CandidatePatch(
            patch_id="patch-fix-zero-div",
            hypothesis_id=hyp.hypothesis_id,
            file_path="math_utils.py",
            original_content="def safe_divide(a, b):\n    return a / b  # Bug: crashes if b == 0\n",
            patched_content="def safe_divide(a, b):\n    if b == 0:\n        return 0.0\n    return a / b\n",
            unified_diff="+    if b == 0:\n+        return 0.0",
            rationale="Added defensive zero divisor check",
            risk_level="low",
            requires_user_approval=False,
        )

    # Mock test runner that checks if safe_divide(10, 0) works
    def regression_tester():
        with open(math_file, "r", encoding="utf-8") as f:
            content = f.read()
        if "if b == 0:" in content:
            return True, "1 passed in 0.01s"
        return False, "ZeroDivisionError"

    # 4. Execute repair loop
    result_session = engine.execute_repair_loop(
        session=session,
        candidate_patch_generator=patch_gen,
        custom_test_runner=regression_tester,
    )

    assert result_session.status == RepairSessionStatus.RESOLVED
    assert result_session.current_attempt == 1
    assert result_session.attempts[0].outcome == AttemptOutcome.ACCEPTED
    assert result_session.final_patch_applied is not None

    # Check file content on disk was actually updated
    with open(math_file, "r", encoding="utf-8") as f:
        updated = f.read()
    assert "if b == 0:" in updated


def test_automatic_rollback_on_regression_failure(temp_workspace):
    calc_file = os.path.join(temp_workspace, "calc.py")
    original_code = "def compute(x):\n    return x * 2\n"
    with open(calc_file, "w", encoding="utf-8") as f:
        f.write(original_code)

    bug_logs = 'File "calc.py", line 2, in compute\nTypeError: unsupported operand type'

    engine = AutonomousRepairEngine(workspace_root=temp_workspace, max_attempts=2, auto_rollback_on_failure=True)
    session = engine.create_session(raw_logs=bug_logs)

    # Patch that fails regression tests
    def broken_patch_gen(hyp, file_path):
        return CandidatePatch(
            patch_id="broken-patch-1",
            hypothesis_id=hyp.hypothesis_id,
            file_path="calc.py",
            original_content=original_code,
            patched_content="def compute(x):\n    return x * 9999\n",  # Breaks test
            unified_diff="+ return x * 9999",
            rationale="Faulty fix",
            risk_level="low",
            requires_user_approval=False,
        )

    # Regression runner fails
    def failing_regression_tester():
        return False, "AssertionError: compute(2) != 4"

    result_session = engine.execute_repair_loop(
        session=session,
        candidate_patch_generator=broken_patch_gen,
        custom_test_runner=failing_regression_tester,
    )

    # After exceeding max attempts with failure, rollback restored original file
    assert result_session.status == RepairSessionStatus.MAX_ATTEMPTS_EXCEEDED
    with open(calc_file, "r", encoding="utf-8") as f:
        restored = f.read()
    assert restored == original_code


def test_infinite_repair_loop_prevention_max_attempts(temp_workspace):
    dummy_file = os.path.join(temp_workspace, "dummy.py")
    with open(dummy_file, "w", encoding="utf-8") as f:
        f.write("val = 1\n")

    logs = 'File "dummy.py", line 1\nRuntimeError: test'
    engine = AutonomousRepairEngine(workspace_root=temp_workspace, max_attempts=3)
    session = engine.create_session(raw_logs=logs, custom_max_attempts=3)

    attempt_counter = [0]

    def unique_failing_patch_gen(hyp, file_path):
        attempt_counter[0] += 1
        return CandidatePatch(
            patch_id=f"patch-{attempt_counter[0]}",
            hypothesis_id=hyp.hypothesis_id,
            file_path="dummy.py",
            original_content="val = 1\n",
            patched_content=f"val = {attempt_counter[0]}\n",
            unified_diff=f"+ val = {attempt_counter[0]}",
            rationale=f"Attempt {attempt_counter[0]}",
            risk_level="low",
            requires_user_approval=False,
        )

    result_session = engine.execute_repair_loop(
        session=session,
        candidate_patch_generator=unique_failing_patch_gen,
        custom_test_runner=lambda: (False, "Test failed"),
    )

    # Halted at exactly 3 attempts
    assert result_session.current_attempt == 3
    assert len(result_session.attempts) == 3
    assert result_session.status == RepairSessionStatus.MAX_ATTEMPTS_EXCEEDED


def test_user_approval_gated_execution(temp_workspace):
    schema_file = os.path.join(temp_workspace, "schema.sql")
    with open(schema_file, "w", encoding="utf-8") as f:
        f.write("CREATE TABLE users (id INT);\n")

    db_logs = "sqlite3.OperationalError: no such table: users"
    engine = AutonomousRepairEngine(workspace_root=temp_workspace, max_attempts=2)
    session = engine.create_session(raw_logs=db_logs)

    # Patch flagged with high risk / requires_user_approval
    def high_risk_patch_gen(hyp, file_path):
        return CandidatePatch(
            patch_id="patch-migration-1",
            hypothesis_id=hyp.hypothesis_id,
            file_path="schema.sql",
            original_content="CREATE TABLE users (id INT);\n",
            patched_content="CREATE TABLE users (id INT PRIMARY KEY, email TEXT);\n",
            unified_diff="+ email TEXT",
            rationale="Modify table schema",
            risk_level="high",
            requires_user_approval=True,  # Approval gate!
        )

    # Initial loop pauses at approval gate
    session = engine.execute_repair_loop(
        session=session,
        candidate_patch_generator=high_risk_patch_gen,
        require_approval_gate=True,
    )

    assert session.status == RepairSessionStatus.AWAITING_APPROVAL
    assert len(session.attempts) == 1
    assert session.attempts[0].outcome == AttemptOutcome.AWAITING_APPROVAL

    # Now user approves the change
    resolved_session = engine.approve_and_continue(
        session_id=session.session_id,
        custom_test_runner=lambda: (True, "Migration verified"),
    )

    assert resolved_session.status == RepairSessionStatus.RESOLVED
    assert resolved_session.attempts[0].outcome == AttemptOutcome.ACCEPTED
    with open(schema_file, "r", encoding="utf-8") as f:
        final_sql = f.read()
    assert "email TEXT" in final_sql
