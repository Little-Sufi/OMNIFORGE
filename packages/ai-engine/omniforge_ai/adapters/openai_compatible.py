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
    AuthenticationError,
    ProviderUnavailableError,
    RateLimitError,
    ToolCallError
)
from .base import BaseModelAdapter, BaseProvider


class OpenAICompatibleProvider(BaseProvider):
    """Generic provider for any OpenAI-compliant API endpoint."""

    async def initialize(self) -> None:
        try:
            res = await self.test_connection()
            self._is_available = res.success
            self._last_latency_ms = res.latency_ms
        except Exception:
            self._is_available = False

    async def health_check(self) -> bool:
        start = time.perf_counter()
        try:
            async with httpx.AsyncClient(timeout=self.config.timeout_seconds) as client:
                headers = self._build_headers()
                # Query /models endpoint
                url = f"{self.config.base_url.rstrip('/')}/models"
                response = await client.get(url, headers=headers)
                self._last_latency_ms = (time.perf_counter() - start) * 1000.0
                self._is_available = (response.status_code == 200)
                return self._is_available
        except Exception:
            self._is_available = False
            return False

    def _extract_model_ids(self, payload: Any) -> List[str]:
        """Extracts model IDs from either OpenAI {'data': [...]} or array [...] payloads."""
        if isinstance(payload, dict):
            raw_list = payload.get("data", [])
        elif isinstance(payload, list):
            raw_list = payload
        else:
            raw_list = []
        models: List[str] = []
        for m in raw_list:
            if isinstance(m, str):
                models.append(m)
            elif isinstance(m, dict):
                mid = m.get("id") or m.get("name")
                if mid:
                    models.append(mid)
        return sorted(set(models))

    async def discover_models(self) -> List[str]:
        if not self.config.is_local and self.config.requires_api_key and not self.get_active_api_key():
            return []
        headers = self._build_headers()
        url = f"{self.config.base_url.rstrip('/')}/models"
        try:
            async with httpx.AsyncClient(timeout=min(self.config.timeout_seconds, 12.0)) as client:
                resp = await client.get(url, headers=headers)
                if resp.status_code == 200:
                    return self._extract_model_ids(resp.json())
                return []
        except Exception:
            return []

    async def test_connection(self) -> ConnectionTestResult:
        start = time.perf_counter()
        if not self.config.is_local and self.config.requires_api_key and not self.get_active_api_key():
            return ConnectionTestResult(
                success=False,
                latency_ms=0.0,
                available_models=[],
                error_message=f"No API key configured for provider '{self.name}'."
            )

        headers = self._build_headers()
        url = f"{self.config.base_url.rstrip('/')}/models"
        try:
            async with httpx.AsyncClient(timeout=min(self.config.timeout_seconds, 12.0)) as client:
                resp = await client.get(url, headers=headers)
                latency = (time.perf_counter() - start) * 1000.0
                if resp.status_code == 200:
                    models = self._extract_model_ids(resp.json())
                    self._is_available = True
                    self._last_latency_ms = round(latency, 2)
                    return ConnectionTestResult(
                        success=True,
                        latency_ms=round(latency, 2),
                        available_models=models,
                        error_message=None
                    )
                elif resp.status_code in (401, 403):
                    self._is_available = False
                    return ConnectionTestResult(
                        success=False,
                        latency_ms=round(latency, 2),
                        available_models=[],
                        error_message=f"Authentication failed (HTTP {resp.status_code}): Invalid or unauthorized API key."
                    )
                elif resp.status_code == 429:
                    self._is_available = False
                    return ConnectionTestResult(
                        success=False,
                        latency_ms=round(latency, 2),
                        available_models=[],
                        error_message="Rate limit exceeded (HTTP 429)."
                    )
                else:
                    self._is_available = False
                    return ConnectionTestResult(
                        success=False,
                        latency_ms=round(latency, 2),
                        available_models=[],
                        error_message=f"Provider returned HTTP {resp.status_code}: {resp.text[:200]}"
                    )
        except Exception as e:
            latency = (time.perf_counter() - start) * 1000.0
            self._is_available = False
            return ConnectionTestResult(
                success=False,
                latency_ms=round(latency, 2),
                available_models=[],
                error_message=f"Connection failed: {str(e)}"
            )

    def _build_headers(self) -> Dict[str, str]:
        headers = {
            "Content-Type": "application/json",
            **self.config.headers
        }
        key = self.get_active_api_key()
        if key:
            headers["Authorization"] = f"Bearer {key}"
        if self.config.organization_id:
            headers["OpenAI-Organization"] = self.config.organization_id
        return headers


