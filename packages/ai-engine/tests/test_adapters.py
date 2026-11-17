import pytest
from omniforge_ai.types import (
    Message,
    ProviderConfig,
    ProviderType,
    Role,
    ToolDefinition
)
from omniforge_ai.adapters.registry import DEFAULT_PROVIDERS, ProviderFactory
from omniforge_ai.adapters.anthropic import AnthropicAdapter, AnthropicProvider
from omniforge_ai.adapters.google import GoogleGeminiAdapter, GoogleGeminiProvider
from omniforge_ai.adapters.ollama import OllamaAdapter, OllamaProvider
from omniforge_ai.adapters.openai_compatible import OpenAICompatibleAdapter, OpenAICompatibleProvider


EXPECTED_20_PROVIDERS = [
    "openai", "anthropic", "google", "deepseek", "moonshot",
    "xai", "mistral", "groq", "openrouter", "together",
    "fireworks", "cerebras", "nvidia_nim", "huggingface",
    "ollama", "lmstudio", "llamacpp", "vllm", "localai", "custom"
]


def test_all_20_providers_registered():
    for p_id in EXPECTED_20_PROVIDERS:
        assert p_id in DEFAULT_PROVIDERS, f"Provider '{p_id}' missing from defaults."


def test_factory_creates_proper_provider_subclasses():
    # Anthropic
    anthro_prov = ProviderFactory.create_provider(DEFAULT_PROVIDERS["anthropic"])
    assert isinstance(anthro_prov, AnthropicProvider)
    anthro_adapt = ProviderFactory.create_adapter(anthro_prov, "claude-3-5-sonnet-20241022")
    assert isinstance(anthro_adapt, AnthropicAdapter)

    # Google
    google_prov = ProviderFactory.create_provider(DEFAULT_PROVIDERS["google"])
    assert isinstance(google_prov, GoogleGeminiProvider)
    google_adapt = ProviderFactory.create_adapter(google_prov, "gemini-1.5-pro")
    assert isinstance(google_adapt, GoogleGeminiAdapter)

    # Ollama
    ollama_prov = ProviderFactory.create_provider(DEFAULT_PROVIDERS["ollama"])
    assert isinstance(ollama_prov, OllamaProvider)
    ollama_adapt = ProviderFactory.create_adapter(ollama_prov, "qwen2.5-coder:14b")
    assert isinstance(ollama_adapt, OllamaAdapter)

    # OpenAI-compatible (DeepSeek, Groq, Mistral, LocalAI, vLLM, etc.)
    for generic_id in ["openai", "deepseek", "groq", "mistral", "vllm", "localai", "lmstudio"]:
        prov = ProviderFactory.create_provider(DEFAULT_PROVIDERS[generic_id])
        assert isinstance(prov, OpenAICompatibleProvider)
        adapt = ProviderFactory.create_adapter(prov)
        assert isinstance(adapt, OpenAICompatibleAdapter)


def test_multi_key_rotation_and_penalty():
    config = ProviderConfig(
        id="test_prov",
        name="Test Multi-Key Provider",
        provider_type=ProviderType.OPENAI,
        base_url="https://api.openai.com/v1",
        api_keys=["key_alpha", "key_beta", "key_gamma"]
    )
    provider = ProviderFactory.create_provider(config)

    assert provider.get_active_api_key() == "key_alpha"
    provider.rotate_key()
    assert provider.get_active_api_key() == "key_beta"
    provider.rotate_key()
    assert provider.get_active_api_key() == "key_gamma"

    # Penalty testing
    provider.mark_key_rate_limited(cool_down_seconds=100.0)  # Penalizes gamma, rotates to alpha
    assert provider.get_active_api_key() == "key_alpha"


def test_anthropic_payload_formatting():
    prov = ProviderFactory.create_provider(DEFAULT_PROVIDERS["anthropic"])
    adapt = ProviderFactory.create_adapter(prov, "claude-3-5-sonnet-20241022")

    messages = [
        Message(role=Role.SYSTEM, content="You are an autonomous architect."),
        Message(role=Role.USER, content="Hello")
    ]
    tools = [
        ToolDefinition(name="read_file", description="Reads file", parameters_schema={"type": "object"})
    ]

    payload = adapt._build_payload(messages, tools, temperature=0.0, max_tokens=1024)
    assert payload["system"] == "You are an autonomous architect."
    assert len(payload["messages"]) == 1
    assert payload["messages"][0]["role"] == "user"
    assert len(payload["tools"]) == 1
    assert payload["tools"][0]["name"] == "read_file"
