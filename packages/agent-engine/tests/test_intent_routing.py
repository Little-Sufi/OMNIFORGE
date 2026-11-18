"""
Unit and integration tests for OMNIFORGE Intelligent Conversation & Intent Routing.
Verifies the 10 required prompt types, 13 intents, and 3 conversation modes.
"""

import json
import urllib.request
import pytest
from omniforge_engine.intent import (
    IntentClassifier,
    ExecutionRouter,
    ConversationMode,
    ExecutionPath,
    UserIntent,
    RoutingDecision,
)
from omniforge_engine.desktop.sidecar import DesktopSidecarServer


@pytest.fixture
def classifier():
    return IntentClassifier()


@pytest.fixture
def router(classifier):
    return ExecutionRouter(classifier)


class TestIntentClassification:
    """Verifies intent classification across all 13 categories."""

    def test_greetings(self, classifier):
        greetings = ["Hi", "Hello", "hey", "Hey there", "Good morning", "hello omniforge"]
        for g in greetings:
            intent, conf, reason = classifier.classify(g)
            assert intent == UserIntent.GREETING
            assert conf >= 0.95

    def test_general_conversation(self, classifier):
        conversations = [
            "How are you?",
            "What can you do?",
            "Who are you",
            "What are your capabilities?",
            "Thanks for the help",
            "Goodbye",
        ]
        for c in conversations:
            intent, conf, reason = classifier.classify(c)
            assert intent == UserIntent.GENERAL_CONVERSATION
            assert conf >= 0.85

    def test_code_analysis(self, classifier):
        queries = [
            "Explain this function.",
            "What does this function do?",
            "Analyze this class",
            "Inspect this method",
        ]
        for q in queries:
            intent, conf, reason = classifier.classify(q)
            assert intent == UserIntent.CODE_ANALYSIS

    def test_debugging(self, classifier):
        queries = [
            "Find the authentication bug.",
            "Fix this error.",
            "Why is this failing?",
            "Debug this crash",
            "Fix the NullPointerException in auth service",
        ]
        for q in queries:
            intent, conf, reason = classifier.classify(q)
            assert intent == UserIntent.DEBUGGING

    def test_multi_step_autonomous_task(self, classifier):
        queries = [
            "Build a React application.",
            "Build me a complete application",
            "Create a full application for tracking finances",
            "Develop an end-to-end user management system",
        ]
        for q in queries:
            intent, conf, reason = classifier.classify(q)
            assert intent == UserIntent.MULTI_STEP_AUTONOMOUS_TASK

    def test_tool_execution(self, classifier):
        queries = [
            "Run all tests.",
            "Run pytest",
            "Execute jest",
            "Run terminal command",
        ]
        for q in queries:
            intent, conf, reason = classifier.classify(q)
            assert intent == UserIntent.TOOL_EXECUTION

    def test_security_assessment(self, classifier):
        queries = [
            "Research this vulnerability.",
            "Scan for CVE vulnerabilities",
            "Perform a security audit",
            "Run semgrep on the codebase",
        ]
        for q in queries:
            intent, conf, reason = classifier.classify(q)
            assert intent == UserIntent.SECURITY_ASSESSMENT

    def test_code_modification(self, classifier):
        queries = [
            "Refactor this function",
            "Rename this class to UserManager",
            "Add error handling to the parser",
        ]
        for q in queries:
            intent, conf, reason = classifier.classify(q)
            assert intent == UserIntent.CODE_MODIFICATION

    def test_code_generation(self, classifier):
        queries = [
            "Write a function to calculate checksum",
            "Generate a React component for user avatar",
            "Create a helper script for data export",
        ]
        for q in queries:
            intent, conf, reason = classifier.classify(q)
            assert intent == UserIntent.CODE_GENERATION

    def test_project_analysis(self, classifier):
        queries = [
            "Analyze the project structure",
            "Give me an overview of this repo",
            "What dependencies are used in this project?",
        ]
        for q in queries:
            intent, conf, reason = classifier.classify(q)
            assert intent == UserIntent.PROJECT_ANALYSIS

    def test_technical_explanation(self, classifier):
        intent, conf, _ = classifier.classify("Explain how async/await works under the hood")
        assert intent == UserIntent.TECHNICAL_EXPLANATION

    def test_research(self, classifier):
        intent, conf, _ = classifier.classify("Research best practices for microfrontends")
        assert intent == UserIntent.RESEARCH


