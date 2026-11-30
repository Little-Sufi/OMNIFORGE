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
    POLLINATIONS = "pollinations"
    GITHUB_MODELS = "github_models"
    SAMBANOVA = "sambanova"
    CLOUDFLARE = "cloudflare"
    COHERE = "cohere"
    SILICONFLOW = "siliconflow"
    CHUTES = "chutes"
    DEEPINFRA = "deepinfra"
    HYPERBOLIC = "hyperbolic"
    ELECTRONHUB = "electronhub"
    PUTER = "puter"
    G4F = "g4f"
    OLLAMA = "ollama"
    LMSTUDIO = "lmstudio"
    LLAMACPP = "llamacpp"
    VLLM = "vllm"
    LOCALAI = "localai"
    CUSTOM = "custom"


class ModelAvailabilityStatus(str, Enum):
    """
    Granular, independent availability lifecycle status of an AI model.
    Never confuse DISCOVERED with VERIFIED or ACTIVE.
    """
    DISCOVERED = "DISCOVERED"                       # Model exists in a catalogue/registry
    CONNECTED = "CONNECTED"                         # Provider credentials configured and reachability confirmed
    AVAILABLE = "AVAILABLE"                         # Provider confirms access to this specific model
    VERIFIED = "VERIFIED"                           # Real inference request succeeded
    ACTIVE = "ACTIVE"                               # Model is selected and currently in active service
    LOADED = "LOADED"                               # Local inference runtime has model weights loaded in memory
    UNAVAILABLE = "UNAVAILABLE"                     # Model is not accessible (404, not in account, or decommissioned)
    RATE_LIMITED = "RATE_LIMITED"                   # Provider returned HTTP 429 or quota limit
    AUTHENTICATION_FAILED = "AUTHENTICATION_FAILED" # Invalid API key or permission denied (HTTP 401/403)
    PROVIDER_OFFLINE = "PROVIDER_OFFLINE"           # Provider daemon or server is unreachable / timed out
    UNKNOWN = "UNKNOWN"                             # Availability has not been tested


@dataclass
class ModelVerificationRecord:
    """Historical and real-time verification record for an AI model."""
    model_id: str
    provider_id: str
    status: ModelAvailabilityStatus
    last_verified_at: float
    verification_method: str = "none"  # "metadata_check", "inference_probe", "local_runtime_query", "none"
    latency_ms: float = 0.0
    error_message: Optional[str] = None
    is_stale: bool = False
    details: Dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "model_id": self.model_id,
            "provider_id": self.provider_id,
            "status": self.status.value,
            "last_verified_at": self.last_verified_at,
            "verification_method": self.verification_method,
            "latency_ms": self.latency_ms,
            "error_message": self.error_message,
            "is_stale": self.is_stale,
            "details": self.details,
        }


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
    requires_api_key: bool = True
    default_model: Optional[str] = None
    headers: Dict[str, str] = field(default_factory=dict)
    timeout_seconds: float = 60.0
    organization_id: Optional[str] = None
    rate_limit_rpm: Optional[int] = None