class OpenAICompatibleAdapter(BaseModelAdapter):
    """Adapter for OpenAI-compatible streaming chat completions."""

    async def generate_stream(
        self,
        messages: List[Message],
        tools: Optional[List[ToolDefinition]] = None,
        temperature: float = 0.2,
        max_tokens: Optional[int] = None,
        json_schema: Optional[Dict[str, Any]] = None,
    ) -> AsyncGenerator[StreamChunk, None]:
        base = self.provider.base_url.rstrip("/")
        url = base if base.endswith("/chat/completions") else (base if base.endswith("/openai") else f"{base}/chat/completions")
        provider = self.provider  # type: OpenAICompatibleProvider
        headers = provider._build_headers()

        payload = self._build_payload(messages, tools, temperature, max_tokens, json_schema)

        async with httpx.AsyncClient(timeout=self.provider.config.timeout_seconds) as client:
            for attempt in range(3):
                try:
                    async with client.stream("POST", url, headers=headers, json=payload) as response:
                        if response.status_code == 401:
                            raise AuthenticationError("Invalid or missing API key", provider_id=self.provider.provider_id)
                        if response.status_code in (429, 503):
                            err_text = (await response.aread()).decode("utf-8", errors="ignore")
                            is_free_tier = (self.provider.provider_id == "pollinations") or (":free" in self.model_id)
                            if is_free_tier and attempt < 2:
                                import asyncio as _aio
                                await _aio.sleep(2.5 * (attempt + 1))
                                continue
                            if response.status_code == 429:
                                self.provider.mark_key_rate_limited()
                                raise RateLimitError(f"Rate limit / quota exceeded (HTTP 429): {err_text[:180]}", provider_id=self.provider.provider_id)
                            raise ProviderUnavailableError(f"Service temporarily unavailable (HTTP 503): {err_text[:180]}", provider_id=self.provider.provider_id, status_code=503)
                        if response.status_code != 200:
                            err_text = (await response.aread()).decode("utf-8", errors="ignore")
                            if response.status_code == 402 and "FREE_LIMIT" in err_text:
                                raise RateLimitError(f"Free cloud rate limit: {err_text[:220]}", provider_id=self.provider.provider_id)
                            raise ProviderUnavailableError(f"Provider returned error {response.status_code}: {err_text}", provider_id=self.provider.provider_id, status_code=response.status_code)

                        content_type = (response.headers.get("content-type") or "").lower()
                        if "application/json" in content_type or not payload.get("stream", True):
                            raw_body = await response.aread()
                            data = json.loads(raw_body.decode("utf-8", errors="ignore"))
                            choice = (data.get("choices") or [{}])[0]
                            msg = choice.get("message", {})
                            parsed_calls = None
                            if msg.get("tool_calls"):
                                parsed_calls = []
                                for idx, tc in enumerate(msg["tool_calls"]):
                                    fn = tc.get("function", {})
                                    raw_args = fn.get("arguments", "{}")
                                    try:
                                        args = json.loads(raw_args) if isinstance(raw_args, str) else raw_args
                                    except Exception:
                                        args = {"raw": raw_args}
                                    parsed_calls.append(ToolCall(id=tc.get("id", f"call_{idx}"), name=fn.get("name", ""), arguments=args))
                            usage = data.get("usage") or {}
                            yield StreamChunk(
                                delta_text=msg.get("content") or "",
                                thought_delta=msg.get("reasoning") or msg.get("reasoning_content") or "",
                                tool_calls=parsed_calls,
                                is_finish=True,
                                finish_reason=choice.get("finish_reason") or "stop",
                                input_tokens=usage.get("prompt_tokens", 0),
                                output_tokens=usage.get("completion_tokens", 0),
                            )
                            return

                        # Stream Server-Sent Events (SSE)
                        active_tool_calls: Dict[int, Dict[str, Any]] = {}
                        emitted_finish = False

                        async for line in response.aiter_lines():
                            if not line or not line.startswith("data: "):
                                continue
                            data_str = line[6:].strip()
                            if data_str == "[DONE]":
                                if not emitted_finish:
                                    emitted_finish = True
                                    yield StreamChunk(is_finish=True, finish_reason="stop")
                                break

                            try:
                                chunk = json.loads(data_str)
                                choices = chunk.get("choices") or []
                                if not choices:
                                    continue
                                choice = choices[0]
                                delta = choice.get("delta", {})
                                content_delta = delta.get("content") or ""
                                thought_delta = delta.get("reasoning_content") or delta.get("reasoning") or ""
                                finish_reason = choice.get("finish_reason")

                                # Handle streaming tool calls
                                delta_tools = delta.get("tool_calls")
                                parsed_calls = None
                                if delta_tools:
                                    for tc in delta_tools:
                                        idx = tc.get("index", 0)
                                        if idx not in active_tool_calls:
                                            active_tool_calls[idx] = {
                                                "id": tc.get("id", f"call_{idx}"),
                                                "name": tc.get("function", {}).get("name", ""),
                                                "arguments": ""
                                            }
                                        if "function" in tc:
                                            if tc["function"].get("name") and not active_tool_calls[idx]["name"]:
                                                active_tool_calls[idx]["name"] = tc["function"]["name"]
                                            if "arguments" in tc["function"] and tc["function"]["arguments"]:
                                                active_tool_calls[idx]["arguments"] += tc["function"]["arguments"]

                                    if finish_reason:
                                        parsed_calls = []
                                        for tc_dict in active_tool_calls.values():
                                            try:
                                                args = json.loads(tc_dict["arguments"])
                                            except Exception:
                                                args = {"raw": tc_dict["arguments"]}
                                            parsed_calls.append(ToolCall(id=tc_dict["id"], name=tc_dict["name"], arguments=args))

                                usage = chunk.get("usage")
                                in_tokens = usage.get("prompt_tokens", 0) if usage else 0
                                out_tokens = usage.get("completion_tokens", 0) if usage else 0

                                if finish_reason:
                                    emitted_finish = True

                                yield StreamChunk(
                                    delta_text=content_delta,
                                    thought_delta=thought_delta,
                                    tool_calls=parsed_calls,
                                    is_finish=bool(finish_reason),
                                    finish_reason=finish_reason,
                                    input_tokens=in_tokens,
                                    output_tokens=out_tokens
                                )
                            except json.JSONDecodeError:
                                continue

                        if not emitted_finish:
                            final_calls = None
                            if active_tool_calls:
                                final_calls = []
                                for tc_dict in active_tool_calls.values():
                                    try:
                                        args = json.loads(tc_dict["arguments"])
                                    except Exception:
                                        args = {"raw": tc_dict["arguments"]}
                                    final_calls.append(ToolCall(id=tc_dict["id"], name=tc_dict["name"], arguments=args))
                            yield StreamChunk(tool_calls=final_calls, is_finish=True, finish_reason="stop")
                            return
                        return

                except httpx.ConnectError as e:
                    if attempt < 2 and self.provider.provider_id == "pollinations":
                        import asyncio as _aio
                        await _aio.sleep(1.5)
                        continue
                    raise ProviderUnavailableError(f"Connection failed: {str(e)}", provider_id=self.provider.provider_id)
                except httpx.TimeoutException as e:
                    raise ProviderUnavailableError(f"Request timed out: {str(e)}", provider_id=self.provider.provider_id)

    def _build_payload(
        self,
        messages: List[Message],
        tools: Optional[List[ToolDefinition]],
        temperature: float,
        max_tokens: Optional[int],
        json_schema: Optional[Dict[str, Any]]
    ) -> Dict[str, Any]:
        formatted_messages = []
        for msg in messages:
            item: Dict[str, Any] = {"role": msg.role.value}
            if isinstance(msg.content, str):
                item["content"] = msg.content
            elif isinstance(msg.content, list):
                # Multimodal parts
                parts = []
                for p in msg.content:
                    if isinstance(p, str):
                        parts.append({"type": "text", "text": p})
                    else:
                        if p.url:
                            parts.append({"type": "image_url", "image_url": {"url": p.url}})
                        elif p.base64_data:
                            parts.append({"type": "image_url", "image_url": {"url": f"data:{p.mime_type};base64,{p.base64_data}"}})
                item["content"] = parts

            if msg.name:
                item["name"] = msg.name
            if msg.tool_call_id:
                item["tool_call_id"] = msg.tool_call_id
            if msg.tool_calls:
                item["tool_calls"] = [
                    {
                        "id": tc.id,
                        "type": "function",
                        "function": {"name": tc.name, "arguments": json.dumps(tc.arguments)}
                    }
                    for tc in msg.tool_calls
                ]
            formatted_messages.append(item)

        payload: Dict[str, Any] = {
            "model": self.model_id,
            "messages": formatted_messages,
            "temperature": temperature,
            "stream": False if self.provider.provider_id == "pollinations" else True,
        }

        if max_tokens:
            payload["max_tokens"] = max_tokens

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
            payload["tool_choice"] = "auto"

        if json_schema and self.capabilities.supports_json_schema:
            payload["response_format"] = {
                "type": "json_schema",
                "json_schema": {"schema": json_schema, "name": "response_schema", "strict": True}
            }

        return payload
