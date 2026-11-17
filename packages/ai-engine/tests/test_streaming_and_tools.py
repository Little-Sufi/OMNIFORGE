import json
import pytest
from omniforge_ai.types import (
    Message,
    ModelCapabilities,
    ProviderConfig,
    ProviderType,
    Role,
    StreamChunk,
    ToolCall,
    ToolDefinition
)
from omniforge_ai.adapters.openai_compatible import OpenAICompatibleAdapter, OpenAICompatibleProvider


def test_openai_payload_tools_and_schema():
    config = ProviderConfig(
        id="test_openai",
        name="Test OpenAI",
        provider_type=ProviderType.OPENAI,
        base_url="https://api.openai.com/v1"
    )
    provider = OpenAICompatibleProvider(config)
    adapter = OpenAICompatibleAdapter(provider, "gpt-4o", ModelCapabilities(supports_tools=True, supports_json_schema=True))

    messages = [
        Message(role=Role.USER, content="Generate weather tool call")
    ]
    tools = [
        ToolDefinition(
            name="get_weather",
            description="Fetches weather for city",
            parameters_schema={
                "type": "object",
                "properties": {"city": {"type": "string"}},
                "required": ["city"]
            }
        )
    ]
    schema = {"type": "object", "properties": {"success": {"type": "boolean"}}}

    payload = adapter._build_payload(messages, tools, temperature=0.1, max_tokens=500, json_schema=schema)

    assert payload["model"] == "gpt-4o"
    assert payload["temperature"] == 0.1
    assert payload["max_tokens"] == 500
    assert "tools" in payload
    assert payload["tools"][0]["function"]["name"] == "get_weather"
    assert "response_format" in payload
    assert payload["response_format"]["type"] == "json_schema"


def test_token_counting_multimodal():
    config = ProviderConfig(id="test", name="Test", provider_type=ProviderType.OPENAI, base_url="http://localhost")
    provider = OpenAICompatibleProvider(config)
    adapter = OpenAICompatibleAdapter(provider, "gpt-4o")

    from omniforge_ai.types import ImageContent
    messages = [
        Message(role=Role.USER, content=[
            "Describe this diagram: ",
            ImageContent(mime_type="image/png", url="https://example.com/diagram.png")
        ])
    ]

    tokens = adapter.count_tokens(messages)
    assert tokens >= 125  # Character estimate + image tokens
