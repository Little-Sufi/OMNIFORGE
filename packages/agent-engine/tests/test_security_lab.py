import json
import pytest
from omniforge_engine.security_lab import (
    AssessmentMode,
    AssessmentStep,
    SecurityAgentRole,
    SecurityAgentSpec,
    SecurityAssessmentProject,
    SecurityAssessmentWorkflow,
    SecurityFinding,
    SecurityLabEngine,
    SecurityLabEnvironmentManager,
    SecurityReportGenerator,
    SecuritySeverity,
    SecurityToolDetector,
    ToolCategory,
)


def test_tool_detector_no_fabrication():
    """Verify detector reports accurately without pretending tools are installed."""
    detector = SecurityToolDetector()
    tools = detector.detect_all()
    assert len(tools) == 12

    # Spot check Nmap tool info
    nmap_tool = next(t for t in tools if t.id == "nmap")
    assert nmap_tool.category == ToolCategory.NETWORK_SCANNER
    assert nmap_tool.is_intrusive is False
    assert "https://nmap.org" in nmap_tool.documentation_url

    # Non-existent tool
    unknown = detector.detect_tool("non_existent_tool_xyz")
    assert unknown.is_detected is False


def test_tool_detector_custom_path(tmp_path):
    """Verify custom path override works when file exists."""
    fake_tool = tmp_path / "custom_semgrep.bat"
    fake_tool.write_text("@echo semgrep 1.50.0")

    detector = SecurityToolDetector(custom_paths={"semgrep": str(fake_tool)})
    tool = detector.detect_tool("semgrep")
    assert tool.is_detected is True
    assert tool.executable_path == str(fake_tool)


def test_workflow_target_scope_lab_only():
    """Verify Lab-Only mode strictly restricts targets to localhost or RFC1918."""
    workflow = SecurityAssessmentWorkflow()

    # Valid targets in lab mode
    ok, msg = workflow.validate_target_scope("http://localhost:3000", AssessmentMode.LAB_ONLY)
    assert ok is True

    ok, msg = workflow.validate_target_scope("127.0.0.1", AssessmentMode.LAB_ONLY)
    assert ok is True

    ok, msg = workflow.validate_target_scope("192.168.1.100", AssessmentMode.LAB_ONLY)
    assert ok is True

    ok, msg = workflow.validate_target_scope("10.0.5.21", AssessmentMode.LAB_ONLY)
    assert ok is True

    # Invalid public targets in lab mode
    ok, msg = workflow.validate_target_scope("8.8.8.8", AssessmentMode.LAB_ONLY)
    assert ok is False
    assert "public internet address" in msg

    ok, msg = workflow.validate_target_scope("https://example.com", AssessmentMode.LAB_ONLY)
    assert ok is False
    assert "not a local test domain" in msg


def test_workflow_out_of_scope_rejection():
    """Verify out-of-scope exclusions are strictly enforced."""
    workflow = SecurityAssessmentWorkflow()

    ok, msg = workflow.validate_target_scope(
        target="192.168.1.50",
        mode=AssessmentMode.LAB_ONLY,
        out_of_scope="192.168.1.50, 192.168.1.51"
    )
    assert ok is False
    assert "explicitly listed in Out-of-Scope exclusions" in msg


def test_workflow_authorization_prerequisites():
    """Verify testing is blocked without explicit authorization."""
    workflow = SecurityAssessmentWorkflow()
    project = SecurityAssessmentProject(
        id="test-proj-01",
        title="Unauthorized Assessment Attempt",
        target_scope="127.0.0.1",
        authorization_confirmed=False,
        authorized_entity="",
        mode=AssessmentMode.LAB_ONLY,
    )

    ok, msg = workflow.verify_assessment_prerequisites(project)
    assert ok is False
    assert "BLOCKED" in msg
    assert "without explicit confirmation" in msg


def test_workflow_intrusive_tool_approval():
    """Verify intrusive tools require explicit user confirmation."""
    workflow = SecurityAssessmentWorkflow()
    project = SecurityAssessmentProject(
        id="test-proj-02",
        title="Authorized Assessment with Intrusive Tools",
        target_scope="127.0.0.1",
        authorization_confirmed=True,
        authorized_entity="Internal QA Team",
        mode=AssessmentMode.ACTIVE_AUTHORIZED,
        selected_tools=["sqlmap"],  # SQLMap is intrusive
        intrusive_approved_by_user=False,
    )

    ok, msg = workflow.verify_assessment_prerequisites(project)
    assert ok is False
    assert "require explicit intrusive authorization" in msg

    # Approve intrusive tools
    project.intrusive_approved_by_user = True
    ok, msg = workflow.verify_assessment_prerequisites(project)
    assert ok is True
    assert "verified" in msg


