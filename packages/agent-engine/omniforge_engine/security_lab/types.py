from __future__ import annotations
from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Dict, List, Optional


class SecuritySection(str, Enum):
    DASHBOARD = "Security Dashboard"
    PROJECTS = "Assessment Projects"
    NETWORK = "Network Analysis"
    WEB_TESTING = "Web Application Testing"
    VULN_RESEARCH = "Vulnerability Research"
    CODE_REVIEW = "Code Security Review"
    REVERSE_ENG = "Reverse Engineering"
    FORENSICS = "Digital Forensics"
    CONTAINERS = "Container Security"
    REPORTS = "Security Reports"
    AGENTS = "Security Agents"
    TOOLS = "Tool Integrations"


class ToolCategory(str, Enum):
    NETWORK_SCANNER = "Network Scanner"
    WEB_PROXY = "Web Application Proxy"
    STATIC_ANALYSIS = "Static Analysis (SAST)"
    CONTAINER_SCANNER = "Container & Dependency Scanner"
    REVERSE_ENGINEERING = "Reverse Engineering & Disassembly"
    FUZZER = "Fuzzer & Discovery"
    PACKET_ANALYZER = "Packet Analyzer"
    EXPLOIT_FRAMEWORK = "Exploitation & Research Framework"


class AssessmentMode(str, Enum):
    READ_ONLY = "Read-Only Assessment"
    LAB_ONLY = "Lab-Only Mode"
    ACTIVE_AUTHORIZED = "Active Authorized Assessment"


class SecuritySeverity(str, Enum):
    CRITICAL = "CRITICAL"
    HIGH = "HIGH"
    MEDIUM = "MEDIUM"
    LOW = "LOW"
    INFO = "INFO"


class SecurityAgentRole(str, Enum):
    SECURITY_ARCHITECT = "Security Architect"
    VULNERABILITY_RESEARCH_AGENT = "Vulnerability Research Agent"
    SECURE_CODE_REVIEW_AGENT = "Secure Code Review Agent"
    NETWORK_ASSESSMENT_AGENT = "Network Assessment Agent"
    WEB_APP_SECURITY_AGENT = "Web Application Security Agent"
    REVERSE_ENG_AGENT = "Reverse Engineering Research Agent"
    DIGITAL_FORENSICS_AGENT = "Digital Forensics Agent"
    SECURITY_REPORT_WRITER = "Security Report Writer"


@dataclass
class SecurityToolInfo:
    id: str
    name: str
    category: ToolCategory
    is_detected: bool = False
    version: Optional[str] = None
    executable_path: Optional[str] = None
    description: str = ""
    is_intrusive: bool = False
    requires_approval: bool = False
    documentation_url: str = ""

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "name": self.name,
            "category": self.category.value,
            "is_detected": self.is_detected,
            "version": self.version,
            "executable_path": self.executable_path,
            "description": self.description,
            "is_intrusive": self.is_intrusive,
            "requires_approval": self.requires_approval,
            "documentation_url": self.documentation_url,
        }


@dataclass
class SecurityFinding:
    id: str
    title: str
    severity: SecuritySeverity
    cve_id: Optional[str] = None
    cvss_score: Optional[float] = None
    affected_component: str = ""
    description: str = ""
    evidence: str = ""
    remediation: str = ""
    references: List[str] = field(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "title": self.title,
            "severity": self.severity.value,
            "cve_id": self.cve_id,
            "cvss_score": self.cvss_score,
            "affected_component": self.affected_component,
            "description": self.description,
            "evidence": self.evidence,
            "remediation": self.remediation,
            "references": self.references,
        }


@dataclass
class SecurityAssessmentProject:
    id: str
    title: str
    target_scope: str
    out_of_scope: str = ""
    authorization_confirmed: bool = False
    authorized_entity: str = ""
    mode: AssessmentMode = AssessmentMode.LAB_ONLY
    selected_tools: List[str] = field(default_factory=list)
    status: str = "planning"  # "planning", "approved", "in_progress", "completed", "halted"
    created_at: str = ""
    findings: List[SecurityFinding] = field(default_factory=list)
    intrusive_approved_by_user: bool = False

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "title": self.title,
            "target_scope": self.target_scope,
            "out_of_scope": self.out_of_scope,
            "authorization_confirmed": self.authorization_confirmed,
            "authorized_entity": self.authorized_entity,
            "mode": self.mode.value,
            "selected_tools": self.selected_tools,
            "status": self.status,
            "created_at": self.created_at,
            "findings": [f.to_dict() for f in self.findings],
            "intrusive_approved_by_user": self.intrusive_approved_by_user,
        }


@dataclass
class LabEnvironment:
    id: str
    name: str
    description: str
    docker_image: str
    local_port: int
    status: str = "stopped"  # "running", "stopped", "not_installed"
    is_isolated: bool = True

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "name": self.name,
            "description": self.description,
            "docker_image": self.docker_image,
            "local_port": self.local_port,
            "status": self.status,
            "is_isolated": self.is_isolated,
        }


@dataclass
class SecurityAgentSpec:
    role: SecurityAgentRole
    title: str
    system_instruction: str
    allowed_tools: List[str]
    is_intrusive: bool
    requires_confirmation: bool

    def to_dict(self) -> Dict[str, Any]:
        return {
            "role": self.role.value,
            "title": self.title,
            "system_instruction": self.system_instruction,
            "allowed_tools": self.allowed_tools,
            "is_intrusive": self.is_intrusive,
            "requires_confirmation": self.requires_confirmation,
        }
