from __future__ import annotations
import json
from typing import Any, AsyncGenerator, Dict, List, Optional, Tuple
import httpx

from .types import (
    AgentRoleMapping,
    LocalModelParameters,
    ModelDownloadProgress
)
from ..exceptions import AIProviderError, ProviderUnavailableError


class LocalModelManager:
    """Manages local model parameters, agent role bindings, and model downloads."""

    def __init__(self, installed_models: Optional[List[str]] = None):
        # model_id -> LocalModelParameters
        self._model_parameters: Dict[str, LocalModelParameters] = {}
        first_model = installed_models[0] if installed_models else "auto"
        coder_model = next((m for m in (installed_models or []) if "coder" in m.lower()), first_model)
        reason_model = next((m for m in (installed_models or []) if any(k in m.lower() for k in ("r1", "reason", "qwq"))), first_model)
        # role_name -> AgentRoleMapping
        self._role_mappings: Dict[str, AgentRoleMapping] = {
            "planner": AgentRoleMapping(
                role="planner",
                assigned_provider_id="ollama",
                assigned_model_id=reason_model,
                fallback_model_id=first_model,
            ),
            "coder": AgentRoleMapping(
                role="coder",
                assigned_provider_id="ollama",
                assigned_model_id=coder_model,
                fallback_model_id=first_model,
            ),
            "reviewer": AgentRoleMapping(
                role="reviewer",
                assigned_provider_id="ollama",
                assigned_model_id=reason_model,
                fallback_model_id=coder_model,
            ),
            "terminal": AgentRoleMapping(
                role="terminal",
                assigned_provider_id="ollama",
                assigned_model_id=coder_model,
                fallback_model_id=first_model,
            ),
        }

    def sync_installed_models(self, installed_models: List[str]) -> None:
        """Dynamically updates 'auto' or missing role mappings from live installed models."""
        if not installed_models:
            return
        first_model = installed_models[0]
        coder_model = next((m for m in installed_models if "coder" in m.lower()), first_model)
        reason_model = next((m for m in installed_models if any(k in m.lower() for k in ("r1", "reason", "qwq"))), first_model)
        targets = {
            "planner": (reason_model, first_model),
            "coder": (coder_model, first_model),
            "reviewer": (reason_model, coder_model),
            "terminal": (coder_model, first_model),
        }
        for role, (model_id, fallback_id) in targets.items():
            existing = self._role_mappings.get(role)
            if not existing or existing.assigned_model_id == "auto" or existing.assigned_model_id not in installed_models:
                self._role_mappings[role] = AgentRoleMapping(
                    role=role,
                    assigned_provider_id="ollama",
                    assigned_model_id=model_id,
                    fallback_model_id=fallback_id,
                )

    def configure_parameters(self, model_id: str, params: LocalModelParameters) -> None:
        """Sets runtime parameters (context length, temperature, threads, etc.) for a local model."""
        self._model_parameters[model_id] = params

    def get_parameters(self, model_id: str) -> LocalModelParameters:
        """Retrieves configured parameters or sensible defaults."""
        return self._model_parameters.get(model_id, LocalModelParameters())

    def set_role_mapping(self, role: str, provider_id: str, model_id: str, fallback_model_id: Optional[str] = None) -> None:
        """Assigns a local model to an agent archetype (e.g. planner, coder, reviewer, terminal)."""
        self._role_mappings[role.lower()] = AgentRoleMapping(
            role=role.lower(),
            assigned_provider_id=provider_id,
            assigned_model_id=model_id,
            fallback_model_id=fallback_model_id
        )

    def get_role_mapping(self, role: str) -> Optional[AgentRoleMapping]:
        return self._role_mappings.get(role.lower())

    def list_role_mappings(self) -> Dict[str, AgentRoleMapping]:
        return dict(self._role_mappings)

    async def pull_model_ollama(
        self,
        base_url: str,
        model_name: str
    ) -> AsyncGenerator[ModelDownloadProgress, None]:
        """Streams model download progress via Ollama's /api/pull endpoint."""
        url = f"{base_url.rstrip('/')}/api/pull"
        payload = {"name": model_name, "stream": True}

        yield ModelDownloadProgress(
            model_name=model_name,
            status="initializing",
            percent=0.0
        )

        try:
            async with httpx.AsyncClient(timeout=3600.0) as client:
                async with client.stream("POST", url, json=payload) as response:
                    if response.status_code != 200:
                        err_text = await response.aread()
                        yield ModelDownloadProgress(
                            model_name=model_name,
                            status="failed",
                            error_message=f"HTTP {response.status_code}: {err_text.decode('utf-8')}"
                        )
                        return

                    async for line in response.aiter_lines():
                        if not line:
                            continue
                        try:
                            data = json.loads(line)
                            status_str = data.get("status", "downloading")
                            total = data.get("total", 0)
                            completed = data.get("completed", 0)
                            percent = round((completed / total) * 100.0, 1) if total > 0 else 0.0

                            is_done = "success" in status_str.lower()
                            yield ModelDownloadProgress(
                                model_name=model_name,
                                status="completed" if is_done else status_str,
                                total_bytes=total,
                                completed_bytes=completed,
                                percent=100.0 if is_done else percent
                            )
                        except json.JSONDecodeError:
                            continue

        except Exception as e:
            yield ModelDownloadProgress(
                model_name=model_name,
                status="failed",
                error_message=str(e)
            )

    async def delete_model_ollama(self, base_url: str, model_name: str) -> bool:
        """Deletes a local model from Ollama storage."""
        url = f"{base_url.rstrip('/')}/api/delete"
        async with httpx.AsyncClient(timeout=10.0) as client:
            resp = await client.request("DELETE", url, json={"name": model_name})
            return resp.status_code == 200
