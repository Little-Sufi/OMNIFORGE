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
    RateLimitError
)
from .base import BaseModelAdapter, BaseProvider


class AnthropicProvider(BaseProvider):
    """Provider adapter for Anthropic Claude Cloud API."""

    async def initialize(self) -> None:
        res = await self.test_connection()
        self._is_available = res.success
        self._last_latency_ms = res.latency_ms

    async def health_check(self) -> bool:
        res = await self.test_connection()
        self._is_available = res.success
        self._last_latency_ms = res.latency_ms
        return res.success

    async def discover_models(self) -> List[str]:
        # Anthropic doesn't have a public dynamic model list endpoint; return standard registry
        return [
            "claude-3-5-sonnet-20241022",
            "claude-3-5-haiku-20241022",
            "claude-3-opus-20240229"
        ]

    async def test_connection(self) -> ConnectionTestResult:
        start = time.perf_counter()
        key = self.get_active_api_key()
        if not key:
            return ConnectionTestResult(
                success=False,
                latency_ms=0.0,
                available_models=[],
                error_message="No Anthropic API key configured."
            )

        headers = self._build_headers()
        url = f"{self.config.base_url.rstrip('/')}/messages"

        # Send minimal ping
        payload = {
            "model": self.config.default_model or "claude-3-5-haiku-20241022",
            "max_tokens": 1,
            "messages": [{"role": "user", "content": "ping"}]
        }

        try:
            async with httpx.AsyncClient(timeout=10.0) as client:
                resp = await client.post(url, headers=headers, json=payload)
                latency = (time.perf_counter() - start) * 1000.0

                if resp.status_code == 200:
                    return ConnectionTestResult(
                        success=True,
                        latency_ms=round(latency, 2),
                        available_models=await self.discover_models()
                    )
                elif resp.status_code == 401:
                    return ConnectionTestResult(
                        success=False,
                        latency_ms=round(latency, 2),
                        error_message="Invalid Anthropic API Key (HTTP 401)"
                    )
                elif resp.status_code == 429:
                    return ConnectionTestResult(
                        success=False,
                        latency_ms=round(latency, 2),
                        error_message="Anthropic rate limit exceeded (HTTP 429)"
                    )
                else:
                    return ConnectionTestResult(
                        success=False,
                        latency_ms=round(latency, 2),
                        error_message=f"Anthropic returned HTTP {resp.status_code}: {resp.text}"
                    )
        except Exception as e:
            latency = (time.perf_counter() - start) * 1000.0
            return ConnectionTestResult(
                success=False,
                latency_ms=round(latency, 2),
                error_message=str(e)
            )

    def _build_headers(self) -> Dict[str, str]:
        headers = {
            "Content-Type": "application/json",
            "anthropic-version": "2023-06-01",
            **self.config.headers
        }
        key = self.get_active_api_key()
        if key:
            headers["x-api-key"] = key
        return headers


