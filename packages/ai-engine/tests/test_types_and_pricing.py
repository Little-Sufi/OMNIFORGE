import pytest
from omniforge_ai.types import (
    Message,
    Role,
    TokenUsage,
    ToolCall,
    ToolDefinition
)
from omniforge_ai.pricing import CostEstimator
from omniforge_ai.capabilities import CapabilityDetector


def test_token_cost_estimation_cloud():
    usage = TokenUsage(input_tokens=1_000_000, output_tokens=500_000, total_tokens=1_500_000)
    # Claude 3.5 Sonnet: $3.00 / 1M input, $15.00 / 1M output
    cost = CostEstimator.estimate_cost("claude-3-5-sonnet-20241022", usage, is_local=False)
    assert cost.input_cost == 3.00
    assert cost.output_cost == 7.50
    assert cost.total_cost == 10.50


def test_token_cost_estimation_local():
    usage = TokenUsage(input_tokens=2_000_000, output_tokens=1_000_000, total_tokens=3_000_000)
    cost = CostEstimator.estimate_cost("qwen2.5-coder:14b", usage, is_local=True)
    assert cost.total_cost == 0.0


def test_capability_detection_known_models():
    gpt4o_caps = CapabilityDetector.get_capabilities_for_model("gpt-4o")
    assert gpt4o_caps.supports_vision is True
    assert gpt4o_caps.supports_tools is True
    assert gpt4o_caps.context_window == 128000

    gemini_caps = CapabilityDetector.get_capabilities_for_model("gemini-1.5-pro")
    assert gemini_caps.supports_vision is True
    assert gemini_caps.context_window >= 1_000_000

    r1_caps = CapabilityDetector.get_capabilities_for_model("deepseek-reasoner")
    assert r1_caps.supports_reasoning_tokens is True


def test_capability_detection_heuristic():
    llava_caps = CapabilityDetector.get_capabilities_for_model("custom/my-local-llava-v1")
    assert llava_caps.supports_vision is True

    reasoner_caps = CapabilityDetector.get_capabilities_for_model("custom/model-r1-distill")
    assert reasoner_caps.supports_reasoning_tokens is True