class TestExecutionRoutingAndFastPath:
    """Verifies fast path vs tool selection across all 10 required prompt types."""

    @pytest.mark.parametrize(
        "prompt,expected_intent,expected_fast_path",
        [
            ("Hi", UserIntent.GREETING, True),
            ("Hello", UserIntent.GREETING, True),
            ("How are you?", UserIntent.GENERAL_CONVERSATION, True),
            ("What can you do?", UserIntent.GENERAL_CONVERSATION, True),
            ("Explain this function.", UserIntent.CODE_ANALYSIS, False),
            ("Find the authentication bug.", UserIntent.DEBUGGING, False),
            ("Fix this error.", UserIntent.DEBUGGING, False),
            ("Build a React application.", UserIntent.MULTI_STEP_AUTONOMOUS_TASK, False),
            ("Run all tests.", UserIntent.TOOL_EXECUTION, False),
            ("Research this vulnerability.", UserIntent.SECURITY_ASSESSMENT, False),
        ],
    )
    def test_required_acceptance_prompts(self, router, prompt, expected_intent, expected_fast_path):
        decision = router.route(prompt, mode=ConversationMode.ASSISTED)
        assert decision.intent == expected_intent
        assert decision.fast_path == expected_fast_path
        if expected_fast_path:
            assert len(decision.allowed_tools) == 0, f"Fast path must execute 0 tools for '{prompt}'"
        else:
            assert len(decision.allowed_tools) > 0, f"Expected targeted tools for '{prompt}'"

    def test_chat_mode_strictly_disables_all_tools(self, router):
        """Chat mode must NEVER execute tools even for complex code or commands."""
        technical_prompts = [
            "Build a React application.",
            "Run all tests.",
            "Fix this error.",
            "Find the authentication bug.",
            "Run pytest",
            "Refactor this file",
        ]
        for p in technical_prompts:
            decision = router.route(p, mode=ConversationMode.CHAT)
            assert decision.mode == ConversationMode.CHAT
            assert decision.fast_path is True
            assert len(decision.allowed_tools) == 0
            assert decision.execution_path == ExecutionPath.FAST_PATH
            assert "Chat mode active" in decision.reasoning

    def test_autonomous_mode_for_multi_step_tasks(self, router):
        """Autonomous mode routes multi-step tasks to autonomous_loop."""
        decision = router.route("Build a React application.", mode=ConversationMode.AUTONOMOUS)
        assert decision.execution_path == ExecutionPath.AUTONOMOUS_LOOP
        assert decision.fast_path is False
        assert decision.can_modify_files is True
        assert "Autonomous engineering pipeline" in decision.reasoning

    def test_autonomous_mode_maintains_fast_path_for_greetings(self, router):
        """Autonomous mode must NOT trigger loops or tools for greetings."""
        decision = router.route("Hello there!", mode=ConversationMode.AUTONOMOUS)
        assert decision.execution_path == ExecutionPath.FAST_PATH
        assert decision.fast_path is True
        assert len(decision.allowed_tools) == 0
        assert decision.can_modify_files is False


class TestSidecarRoutingEndpoints:
    """Verifies sidecar HTTP API endpoints for intent routing."""

    def test_sidecar_classify_and_chat_route(self):
        server = DesktopSidecarServer(port=8991, auth_token="test-token-intent-999")
        server.start()
        try:
            # 1. Classify Greeting
            req1 = urllib.request.Request(
                "http://127.0.0.1:8991/api/intent/classify",
                data=json.dumps({"text": "Hi", "mode": "assisted"}).encode("utf-8"),
                headers={"X-Omniforge-Token": "test-token-intent-999", "Content-Type": "application/json"},
            )
            with urllib.request.urlopen(req1) as resp:
                data = json.loads(resp.read().decode("utf-8"))
                assert data["intent"] == "GREETING"
                assert data["fast_path"] is True
                assert data["allowed_tools"] == []

            # 2. Chat Route for Tool Execution
            req2 = urllib.request.Request(
                "http://127.0.0.1:8991/api/chat/route",
                data=json.dumps({"prompt": "Run all tests.", "mode": "assisted"}).encode("utf-8"),
                headers={"X-Omniforge-Token": "test-token-intent-999", "Content-Type": "application/json"},
            )
            with urllib.request.urlopen(req2) as resp:
                data2 = json.loads(resp.read().decode("utf-8"))
                assert data2["fast_path"] is False
                assert "terminal_command" in data2["allowed_tools"]
                assert data2["decision"]["intent"] == "TOOL_EXECUTION"
        finally:
            server.stop()
