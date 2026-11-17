"""
OMNIFORGE Security Lab Module.
Provides defensive security engineering, tool detection, 10-step assessment workflows,
isolated container environments, and professional reporting.
"""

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
    ToolCategory,
)
from .tool_detector import SecurityToolDetector, TOOL_CATALOG
from .workflow import SecurityAssessmentWorkflow, AssessmentStep
from .lab_manager import SecurityLabEnvironmentManager
from .agents import SecurityAgentManager, SECURITY_AGENT_ROSTER
from .reporting import SecurityReportGenerator
from .engine import SecurityLabEngine

__all__ = [
    "AssessmentMode",
    "LabEnvironment",
    "SecurityAgentRole",
    "SecurityAgentSpec",
    "SecurityAssessmentProject",
    "SecurityFinding",
    "SecuritySection",
    "SecuritySeverity",
    "SecurityToolInfo",
    "ToolCategory",
    "SecurityToolDetector",
    "TOOL_CATALOG",
    "SecurityAssessmentWorkflow",
    "AssessmentStep",
    "SecurityLabEnvironmentManager",
    "SecurityAgentManager",
    "SECURITY_AGENT_ROSTER",
    "SecurityReportGenerator",
    "SecurityLabEngine",
]
