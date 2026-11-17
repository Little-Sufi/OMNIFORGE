from __future__ import annotations
import json
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional
from .types import SecurityAssessmentProject, SecurityFinding, SecuritySeverity


class SecurityReportGenerator:
    """
    Generates industry-standard security assessment reports
    including Executive Summary, Scope, Findings, CVSS v3.1 scores,
    Evidence, and Remediation Guidance in Markdown, HTML, and JSON.
    """

    @staticmethod
    def generate_markdown(project: SecurityAssessmentProject) -> str:
        date_str = project.created_at or datetime.now(timezone.utc).strftime("%Y-%m-%d")
        lines = []

        # Title & Meta
        lines.append(f"# Cybersecurity Assessment Report: {project.title}")
        lines.append("")
        lines.append(f"**Date:** {date_str}  ")
        lines.append(f"**Authorized Client / Organization:** {project.authorized_entity or 'Internal Lab'}  ")
        lines.append(f"**Assessment Mode:** {project.mode.value}  ")
        lines.append(f"**Status:** {project.status.capitalize()}  ")
        lines.append("")

        # Executive Summary
        lines.append("## 1. Executive Summary")
        lines.append("")
        lines.append(
            f"An authorized technical security assessment was conducted on target `{project.target_scope}`. "
            f"The evaluation was performed under the **{project.mode.value}** framework with strict "
            "guardrails, verified scope containment, and defensive remediation objectives."
        )
        lines.append("")

        # Severity breakdown table
        counts = {sev: 0 for sev in SecuritySeverity}
        for f in project.findings:
            counts[f.severity] = counts.get(f.severity, 0) + 1

        lines.append("### Finding Severity Breakdown")
        lines.append("")
        lines.append("| Severity Level | Count | Action Required |")
        lines.append("| :--- | :--- | :--- |")
        lines.append(f"| **CRITICAL** | {counts[SecuritySeverity.CRITICAL]} | Immediate mitigation (< 24 hours) |")
        lines.append(f"| **HIGH** | {counts[SecuritySeverity.HIGH]} | Priority remediation (< 7 days) |")
        lines.append(f"| **MEDIUM** | {counts[SecuritySeverity.MEDIUM]} | Scheduled remediation (< 30 days) |")
        lines.append(f"| **LOW** | {counts[SecuritySeverity.LOW]} | Best practice hardening |")
        lines.append(f"| **INFO** | {counts[SecuritySeverity.INFO]} | Architectural observation |")
        lines.append("")

        # Scope & Methodology
        lines.append("## 2. Assessment Scope & Methodology")
        lines.append("")
        lines.append(f"- **In-Scope Targets:** `{project.target_scope}`")
        lines.append(f"- **Explicit Out-of-Scope:** `{project.out_of_scope or 'None specified'}`")
        lines.append(f"- **Integrated Assessment Tools:** {', '.join(project.selected_tools) or 'Automated code review & inspection'}")
        lines.append("- **Standards Followed:** OWASP ASVS v4.0, NIST SP 800-115, CWE Top 25.")
        lines.append("")

        # Detailed Technical Findings
        lines.append("## 3. Technical Findings & Vulnerability Details")
        lines.append("")

        if not project.findings:
            lines.append("*(No security vulnerabilities or deviations detected within the specified target scope.)*")
            lines.append("")
        else:
            for idx, finding in enumerate(project.findings, 1):
                lines.append(f"### {idx}. [{finding.severity.value}] {finding.title}")
                lines.append("")
                lines.append(f"- **Vulnerability ID:** `{finding.id}`")
                if finding.cve_id:
                    lines.append(f"- **CVE Reference:** `{finding.cve_id}`")
                if finding.cvss_score is not None:
                    lines.append(f"- **CVSS v3.1 Base Score:** **{finding.cvss_score:.1f}**")
                lines.append(f"- **Affected Component:** `{finding.affected_component or 'System / Endpoint'}`")
                lines.append("")
                lines.append("#### Description")
                lines.append(finding.description or "No description provided.")
                lines.append("")

                if finding.evidence:
                    lines.append("#### Evidence & Proof of Concept")
                    lines.append("```")
                    lines.append(finding.evidence)
                    lines.append("```")
                    lines.append("")

                if finding.remediation:
                    lines.append("#### Defensive Remediation & Fix Guidance")
                    lines.append(finding.remediation)
                    lines.append("")

                if finding.references:
                    lines.append("#### References")
                    for ref in finding.references:
                        lines.append(f"- <{ref}>")
                    lines.append("")

        # Defensive Roadmap & Conclusion
        lines.append("## 4. Remediation Roadmap & Strategic Guidance")
        lines.append("")
        lines.append("1. **Patch Critical & High Exposures:** Prioritize remediation of all issues scoring CVSS >= 7.0.")
        lines.append("2. **Implement Automated Guardrails:** Integrate static code analysis (Semgrep) and container scanning (Trivy) into CI/CD.")
        lines.append("3. **Least Privilege & Isolation:** Ensure network and credential isolation across sensitive environments.")
        lines.append("")
        lines.append("---")
        lines.append("*Report generated by OMNIFORGE Security Lab Engine.*")

        return "\n".join(lines)

    @staticmethod
    def generate_json(project: SecurityAssessmentProject) -> str:
        report_data = {
            "metadata": {
                "report_title": f"Cybersecurity Assessment Report: {project.title}",
                "generated_at": datetime.now(timezone.utc).isoformat(),
                "generator": "OMNIFORGE Security Lab",
                "version": "1.0.0",
            },
            "assessment": project.to_dict(),
            "summary": {
                "total_findings": len(project.findings),
                "severity_counts": {
                    sev.value: sum(1 for f in project.findings if f.severity == sev)
                    for sev in SecuritySeverity
                },
            },
        }
        return json.dumps(report_data, indent=2)

    @staticmethod
    def generate_html(project: SecurityAssessmentProject) -> str:
        md = SecurityReportGenerator.generate_markdown(project)
        # Convert simple markdown headers and paragraphs to basic HTML
        title = f"Security Assessment Report - {project.title}"
        html_body = []
        for line in md.splitlines():
            if line.startswith("# "):
                html_body.append(f"<h1>{line[2:]}</h1>")
            elif line.startswith("## "):
                html_body.append(f"<h2>{line[3:]}</h2>")
            elif line.startswith("### "):
                html_body.append(f"<h3>{line[4:]}</h3>")
            elif line.startswith("- "):
                html_body.append(f"<li>{line[2:]}</li>")
            elif line.strip() == "":
                html_body.append("<br/>")
            else:
                html_body.append(f"<p>{line}</p>")

        content = "\n".join(html_body)
        return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <title>{title}</title>
  <style>
    body {{ font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif; line-height: 1.6; color: #24292e; max-width: 900px; margin: 40px auto; padding: 0 20px; }}
    h1 {{ color: #0366d6; border-bottom: 2px solid #e1e4e8; padding-bottom: 8px; }}
    h2 {{ color: #24292e; border-bottom: 1px solid #eaecef; padding-bottom: 6px; margin-top: 24px; }}
    h3 {{ color: #444d56; margin-top: 18px; }}
    code, pre {{ background: #f6f8fa; border-radius: 4px; padding: 2px 6px; font-family: monospace; }}
    pre {{ padding: 12px; overflow-x: auto; }}
    table {{ border-collapse: collapse; width: 100%; margin: 16px 0; }}
    th, td {{ border: 1px solid #dfe2e5; padding: 8px 12px; text-align: left; }}
    th {{ background: #f6f8fa; }}
  </style>
</head>
<body>
{content}
</body>
</html>"""
