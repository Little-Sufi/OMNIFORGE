"""
OMNIFORGE Intent Classifier - Deterministic Engine & LLM-Powered Fallback.
Classifies incoming user messages into one of the 13 distinct UserIntents.
"""

from __future__ import annotations

import re
from typing import Any, Dict, Optional, Tuple
from .types import UserIntent


class IntentClassifier:
    """
    Two-stage intent classification engine:
    1. Deterministic fast-path regex / keyword classifier (< 1ms execution, zero cloud cost).
    2. Optional LLM model-based fallback for complex or ambiguous natural language queries.
    """

    # 1. Deterministic Regex Patterns for Fast Classification
    _GREETING_PATTERNS = [
        r"^(hi|hello|hey|heya|howdy|sup|yo|hola|bonjour|greetings)[\s!.,?]*$",
        r"^(good\s+(morning|afternoon|evening|day))[\s!.,?]*$",
        r"^(hi|hello|hey|greetings)\s+(omniforge|agent|assistant|bot|there|everyone|team)[\s!.,?]*$",
    ]

    _GENERAL_CONVO_PATTERNS = [
        r"^how\s+(are\s+you|are\s+you\s+doing|is\s+it\s+going|have\s+you\s+been)\b.*",
        r"^what('s|\s+is)\s+up\b.*",
        r"^what\s+can\s+you\s+do\b.*",
        r"^(who\s+are\s+you|what\s+are\s+you|tell\s+me\s+about\s+yourself)\b.*",
        r"^(what\s+are\s+your\s+(capabilities|features|tools|skills))\b.*",
        r"^(thank\s+you|thanks|thx|great\s+job|nice\s+work|good\s+job|awesome)\b.*",
        r"^(goodbye|bye|cya|see\s+you(\s+later)?)\b.*",
        r"^help(\s+me)?[\s!.,?]*$",
    ]

    _TOOL_EXEC_PATTERNS = [
        r"^(run|execute)\s+(all\s+)?(tests?|pytest|jest|cargo\s+test|npm\s+test|go\s+test)\b.*",
        r"^(run|execute)\s+(a\s+)?terminal\s+command\b.*",
        r"^(run|execute)\s+(npm\s+run|cargo\s+build|make|tsc|git\s+status)\b.*",
    ]

    _MULTI_STEP_PATTERNS = [
        r"^(build|create|develop|scaffold)\s+(me\s+)?(a\s+|an\s+)?.*(application|app|react\s+app|web\s+app|service|system|platform)\b.*",
        r"^implement\s+(an?\s+)?end-to-end\s+.*",
    ]

    _DEBUG_PATTERNS = [
        r"^(find|locate|investigate)\s+the\s+.*bug\b.*",
        r"^(fix|repair|resolve|patch)\s+(this|the|any)\s+.*(bug|error|issue|problem|failure|crash|exception)\b.*",
        r"^why\s+is\s+(this|it)\s+(failing|broken|throwing|crashing)\b.*",
        r"^debug\s+(this|the|my)\b.*",
        r"^diagnose\s+(the|this)\b.*",
    ]

    _SECURITY_PATTERNS = [
        r"^(research|investigate|analyze|assess|audit)\s+this\s+vulnerability\b.*",
        r"^(perform|run)\s+(a\s+)?(security\s+(audit|scan|assessment)|penetration\s+test|pentest)\b.*",
        r"^(check|scan)\s+for\s+(cve|vulnerabilit(y|ies)|security\s+flaws)\b.*",
        r"^(run|execute)\s+(semgrep|trivy|nuclei|nmap|owasp|sqlmap)\b.*",
    ]

    _CODE_ANALYSIS_PATTERNS = [
        r"^(explain|analyze|inspect|understand|break\s+down)\s+this\s+(function|method|class|module|file|snippet|code|algorithm)\b.*",
        r"^what\s+does\s+this\s+(function|method|class|code|script)\s+do\b.*",
        r"^where\s+is\s+.*\s+(defined|implemented|called)\b.*",
        r"^find\s+references\s+to\s+.*",
        r"^show\s+callers\s+of\s+.*",
    ]

    _CODE_MODIFICATION_PATTERNS = [
        r"^(refactor|modify|update|change|rewrite|rename|optimize)\s+this\s+(function|method|class|module|file|code)\b.*",
        r"^add\s+error\s+handling\s+to\s+.*",
        r"^convert\s+this\s+from\s+.*\s+to\s+.*",
    ]

    _CODE_GENERATION_PATTERNS = [
        r"^(write|generate|implement|scaffold|create)\s+(a\s+|an\s+)?.*(function|method|class|component|hook|helper|script|parser|endpoint)\b.*",
    ]

    _PROJECT_ANALYSIS_PATTERNS = [
        r"^(analyze|scan|inspect|map|summarize|list|show)\s+(the\s+|all\s+)?(files|folders|directories|directory|project|repository|codebase|repo|workspace)\b.*",
        r"^(what|which)\s+(files|folders|directories)\s+(are\s+)?in\s+(this|that|the)\s+(directory|folder|workspace|project|repo)\b.*",
        r"^(ls|dir|tree|pwd)(\s+.*)?$",
        r"^(give\s+me\s+)?(an\s+)?overview\s+of\s+(this\s+)?(project|repo|codebase)\b.*",
        r"^what\s+dependencies\s+(are\s+used|does\s+this\s+have)\b.*",
    ]

    def classify_deterministic(self, text: str) -> Optional[Tuple[UserIntent, float, str]]:
        """
        Fast deterministic classification. Returns (Intent, Confidence, Reason) or None.
        Runs in < 1ms.
        """
        raw = text.strip()
        cleaned = raw.lower()

        # Step 1: Exact Greeting
        for pattern in self._GREETING_PATTERNS:
            if re.search(pattern, cleaned, re.IGNORECASE):
                return (
                    UserIntent.GREETING,
                    1.0,
                    f"Direct greeting matched deterministic pattern: '{pattern}'",
                )

        # Step 2: General Conversation
        for pattern in self._GENERAL_CONVO_PATTERNS:
            if re.search(pattern, cleaned, re.IGNORECASE):
                return (
                    UserIntent.GENERAL_CONVERSATION,
                    0.98,
                    f"General conversation inquiry matched: '{pattern}'",
                )

        # Step 3: Tool Execution (e.g. "Run all tests", "Run pytest")
        for pattern in self._TOOL_EXEC_PATTERNS:
            if re.search(pattern, cleaned, re.IGNORECASE):
                return (
                    UserIntent.TOOL_EXECUTION,
                    0.99,
                    f"Terminal/Tool command invocation matched: '{pattern}'",
                )

        # Step 4: Multi-Step Autonomous Task (e.g. "Build a React application")
        for pattern in self._MULTI_STEP_PATTERNS:
            if re.search(pattern, cleaned, re.IGNORECASE):
                return (
                    UserIntent.MULTI_STEP_AUTONOMOUS_TASK,
                    0.97,
                    f"Multi-step application building goal matched: '{pattern}'",
                )

        # Step 5: Debugging (e.g. "Find the authentication bug", "Fix this error")
        for pattern in self._DEBUG_PATTERNS:
            if re.search(pattern, cleaned, re.IGNORECASE):
                return (
                    UserIntent.DEBUGGING,
                    0.95,
                    f"Debugging / repair objective matched: '{pattern}'",
                )

        # Step 6: Security Assessment (e.g. "Research this vulnerability")
        for pattern in self._SECURITY_PATTERNS:
            if re.search(pattern, cleaned, re.IGNORECASE):
                return (
                    UserIntent.SECURITY_ASSESSMENT,
                    0.95,
                    f"Security assessment / vulnerability research matched: '{pattern}'",
                )

        # Step 7: Code Analysis (e.g. "Explain this function")
        for pattern in self._CODE_ANALYSIS_PATTERNS:
            if re.search(pattern, cleaned, re.IGNORECASE):
                return (
                    UserIntent.CODE_ANALYSIS,
                    0.95,
                    f"Code inspection / analysis matched: '{pattern}'",
                )

        # Step 8: Code Modification
        for pattern in self._CODE_MODIFICATION_PATTERNS:
            if re.search(pattern, cleaned, re.IGNORECASE):
                return (
                    UserIntent.CODE_MODIFICATION,
                    0.92,
                    f"Code refactoring / modification matched: '{pattern}'",
                )

        # Step 9: Code Generation
        for pattern in self._CODE_GENERATION_PATTERNS:
            if re.search(pattern, cleaned, re.IGNORECASE):
                return (
                    UserIntent.CODE_GENERATION,
                    0.92,
                    f"Code synthesis / generation matched: '{pattern}'",
                )

        # Step 10: Project Analysis
        for pattern in self._PROJECT_ANALYSIS_PATTERNS:
            if re.search(pattern, cleaned, re.IGNORECASE):
                return (
                    UserIntent.PROJECT_ANALYSIS,
                    0.93,
                    f"Project structural analysis matched: '{pattern}'",
                )

        # Keyword Heuristics
        # Security terms
        if any(term in cleaned for term in ["vulnerability", "cve-", "exploit", "pentest", "burp suite", "wireshark", "ghidra"]):
            return (
                UserIntent.SECURITY_ASSESSMENT,
                0.88,
                "Security domain keywords detected",
            )

        # Debug terms
        if any(term in cleaned for term in ["stack trace", "traceback", "nullpointer", "undefined is not", "segfault", "bug in", "fix error"]):
            return (
                UserIntent.DEBUGGING,
                0.88,
                "Error/stack trace keywords detected",
            )

        # Build app / system terms
        if any(term in cleaned for term in ["build an app", "build a web app", "create an application", "scaffold full"]):
            return (
                UserIntent.MULTI_STEP_AUTONOMOUS_TASK,
                0.89,
                "Multi-step project scaffolding keywords detected",
            )

        # Project & workspace file/directory inspection heuristics
        if re.search(r"\b(files?|folders?|director(y|ies)|workspace|codebase|repo|repository)\b", cleaned) and re.search(
            r"\b(list|show|what|which|find|read|open|check|inspect|search|create|write|edit|delete|count)\b", cleaned
        ):
            return (
                UserIntent.PROJECT_ANALYSIS,
                0.92,
                "Workspace file/directory operation keywords detected",
            )

        # Research terms
        if cleaned.startswith("research ") or "what is the best approach for" in cleaned or "compare the performance of" in cleaned:
            return (
                UserIntent.RESEARCH,
                0.85,
                "Technical research keywords detected",
            )

        # Technical explanation
        if cleaned.startswith("explain how ") or cleaned.startswith("explain the architecture") or cleaned.startswith("how does the"):
            return (
                UserIntent.TECHNICAL_EXPLANATION,
                0.86,
                "Technical architectural query detected",
            )

        # Question fallback
        if cleaned.endswith("?") or cleaned.startswith(("what ", "why ", "when ", "where ", "can you ", "could you ")):
            return (
                UserIntent.QUESTION,
                0.80,
                "General informational question structure detected",
            )

        return None

    def classify(self, text: str, model_client: Optional[Any] = None) -> Tuple[UserIntent, float, str]:
        """
        Classifies incoming user input.
        Always runs deterministic rule engine first.
        If no confident rule matches and a model_client is provided, falls back to LLM classification.
        Otherwise falls back to GENERAL_CONVERSATION or QUESTION.
        """
        deterministic_match = self.classify_deterministic(text)
        if deterministic_match:
            return deterministic_match

        # If LLM model client is available and text is long/nuanced, classify with LLM:
        if model_client is not None and hasattr(model_client, "complete"):
            try:
                system_prompt = (
                    "Classify the following user message into exactly ONE of these categories:\n"
                    "GREETING, GENERAL_CONVERSATION, QUESTION, TECHNICAL_EXPLANATION, "
                    "CODE_ANALYSIS, CODE_GENERATION, CODE_MODIFICATION, DEBUGGING, "
                    "PROJECT_ANALYSIS, RESEARCH, SECURITY_ASSESSMENT, TOOL_EXECUTION, "
                    "MULTI_STEP_AUTONOMOUS_TASK.\n"
                    "Respond with ONLY the category name."
                )
                response = model_client.complete(f"{system_prompt}\n\nMessage: {text}")
                category_name = response.strip().upper()
                for intent in UserIntent:
                    if intent.value == category_name:
                        return (intent, 0.90, "LLM active model classification")
            except Exception:
                pass

        # Default fallback
        if "?" in text:
            return (UserIntent.QUESTION, 0.70, "Default interrogative fallback")
        return (UserIntent.GENERAL_CONVERSATION, 0.65, "Default conversational fallback")
