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


class GoogleGeminiProvider(BaseProvider):
    """Provider adapter for Google Gemini API."""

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
        key = self.get_active_api_key()
        if not key:
            return ["gemini-1.5-pro", "gemini-1.5-flash", "gemini-2.0-flash"]

        url = f"{self.config.base_url.rstrip('/')}/models?key={key}"
        try:
            async with httpx.AsyncClient(timeout=10.0) as client:
                resp = await client.get(url)
                if resp.status_code == 200:
                    data = resp.json()
                    models = [
                        m["name"].replace("models/", "")
                        for m in data.get("models", [])
                        if "generateContent" in m.get("supportedGenerationMethods", [])
                    ]
                    return sorted(models)
        except Exception:
            pass
        return ["gemini-1.5-pro", "gemini-1.5-flash", "gemini-2.0-flash"]

    async def test_connection(self) -> ConnectionTestResult:
        start = time.perf_counter()
        key = self.get_active_api_key()
        if not key:
            return ConnectionTestResult(
                success=False,
                latency_ms=0.0,
                available_models=[],
                error_message="No Google Gemini API key configured."
            )

        url = f"{self.config.base_url.rstrip('/')}/models?key={key}"
        try:
            async with httpx.AsyncClient(timeout=10.0) as client:
                resp = await client.get(url)
                latency = (time.perf_counter() - start) * 1000.0
                if resp.status_code == 200:
                    models = await self.discover_models()
                    return ConnectionTestResult(
                        success=True,
                        latency_ms=round(latency, 2),
                        available_models=models
                    )
                else:
                    return ConnectionTestResult(
                        success=False,
                        latency_ms=round(latency, 2),
                        error_message=f"Google returned HTTP {resp.status_code}: {resp.text}"
                    )
        except Exception as e:
            latency = (time.perf_counter() - start) * 1000.0
            return ConnectionTestResult(
                success=False,
                latency_ms=round(latency, 2),
                error_message=str(e)
            )


class GoogleGeminiAdapter(BaseModelAdapter):
    """Adapter for Google Gemini streamGenerateContent API."""

    async def generate_stream(
        self,
        messages: List[Message],
        tools: Optional[List[ToolDefinition]] = None,
        temperature: float = 0.2,
        max_tokens: Optional[int] = None,
        json_schema: Optional[Dict[str, Any]] = None,
    ) -> AsyncGenerator[StreamChunk, None]:
        key = self.provider.get_active_api_key()
        model_name = self.model_id if "/" not in self.model_id else self.model_id.split("/")[-1]
        url = f"{self.provider.base_url.rstrip('/')}/models/{model_name}:streamGenerateContent?alt=sse&key={key}"

        payload = self._build_payload(messages, tools, temperature, max_tokens)

        async with httpx.AsyncClient(timeout=self.provider.config.timeout_seconds) as client:
            try:
                async with client.stream("POST", url, json=payload) as response:
                    if response.status_code == 400:
                        err_text = await response.aread()
                        raise ProviderUnavailableError(f"Bad Request: {err_text.decode('utf-8')}", provider_id=self.provider.provider_id)
                    if response.status_code == 403:
                        raise AuthenticationError("Invalid Google Gemini API key", provider_id=self.provider.provider_id)
                    if response.status_code == 429:
                        self.provider.mark_key_rate_limited()
                        raise RateLimitError("Google Gemini rate limit exceeded", provider_id=self.provider.provider_id)
                    if response.status_code != 200:
                        err_text = await response.aread()
                        raise ProviderUnavailableError(f"Google Gemini error {response.status_code}: {err_text.decode('utf-8')}", provider_id=self.provider.provider_id)

                    async for line in response.aiter_lines():
                        if not line or not line.startswith("data: "):
                            continue
                        data_str = line[6:].strip()
                        try:
                            chunk = json.loads(data_str)
                            candidates = chunk.get("candidates", [])
                            if not candidates:
                                continue
                            candidate = candidates[0]
                            parts = candidate.get("content", {}).get("parts", [])

                            content_delta = ""
                            tool_calls = []

                            for p in parts:
                                if "text" in p:
                                    content_delta += p["text"]
                                if "functionCall" in p:
                                    fc = p["functionCall"]
                                    tool_calls.append(ToolCall(
                                        id=f"call_{fc.get('name')}_{int(time.time()*1000)}",
                                        name=fc.get("name", ""),
                                        arguments=fc.get("args", {})
                                    ))

                            finish_reason = candidate.get("finishReason")
                            usage = chunk.get("usageMetadata", {})
                            in_tokens = usage.get("promptTokenCount", 0)
                            out_tokens = usage.get("candidatesTokenCount", 0)

                            yield StreamChunk(
                                delta_text=content_delta,
                                tool_calls=tool_calls if tool_calls else None,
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
        system_instruction = None
        gemini_contents = []

        for msg in messages:
            if msg.role == Role.SYSTEM:
                if isinstance(msg.content, str):
                    system_instruction = {"parts": [{"text": msg.content}]}
            elif msg.role == Role.USER:
                parts = []
                if isinstance(msg.content, str):
                    parts.append({"text": msg.content})
                elif isinstance(msg.content, list):
                    for part in msg.content:
                        if isinstance(part, str):
                            parts.append({"text": part})
                        elif part.base64_data:
                            parts.append({
                                "inlineData": {
                                    "mimeType": part.mime_type,
                                    "data": part.base64_data
                                }
                            })
                gemini_contents.append({"role": "user", "parts": parts})
            elif msg.role == Role.ASSISTANT:
                parts = []
                if isinstance(msg.content, str) and msg.content:
                    parts.append({"text": msg.content})
                if msg.tool_calls:
                    for tc in msg.tool_calls:
                        parts.append({
                            "functionCall": {
                                "name": tc.name,
                                "args": tc.arguments
                            }
                        })
                gemini_contents.append({"role": "model", "parts": parts})
            elif msg.role == Role.TOOL:
                gemini_contents.append({
                    "role": "function",
                    "parts": [
                        {
                            "functionResponse": {
                                "name": msg.name or "tool_response",
                                "response": {"result": msg.content}
                            }
                        }
                    ]
                })

        payload: Dict[str, Any] = {
            "contents": gemini_contents,
            "generationConfig": {
                "temperature": temperature,
                "maxOutputTokens": max_tokens or self.capabilities.max_output_tokens
            }
        }

        if system_instruction:
            payload["systemInstruction"] = system_instruction

        if tools and self.capabilities.supports_tools:
            payload["tools"] = [
                {
                    "functionDeclarations": [
                        {
                            "name": t.name,
                            "description": t.description,
                            "parameters": t.parameters_schema
                        }
                        for t in tools
                    ]
                }
            ]

        return payload
