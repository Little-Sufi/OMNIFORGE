"""
Unit tests validating all 14 node types supported by the OMNIFORGE Workflow Engine.
"""

import pytest
from omniforge_engine.workflows import (
    NodeExecutionDispatcher,
    NodeExecutionStatus,
    WorkflowNode,
    WorkflowNodeType,
)


@pytest.mark.asyncio
async def test_all_fourteen_node_types_execution():
    variables = {}

    nodes_to_test = [
        WorkflowNode(node_type=WorkflowNodeType.AI_AGENT, name="Architect", config={"role": "software_architect", "prompt": "Design API"}),
        WorkflowNode(node_type=WorkflowNodeType.MODEL_SELECTION, name="ModelConfig", config={"provider": "anthropic", "model": "claude-3-7-sonnet"}),
        WorkflowNode(node_type=WorkflowNodeType.MCP_TOOL, name="MCPRead", config={"server_name": "filesystem", "tool_name": "read"}),
        WorkflowNode(node_type=WorkflowNodeType.API_REQUEST, name="OutboundAPI", config={"url": "https://api.github.com", "method": "GET"}),
        WorkflowNode(node_type=WorkflowNodeType.FILE_OPERATION, name="WriteFile", config={"operation": "write", "path": "test.txt", "content": "hello"}),
        WorkflowNode(node_type=WorkflowNodeType.TERMINAL_COMMAND, name="EchoCmd", config={"command": "echo 'Hello World'"}),
        WorkflowNode(node_type=WorkflowNodeType.BROWSER_ACTION, name="NavigateWeb", config={"action": "navigate", "url": "http://localhost:3000"}),
        WorkflowNode(node_type=WorkflowNodeType.CONDITION, name="CheckFlag", config={"expression": "1 + 1 == 2"}),
        WorkflowNode(node_type=WorkflowNodeType.LOOP, name="IterateList", config={"items": ["a", "b", "c"]}),
        WorkflowNode(node_type=WorkflowNodeType.DELAY, name="SleepStep", config={"seconds": 0.01}),
        WorkflowNode(node_type=WorkflowNodeType.HUMAN_APPROVAL, name="ApprovalGate", config={"prompt": "Confirm deploy"}),
        WorkflowNode(node_type=WorkflowNodeType.TESTING, name="RunPytest", config={"test_suite": "unit"}),
        WorkflowNode(node_type=WorkflowNodeType.GIT_OPERATION, name="GitStatus", config={"operation": "status"}),
        WorkflowNode(node_type=WorkflowNodeType.NOTIFICATION, name="NotifySlack", config={"message": "Build passed", "channel": "in_app"}),
    ]

    assert len(nodes_to_test) == 14

    for node in nodes_to_test:
        result = await NodeExecutionDispatcher.execute_node(node, variables)
        assert result.status == NodeExecutionStatus.SUCCESS
        assert result.output is not None
        assert result.duration_ms >= 0.0

    # Verify model selection updated variables
    assert variables.get("current_model") == "claude-3-7-sonnet"
    assert variables.get("current_provider") == "anthropic"
