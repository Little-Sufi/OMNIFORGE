from __future__ import annotations
from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Dict, List, Optional, Union
from pydantic import BaseModel, Field


class Role(str, Enum):
    SYSTEM = "system"
    USER = "user"
    ASSISTANT = "assistant"
    TOOL = "tool"


class ProviderType(str, Enum):
    OPENAI = "openai"
    ANTHROPIC = "anthropic"
    GOOGLE = "google"
    DEEPSEEK = "deepseek"
    MOONSHOT = "moonshot"
    XAI = "xai"
    MISTRAL = "mistral"
    GROQ = "groq"
    OPENROUTER = "openrouter"
    TOGETHER = "together"
    FIREWORKS = "fireworks"
    CEREBRAS = "cerebras"
    NVIDIA_NIM = "nvidia_nim"
    HUGGINGFACE = "huggingface"
    OLLAMA = "ollama"
    LMSTUDIO = "lmstudio"
    LLAMACPP = "llamacpp"
    VLLM = "vllm"
    LOCALAI = "localai"
    CUSTOM = "custom"


@dataclass
class ToolDefinition:
    name: str
    description: str
    parameters_schema: Dict[str, Any] = field(default_factory=dict)


@dataclass
class ToolCall:
    id: str
    name: str
    arguments: Dict[str, Any] = field(default_factory=dict)


@dataclass
class ImageContent:
    mime_type: str
    base64_data: Optional[str] = None
    url: Optional[str] = None


@dataclass
class Message:
    role: Role
    content: Union[str, List[Union[str, ImageContent]]]
    name: Optional[str] = None
    tool_calls: Optional[List[ToolCall]] = None
    tool_call_id: Optional[str] = None


@dataclass
class StreamChunk:
    delta_text: str = ""
    thought_delta: str = ""
    tool_calls: Optional[List[ToolCall]] = None
    is_finish: bool = False
    finish_reason: Optional[str] = None
    input_tokens: int = 0
    output_tokens: int = 0


@dataclass
class ModelCapabilities:
    context_window: int = 32768
    max_output_tokens: int = 4096
    supports_tools: bool = True
    supports_vision: bool = False
    supports_streaming: bool = True
    supports_json_schema: bool = False
    supports_reasoning_tokens: bool = False


@dataclass
class TokenUsage:
    input_tokens: int = 0
    output_tokens: int = 0
    total_tokens: int = 0
    cached_tokens: int = 0


@dataclass
class CostEstimate:
    input_cost: float = 0.0
    output_cost: float = 0.0
    total_cost: float = 0.0
    currency: str = "USD"


@dataclass
class ConnectionTestResult:
    success: bool
    latency_ms: float
    available_models: List[str] = field(default_factory=list)
    error_message: Optional[str] = None
    capabilities_detected: Optional[ModelCapabilities] = None


@dataclass
class ProviderConfig:
    id: str
    name: str
    provider_type: ProviderType
    base_url: str
    api_keys: List[str] = field(default_factory=list)
    is_local: bool = False
    default_model: Optional[str] = None
    headers: Dict[str, str] = field(default_factory=dict)
    timeout_seconds: float = 60.0
    organization_id: Optional[str] = None
    rate_limit_rpm: Optional[int] = None
