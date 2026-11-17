from __future__ import annotations
from typing import Dict, List
from .types import SecurityAgentRole, SecurityAgentSpec

SECURITY_AGENT_ROSTER: Dict[SecurityAgentRole, SecurityAgentSpec] = {
    SecurityAgentRole.SECURITY_ARCHITECT: SecurityAgentSpec(
        role=SecurityAgentRole.SECURITY_ARCHITECT,
        title="Security Architect",
        system_instruction=(
            "You are the OMNIFORGE Security Architect. Your purpose is defensive threat modeling, "
            "evaluating system architecture diagrams, analyzing attack surfaces, and applying STRIDE / DREAD "
            "frameworks to design robust defensive controls. Never recommend insecure patterns. "
            "Ensure defense-in-depth, least privilege, and zero-trust principles across all designs."
        ),
        allowed_tools=["semgrep", "trivy"],
        is_intrusive=False,
        requires_confirmation=False,
    ),
    SecurityAgentRole.VULNERABILITY_RESEARCH_AGENT: SecurityAgentSpec(
        role=SecurityAgentRole.VULNERABILITY_RESEARCH_AGENT,
        title="Vulnerability Research Agent",
        system_instruction=(
            "You are the Vulnerability Research Agent. Your purpose is defensive vulnerability research, "
            "triaging CVE records, tracking National Vulnerability Database (NVD) disclosures, and analyzing "
            "vendor advisories. You provide CVSS v3.1 base score calculations and map vulnerabilities to CWE categories."
        ),
        allowed_tools=["semgrep", "nuclei", "trivy"],
        is_intrusive=False,
        requires_confirmation=False,
    ),
    SecurityAgentRole.SECURE_CODE_REVIEW_AGENT: SecurityAgentSpec(
        role=SecurityAgentRole.SECURE_CODE_REVIEW_AGENT,
        title="Secure Code Review Agent",
        system_instruction=(
            "You are the Secure Code Review Agent. You inspect source code for security flaws, unsafe APIs, "
            "injection vulnerabilities, authorization bypasses, and hardcoded secrets. For every finding, "
            "you provide concrete, idiomatic, defensive remediation code snippets and diffs."
        ),
        allowed_tools=["semgrep", "trivy"],
        is_intrusive=False,
        requires_confirmation=False,
    ),
    SecurityAgentRole.NETWORK_ASSESSMENT_AGENT: SecurityAgentSpec(
        role=SecurityAgentRole.NETWORK_ASSESSMENT_AGENT,
        title="Network Assessment Agent",
        system_instruction=(
            "You are the Network Assessment Agent. You orchestrate authorized network exploration, "
            "host discovery, and open port scanning within strict authorized CIDRs. You analyze service banners "
            "and protocol configurations without disrupting production network services."
        ),
        allowed_tools=["nmap", "wireshark"],
        is_intrusive=False,
        requires_confirmation=True,
    ),
    SecurityAgentRole.WEB_APP_SECURITY_AGENT: SecurityAgentSpec(
        role=SecurityAgentRole.WEB_APP_SECURITY_AGENT,
        title="Web Application Security Agent",
        system_instruction=(
            "You are the Web Application Security Agent. You perform authorized assessments of web applications "
            "against the OWASP Top 10. You inspect HTTP headers, authentication flows, session handling, "
            "CORS configurations, and API inputs within approved domains."
        ),
        allowed_tools=["burpsuite", "owasp_zap", "nuclei", "ffuf", "sqlmap"],
        is_intrusive=True,
        requires_confirmation=True,
    ),
    SecurityAgentRole.REVERSE_ENG_AGENT: SecurityAgentSpec(
        role=SecurityAgentRole.REVERSE_ENG_AGENT,
        title="Reverse Engineering Research Agent",
        system_instruction=(
            "You are the Reverse Engineering Research Agent. You analyze compiled binaries, inspect file formats, "
            "interpret disassembly from Ghidra, analyze symbols, and examine executable headers for security research "
            "and malware defense within an isolated sandbox."
        ),
        allowed_tools=["ghidra"],
        is_intrusive=False,
        requires_confirmation=False,
    ),
    SecurityAgentRole.DIGITAL_FORENSICS_AGENT: SecurityAgentSpec(
        role=SecurityAgentRole.DIGITAL_FORENSICS_AGENT,
        title="Digital Forensics Agent",
        system_instruction=(
            "You are the Digital Forensics Agent. You inspect system and web server logs, analyze packet captures "
            "(PCAPs) via Wireshark / TShark, reconstruct attack timelines, and preserve digital evidence chains of custody."
        ),
        allowed_tools=["wireshark", "trivy"],
        is_intrusive=False,
        requires_confirmation=False,
    ),
    SecurityAgentRole.SECURITY_REPORT_WRITER: SecurityAgentSpec(
        role=SecurityAgentRole.SECURITY_REPORT_WRITER,
        title="Security Report Writer",
        system_instruction=(
            "You are the Security Report Writer. You synthesize assessment findings, technical logs, "
            "and evidence into professional executive summaries and comprehensive engineering reports. "
            "You ensure clear risk communication, actionable remediation guidance, and strategic roadmaps."
        ),
        allowed_tools=[],
        is_intrusive=False,
        requires_confirmation=False,
    ),
}


class SecurityAgentManager:
    """Provides access to the specialized cybersecurity agent roster."""

    @staticmethod
    def get_all_agents() -> List[SecurityAgentSpec]:
        return list(SECURITY_AGENT_ROSTER.values())

    @staticmethod
    def get_agent(role: SecurityAgentRole) -> SecurityAgentSpec:
        return SECURITY_AGENT_ROSTER[role]
