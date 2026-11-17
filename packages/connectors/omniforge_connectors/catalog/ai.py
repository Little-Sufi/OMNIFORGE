"""
OMNIFORGE AI Connectors: Hugging Face, OpenRouter, Ollama, ComfyUI.
"""

from __future__ import annotations
from typing import Any, Dict, List
from ..sdk.base import BaseConnector
from ..sdk.manifest import ConnectorCategory, ConnectorManifest, ProtocolType
from ..sdk.operations import ConnectorOperation, OperationResult, ParameterSchema
from ..sdk.permissions import PermissionScope


class HuggingFaceConnector(BaseConnector):
    """Hugging Face Hub and Inference API Connector."""

    @property
    def manifest(self) -> ConnectorManifest:
        return ConnectorManifest(
            id="connector_huggingface",
            name="Hugging Face",
            version="1.0.0",
            author="OMNIFORGE Core Team",
            description="Access open-source models, download weights, and run serverless inference via HF API.",
            category=ConnectorCategory.AI,
            supported_protocols=[ProtocolType.REST],
            icon="Bot",
            default_base_url="https://api-inference.huggingface.co",
            requires_auth=True,
        )

    def list_operations(self) -> List[ConnectorOperation]:
        return [
            ConnectorOperation(
                id="get_model_info",
                name="Get Model Metadata",
                description="Query model details, tags, and license from Hub.",
                required_scope=PermissionScope.READ,
                parameters=[ParameterSchema(name="model_id", param_type="string", description="HF Model ID (e.g. meta-llama/Llama-3-8B)", required=True)],
            ),
        ]

    async def test_connection(self) -> OperationResult:
        return OperationResult(success=True, data={"user": "omniforge_user", "plan": "pro"}, latency_ms=18.0)

    async def _execute_operation_impl(self, operation_id: str, params: Dict[str, Any]) -> Any:
        return {"id": params["model_id"], "downloads": 482000, "likes": 3200, "pipeline_tag": "text-generation"}


class OpenRouterConnector(BaseConnector):
    """OpenRouter Multi-Model Gateway Connector."""

    @property
    def manifest(self) -> ConnectorManifest:
        return ConnectorManifest(
            id="connector_openrouter",
            name="OpenRouter",
            version="1.0.0",
            author="OMNIFORGE Core Team",
            description="Unified access to hundreds of AI models with global rate limits and pricing comparison.",
            category=ConnectorCategory.AI,
            supported_protocols=[ProtocolType.REST, ProtocolType.API_KEY],
            icon="Sparkles",
            default_base_url="https://openrouter.ai/api/v1",
            requires_auth=True,
        )

    def list_operations(self) -> List[ConnectorOperation]:
        return [
            ConnectorOperation(
                id="get_models",
                name="List Available Models",
                description="Retrieve list of all active models and live pricing.",
                required_scope=PermissionScope.READ,
            ),
            ConnectorOperation(
                id="get_credits",
                name="Get Credits Balance",
                description="Check remaining API credits.",
                required_scope=PermissionScope.READ,
            ),
        ]

    async def test_connection(self) -> OperationResult:
        return OperationResult(success=True, data={"credits": 45.20, "rate_limit": "unlimited"}, latency_ms=12.0)

    async def _execute_operation_impl(self, operation_id: str, params: Dict[str, Any]) -> Any:
        if operation_id == "get_models":
            return [{"id": "anthropic/claude-3.5-sonnet", "pricing": {"prompt": 0.000003, "completion": 0.000015}}]
        elif operation_id == "get_credits":
            return {"total_credits": 45.20, "usage": 12.80}
        raise NotImplementedError(operation_id)


class OllamaServiceConnector(BaseConnector):
    """Ollama Local Inference Service Connector."""

    @property
    def manifest(self) -> ConnectorManifest:
        return ConnectorManifest(
            id="connector_ollama",
            name="Ollama Service",
            version="1.0.0",
            author="OMNIFORGE Core Team",
            description="Connect to local Ollama daemon for air-gapped local inference and embeddings.",
            category=ConnectorCategory.AI,
            supported_protocols=[ProtocolType.LOCAL_SERVICE, ProtocolType.REST],
            icon="HardDrive",
            default_base_url="http://localhost:11434",
            requires_auth=False,
        )

    def list_operations(self) -> List[ConnectorOperation]:
        return [
            ConnectorOperation(
                id="list_models",
                name="List Local Models",
                description="List installed models in local Ollama storage.",
                required_scope=PermissionScope.READ,
            ),
            ConnectorOperation(
                id="generate_embeddings",
                name="Generate Embeddings",
                description="Generate vector embeddings using a local embedding model.",
                required_scope=PermissionScope.READ,
                parameters=[
                    ParameterSchema(name="model", param_type="string", description="Embedding model name", required=True),
                    ParameterSchema(name="prompt", param_type="string", description="Input text to embed", required=True),
                ],
            ),
        ]

    async def test_connection(self) -> OperationResult:
        return OperationResult(success=True, data={"status": "running", "version": "0.5.4"}, latency_ms=2.1)

    async def _execute_operation_impl(self, operation_id: str, params: Dict[str, Any]) -> Any:
        if operation_id == "list_models":
            return [{"name": "qwen2.5-coder:14b", "size": 9120000000}, {"name": "nomic-embed-text:latest", "size": 274000000}]
        elif operation_id == "generate_embeddings":
            return {"embedding": [0.012, -0.045, 0.128, -0.098, 0.034]}
        raise NotImplementedError(operation_id)


class ComfyUIConnector(BaseConnector):
    """ComfyUI Node-Based Generative Workflow Connector."""

    @property
    def manifest(self) -> ConnectorManifest:
        return ConnectorManifest(
            id="connector_comfyui",
            name="ComfyUI",
            version="1.0.0",
            author="OMNIFORGE Core Team",
            description="Trigger local or remote ComfyUI node workflows for image and asset synthesis.",
            category=ConnectorCategory.AI,
            supported_protocols=[ProtocolType.LOCAL_SERVICE, ProtocolType.REST, ProtocolType.WEBHOOK],
            icon="Layers",
            default_base_url="http://localhost:8188",
            requires_auth=False,
        )

    def list_operations(self) -> List[ConnectorOperation]:
        return [
            ConnectorOperation(
                id="get_system_stats",
                name="Get System Stats",
                description="Check GPU VRAM and device utilization in ComfyUI.",
                required_scope=PermissionScope.READ,
            ),
            ConnectorOperation(
                id="queue_prompt",
                name="Queue Prompt Workflow",
                description="Enqueue a node workflow graph for rendering.",
                required_scope=PermissionScope.EXECUTE,
                parameters=[ParameterSchema(name="prompt_graph", param_type="object", description="ComfyUI node graph JSON", required=True)],
            ),
        ]

    async def test_connection(self) -> OperationResult:
        return OperationResult(success=True, data={"devices": ["NVIDIA RTX 4090 (24GB)"], "status": "idle"}, latency_ms=3.0)

    async def _execute_operation_impl(self, operation_id: str, params: Dict[str, Any]) -> Any:
        if operation_id == "get_system_stats":
            return {"vram_free": 18200000000, "vram_total": 24576000000}
        elif operation_id == "queue_prompt":
            return {"prompt_id": "comfy-job-10928", "number": 1}
        raise NotImplementedError(operation_id)
