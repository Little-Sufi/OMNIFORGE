"""
OMNIFORGE Root Cause Diagnostician.
Investigates captured error logs, stack traces, and relevant source code to hypothesize root causes.
"""

from __future__ import annotations

import os
import uuid
from typing import Dict, List, Optional
from .types import CapturedError, ErrorCategory, RootCauseHypothesis, StackFrame


class RootCauseDiagnostician:
    """
    Analyzes error context, reads target source snippets, and formulates ranked hypotheses
    with risk levels and user approval requirements.
    """

    def __init__(self, workspace_root: Optional[str] = None):
        self.workspace_root = workspace_root

    def diagnose(self, error: CapturedError, file_contents: Optional[Dict[str, str]] = None) -> List[RootCauseHypothesis]:
        """
        Synthesizes ranked root cause hypotheses based on error category, message, and code context.
        """
        hypotheses: List[RootCauseHypothesis] = []
        file_contents = file_contents or {}

        primary_file = error.affected_files[0] if error.affected_files else "unknown"
        user_frames = [f for f in error.stack_trace if f.is_user_code]
        deepest_frame = user_frames[-1] if user_frames else (error.stack_trace[-1] if error.stack_trace else None)

        # 1. Category-specific root cause analysis
        if error.category == ErrorCategory.SYNTAX_ERROR:
            hypotheses.append(
                RootCauseHypothesis(
                    hypothesis_id=f"hyp-{uuid.uuid4().hex[:6]}",
                    category=error.category,
                    summary=f"Syntax/formatting error in {primary_file}",
                    detailed_analysis=(
                        f"Parser encountered unexpected token or missing delimiter: {error.message}. "
                        f"Location: {deepest_frame.file_path}:{deepest_frame.line_number}."
                        if deepest_frame
                        else f"Details: {error.message}"
                    ),
                    confidence_score=0.95,
                    relevant_files=[primary_file] if primary_file != "unknown" else [],
                    suggested_approach="Correct invalid syntax token, close unclosed brackets/quotes, or adjust indentation.",
                    risk_level="low",
                    requires_user_approval=False,
                )
            )

        elif error.category == ErrorCategory.RUNTIME_EXCEPTION:
            if "not defined" in error.message or "NameError" in error.raw_logs:
                hypotheses.append(
                    RootCauseHypothesis(
                        hypothesis_id=f"hyp-{uuid.uuid4().hex[:6]}",
                        category=error.category,
                        summary="Undefined symbol or missing import",
                        detailed_analysis=f"Referenced variable or function is not imported or declared in scope: {error.message}.",
                        confidence_score=0.90,
                        relevant_files=[primary_file] if primary_file != "unknown" else [],
                        suggested_approach="Add missing import statement or declare the variable before usage.",
                        risk_level="low",
                        requires_user_approval=False,
                    )
                )
            elif "cannot read properties of undefined" in error.message.lower() or "attributeerror" in error.raw_logs.lower() or "nonetype" in error.message.lower():
                hypotheses.append(
                    RootCauseHypothesis(
                        hypothesis_id=f"hyp-{uuid.uuid4().hex[:6]}",
                        category=error.category,
                        summary="Unchecked null/undefined object access",
                        detailed_analysis=f"Code attempted property access on a null/None value: {error.message}.",
                        confidence_score=0.88,
                        relevant_files=[primary_file] if primary_file != "unknown" else [],
                        suggested_approach="Add optional chaining (?.) or defensive null guards before dereferencing.",
                        risk_level="low",
                        requires_user_approval=False,
                    )
                )
            else:
                hypotheses.append(
                    RootCauseHypothesis(
                        hypothesis_id=f"hyp-{uuid.uuid4().hex[:6]}",
                        category=error.category,
                        summary=f"Runtime error in {primary_file}",
                        detailed_analysis=f"Exception raised during execution: {error.message}.",
                        confidence_score=0.75,
                        relevant_files=[primary_file] if primary_file != "unknown" else [],
                        suggested_approach="Inspect input parameters, add try/except guard, or fix boundary condition.",
                        risk_level="medium",
                        requires_user_approval=False,
                    )
                )

        elif error.category == ErrorCategory.DEPENDENCY_CONFLICT:
            is_high_risk = "peer" in error.message.lower() or "eresolve" in error.raw_logs.lower()
            hypotheses.append(
                RootCauseHypothesis(
                    hypothesis_id=f"hyp-{uuid.uuid4().hex[:6]}",
                    category=error.category,
                    summary="Missing or conflicting dependency package",
                    detailed_analysis=f"Dependency resolver failed or package is missing: {error.message}.",
                    confidence_score=0.92,
                    relevant_files=["package.json", "requirements.txt", "pyproject.toml"],
                    suggested_approach="Install missing package or align semantic version constraints in manifest.",
                    risk_level="high" if is_high_risk else "medium",
                    requires_user_approval=is_high_risk,
                )
            )

        elif error.category == ErrorCategory.TYPE_ERROR:
            hypotheses.append(
                RootCauseHypothesis(
                    hypothesis_id=f"hyp-{uuid.uuid4().hex[:6]}",
                    category=error.category,
                    summary=f"Type contract mismatch in {primary_file}",
                    detailed_analysis=f"Value passed does not satisfy interface or type constraint: {error.message}.",
                    confidence_score=0.85,
                    relevant_files=[primary_file] if primary_file != "unknown" else [],
                    suggested_approach="Cast type, update function signature, or supply required fields.",
                    risk_level="low",
                    requires_user_approval=False,
                )
            )

        elif error.category == ErrorCategory.DATABASE_ERROR:
            # Database alterations are inherently high risk and require approval
            hypotheses.append(
                RootCauseHypothesis(
                    hypothesis_id=f"hyp-{uuid.uuid4().hex[:6]}",
                    category=error.category,
                    summary="Database schema divergence or query error",
                    detailed_analysis=f"Database query or migration failure: {error.message}.",
                    confidence_score=0.85,
                    relevant_files=[primary_file] if primary_file != "unknown" else [],
                    suggested_approach="Run missing database migrations, fix column name, or add table creation step.",
                    risk_level="high",
                    requires_user_approval=True,  # Mandatory approval for database alterations
                )
            )

        elif error.category == ErrorCategory.CONFIGURATION_ERROR:
            is_env = any(term in error.message.lower() for term in ["key", "secret", "token", "password", "env"])
            hypotheses.append(
                RootCauseHypothesis(
                    hypothesis_id=f"hyp-{uuid.uuid4().hex[:6]}",
                    category=error.category,
                    summary="Invalid configuration or missing environment setting",
                    detailed_analysis=f"Application configuration could not be parsed or validated: {error.message}.",
                    confidence_score=0.88,
                    relevant_files=[primary_file] if primary_file != "unknown" else [".env.example", "config.json"],
                    suggested_approach="Supply default fallback value or correct json/yaml syntax.",
                    risk_level="high" if is_env else "medium",
                    requires_user_approval=is_env,
                )
            )

        elif error.category == ErrorCategory.FRONTEND_RENDERING_ERROR:
            hypotheses.append(
                RootCauseHypothesis(
                    hypothesis_id=f"hyp-{uuid.uuid4().hex[:6]}",
                    category=error.category,
                    summary="Client-side rendering or hydration crash",
                    detailed_analysis=f"Component threw error during render lifecycle: {error.message}.",
                    confidence_score=0.82,
                    relevant_files=[primary_file] if primary_file != "unknown" else [],
                    suggested_approach="Wrap with ErrorBoundary, ensure props are defined, or defer client-only access.",
                    risk_level="medium",
                    requires_user_approval=False,
                )
            )

        elif error.category == ErrorCategory.TEST_FAILURE:
            hypotheses.append(
                RootCauseHypothesis(
                    hypothesis_id=f"hyp-{uuid.uuid4().hex[:6]}",
                    category=error.category,
                    summary="Assertion failure in test suite",
                    detailed_analysis=f"Tested unit produced output that diverged from expectation: {error.message}.",
                    confidence_score=0.85,
                    relevant_files=[primary_file] if primary_file != "unknown" else [],
                    suggested_approach="Adjust implementation logic to satisfy test specification.",
                    risk_level="low",
                    requires_user_approval=False,
                )
            )

        else:  # BUILD_FAILURE, API_ERROR, or general
            hypotheses.append(
                RootCauseHypothesis(
                    hypothesis_id=f"hyp-{uuid.uuid4().hex[:6]}",
                    category=error.category,
                    summary=f"Build/Execution failure: {error.title}",
                    detailed_analysis=f"Process exited abnormally: {error.message}.",
                    confidence_score=0.70,
                    relevant_files=[primary_file] if primary_file != "unknown" else [],
                    suggested_approach="Address compiler warning/error or adjust build tool configuration.",
                    risk_level="medium",
                    requires_user_approval=False,
                )
            )

        return hypotheses
