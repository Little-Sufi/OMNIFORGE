from __future__ import annotations
from typing import Dict, List, Optional, Tuple
from ..exceptions import AIProviderError
from .types import LocalEndpointStatus, LocalServerType


class OfflineInferenceUnavailableError(AIProviderError):
    """Raised when Offline Engineering Mode is active but no local inference endpoint is functional."""

    def __init__(
        self,
        attempted_endpoints: List[LocalEndpointStatus],
        requested_model: Optional[str] = None
    ):
        lines = [
            "================================================================================",
            " OMNIFORGE OFFLINE ENGINEERING MODE — NO LOCAL INFERENCE ENDPOINTS AVAILABLE",
            "================================================================================",
            "",
            "Offline Engineering Mode is active: all outbound cloud API calls are strictly blocked.",
            f"Requested model: '{requested_model or 'Default Local Model'}'",
            "",
            "Probed Local Endpoints Summary:"
        ]

        for ep in attempted_endpoints:
            status = "RUNNING" if ep.is_running else "UNREACHABLE"
            lines.append(f"  • {ep.name} ({ep.base_url}): [{status}]")
            if ep.error_detail:
                lines.append(f"    Detail: {ep.error_detail}")

        lines.extend([
            "",
            "Resolution & Setup Steps:",
            "  1. Ensure a local LLM daemon is running:",
            "     - Ollama:    Install from https://ollama.com and run 'ollama serve'",
            "     - LM Studio: Launch LM Studio and start Local Server on port 1234",
            "     - vLLM:      Run 'vllm serve <model_id> --port 8000'",
            "     - llama.cpp: Run './llama-server -m <model.gguf> --port 8080'",
            "",
            "  2. Pull a recommended coding model:",
            "     $ ollama pull qwen2.5-coder:14b",
            "     $ ollama pull deepseek-r1:14b",
            "",
            "  3. Hardware Recommendation:",
            "     - 16GB+ RAM: Recommended for 7B/14B Q4 quantized models",
            "     - 32GB+ RAM / 16GB+ VRAM: Recommended for 32B models",
            "================================================================================"
        ])

        full_message = "\n".join(lines)
        super().__init__(full_message, status_code=503)
        self.attempted_endpoints = attempted_endpoints


class OfflineModeController:
    """Controls and enforces air-gapped Offline Engineering Mode."""

    def __init__(self, is_enabled: bool = False):
        self._is_enabled = is_enabled
        self._preferred_local_provider: str = "ollama"

    @property
    def is_enabled(self) -> bool:
        return self._is_enabled

    def enable(self) -> None:
        self._is_enabled = True

    def disable(self) -> None:
        self._is_enabled = False

    def validate_request(self, provider_id: str, is_provider_local: bool) -> None:
        """Validates whether a request to the given provider is permitted."""
        if self._is_enabled and not is_provider_local:
            raise AIProviderError(
                f"Blocked outbound request to cloud provider '{provider_id}'. "
                "Offline Engineering Mode is active. Only local inference runtimes are permitted.",
                provider_id=provider_id,
                status_code=403
            )
