from __future__ import annotations
from abc import ABC, abstractmethod
import time
from typing import Any, AsyncGenerator, Dict, List, Optional
import httpx

from ..types import (
    ConnectionTestResult,
    CostEstimate,
    Message,
    ModelCapabilities,
    ProviderConfig,
    StreamChunk,
    TokenUsage,
    ToolDefinition
)
from ..pricing import CostEstimator
from ..capabilities import CapabilityDetector
from ..exceptions import (
    AuthenticationError,
    ProviderUnavailableError,
    RateLimitError
)


class BaseProvider(ABC):
    """Abstract Base Class for all AI Providers."""

    def __init__(self, config: ProviderConfig):
        self.config = config
        self._is_available: bool = False
        self._current_key_idx: int = 0
        self._key_penalties: Dict[int, float] = {}  # key_idx -> penalty_until_timestamp
        self._last_latency_ms: float = 0.0

    @property
    def provider_id(self) -> str:
        return self.config.id

    @property
    def name(self) -> str:
        return self.config.name

    @property
    def base_url(self) -> str:
        return self.config.base_url

    @property
    def is_available(self) -> bool:
        return self._is_available

    @property
    def latency_ms(self) -> float:
        return self._last_latency_ms

    def get_active_api_key(self) -> Optional[str]:
        """Returns the next non-penalized API key from the multi-key pool."""
        if not self.config.api_keys:
            return None

        total_keys = len(self.config.api_keys)
        now = time.time()

        for _ in range(total_keys):
            idx = self._current_key_idx % total_keys
            penalty_until = self._key_penalties.get(idx, 0.0)
            if now >= penalty_until:
                return self.config.api_keys[idx]
            self._current_key_idx += 1

        # All keys currently penalized; return current key anyway
        return self.config.api_keys[self._current_key_idx % total_keys]

    def rotate_key(self) -> None:
        """Rotates to the next available API key."""
        if self.config.api_keys:
            self._current_key_idx = (self._current_key_idx + 1) % len(self.config.api_keys)

    def mark_key_rate_limited(self, cool_down_seconds: float = 60.0) -> None:
        """Applies a temporary penalty window to the current key on HTTP 429."""
        if self.config.api_keys:
            idx = self._current_key_idx % len(self.config.api_keys)
            self._key_penalties[idx] = time.time() + cool_down_seconds
            self.rotate_key()

    @abstractmethod
    async def initialize(self) -> None:
        """Performs initial connectivity check and credential verification."""
        pass

    @abstractmethod
    async def health_check(self) -> bool:
        """Probes the provider endpoint and updates availability status."""
        pass

    @abstractmethod
    async def discover_models(self) -> List[str]:
        """Discovers available models from the provider endpoint where supported."""
        pass

    @abstractmethod
    async def test_connection(self) -> ConnectionTestResult:
        """Executes a full connection test, returning latency and detected models."""
        pass


class BaseModelAdapter(ABC):
    """Abstract Base Class for Model Inference Adapters."""

    def __init__(self, provider: BaseProvider, model_id: str, capabilities: Optional[ModelCapabilities] = None):
        self.provider = provider
        self.model_id = model_id
        self.capabilities = capabilities or CapabilityDetector.get_capabilities_for_model(model_id)

    @abstractmethod
    async def generate_stream(
        self,
        messages: List[Message],
        tools: Optional[List[ToolDefinition]] = None,
        temperature: float = 0.2,
        max_tokens: Optional[int] = None,
        json_schema: Optional[Dict[str, Any]] = None,
    ) -> AsyncGenerator[StreamChunk, None]:
        """Streams tokens and tool calls from the underlying model."""
        pass

    def count_tokens(self, messages: List[Message]) -> int:
        """Calculates an approximate token count for prompt budgeting."""
        total_chars = 0
        for m in messages:
            if isinstance(m.content, str):
                total_chars += len(m.content)
            elif isinstance(m.content, list):
                for part in m.content:
                    if isinstance(part, str):
                        total_chars += len(part)
                    else:
                        total_chars += 500  # Image token estimate
        # Standard heuristic: ~4 characters per token
        return max(1, total_chars // 4)

    def estimate_cost(self, usage: TokenUsage) -> CostEstimate:
        """Estimates cost for token usage on this model."""
        return CostEstimator.estimate_cost(self.model_id, usage, is_local=self.provider.config.is_local)
