from __future__ import annotations
import asyncio
from typing import Any, AsyncGenerator, Dict, List, Optional, Tuple
from .types import (
    ConnectionTestResult,
    CostEstimate,
    Message,
    ModelCapabilities,
    ProviderConfig,
    StreamChunk,
    TokenUsage,
    ToolDefinition
)
from .adapters.base import BaseModelAdapter, BaseProvider
from .adapters.registry import DEFAULT_PROVIDERS, ProviderFactory
from .exceptions import AIProviderError, ModelNotFoundError, ProviderUnavailableError


class UniversalModelClient:
    """The Universal AI Model Interface for OMNIFORGE.

    Enables the Agent Engine and other subsystems to interact with any AI provider
    through a single uniform API without any provider-specific code.
    """

    def __init__(self):
        self._providers: Dict[str, BaseProvider] = {}
        self._adapters: Dict[str, BaseModelAdapter] = {}  # key: f"{provider_id}:{model_id}"
        self._default_provider_id: str = "ollama"

        # Load default provider templates
        self._load_defaults()

    def _load_defaults(self) -> None:
        for p_id, p_conf in DEFAULT_PROVIDERS.items():
            self.register_provider(p_conf)

    def register_provider(self, config: ProviderConfig) -> BaseProvider:
        """Registers a new provider or updates an existing configuration."""
        provider = ProviderFactory.create_provider(config)
        self._providers[config.id] = provider
        # Evict old cached adapters for this provider
        prefix = f"{config.id}:"
        self._adapters = {k: v for k, v in self._adapters.items() if not k.startswith(prefix)}
        return provider

    def unregister_provider(self, provider_id: str) -> bool:
        """Removes a provider from the active registry."""
        if provider_id in self._providers:
            del self._providers[provider_id]
            prefix = f"{provider_id}:"
            self._adapters = {k: v for k, v in self._adapters.items() if not k.startswith(prefix)}
            return True
        return False

    def get_provider(self, provider_id: str) -> Optional[BaseProvider]:
        return self._providers.get(provider_id)

    def list_providers(self) -> List[ProviderConfig]:
        return [p.config for p in self._providers.values()]

    def set_default_provider(self, provider_id: str) -> None:
        if provider_id not in self._providers:
            raise ProviderUnavailableError(f"Provider '{provider_id}' is not registered.")
        self._default_provider_id = provider_id

    def resolve_adapter(self, model_spec: Optional[str] = None) -> Tuple[BaseModelAdapter, str]:
        """Resolves model specification string into an adapter and canonical model ID.

        Accepts:
          - "provider_id/model_id" (e.g. "anthropic/claude-3-5-sonnet-20241022", "ollama/qwen2.5-coder")
          - "model_id" (searches providers or uses default provider)
          - None (uses default provider and default model)
        """
        if not model_spec:
            provider = self._providers.get(self._default_provider_id)
            if not provider:
                raise ProviderUnavailableError("No default provider configured.")
            model_id = provider.config.default_model or "default"
            provider_id = provider.provider_id
        elif "/" in model_spec:
            provider_id, model_id = model_spec.split("/", 1)
            provider = self._providers.get(provider_id)
            if not provider:
                raise ProviderUnavailableError(f"Provider '{provider_id}' in spec '{model_spec}' is not registered.")
        else:
            # Check if model_spec is a provider ID directly
            if model_spec in self._providers:
                provider = self._providers[model_spec]
                provider_id = provider.provider_id
                model_id = provider.config.default_model or "default"
            else:
                # Use default provider with specified model ID
                provider = self._providers.get(self._default_provider_id)
                if not provider:
                    raise ProviderUnavailableError("No default provider configured.")
                provider_id = provider.provider_id
                model_id = model_spec

        cache_key = f"{provider_id}:{model_id}"
        if cache_key not in self._adapters:
            adapter = ProviderFactory.create_adapter(provider, model_id)
            self._adapters[cache_key] = adapter

        return self._adapters[cache_key], model_id

    async def stream_completion(
        self,
        messages: List[Message],
        model_spec: Optional[str] = None,
        tools: Optional[List[ToolDefinition]] = None,
        temperature: float = 0.2,
        max_tokens: Optional[int] = None,
        json_schema: Optional[Dict[str, Any]] = None,
    ) -> AsyncGenerator[StreamChunk, None]:
        """Universal streaming completion entry point for the agent engine."""
        adapter, canonical_model_id = self.resolve_adapter(model_spec)

        total_input_chars = sum(len(m.content) if isinstance(m.content, str) else 200 for m in messages)
        estimated_in_tokens = adapter.count_tokens(messages)
        accumulated_out_tokens = 0

        async for chunk in adapter.generate_stream(
            messages=messages,
            tools=tools,
            temperature=temperature,
            max_tokens=max_tokens,
            json_schema=json_schema
        ):
            if chunk.delta_text:
                accumulated_out_tokens += max(1, len(chunk.delta_text) // 4)

            # Ensure usage is computed if provider didn't emit it in the stream
            if chunk.is_finish:
                if chunk.input_tokens == 0:
                    chunk.input_tokens = estimated_in_tokens
                if chunk.output_tokens == 0:
                    chunk.output_tokens = accumulated_out_tokens

            yield chunk

    async def test_provider(self, provider_id: str) -> ConnectionTestResult:
        """Tests connectivity and discovers models for the specified provider."""
        provider = self.get_provider(provider_id)
        if not provider:
            return ConnectionTestResult(
                success=False,
                latency_ms=0.0,
                error_message=f"Provider '{provider_id}' is not registered."
            )
        return await provider.test_connection()

    async def test_all_providers(self) -> Dict[str, ConnectionTestResult]:
        """Tests connectivity across all registered providers concurrently."""
        results: Dict[str, ConnectionTestResult] = {}
        tasks = []
        p_ids = list(self._providers.keys())

        for p_id in p_ids:
            tasks.append(self.test_provider(p_id))

        outcomes = await asyncio.gather(*tasks, return_exceptions=True)
        for p_id, outcome in zip(p_ids, outcomes):
            if isinstance(outcome, Exception):
                results[p_id] = ConnectionTestResult(success=False, latency_ms=0.0, error_message=str(outcome))
            else:
                results[p_id] = outcome

        return results
