from __future__ import annotations
import ipaddress
import re
import urllib.parse
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional, Tuple

from .types import (
    AssessmentMode,
    SecurityAssessmentProject,
    SecurityFinding,
    SecuritySeverity,
    SecurityToolInfo,
)
from .tool_detector import SecurityToolDetector, TOOL_CATALOG


class AssessmentStep(str):
    STEP_1_CREATION = "1. Assessment Creation"
    STEP_2_AUTHORIZATION = "2. Target Ownership & Authorization Declaration"
    STEP_3_SCOPE_DEFINITION = "3. Scope Definition & Validation"
    STEP_4_TOOL_SELECTION = "4. Tool Selection & Permission Review"
    STEP_5_PLANNING = "5. Assessment Planning"
    STEP_6_APPROVED_TESTING = "6. Approved Testing & Execution"
    STEP_7_EVIDENCE_COLLECTION = "7. Evidence Collection"
    STEP_8_VULN_CLASSIFICATION = "8. Vulnerability Classification"
    STEP_9_REMEDIATION = "9. Remediation Recommendations"
    STEP_10_REPORTING = "10. Report Generation"


class SecurityAssessmentWorkflow:
    """
    Manages the 10-step cybersecurity assessment workflow with strict
    target authorization gates, scope jailing, lab-only restrictions,
    and intrusive operation approvals.
    """

    RFC1918_NETWORKS = [
        ipaddress.ip_network("127.0.0.0/8"),
        ipaddress.ip_network("10.0.0.0/8"),
        ipaddress.ip_network("172.16.0.0/12"),
        ipaddress.ip_network("192.168.0.0/16"),
    ]

    def __init__(self, detector: Optional[SecurityToolDetector] = None):
        self.detector = detector or SecurityToolDetector()
        self.audit_log: List[Dict[str, Any]] = []

    def log_audit(self, project_id: str, action: str, details: Dict[str, Any]) -> None:
        entry = {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "project_id": project_id,
            "action": action,
            "details": details,
        }
        self.audit_log.append(entry)

    def validate_target_scope(
        self,
        target: str,
        mode: AssessmentMode,
        out_of_scope: Optional[str] = None
    ) -> Tuple[bool, str]:
        """
        Validates target against scope boundaries and lab restrictions.
        """
        if not target or not target.strip():
            return False, "Target scope cannot be empty."

        clean_target = target.strip()

        # Check out-of-scope exclusions
        if out_of_scope:
            exclusions = [e.strip() for e in out_of_scope.split(",") if e.strip()]
            for exc in exclusions:
                if exc in clean_target or clean_target in exc:
                    return False, f"Target '{clean_target}' is explicitly listed in Out-of-Scope exclusions: '{exc}'"

        # Check for Lab-Only mode constraints
        if mode == AssessmentMode.LAB_ONLY:
            # Must be localhost, 127.0.0.1, or RFC1918 private IP
            host = clean_target
            if "://" in host:
                parsed = urllib.parse.urlparse(host)
                host = parsed.hostname or host

            # Remove port if present
            if ":" in host:
                host = host.split(":")[0]

            if host in ("localhost", "127.0.0.1", "::1", "test.local", "lab.local"):
                return True, "Target verified within authorized local lab boundary."

            try:
                ip = ipaddress.ip_address(host)
                is_private = any(ip in net for net in self.RFC1918_NETWORKS)
                if not is_private:
                    return False, (
                        f"Target IP '{host}' is a public internet address. "
                        "Lab-Only mode restricts operations exclusively to RFC1918 private subnets or localhost."
                    )
            except ValueError:
                # Hostname - in lab mode, reject public domains unless explicitly configured
                if not host.endswith((".local", ".internal", ".test", ".corp")):
                    return False, (
                        f"Hostname '{host}' is not a local test domain (*.local, *.test, *.internal). "
                        "Lab-Only mode requires internal lab domains or explicit Active Authorized mode."
                    )

        return True, "Target scope validation passed."

    def validate_tool_selection(
        self,
        tool_ids: List[str],
        mode: AssessmentMode,
        intrusive_approved: bool
    ) -> Tuple[bool, str, List[SecurityToolInfo]]:
        """
        Verifies selected tools are installed, suitable for mode, and checks intrusive gates.
        """
        tools_info: List[SecurityToolInfo] = []
        for tid in tool_ids:
            info = self.detector.detect_tool(tid)
            tools_info.append(info)

        # Check if any tool is intrusive
        intrusive_tools = [t.name for t in tools_info if t.is_intrusive]

        if mode == AssessmentMode.READ_ONLY and intrusive_tools:
            return (
                False,
                f"Read-Only mode strictly forbids intrusive tools: {', '.join(intrusive_tools)}.",
                tools_info,
            )

        if intrusive_tools and not intrusive_approved:
            return (
                False,
                f"Selected tools require explicit intrusive authorization: {', '.join(intrusive_tools)}. "
                "User must provide explicit confirmation before proceeding.",
                tools_info,
            )

        return True, "Tool selection verified.", tools_info

    def verify_assessment_prerequisites(
        self,
        project: SecurityAssessmentProject
    ) -> Tuple[bool, str]:
        """
        Enforces Step 2 (Authorization) and Step 3 (Scope) before testing can run.
        """
        if not project.authorization_confirmed:
            self.log_audit(
                project.id,
                "EXECUTION_BLOCKED",
                {"reason": "Target ownership and testing authorization has not been confirmed."}
            )
            return (
                False,
                "BLOCKED: Assessment cannot execute without explicit confirmation of target ownership "
                "or written authorization. Complete Step 2 before continuing."
            )

        if not project.authorized_entity or len(project.authorized_entity.strip()) < 3:
            return (
                False,
                "BLOCKED: Authorized entity or organization name must be documented."
            )

        scope_valid, scope_msg = self.validate_target_scope(
            project.target_scope,
            project.mode,
            project.out_of_scope
        )
        if not scope_valid:
            self.log_audit(project.id, "SCOPE_VIOLATION", {"target": project.target_scope, "error": scope_msg})
            return False, f"BLOCKED: Scope validation failed: {scope_msg}"

        tool_valid, tool_msg, _ = self.validate_tool_selection(
            project.selected_tools,
            project.mode,
            project.intrusive_approved_by_user
        )
        if not tool_valid:
            self.log_audit(project.id, "TOOL_POLICY_VIOLATION", {"error": tool_msg})
            return False, f"BLOCKED: {tool_msg}"

        return True, "All assessment prerequisites verified. Ready for execution."

    def generate_assessment_plan(
        self,
        project: SecurityAssessmentProject
    ) -> Dict[str, Any]:
        """
        Produces a structured 10-step plan tailored to the project parameters.
        """
        steps = [
            {
                "step": 1,
                "title": AssessmentStep.STEP_1_CREATION,
                "status": "completed",
                "details": f"Project '{project.title}' initialized."
            },
            {
                "step": 2,
                "title": AssessmentStep.STEP_2_AUTHORIZATION,
                "status": "completed" if project.authorization_confirmed else "pending",
                "details": f"Authorized Entity: {project.authorized_entity or 'Unconfirmed'}."
            },
            {
                "step": 3,
                "title": AssessmentStep.STEP_3_SCOPE_DEFINITION,
                "status": "completed" if project.target_scope else "pending",
                "details": f"Target: {project.target_scope}, Excluded: {project.out_of_scope or 'None'}."
            },
            {
                "step": 4,
                "title": AssessmentStep.STEP_4_TOOL_SELECTION,
                "status": "completed" if project.selected_tools else "pending",
                "details": f"Selected Tools: {', '.join(project.selected_tools) or 'None selected'}."
            },
            {
                "step": 5,
                "title": AssessmentStep.STEP_5_PLANNING,
                "status": "completed",
                "details": f"Operating Mode: {project.mode.value}."
            },
            {
                "step": 6,
                "title": AssessmentStep.STEP_6_APPROVED_TESTING,
                "status": "ready" if project.authorization_confirmed else "blocked",
                "details": "Automated security tests & scans with audit trail recording."
            },
            {
                "step": 7,
                "title": AssessmentStep.STEP_7_EVIDENCE_COLLECTION,
                "status": "pending",
                "details": "Capturing scan artifacts, HTTP exchanges, and system configurations."
            },
            {
                "step": 8,
                "title": AssessmentStep.STEP_8_VULN_CLASSIFICATION,
                "status": "pending",
                "details": "Mapping findings to CVSS v3.1, OWASP Top 10, and CWE categories."
            },
            {
                "step": 9,
                "title": AssessmentStep.STEP_9_REMEDIATION,
                "status": "pending",
                "details": "Generating defensive mitigation guidelines and code patches."
            },
            {
                "step": 10,
                "title": AssessmentStep.STEP_10_REPORTING,
                "status": "pending",
                "details": "Generating executive summary and comprehensive technical security report."
            },
        ]
        return {
            "project_id": project.id,
            "mode": project.mode.value,
            "steps": steps,
            "generated_at": datetime.now(timezone.utc).isoformat(),
        }
