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
        default_model="meta-llama/llama-3.3-70b-instruct:free",
        is_local=False
    ),

    # 9b. Pollinations AI (Zero-Key Free Online Endpoint)
    "pollinations": ProviderConfig(
        id="pollinations",
        name="Pollinations AI (Free No-Key)",
        provider_type=ProviderType.POLLINATIONS,
        base_url="https://text.pollinations.ai/openai",
        default_model="openai-fast",
        is_local=False,
        requires_api_key=False,
    ),

    # 9c. GitHub Models (Free Tier with GitHub PAT)
    "github_models": ProviderConfig(
        id="github_models",
        name="GitHub Models",
        provider_type=ProviderType.GITHUB_MODELS,
        base_url="https://models.github.ai/inference",
        default_model="deepseek/DeepSeek-R1",
        is_local=False,
        requires_api_key=True,
    ),

    # 9d. SambaNova Cloud
    "sambanova": ProviderConfig(
        id="sambanova",
        name="SambaNova Cloud",
        provider_type=ProviderType.SAMBANOVA,
        base_url="https://api.sambanova.ai/v1",
        default_model="Meta-Llama-3.3-70B-Instruct",
        is_local=False,
        requires_api_key=True,
    ),

    # 9e. Cohere OpenAI-Compatible
    "cohere": ProviderConfig(
        id="cohere",
        name="Cohere Cloud",
        provider_type=ProviderType.COHERE,
        base_url="https://api.cohere.ai/compatibility/v1",
        default_model="command-r-plus-08-2024",
        is_local=False,
        requires_api_key=True,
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
        default_model="llama-3.3-70b",
        is_local=False
    ),

    # 13. NVIDIA NIM
    "nvidia_nim": ProviderConfig(
        id="nvidia_nim",
        name="NVIDIA NIM Microservices",
        provider_type=ProviderType.NVIDIA_NIM,
        base_url="https://integrate.api.nvidia.com/v1",
        default_model="meta/llama-3.3-70b-instruct",
        is_local=False
    ),

    # 14. Hugging Face Router
    "huggingface": ProviderConfig(
        id="huggingface",
        name="Hugging Face Inference Router",
        provider_type=ProviderType.HUGGINGFACE,
        base_url="https://router.huggingface.co/v1",
        default_model="Qwen/Qwen2.5-Coder-32B-Instruct",
        is_local=False
    ),

    # 14b. SiliconFlow
    "siliconflow": ProviderConfig(
        id="siliconflow",
        name="SiliconFlow Cloud",
        provider_type=ProviderType.SILICONFLOW,
        base_url="https://api.siliconflow.cn/v1",
        default_model="Qwen/Qwen2.5-Coder-32B-Instruct",
        is_local=False
    ),

    # 14c. Chutes AI
    "chutes": ProviderConfig(
        id="chutes",
        name="Chutes AI Serverless",
        provider_type=ProviderType.CHUTES,
        base_url="https://llm.chutes.ai/v1",
        default_model="deepseek-ai/DeepSeek-R1",
        is_local=False
    ),

    # 14d. DeepInfra
    "deepinfra": ProviderConfig(
        id="deepinfra",
        name="DeepInfra OpenAI Gateway",
        provider_type=ProviderType.DEEPINFRA,
        base_url="https://api.deepinfra.com/v1/openai",
        default_model="deepseek-ai/DeepSeek-V3",
        is_local=False
    ),

    # 14e. Hyperbolic
    "hyperbolic": ProviderConfig(
        id="hyperbolic",
        name="Hyperbolic Inference Cloud",
        provider_type=ProviderType.HYPERBOLIC,
        base_url="https://api.hyperbolic.xyz/v1",
        default_model="Qwen/Qwen2.5-Coder-32B-Instruct",
        is_local=False
    ),

    # 14f. Cloudflare Workers AI (Account ID configurable in Base URL)
    "cloudflare": ProviderConfig(
        id="cloudflare",
        name="Cloudflare Workers AI",
        provider_type=ProviderType.CLOUDFLARE,
        base_url="https://api.cloudflare.com/client/v4/accounts/YOUR_ACCOUNT_ID/ai/v1",
        default_model="@cf/meta/llama-3.3-70b-instruct-fp8-fast",
        is_local=False
    ),

    # 14g. ElectronHub
    "electronhub": ProviderConfig(
        id="electronhub",
        name="ElectronHub Gateway",
        provider_type=ProviderType.ELECTRONHUB,
        base_url="https://api.electronhub.ai/v1",
        default_model="gpt-4o-mini",
        is_local=False
    ),

    # 14h. Puter AI Gateway
    "puter": ProviderConfig(
        id="puter",
        name="Puter AI Gateway",
        provider_type=ProviderType.PUTER,
        base_url="https://api.puter.com/puterai/openai/v1",
        default_model="gpt-4o-mini",
        is_local=False
    ),

    # 14i. G4F Local / Community Gateway
    "g4f": ProviderConfig(
        id="g4f",
        name="G4F Open Gateway (No-Key Local/Public)",
        provider_type=ProviderType.G4F,
        base_url="https://g4f.space/v1",
        default_model="gpt-4o-mini",
        is_local=False,
        requires_api_key=False,
    ),

    # 15. Ollama (default_model resolved dynamically from live /api/tags)
    "ollama": ProviderConfig(
        id="ollama",
        name="Ollama Local",
        provider_type=ProviderType.OLLAMA,
        base_url="http://127.0.0.1:11434",
        default_model=None,
        is_local=True,
        requires_api_key=False,
    ),

    # 16. LM Studio
    "lmstudio": ProviderConfig(
        id="lmstudio",
        name="LM Studio Local",
        provider_type=ProviderType.LMSTUDIO,
        base_url="http://127.0.0.1:1234/v1",
        default_model=None,
        is_local=True,
        requires_api_key=False,
    ),

    # 17. llama.cpp
    "llamacpp": ProviderConfig(
        id="llamacpp",
        name="llama.cpp Local Server",
        provider_type=ProviderType.LLAMACPP,
        base_url="http://127.0.0.1:8080/v1",
        default_model="default",
        is_local=True,
        requires_api_key=False,
    ),

    # 18. vLLM
    "vllm": ProviderConfig(
        id="vllm",
        name="vLLM Inference Engine",
        provider_type=ProviderType.VLLM,
        base_url="http://127.0.0.1:8000/v1",
        default_model="default",
        is_local=True,
        requires_api_key=False,
    ),

    # 19. LocalAI
    "localai": ProviderConfig(
        id="localai",
        name="LocalAI Local Server",
        provider_type=ProviderType.LOCALAI,
        base_url="http://127.0.0.1:8080/v1",
        default_model="default",
        is_local=True,
        requires_api_key=False,
    ),

    # 20. Custom OpenAI-compatible
    "custom": ProviderConfig(
        id="custom",
        name="Custom OpenAI Endpoint",
        provider_type=ProviderType.CUSTOM,
        base_url="http://localhost:8000/v1",
        default_model="custom-model",
        is_local=True,
        requires_api_key=False,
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
