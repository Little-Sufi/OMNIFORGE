import json
import time
from typing import Any, AsyncGenerator, Dict, List, Optional
import httpx

from ..types import (
    ConnectionTestResult,
    Message,
    ModelCapabilities,
    ProviderConfig,
    Role,
    StreamChunk,
    ToolCall,
    ToolDefinition
)
from ..exceptions import (
    ProviderUnavailableError
)
from .base import BaseModelAdapter, BaseProvider


class OllamaProvider(BaseProvider):
    """Provider adapter for local Ollama instances."""

    async def initialize(self) -> None:
        res = await self.test_connection()
        self._is_available = res.success
        self._last_latency_ms = res.latency_ms

    async def health_check(self) -> bool:
        start = time.perf_counter()
        try:
            async with httpx.AsyncClient(timeout=2.0) as client:
                resp = await client.get(f"{self.config.base_url.rstrip('/')}/api/tags")
                self._last_latency_ms = (time.perf_counter() - start) * 1000.0
                self._is_available = (resp.status_code == 200)
                return self._is_available
        except Exception:
            self._is_available = False
            return False

    async def discover_models(self) -> List[str]:
        """Discovers installed models on the local Ollama instance via /api/tags."""
        try:
            async with httpx.AsyncClient(timeout=3.0) as client:
                resp = await client.get(f"{self.config.base_url.rstrip('/')}/api/tags")
                if resp.status_code == 200:
                    data = resp.json()
                    return [m["name"] for m in data.get("models", []) if "name" in m]
                return []
        except Exception:
            return []

    async def discover_detailed_models(self) -> List[Dict[str, Any]]:
        """
        Discovers detailed metadata for models installed on Ollama.
        Accurately flags cloud models (e.g. kimi-k2.5:cloud) vs on-disk weights.
        """
        loaded = set(await self.get_loaded_models())
        try:
            async with httpx.AsyncClient(timeout=3.0) as client:
                resp = await client.get(f"{self.config.base_url.rstrip('/')}/api/tags")
                if resp.status_code == 200:
                    data = resp.json()
                    results = []
                    for m in data.get("models", []):
                        name = m.get("name", "")
                        if not name:
                            continue
                        size = m.get("size", 0)
                        details = m.get("details") or {}
                        remote_host = m.get("remote_host", "")
                        remote_model = m.get("remote_model", "")
                        fmt = details.get("format", "")
                        is_cloud = bool(remote_host) or (":cloud" in name) or (size < 1000 and not fmt)

                        results.append({
                            "name": name,
                            "identifier": m.get("digest", "")[:12],
                            "full_digest": m.get("digest", ""),
                            "family": details.get("family", ""),
                            "format": fmt if fmt else ("cloud-pointer" if is_cloud else "unknown"),
                            "parameter_size": details.get("parameter_size", ""),
                            "quantization_level": details.get("quantization_level", ""),
                            "context_length": details.get("context_length", 32768),
                            "disk_size_bytes": size,
                            "modified_at": m.get("modified_at", ""),
                            "is_cloud_model": is_cloud,
                            "category": "Ollama Cloud Model" if is_cloud else "Installed Local Model",
                            "hosting_type": "Cloud-hosted via Ollama" if is_cloud else "Local open-weight (on-disk)",
                            "is_loaded": name in loaded,
                            "remote_host": remote_host if is_cloud else None,
                            "remote_model": remote_model if is_cloud else None,
                        })
                    return results
                return []
        except Exception:
            return []

    async def get_loaded_models(self) -> List[str]:
        """Queries currently loaded/running models in VRAM/RAM via /api/ps."""
        try:
            async with httpx.AsyncClient(timeout=2.0) as client:
                resp = await client.get(f"{self.config.base_url.rstrip('/')}/api/ps")
                if resp.status_code == 200:
                    data = resp.json()
                    return [m["name"] for m in data.get("models", []) if "name" in m]
                return []
        except Exception:
            return []

    async def test_connection(self) -> ConnectionTestResult:
        start = time.perf_counter()
        is_healthy = await self.health_check()
        latency = (time.perf_counter() - start) * 1000.0
        if not is_healthy:
            self._is_available = False
            return ConnectionTestResult(
                success=False,
                latency_ms=round(latency, 2),
                available_models=[],
                error_message="Ollama daemon not reachable on configured port."
            )

        models = await self.discover_models()
        self._is_available = True
        return ConnectionTestResult(
            success=True,
            latency_ms=round(latency, 2),
            available_models=models,
            error_message=None
        )