class AnthropicAdapter(BaseModelAdapter):
    """Adapter for Anthropic streaming Messages API."""

    async def generate_stream(
        self,
        messages: List[Message],
        tools: Optional[List[ToolDefinition]] = None,
        temperature: float = 0.2,
        max_tokens: Optional[int] = None,
        json_schema: Optional[Dict[str, Any]] = None,
    ) -> AsyncGenerator[StreamChunk, None]:
        url = f"{self.provider.base_url.rstrip('/')}/messages"
        provider = self.provider  # type: AnthropicProvider
        headers = provider._build_headers()

        payload = self._build_payload(messages, tools, temperature, max_tokens)

        async with httpx.AsyncClient(timeout=self.provider.config.timeout_seconds) as client:
            try:
                async with client.stream("POST", url, headers=headers, json=payload) as response:
                    if response.status_code == 401:
                        raise AuthenticationError("Invalid Anthropic API key", provider_id=self.provider.provider_id)
                    if response.status_code == 429:
                        self.provider.mark_key_rate_limited()
                        raise RateLimitError("Anthropic rate limit exceeded", provider_id=self.provider.provider_id)
                    if response.status_code != 200:
                        err_text = await response.aread()
                        raise ProviderUnavailableError(f"Anthropic returned HTTP {response.status_code}: {err_text.decode('utf-8', errors='ignore')}", provider_id=self.provider.provider_id)

                    current_tool_id = ""
                    current_tool_name = ""
                    current_tool_input = ""
                    in_tokens = 0
                    out_tokens = 0

                    async for line in response.aiter_lines():
                        if not line or not line.startswith("data: "):
                            continue
                        data_str = line[6:].strip()
                        try:
                            event = json.loads(data_str)
                            event_type = event.get("type")

                            if event_type == "message_start":
                                usage = event.get("message", {}).get("usage", {})
                                in_tokens = usage.get("input_tokens", 0)

                            elif event_type == "content_block_start":
                                block = event.get("content_block", {})
                                if block.get("type") == "tool_use":
                                    current_tool_id = block.get("id", "")
                                    current_tool_name = block.get("name", "")
                                    current_tool_input = ""

                            elif event_type == "content_block_delta":
                                delta = event.get("delta", {})
                                delta_type = delta.get("type")
                                if delta_type == "text_delta":
                                    yield StreamChunk(delta_text=delta.get("text", ""))
                                elif delta_type == "thinking_delta":
                                    yield StreamChunk(thought_delta=delta.get("thinking", ""))
                                elif delta_type == "input_json_delta":
                                    current_tool_input += delta.get("partial_json", "")

                            elif event_type == "content_block_stop":
                                if current_tool_name:
                                    try:
                                        args = json.loads(current_tool_input)
                                    except Exception:
                                        args = {"raw": current_tool_input}

                                    yield StreamChunk(
                                        tool_calls=[ToolCall(id=current_tool_id, name=current_tool_name, arguments=args)]
                                    )
                                    current_tool_id = ""
                                    current_tool_name = ""
                                    current_tool_input = ""

                            elif event_type == "message_delta":
                                usage = event.get("usage", {})
                                out_tokens = usage.get("output_tokens", 0)
                                finish_reason = event.get("delta", {}).get("stop_reason")
                                yield StreamChunk(
                                    is_finish=bool(finish_reason),
                                    finish_reason=finish_reason,
                                    input_tokens=in_tokens,
                                    output_tokens=out_tokens
                                )

                        except json.JSONDecodeError:
                            continue

            except httpx.ConnectError as e:
                raise ProviderUnavailableError(f"Connection failed: {str(e)}", provider_id=self.provider.provider_id)
            except httpx.TimeoutException as e:
                raise ProviderUnavailableError(f"Request timed out: {str(e)}", provider_id=self.provider.provider_id)

    def _build_payload(
        self,
        messages: List[Message],
        tools: Optional[List[ToolDefinition]],
        temperature: float,
        max_tokens: Optional[int]
    ) -> Dict[str, Any]:
        system_prompts = []
        anthropic_messages = []

        for msg in messages:
            if msg.role == Role.SYSTEM:
                if isinstance(msg.content, str):
                    system_prompts.append(msg.content)
            elif msg.role in (Role.USER, Role.ASSISTANT):
                item: Dict[str, Any] = {"role": msg.role.value}
                if isinstance(msg.content, str):
                    item["content"] = msg.content
                elif isinstance(msg.content, list):
                    blocks = []
                    for part in msg.content:
                        if isinstance(part, str):
                            blocks.append({"type": "text", "text": part})
                        elif part.base64_data:
                            blocks.append({
                                "type": "image",
                                "source": {
                                    "type": "base64",
                                    "media_type": part.mime_type,
                                    "data": part.base64_data
                                }
                            })
                    item["content"] = blocks
                anthropic_messages.append(item)
            elif msg.role == Role.TOOL:
                anthropic_messages.append({
                    "role": "user",
                    "content": [
                        {
                            "type": "tool_result",
                            "tool_use_id": msg.tool_call_id or "call_unknown",
                            "content": msg.content if isinstance(msg.content, str) else str(msg.content)
                        }
                    ]
                })

        payload: Dict[str, Any] = {
            "model": self.model_id,
            "messages": anthropic_messages,
            "max_tokens": max_tokens or self.capabilities.max_output_tokens,
            "temperature": temperature,
            "stream": True
        }

        if system_prompts:
            payload["system"] = "\n\n".join(system_prompts)

        if tools and self.capabilities.supports_tools:
            payload["tools"] = [
                {
                    "name": t.name,
                    "description": t.description,
                    "input_schema": t.parameters_schema
                }
                for t in tools
            ]

        return payload
