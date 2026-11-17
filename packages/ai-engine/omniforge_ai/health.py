import asyncio
import time
from typing import Dict, List, Optional
from dataclasses import dataclass
from .types import ProviderConfig
from .adapters.base import BaseProvider


@dataclass
class HealthStatus:
    provider_id: str
    name: str
    is_available: bool
    latency_ms: float
    last_checked: float
    error_summary: Optional[str] = None


class ProviderHealthMonitor:
    """Continuously monitors health and latency of active AI providers."""

    def __init__(self, providers: Dict[str, BaseProvider]):
        self.providers = providers
        self._statuses: Dict[str, HealthStatus] = {}

    async def probe_provider(self, provider_id: str) -> HealthStatus:
        provider = self.providers.get(provider_id)
        if not provider:
            status = HealthStatus(
                provider_id=provider_id,
                name="Unknown",
                is_available=False,
                latency_ms=0.0,
                last_checked=time.time(),
                error_summary="Provider not registered"
            )
            self._statuses[provider_id] = status
            return status

        start = time.perf_counter()
        try:
            is_healthy = await provider.health_check()
            latency = (time.perf_counter() - start) * 1000.0
            status = HealthStatus(
                provider_id=provider_id,
                name=provider.name,
                is_available=is_healthy,
                latency_ms=round(latency, 2),
                last_checked=time.time(),
                error_summary=None if is_healthy else "Health check probe failed"
            )
        except Exception as e:
            latency = (time.perf_counter() - start) * 1000.0
            status = HealthStatus(
                provider_id=provider_id,
                name=provider.name,
                is_available=False,
                latency_ms=round(latency, 2),
                last_checked=time.time(),
                error_summary=str(e)
            )

        self._statuses[provider_id] = status
        return status

    async def probe_all(self) -> Dict[str, HealthStatus]:
        tasks = [self.probe_provider(p_id) for p_id in self.providers.keys()]
        await asyncio.gather(*tasks, return_exceptions=True)
        return self._statuses

    def get_status(self, provider_id: str) -> Optional[HealthStatus]:
        return self._statuses.get(provider_id)
