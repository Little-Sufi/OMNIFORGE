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
    """Adapter for local streaming Ollama /api/chat with automatic tool-fallback & <think> routing."""

    def __init__(self, provider: BaseProvider, model_id: str):
        super().__init__(provider, model_id)
        self._native_tools_unsupported = False

    async def generate_stream(
        self,
        messages: List[Message],
        tools: Optional[List[ToolDefinition]] = None,
        temperature: float = 0.2,
        max_tokens: Optional[int] = None,
        json_schema: Optional[Dict[str, Any]] = None,
    ) -> AsyncGenerator[StreamChunk, None]:
        url = f"{self.provider.base_url.rstrip('/')}/api/chat"
        use_tools = tools if (tools and not self._native_tools_unsupported) else None
        payload = self._build_payload(messages, use_tools, temperature, json_schema)

        async with httpx.AsyncClient(timeout=self.provider.config.timeout_seconds) as client:
            for attempt in range(2):
                try:
                    in_think_block = False
                    async with client.stream("POST", url, json=payload) as response:
                        if response.status_code == 400 and "tools" in payload and attempt == 0:
                            err_text = (await response.aread()).decode("utf-8", errors="ignore")
                            if "tool" in err_text.lower() or "support" in err_text.lower():
                                self._native_tools_unsupported = True
                                payload.pop("tools", None)
                                continue
                            raise ProviderUnavailableError(f"Ollama returned HTTP 400: {err_text}", provider_id=self.provider.provider_id)

                        if response.status_code != 200:
                            err_text = await response.aread()
                            err_str = err_text.decode("utf-8", errors="ignore")
                            if attempt == 0 and any(k in err_str.lower() for k in ("cudamalloc", "out of memory", "kv cache")):
                                payload.setdefault("options", {})["num_ctx"] = 2048
                                continue
                            raise ProviderUnavailableError(f"Ollama returned HTTP {response.status_code}: {err_str}", provider_id=self.provider.provider_id)

                        async for line in response.aiter_lines():
                            if not line:
                                continue
                            try:
                                chunk = json.loads(line)
                                msg = chunk.get("message", {})
                                raw_content = msg.get("content", "") or ""
                                thought_delta = msg.get("thinking", "") or ""
                                content_delta = ""

                                if raw_content:
                                    # Route <think>...</think> blocks emitted inline by DeepSeek R1 / QwQ into thought_delta
                                    remaining = raw_content
                                    while remaining:
                                        if in_think_block:
                                            end_idx = remaining.find("</think>")
                                            if end_idx == -1:
                                                thought_delta += remaining
                                                remaining = ""
                                            else:
                                                thought_delta += remaining[:end_idx]
                                                remaining = remaining[end_idx + 8:]
                                                in_think_block = False
                                        else:
                                            start_idx = remaining.find("<think>")
                                            if start_idx == -1:
                                                content_delta += remaining
                                                remaining = ""
                                            else:
                                                content_delta += remaining[:start_idx]
                                                remaining = remaining[start_idx + 7:]
                                                in_think_block = True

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
                                    thought_delta=thought_delta,
                                    tool_calls=tool_calls,
                                    is_finish=is_done,
                                    finish_reason="stop" if is_done else None,
                                    input_tokens=in_tokens,
                                    output_tokens=out_tokens
                                )
                            except json.JSONDecodeError:
                                continue
                        break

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

        import os
        raw_ctx = os.environ.get("OMNIFORGE_OLLAMA_NUM_CTX", "auto").strip().lower()
        if raw_ctx == "auto":
            low_m = self.model_id.lower()
            if any(k in low_m for k in ("14b", "20b", "27b", "32b", "70b", "72b")):
                num_ctx = 16384
            elif any(k in low_m for k in ("7b", "8b", "9b")):
                num_ctx = 8192
            else:
                num_ctx = 4096
        else:
            try:
                num_ctx = max(2048, int(raw_ctx))
            except ValueError:
                num_ctx = 4096

        payload: Dict[str, Any] = {
            "model": self.model_id,
            "messages": formatted,
            "stream": True,
            "options": {
                "temperature": temperature,
                "num_ctx": num_ctx,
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
