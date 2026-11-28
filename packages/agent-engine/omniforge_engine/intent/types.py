"""
OMNIFORGE Intelligent Conversation & Intent Routing - Type Definitions.
"""

from __future__ import annotations

from enum import Enum
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field


class UserIntent(str, Enum):
    """
    The 13 distinct intent classifications for incoming user messages.
    """
    GREETING = "GREETING"
    GENERAL_CONVERSATION = "GENERAL_CONVERSATION"
    QUESTION = "QUESTION"
    TECHNICAL_EXPLANATION = "TECHNICAL_EXPLANATION"
    CODE_ANALYSIS = "CODE_ANALYSIS"
    CODE_GENERATION = "CODE_GENERATION"
    CODE_MODIFICATION = "CODE_MODIFICATION"
    DEBUGGING = "DEBUGGING"
    PROJECT_ANALYSIS = "PROJECT_ANALYSIS"
    RESEARCH = "RESEARCH"
    SECURITY_ASSESSMENT = "SECURITY_ASSESSMENT"
    TOOL_EXECUTION = "TOOL_EXECUTION"
    MULTI_STEP_AUTONOMOUS_TASK = "MULTI_STEP_AUTONOMOUS_TASK"


class ConversationMode(str, Enum):
    """
    User-controlled execution autonomy level for the conversation workspace.
    """
    CHAT = "chat"                    # Direct conversational responses only. 0 autonomous tools.
    ASSISTED = "assisted"            # Inspects project context and uses targeted tools when explicitly required.
    AUTONOMOUS = "autonomous"        # Full agent loop can plan, modify, test, and execute multi-step tasks.
    UNRESTRICTED = "unrestricted"    # Complete restriction-free Cline-style execution with all tools auto-approved.


class ExecutionPath(str, Enum):
    """
    The routing destination computed by the execution router.
    """
    FAST_PATH = "fast_path"              # Direct conversational response, 0 tools, no loop, no disk/vector ops
    ASSISTED_TOOL = "assisted_tool"      # Targeted single-purpose tool execution (inspect, search, run test)
    AUTONOMOUS_LOOP = "autonomous_loop"  # 9-stage autonomous software engineering pipeline


class RoutingDecision(BaseModel):
    """
    Complete execution routing decision for an incoming message.
    """
    intent: UserIntent
    confidence: float = Field(ge=0.0, le=1.0)
    mode: ConversationMode
    execution_path: ExecutionPath
    fast_path: bool                      # Convenience flag: True if execution_path == FAST_PATH
    allowed_tools: List[str] = Field(default_factory=list)
    suggested_tools: List[str] = Field(default_factory=list)
    reasoning: str
    can_modify_files: bool = False
    requires_approval: bool = False

    def to_dict(self) -> Dict[str, Any]:
        return {
            "intent": self.intent.value,
            "confidence": self.confidence,
            "mode": self.mode.value,
            "execution_path": self.execution_path.value,
            "fast_path": self.fast_path,
            "allowed_tools": self.allowed_tools,
            "suggested_tools": self.suggested_tools,
            "reasoning": self.reasoning,
            "can_modify_files": self.can_modify_files,
            "requires_approval": self.requires_approval,
        }
