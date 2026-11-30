from __future__ import annotations
import asyncio
import time
import logging
from typing import List, Dict, Any, Optional

from .types import (
    DiscoveredModel,
    ModelCategory,
    FreeAccessClassification,
)
from .crawlers import (
    BaseProviderCrawler,
    GoogleAIStudioCrawler,
    GroqCrawler,
    OpenRouterCrawler,
    MistralCrawler,
    CloudflareWorkersAICrawler,
    NvidiaNIMCrawler,
    SambaNovaCrawler,
    CohereCrawler,
    HuggingFaceCrawler,
    PollinationsCrawler,
    GitHubModelsCrawler,
    CerebrasCrawler,
    SiliconFlowCrawler,
    ChutesCrawler,
    DeepInfraCrawler,
    HyperbolicCrawler,
    TogetherCrawler,
    FireworksCrawler,
    ElectronHubCrawler,
    PuterCrawler,
    G4FCrawler,
    OllamaLocalCrawler,
    LMStudioLocalCrawler,
    VLLMCrawler,
)

logger = logging.getLogger("omniforge.discovery.engine")


class UniversalModelDiscoveryEngine:
    """Discovers, categorizes, monitors, and evaluates AI models across cloud and local engines."""

    def __init__(self, cache_ttl_seconds: float = 3600.0):
        self.cache_ttl_seconds = cache_ttl_seconds
        self._crawlers: Dict[str, BaseProviderCrawler] = {
            "google": GoogleAIStudioCrawler(),
            "groq": GroqCrawler(),
            "openrouter": OpenRouterCrawler(),
            "mistral": MistralCrawler(),
            "cloudflare": CloudflareWorkersAICrawler(),
            "nvidia_nim": NvidiaNIMCrawler(),
            "sambanova": SambaNovaCrawler(),
            "cohere": CohereCrawler(),
            "huggingface": HuggingFaceCrawler(),
            "pollinations": PollinationsCrawler(),
            "github_models": GitHubModelsCrawler(),
            "cerebras": CerebrasCrawler(),
            "siliconflow": SiliconFlowCrawler(),
            "chutes": ChutesCrawler(),
            "deepinfra": DeepInfraCrawler(),
            "hyperbolic": HyperbolicCrawler(),
            "together": TogetherCrawler(),
            "fireworks": FireworksCrawler(),
            "electronhub": ElectronHubCrawler(),
            "puter": PuterCrawler(),
            "g4f": G4FCrawler(),
            "ollama": OllamaLocalCrawler(),
            "lmstudio": LMStudioLocalCrawler(),
            "vllm": VLLMCrawler(),
        }
        self._models: Dict[str, DiscoveredModel] = {}
        self._last_sync_time: float = 0.0
        self._favorites: set[str] = set()
        self._agent_assignments: Dict[str, List[str]] = {}  # role -> model_ids

    def register_crawler(self, crawler: BaseProviderCrawler) -> None:
        self._crawlers[crawler.provider_id] = crawler

    async def sync_all(
        self,
        provider_keys: Optional[Dict[str, str]] = None,
        base_urls: Optional[Dict[str, str]] = None,
        force: bool = False,
    ) -> List[DiscoveredModel]:
        now = time.time()
        # Respect TTL to prevent excessive querying (Directive 18 & 24)
        if not force and (now - self._last_sync_time < self.cache_ttl_seconds) and self._models:
            logger.info("Using cached model discovery catalog (TTL active).")
            return list(self._models.values())

        provider_keys = provider_keys or {}
        base_urls = base_urls or {}

        tasks = []
        for p_id, crawler in self._crawlers.items():
            key = provider_keys.get(p_id)
            url = base_urls.get(p_id)
            tasks.append(self._crawl_single_safe(crawler, key, url))

        results = await asyncio.gather(*tasks, return_exceptions=True)
        new_catalog: Dict[str, DiscoveredModel] = {}

        for batch in results:
            if isinstance(batch, list):
                for m in batch:
                    # Preserve favorite and agent assignments
                    m.is_favorite = m.id in self._favorites
                    m.last_verified_at = now
                    new_catalog[m.id] = m
            elif isinstance(batch, Exception):
                logger.error(f"Crawler batch execution encountered error: {batch}")

        self._models = new_catalog
        self._last_sync_time = now
        logger.info(f"Synchronized model registry. Total models discovered: {len(self._models)}")
        return list(self._models.values())

    async def _crawl_single_safe(
        self, crawler: BaseProviderCrawler, key: Optional[str], url: Optional[str]
    ) -> List[DiscoveredModel]:
        try:
            return await crawler.crawl(api_key=key, base_url=url)
        except Exception as e:
            logger.warning(f"Error crawling provider {crawler.provider_id}: {e}")
            return []

    def get_models(
        self,
        category: Optional[str] = None,
        provider_id: Optional[str] = None,
        free_only: bool = False,
        min_context: int = 0,
        supports_tools: Optional[bool] = None,
        supports_vision: Optional[bool] = None,
        supports_reasoning: Optional[bool] = None,
        search_query: Optional[str] = None,
    ) -> List[DiscoveredModel]:
        models = list(self._models.values())

        if category:
            models = [
                m for m in models
                if any(c.value.lower() == category.lower() for c in m.categories)
            ]

        if provider_id:
            models = [m for m in models if m.provider_id.lower() == provider_id.lower()]

        if free_only:
            models = [
                m for m in models
                if m.access_classification != FreeAccessClassification.PAID
            ]

        if min_context > 0:
            models = [m for m in models if m.context_window >= min_context]

        if supports_tools is not None:
            models = [m for m in models if m.supports_tools == supports_tools]

        if supports_vision is not None:
            models = [m for m in models if m.supports_vision == supports_vision]

        if supports_reasoning is not None:
            models = [m for m in models if m.supports_reasoning == supports_reasoning]

        if search_query:
            q = search_query.lower()
            models = [
                m for m in models
                if q in m.name.lower() or q in m.id.lower() or q in m.description.lower() or q in m.provider_name.lower()
            ]

        return models

    def get_model(self, model_id: str) -> Optional[DiscoveredModel]:
        return self._models.get(model_id)

    def toggle_favorite(self, model_id: str) -> bool:
        if model_id in self._favorites:
            self._favorites.remove(model_id)
            is_fav = False
        else:
            self._favorites.add(model_id)
            is_fav = True

        if model_id in self._models:
            self._models[model_id].is_favorite = is_fav
        return is_fav

    def assign_to_agent_role(self, model_id: str, role: str) -> None:
        if role not in self._agent_assignments:
            self._agent_assignments[role] = []
        if model_id not in self._agent_assignments[role]:
            self._agent_assignments[role].append(model_id)

        if model_id in self._models:
            if role not in self._models[model_id].assigned_agent_roles:
                self._models[model_id].assigned_agent_roles.append(role)

    def unassign_from_agent_role(self, model_id: str, role: str) -> None:
        if role in self._agent_assignments and model_id in self._agent_assignments[role]:
            self._agent_assignments[role].remove(model_id)

        if model_id in self._models:
            if role in self._models[model_id].assigned_agent_roles:
                self._models[model_id].assigned_agent_roles.remove(role)

    def compare_models(self, model_ids: List[str]) -> List[Dict[str, Any]]:
        results = []
        for m_id in model_ids:
            model = self.get_model(m_id)
            if model:
                results.append(model.to_dict())
        return results

    async def test_model_connection(
        self,
        model_id: str,
        api_key: Optional[str] = None,
        run_inference: bool = False,
    ) -> Dict[str, Any]:
        """Performs a real latency and health check for a model with zero fake online status."""
        model = self.get_model(model_id)
        if not model:
            return {"success": False, "health_status": "offline", "error": f"Model {model_id} not found in catalog."}

        from ..adapters.registry import DEFAULT_PROVIDERS, ProviderFactory
        from ..types import ModelAvailabilityStatus, ProviderConfig
        from ..verification.verifier import ModelVerifier

        start = time.perf_counter()
        prov_conf = DEFAULT_PROVIDERS.get(model.provider_id)
        if not prov_conf:
            return {
                "success": False,
                "latency_ms": 0.0,
                "health_status": "offline",
                "model_id": model_id,
                "error": f"Provider '{model.provider_id}' adapter is not configured.",
            }

        conf = ProviderConfig(
            id=prov_conf.id,
            name=prov_conf.name,
            provider_type=prov_conf.provider_type,
            base_url=prov_conf.base_url,
            api_keys=[api_key] if api_key else list(prov_conf.api_keys),
            is_local=prov_conf.is_local,
            requires_api_key=prov_conf.requires_api_key,
            default_model=prov_conf.default_model,
            headers=dict(prov_conf.headers),
            timeout_seconds=10.0,
        )
        provider = ProviderFactory.create_provider(conf)
        verifier = ModelVerifier(timeout_seconds=8.0)

        if conf.is_local:
            record = await verifier.verify_local_model(provider, model_id, run_inference=run_inference)
        else:
            record = await verifier.verify_cloud_model(provider, model_id, run_inference=run_inference)

        model.availability_status = record.status
        model.verification_record = record
        model.latency_ms = record.latency_ms or round((time.perf_counter() - start) * 1000.0, 2)
        model.last_verified_at = record.last_verified_at
        is_ok = record.status in (
            ModelAvailabilityStatus.AVAILABLE,
            ModelAvailabilityStatus.VERIFIED,
            ModelAvailabilityStatus.LOADED,
            ModelAvailabilityStatus.ACTIVE,
        )
        model.health_status = "online" if is_ok else ("degraded" if record.status == ModelAvailabilityStatus.RATE_LIMITED else "offline")
        model.is_loaded = record.status == ModelAvailabilityStatus.LOADED

        return {
            "success": is_ok,
            "latency_ms": model.latency_ms,
            "health_status": model.health_status,
            "availability_status": record.status.value,
            "model_id": model_id,
            "message": record.error_message or f"Connection verified ({record.status.value}).",
            "error": record.error_message if not is_ok else None,
        }