def test_workflow_read_only_blocks_intrusive():
    """Verify Read-Only mode rejects intrusive tools even if approved."""
    workflow = SecurityAssessmentWorkflow()
    project = SecurityAssessmentProject(
        id="test-proj-03",
        title="Read-Only Assessment",
        target_scope="127.0.0.1",
        authorization_confirmed=True,
        authorized_entity="Security Audit Org",
        mode=AssessmentMode.READ_ONLY,
        selected_tools=["sqlmap"],
        intrusive_approved_by_user=True,
    )

    ok, msg = workflow.verify_assessment_prerequisites(project)
    assert ok is False
    assert "Read-Only mode strictly forbids intrusive tools" in msg


def test_report_generation():
    """Verify Markdown, JSON, and HTML report generation."""
    project = SecurityAssessmentProject(
        id="proj-audit-99",
        title="Payment Service Security Review",
        target_scope="127.0.0.1:8080",
        authorization_confirmed=True,
        authorized_entity="FinTech Corp",
        mode=AssessmentMode.ACTIVE_AUTHORIZED,
        selected_tools=["semgrep", "nmap"],
        findings=[
            SecurityFinding(
                id="VULN-001",
                title="SQL Injection in Order Query",
                severity=SecuritySeverity.CRITICAL,
                cve_id="CVE-2024-XXXX",
                cvss_score=9.8,
                affected_component="/api/v1/orders",
                description="Unsanitized user input passed directly to database query.",
                evidence="GET /api/v1/orders?id=1' OR '1'='1",
                remediation="Use parameterized queries with prepared statements.",
                references=["https://owasp.org/Top10/A03_2021-Injection/"]
            )
        ]
    )

    # Markdown
    md = SecurityReportGenerator.generate_markdown(project)
    assert "# Cybersecurity Assessment Report" in md
    assert "Payment Service Security Review" in md
    assert "CVSS v3.1 Base Score" in md
    assert "9.8" in md
    assert "SQL Injection in Order Query" in md
    assert "parameterized queries" in md

    # JSON
    raw_json = SecurityReportGenerator.generate_json(project)
    data = json.loads(raw_json)
    assert data["assessment"]["id"] == "proj-audit-99"
    assert data["summary"]["severity_counts"]["CRITICAL"] == 1

    # HTML
    html = SecurityReportGenerator.generate_html(project)
    assert "<!DOCTYPE html>" in html
    assert "Payment Service Security Review" in html


def test_security_lab_engine_end_to_end():
    """Verify full engine workflow from project creation to report."""
    engine = SecurityLabEngine()

    summary_init = engine.get_dashboard_summary()
    assert summary_init["total_tools"] == 12
    assert summary_init["total_agents"] == 8
    assert summary_init["total_labs"] == 3

    # Create project
    proj = engine.create_project(
        title="DVWA Lab Assessment",
        target_scope="127.0.0.1:8085",
        mode=AssessmentMode.LAB_ONLY,
        authorized_entity="Local Training",
        selected_tools=["semgrep"]
    )
    assert proj.status == "planning"

    # Confirm authorization
    engine.confirm_authorization(proj.id, "Local Training Lab", intrusive_approved=False)
    assert proj.authorization_confirmed is True

    # Add finding
    finding = engine.add_finding(
        project_id=proj.id,
        title="Hardcoded API Secret Key",
        severity=SecuritySeverity.HIGH,
        cvss_score=7.5,
        affected_component="config.py",
        description="Private API key committed in repository.",
        evidence="API_KEY = 'sk-prod-12345'",
        remediation="Store secrets in environment variables or vault."
    )
    assert finding.id == "VULN-001"

    # Dashboard summary reflects new state
    summary_after = engine.get_dashboard_summary()
    assert summary_after["total_projects"] == 1
    assert summary_after["severity_breakdown"]["HIGH"] == 1

    # Report generation
    report = engine.generate_report(proj.id, format="markdown")
    assert "Hardcoded API Secret Key" in report
