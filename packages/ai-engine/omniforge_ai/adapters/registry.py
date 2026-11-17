from typing import Dict, List, Optional
from ..types import ProviderConfig, ProviderType
from .base import BaseModelAdapter, BaseProvider
from .openai_compatible import OpenAICompatibleAdapter, OpenAICompatibleProvider
from .anthropic import AnthropicAdapter, AnthropicProvider
from .google import GoogleGeminiAdapter, GoogleGeminiProvider
from .ollama import OllamaAdapter, OllamaProvider


# Default standard configurations for all 20 initial providers
DEFAULT_PROVIDERS: Dict[str, ProviderConfig] = {
    # 1. OpenAI
    "openai": ProviderConfig(
        id="openai",
        name="OpenAI Cloud",
        provider_type=ProviderType.OPENAI,
        base_url="https://api.openai.com/v1",
        default_model="gpt-4o",
        is_local=False
    ),

    # 2. Anthropic
    "anthropic": ProviderConfig(
        id="anthropic",
        name="Anthropic Cloud",
        provider_type=ProviderType.ANTHROPIC,
        base_url="https://api.anthropic.com/v1",
        default_model="claude-3-5-sonnet-20241022",
        is_local=False
    ),

    # 3. Google Gemini
    "google": ProviderConfig(
        id="google",
        name="Google Gemini",
        provider_type=ProviderType.GOOGLE,
        base_url="https://generativelanguage.googleapis.com/v1beta",
        default_model="gemini-1.5-pro",
        is_local=False
    ),

    # 4. DeepSeek
    "deepseek": ProviderConfig(
        id="deepseek",
        name="DeepSeek Cloud",
        provider_type=ProviderType.DEEPSEEK,
        base_url="https://api.deepseek.com/v1",
        default_model="deepseek-chat",
        is_local=False
    ),

    # 5. Moonshot / Kimi
    "moonshot": ProviderConfig(
        id="moonshot",
        name="Moonshot AI (Kimi)",
        provider_type=ProviderType.MOONSHOT,
        base_url="https://api.moonshot.cn/v1",
        default_model="moonshot-v1-32k",
        is_local=False
    ),

    # 6. xAI
    "xai": ProviderConfig(
        id="xai",
        name="xAI Grok",
        provider_type=ProviderType.XAI,
        base_url="https://api.x.ai/v1",
        default_model="grok-2-1212",
        is_local=False
    ),

    # 7. Mistral
    "mistral": ProviderConfig(
        id="mistral",
        name="Mistral AI",
        provider_type=ProviderType.MISTRAL,
        base_url="https://api.mistral.ai/v1",
        default_model="codestral-latest",
        is_local=False
    ),

    # 8. Groq
    "groq": ProviderConfig(
        id="groq",
        name="Groq Cloud LPU",
        provider_type=ProviderType.GROQ,
        base_url="https://api.groq.com/openai/v1",
        default_model="llama-3.3-70b-versatile",
        is_local=False
    ),

    # 9. OpenRouter
    "openrouter": ProviderConfig(
        id="openrouter",
        name="OpenRouter Gateway",
        provider_type=ProviderType.OPENROUTER,
        base_url="https://openrouter.ai/api/v1",
        default_model="anthropic/claude-3.5-sonnet",
        is_local=False
    ),

    # 10. Together AI
    "together": ProviderConfig(
        id="together",
        name="Together AI",
        provider_type=ProviderType.TOGETHER,
        base_url="https://api.together.xyz/v1",
        default_model="meta-llama/Meta-Llama-3.1-70B-Instruct-Turbo",
        is_local=False
    ),

    # 11. Fireworks AI
    "fireworks": ProviderConfig(
        id="fireworks",
        name="Fireworks AI",
        provider_type=ProviderType.FIREWORKS,
        base_url="https://api.fireworks.ai/inference/v1",
        default_model="accounts/fireworks/models/llama-v3p1-70b-instruct",
        is_local=False
    ),

    # 12. Cerebras
    "cerebras": ProviderConfig(
        id="cerebras",
        name="Cerebras Wafer Scale",
        provider_type=ProviderType.CEREBRAS,
        base_url="https://api.cerebras.ai/v1",
        default_model="llama3.1-70b",
        is_local=False
    ),

    # 13. NVIDIA NIM
    "nvidia_nim": ProviderConfig(
        id="nvidia_nim",
        name="NVIDIA NIM Microservices",
        provider_type=ProviderType.NVIDIA_NIM,
        base_url="https://integrate.api.nvidia.com/v1",
        default_model="meta/llama-3.1-70b-instruct",
        is_local=False
    ),

    # 14. Hugging Face
    "huggingface": ProviderConfig(
        id="huggingface",
        name="Hugging Face TGI",
        provider_type=ProviderType.HUGGINGFACE,
        base_url="https://api-inference.huggingface.co/v1",
        default_model="meta-llama/Meta-Llama-3-8B-Instruct",
        is_local=False
    ),

    # 15. Ollama
    "ollama": ProviderConfig(
        id="ollama",
        name="Ollama Local",
        provider_type=ProviderType.OLLAMA,
        base_url="http://127.0.0.1:11434",
        default_model="qwen2.5-coder:14b",
        is_local=True
    ),

    # 16. LM Studio
    "lmstudio": ProviderConfig(
        id="lmstudio",
        name="LM Studio Local",
        provider_type=ProviderType.LMSTUDIO,
        base_url="http://127.0.0.1:1234/v1",
        default_model="deepseek-r1-distill-qwen-14b",
        is_local=True
    ),

    # 17. llama.cpp
    "llamacpp": ProviderConfig(
        id="llamacpp",
        name="llama.cpp Local Server",
        provider_type=ProviderType.LLAMACPP,
        base_url="http://127.0.0.1:8080/v1",
        default_model="default",
        is_local=True
    ),

    # 18. vLLM
    "vllm": ProviderConfig(
        id="vllm",
        name="vLLM Inference Engine",
        provider_type=ProviderType.VLLM,
        base_url="http://127.0.0.1:8000/v1",
        default_model="default",
        is_local=True
    ),

    # 19. LocalAI
    "localai": ProviderConfig(
        id="localai",
        name="LocalAI Local Server",
        provider_type=ProviderType.LOCALAI,
        base_url="http://127.0.0.1:8080/v1",
        default_model="default",
        is_local=True
    ),

    # 20. Custom OpenAI-compatible
    "custom": ProviderConfig(
        id="custom",
        name="Custom OpenAI Endpoint",
        provider_type=ProviderType.CUSTOM,
        base_url="http://localhost:8000/v1",
        default_model="custom-model",
        is_local=True
    )
}


class ProviderFactory:
    """Factory creating appropriate providers and adapters."""

    @staticmethod
    def create_provider(config: ProviderConfig) -> BaseProvider:
        if config.provider_type == ProviderType.ANTHROPIC:
            return AnthropicProvider(config)
        elif config.provider_type == ProviderType.GOOGLE:
            return GoogleGeminiProvider(config)
        elif config.provider_type == ProviderType.OLLAMA:
            return OllamaProvider(config)
        else:
            # All other providers conform to the standardized OpenAI-compatible API
            return OpenAICompatibleProvider(config)

    @staticmethod
    def create_adapter(provider: BaseProvider, model_id: Optional[str] = None) -> BaseModelAdapter:
        target_model = model_id or provider.config.default_model or "default"

        if isinstance(provider, AnthropicProvider):
            return AnthropicAdapter(provider, target_model)
        elif isinstance(provider, GoogleGeminiProvider):
            return GoogleGeminiAdapter(provider, target_model)
        elif isinstance(provider, OllamaProvider):
            return OllamaAdapter(provider, target_model)
        else:
            return OpenAICompatibleAdapter(provider, target_model)
