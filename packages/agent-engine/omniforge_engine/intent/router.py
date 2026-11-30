"""
OMNIFORGE Execution Router - Maps (Intent, Mode) to Execution Paths and Allowed Tools.
Ensures zero unnecessary tool execution for conversational queries.
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional
from .types import ConversationMode, ExecutionPath, RoutingDecision, UserIntent
from .classifier import IntentClassifier


class ExecutionRouter:
    """
    Intelligent routing engine enforcing conversational fast paths and strict tool boundaries.
    """

    # Intent to Targeted Tools Mapping
    INTENT_TOOL_MAP: Dict[UserIntent, List[str]] = {
        UserIntent.GREETING: [],
        UserIntent.GENERAL_CONVERSATION: [],
        UserIntent.QUESTION: [],
        UserIntent.TECHNICAL_EXPLANATION: [],
        UserIntent.CODE_ANALYSIS: [
            "read_file",
            "search_code",
            "list_symbols",
            "find_references",
        ],
        UserIntent.CODE_GENERATION: [
            "read_file",
            "write_file",
            "edit_file",
        ],
        UserIntent.CODE_MODIFICATION: [
            "read_file",
            "edit_file",
            "create_diff",
        ],
        UserIntent.DEBUGGING: [
            "read_file",
            "search_code",
            "edit_file",
            "run_test",
            "read_terminal_output",
        ],
        UserIntent.PROJECT_ANALYSIS: [
            "scan_project",
            "list_files",
            "inspect_dependencies",
        ],
        UserIntent.RESEARCH: [
            "search_documentation",
            "read_file",
        ],
        UserIntent.SECURITY_ASSESSMENT: [
            "security_scan",
            "trivy_audit",
            "semgrep_inspect",
            "read_file",
        ],
        UserIntent.TOOL_EXECUTION: [
            "terminal_command",
            "run_test",
        ],
        UserIntent.MULTI_STEP_AUTONOMOUS_TASK: [
            "read_file",
            "write_file",
            "edit_file",
            "run_test",
            "terminal_command",
            "create_checkpoint",
            "restore_checkpoint",
            "search_vector_index",
        ],
    }

    def __init__(self, classifier: Optional[IntentClassifier] = None):
        self.classifier = classifier or IntentClassifier()

    def route(
        self,
        prompt: str,
        mode: ConversationMode = ConversationMode.ASSISTED,
        model_client: Optional[Any] = None,
        context: Optional[Dict[str, Any]] = None,
    ) -> RoutingDecision:
        """
        Computes the routing decision based on message intent and conversation mode.
        """
        intent, confidence, reason = self.classifier.classify(prompt, model_client=model_client)

        # Rule 0: Unrestricted Mode gives full Cline-style tool freedom without approval gates
        if mode == ConversationMode.UNRESTRICTED:
            if intent == UserIntent.GREETING or (intent == UserIntent.GENERAL_CONVERSATION and confidence >= 0.85):
                return RoutingDecision(
                    intent=intent,
                    confidence=confidence,
                    mode=mode,
                    execution_path=ExecutionPath.FAST_PATH,
                    fast_path=True,
                    allowed_tools=[],
                    suggested_tools=[],
                    reasoning=f"Unrestricted mode fast conversational response. ({reason})",
                    can_modify_files=False,
                    requires_approval=False,
                )
            all_tools = [
                "list_files",
                "read_file",
                "write_to_file",
                "replace_in_file",
                "search_files",
                "execute_command",
                "git_diff",
                "web_fetch",
                "attempt_completion",
            ]
            return RoutingDecision(
                intent=intent,
                confidence=confidence,
                mode=mode,
                execution_path=ExecutionPath.AUTONOMOUS_LOOP,
                fast_path=False,
                allowed_tools=all_tools,
                suggested_tools=all_tools[:6],
                reasoning=f"Unrestricted coding mode active: full autonomous tool execution with zero approval gates. ({reason})",
                can_modify_files=True,
                requires_approval=False,
            )

        # Rule 1: Chat Mode overrides everything - ALWAYS direct fast path, ZERO tools.
        if mode == ConversationMode.CHAT:
            return RoutingDecision(
                intent=intent,
                confidence=confidence,
                mode=mode,
                execution_path=ExecutionPath.FAST_PATH,
                fast_path=True,
                allowed_tools=[],
                suggested_tools=[],
                reasoning=f"Chat mode active. Pure conversational response. Zero tools allowed. ({reason})",
                can_modify_files=False,
                requires_approval=False,
            )

        # Rule 2: GREETING and GENERAL_CONVERSATION ALWAYS take the Fast Path in ALL modes.
        if intent in (UserIntent.GREETING, UserIntent.GENERAL_CONVERSATION):
            return RoutingDecision(
                intent=intent,
                confidence=confidence,
                mode=mode,
                execution_path=ExecutionPath.FAST_PATH,
                fast_path=True,
                allowed_tools=[],
                suggested_tools=[],
                reasoning=f"Conversational fast path. No tools, no repo inspection, no vector queries needed. ({reason})",
                can_modify_files=False,
                requires_approval=False,
            )

        # Rule 3: Pure Informational Questions & Explanations (unless workspace inspection explicitly requested)
        if intent in (UserIntent.QUESTION, UserIntent.TECHNICAL_EXPLANATION):
            # Check if specific local file path or workspace keyword is present
            lower = prompt.lower()
            needs_workspace = any(k in lower for k in ["this repo", "in our project", "in this file", "my code", "this codebase"])
            if not needs_workspace:
                return RoutingDecision(
                    intent=intent,
                    confidence=confidence,
                    mode=mode,
                    execution_path=ExecutionPath.FAST_PATH,
                    fast_path=True,
                    allowed_tools=[],
                    suggested_tools=[],
                    reasoning=f"Conceptual question / technical explanation answered conversationally. Zero tools invoked. ({reason})",
                    can_modify_files=False,
                    requires_approval=False,
                )

        # Rule 4: Autonomous Mode for multi-step tasks or complex modifications
        if mode == ConversationMode.AUTONOMOUS:
            if intent in (
                UserIntent.MULTI_STEP_AUTONOMOUS_TASK,
                UserIntent.CODE_MODIFICATION,
                UserIntent.CODE_GENERATION,
                UserIntent.DEBUGGING,
            ):
                allowed = self.INTENT_TOOL_MAP.get(intent, [])
                return RoutingDecision(
                    intent=intent,
                    confidence=confidence,
                    mode=mode,
                    execution_path=ExecutionPath.AUTONOMOUS_LOOP,
                    fast_path=False,
                    allowed_tools=allowed,
                    suggested_tools=allowed,
                    reasoning=f"Autonomous engineering pipeline activated for {intent.value}. 9-stage loop engaged. ({reason})",
                    can_modify_files=True,
                    requires_approval=False,
                )

        # Rule 5: Assisted Mode (Targeted Tools Only)
        allowed = self.INTENT_TOOL_MAP.get(intent, [])
        is_modifying = intent in (UserIntent.CODE_GENERATION, UserIntent.CODE_MODIFICATION, UserIntent.DEBUGGING)

        # If it's a multi-step task in assisted mode, use assisted tool execution with plan preview
        if intent == UserIntent.MULTI_STEP_AUTONOMOUS_TASK:
            return RoutingDecision(
                intent=intent,
                confidence=confidence,
                mode=mode,
                execution_path=ExecutionPath.ASSISTED_TOOL,
                fast_path=False,
                allowed_tools=allowed,
                suggested_tools=allowed[:4],
                reasoning=f"Assisted mode: Structured multi-step task initialized with plan generation. ({reason})",
                can_modify_files=False,
                requires_approval=True,
            )

        return RoutingDecision(
            intent=intent,
            confidence=confidence,
            mode=mode,
            execution_path=ExecutionPath.ASSISTED_TOOL if allowed else ExecutionPath.FAST_PATH,
            fast_path=len(allowed) == 0,
            allowed_tools=allowed,
            suggested_tools=allowed[:3],
            reasoning=f"Targeted assisted execution. Allowed tools: {allowed}. ({reason})",
            can_modify_files=is_modifying,
            requires_approval=is_modifying,
        )
