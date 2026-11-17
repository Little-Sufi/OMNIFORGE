from __future__ import annotations
from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Dict, List, Optional


class LocalServerType(str, Enum):
    OLLAMA = "ollama"
    LMSTUDIO = "lmstudio"
    LLAMACPP = "llamacpp"
    VLLM = "vllm"
    LOCALAI = "localai"
    CUSTOM = "custom"


@dataclass
class LocalEndpointStatus:
    server_type: LocalServerType
    name: str
    base_url: str
    is_running: bool
    version: Optional[str] = None
    detected_models: List[str] = field(default_factory=list)
    latency_ms: float = 0.0
    error_detail: Optional[str] = None


@dataclass
class LocalModelParameters:
    context_length: int = 32768
    temperature: float = 0.2
    top_p: float = 0.95
    top_k: int = 40
    gpu_layers: Optional[int] = None
    threads: Optional[int] = None
    repeat_penalty: float = 1.1
    stop_tokens: List[str] = field(default_factory=list)


@dataclass
class AgentRoleMapping:
    role: str  # e.g., "planner", "coder", "reviewer", "terminal"
    assigned_provider_id: str
    assigned_model_id: str
    fallback_model_id: Optional[str] = None


@dataclass
class ModelDownloadProgress:
    model_name: str
    status: str  # "initializing", "downloading", "verifying", "completed", "failed"
    total_bytes: int = 0
    completed_bytes: int = 0
    percent: float = 0.0
    error_message: Optional[str] = None


@dataclass
class HardwareAssessment:
    total_ram_gb: float
    available_ram_gb: float
    has_gpu: bool
    gpu_name: Optional[str] = None
    recommended_quantization: str = "Q4_K_M"
    max_recommended_param_size: str = "14B"