class OllamaAdapter(BaseModelAdapter):
    """Adapter for local streaming Ollama /api/chat."""

    async def generate_stream(
        self,
        messages: List[Message],
        tools: Optional[List[ToolDefinition]] = None,
        temperature: float = 0.2,
        max_tokens: Optional[int] = None,
        json_schema: Optional[Dict[str, Any]] = None,
    ) -> AsyncGenerator[StreamChunk, None]:
        url = f"{self.provider.base_url.rstrip('/')}/api/chat"

        payload = self._build_payload(messages, tools, temperature, json_schema)

        async with httpx.AsyncClient(timeout=self.provider.config.timeout_seconds) as client:
            try:
                async with client.stream("POST", url, json=payload) as response:
                    if response.status_code != 200:
                        err_text = await response.aread()
                        raise ProviderUnavailableError(f"Ollama returned HTTP {response.status_code}: {err_text.decode('utf-8')}", provider_id=self.provider.provider_id)

                    async for line in response.aiter_lines():
                        if not line:
                            continue
                        try:
                            chunk = json.loads(line)
                            msg = chunk.get("message", {})
                            content_delta = msg.get("content", "")
                            is_done = chunk.get("done", False)

                            tool_calls = None
                            raw_calls = msg.get("tool_calls")
                            if raw_calls:
                                tool_calls = []
                                for tc in raw_calls:
                                    fn = tc.get("function", {})
                                    tool_calls.append(ToolCall(
                                        id=f"call_{fn.get('name')}_{int(time.time()*1000)}",
                                        name=fn.get("name", ""),
                                        arguments=fn.get("arguments", {})
                                    ))

                            in_tokens = chunk.get("prompt_eval_count", 0)
                            out_tokens = chunk.get("eval_count", 0)

                            yield StreamChunk(
                                delta_text=content_delta,
                                tool_calls=tool_calls,
                                is_finish=is_done,
                                finish_reason="stop" if is_done else None,
                                input_tokens=in_tokens,
                                output_tokens=out_tokens
                            )
                        except json.JSONDecodeError:
                            continue

            except httpx.ConnectError as e:
                raise ProviderUnavailableError(f"Cannot connect to local Ollama daemon: {str(e)}", provider_id=self.provider.provider_id)
            except httpx.TimeoutException as e:
                raise ProviderUnavailableError(f"Ollama inference timed out: {str(e)}", provider_id=self.provider.provider_id)

    def _build_payload(
        self,
        messages: List[Message],
        tools: Optional[List[ToolDefinition]],
        temperature: float,
        json_schema: Optional[Dict[str, Any]]
    ) -> Dict[str, Any]:
        formatted = []
        for m in messages:
            item = {"role": m.role.value, "content": m.content if isinstance(m.content, str) else str(m.content)}
            formatted.append(item)

        payload: Dict[str, Any] = {
            "model": self.model_id,
            "messages": formatted,
            "stream": True,
            "options": {
                "temperature": temperature
            }
        }

        if tools and self.capabilities.supports_tools:
            payload["tools"] = [
                {
                    "type": "function",
                    "function": {
                        "name": t.name,
                        "description": t.description,
                        "parameters": t.parameters_schema
                    }
                }
                for t in tools
            ]

        if json_schema and self.capabilities.supports_json_schema:
            payload["format"] = "json"

        return payload
