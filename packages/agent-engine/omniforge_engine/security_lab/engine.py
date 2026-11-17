from __future__ import annotations
import uuid
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from .types import (
    AssessmentMode,
    LabEnvironment,
    SecurityAgentRole,
    SecurityAgentSpec,
    SecurityAssessmentProject,
    SecurityFinding,
    SecuritySection,
    SecuritySeverity,
    SecurityToolInfo,
)
from .tool_detector import SecurityToolDetector
from .workflow import SecurityAssessmentWorkflow
from .lab_manager import SecurityLabEnvironmentManager
from .agents import SecurityAgentManager
from .reporting import SecurityReportGenerator


class SecurityLabEngine:
    """
    Central orchestration engine for the OMNIFORGE Security Lab.
    Provides project management, tool detection, 10-step workflows,
    isolated lab container orchestration, and professional reporting.
    """

    def __init__(self, custom_paths: Optional[Dict[str, str]] = None):
        self.tool_detector = SecurityToolDetector(custom_paths=custom_paths)
        self.workflow = SecurityAssessmentWorkflow(detector=self.tool_detector)
        self.lab_manager = SecurityLabEnvironmentManager()
        self.agent_manager = SecurityAgentManager()
        self.report_generator = SecurityReportGenerator()
        self._projects: Dict[str, SecurityAssessmentProject] = {}

    def get_dashboard_summary(self) -> Dict[str, Any]:
        """Provides real-time aggregate statistics for the Security Dashboard."""
        tools = self.tool_detector.detect_all()
        detected_tools = [t for t in tools if t.is_detected]
        labs = self.lab_manager.list_environments()
        running_labs = [l for l in labs if l.status == "running"]

        sev_counts = {sev.value: 0 for sev in SecuritySeverity}
        for p in self._projects.values():
            for f in p.findings:
                sev_counts[f.severity.value] = sev_counts.get(f.severity.value, 0) + 1

        return {
            "total_tools": len(tools),
            "detected_tools": len(detected_tools),
            "total_projects": len(self._projects),
            "total_labs": len(labs),
            "running_labs": len(running_labs),
            "total_agents": len(self.agent_manager.get_all_agents()),
            "severity_breakdown": sev_counts,
            "sections": [s.value for s in SecuritySection],
        }

    # Projects
    def create_project(
        self,
        title: str,
        target_scope: str,
        out_of_scope: str = "",
        mode: AssessmentMode = AssessmentMode.LAB_ONLY,
        authorized_entity: str = "",
        selected_tools: Optional[List[str]] = None,
    ) -> SecurityAssessmentProject:
        project_id = f"proj-{uuid.uuid4().hex[:8]}"
        project = SecurityAssessmentProject(
            id=project_id,
            title=title,
            target_scope=target_scope,
            out_of_scope=out_of_scope,
            authorization_confirmed=False,
            authorized_entity=authorized_entity,
            mode=mode,
            selected_tools=selected_tools or [],
            status="planning",
            created_at=datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S"),
            findings=[],
            intrusive_approved_by_user=False,
        )
        self._projects[project_id] = project
        self.workflow.log_audit(project_id, "PROJECT_CREATED", {"title": title, "target": target_scope, "mode": mode.value})
        return project

    def get_project(self, project_id: str) -> Optional[SecurityAssessmentProject]:
        return self._projects.get(project_id)

    def list_projects(self) -> List[SecurityAssessmentProject]:
        return list(self._projects.values())

    def confirm_authorization(
        self,
        project_id: str,
        authorized_entity: str,
        intrusive_approved: bool = False
    ) -> bool:
        project = self._projects.get(project_id)
        if not project:
            return False

        project.authorization_confirmed = True
        project.authorized_entity = authorized_entity
        project.intrusive_approved_by_user = intrusive_approved
        project.status = "authorized"
        self.workflow.log_audit(
            project_id,
            "AUTHORIZATION_CONFIRMED",
            {"entity": authorized_entity, "intrusive_approved": intrusive_approved}
        )
        return True

    def add_finding(
        self,
        project_id: str,
        title: str,
        severity: SecuritySeverity,
        cve_id: Optional[str] = None,
        cvss_score: Optional[float] = None,
        affected_component: str = "",
        description: str = "",
        evidence: str = "",
        remediation: str = "",
        references: Optional[List[str]] = None
    ) -> Optional[SecurityFinding]:
        project = self._projects.get(project_id)
        if not project:
            return None

        finding_id = f"VULN-{len(project.findings) + 1:03d}"
        finding = SecurityFinding(
            id=finding_id,
            title=title,
            severity=severity,
            cve_id=cve_id,
            cvss_score=cvss_score,
            affected_component=affected_component,
            description=description,
            evidence=evidence,
            remediation=remediation,
            references=references or []
        )
        project.findings.append(finding)
        self.workflow.log_audit(
            project_id,
            "FINDING_RECORDED",
            {"id": finding_id, "title": title, "severity": severity.value}
        )
        return finding

    def generate_report(self, project_id: str, format: str = "markdown") -> Optional[str]:
        project = self._projects.get(project_id)
        if not project:
            return None

        if format == "json":
            return self.report_generator.generate_json(project)
        elif format == "html":
            return self.report_generator.generate_html(project)
        else:
            return self.report_generator.generate_markdown(project)
