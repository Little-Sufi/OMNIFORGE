from typing import Dict, Optional
from .types import ModelCapabilities

KNOWN_CAPABILITIES: Dict[str, ModelCapabilities] = {
    # OpenAI
    "gpt-4o": ModelCapabilities(context_window=128000, max_output_tokens=16384, supports_tools=True, supports_vision=True, supports_streaming=True, supports_json_schema=True),
    "gpt-4o-mini": ModelCapabilities(context_window=128000, max_output_tokens=16384, supports_tools=True, supports_vision=True, supports_streaming=True, supports_json_schema=True),
    "o1": ModelCapabilities(context_window=200000, max_output_tokens=100000, supports_tools=True, supports_vision=True, supports_streaming=True, supports_json_schema=True, supports_reasoning_tokens=True),
    "o3-mini": ModelCapabilities(context_window=200000, max_output_tokens=100000, supports_tools=True, supports_vision=False, supports_streaming=True, supports_json_schema=True, supports_reasoning_tokens=True),

    # Anthropic
    "claude-3-5-sonnet-20241022": ModelCapabilities(context_window=200000, max_output_tokens=8192, supports_tools=True, supports_vision=True, supports_streaming=True, supports_json_schema=True, supports_reasoning_tokens=True),
    "claude-3-5-haiku-20241022": ModelCapabilities(context_window=200000, max_output_tokens=8192, supports_tools=True, supports_vision=False, supports_streaming=True, supports_json_schema=True),
    "claude-3-opus-20240229": ModelCapabilities(context_window=200000, max_output_tokens=4096, supports_tools=True, supports_vision=True, supports_streaming=True, supports_json_schema=True),

    # Google Gemini
    "gemini-1.5-pro": ModelCapabilities(context_window=2097152, max_output_tokens=8192, supports_tools=True, supports_vision=True, supports_streaming=True, supports_json_schema=True),
    "gemini-1.5-flash": ModelCapabilities(context_window=1048576, max_output_tokens=8192, supports_tools=True, supports_vision=True, supports_streaming=True, supports_json_schema=True),
    "gemini-2.0-flash": ModelCapabilities(context_window=1048576, max_output_tokens=8192, supports_tools=True, supports_vision=True, supports_streaming=True, supports_json_schema=True),

    # DeepSeek
    "deepseek-chat": ModelCapabilities(context_window=65536, max_output_tokens=8192, supports_tools=True, supports_vision=False, supports_streaming=True, supports_json_schema=True),
    "deepseek-reasoner": ModelCapabilities(context_window=65536, max_output_tokens=8192, supports_tools=False, supports_vision=False, supports_streaming=True, supports_json_schema=False, supports_reasoning_tokens=True),

    # Mistral
    "codestral-latest": ModelCapabilities(context_window=32768, max_output_tokens=8192, supports_tools=True, supports_vision=False, supports_streaming=True, supports_json_schema=True),
    "mistral-large-latest": ModelCapabilities(context_window=128000, max_output_tokens=8192, supports_tools=True, supports_vision=True, supports_streaming=True, supports_json_schema=True),

    # Local & Open Weights Defaults
    "qwen2.5-coder": ModelCapabilities(context_window=32768, max_output_tokens=8192, supports_tools=True, supports_vision=False, supports_streaming=True, supports_json_schema=True),
    "llama3": ModelCapabilities(context_window=8192, max_output_tokens=4096, supports_tools=True, supports_vision=False, supports_streaming=True, supports_json_schema=False),
    "llama3.1": ModelCapabilities(context_window=131072, max_output_tokens=8192, supports_tools=True, supports_vision=False, supports_streaming=True, supports_json_schema=True),
    "llava": ModelCapabilities(context_window=4096, max_output_tokens=2048, supports_tools=False, supports_vision=True, supports_streaming=True, supports_json_schema=False),
}


class CapabilityDetector:
    """Detects and infers capabilities for models across any provider."""

    @staticmethod
    def get_capabilities_for_model(model_id: str) -> ModelCapabilities:
        clean_name = model_id.split("/")[-1].lower()

        # Check direct lookup or partial match
        for key, caps in KNOWN_CAPABILITIES.items():
            if key in clean_name:
                return caps

        # Fallback conservative capability inference based on model naming patterns
        supports_vision = any(v in clean_name for v in ["vision", "vl", "omni", "4o", "llava", "multimodal"])
        supports_reasoning = any(r in clean_name for r in ["reasoner", "r1", "o1", "o3", "thinking", "qwq"])
        is_non_chat = any(k in clean_name for k in ["embed", "rerank", "bge", "nomic-embed", "whisper"])
        supports_tools = not is_non_chat and clean_name != "deepseek-reasoner"

        return ModelCapabilities(
            context_window=32768,
            max_output_tokens=4096,
            supports_tools=supports_tools,
            supports_vision=supports_vision,
            supports_streaming=True,
            supports_json_schema=True,
            supports_reasoning_tokens=supports_reasoning
        )
