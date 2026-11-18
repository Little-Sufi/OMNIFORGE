"""
OMNIFORGE Model Verification Manager.
Orchestrates model verification, cache TTL, live status synchronization,
model activation gating, and verification dashboard analytics.
"""

from __future__ import annotations
import asyncio
import logging
import time
from typing import Any, Dict, List, Optional, Set

from ..types import (
    ModelAvailabilityStatus,
    ModelVerificationRecord,
    ProviderConfig,
    ProviderType
)
from ..adapters.base import BaseProvider
from ..adapters.registry import ProviderFactory, DEFAULT_PROVIDERS
from ..vault.key_vault import KeyVault
from .verifier import ModelVerifier

logger = logging.getLogger("omniforge.verification.manager")


class ModelVerificationManager:
    """
    Central Manager for Model Status and Verification.
    Maintains verified availability states, enforces activation prerequisites,
    and synchronizes real-time status with the router and UI.
    """

    def __init__(
        self,
        vault: Optional[KeyVault] = None,
        cache_ttl_seconds: float = 900.0,  # 15 minutes
        timeout_seconds: float = 10.0,
    ):
        self.vault = vault or KeyVault()
        self.cache_ttl_seconds = cache_ttl_seconds
        self.verifier = ModelVerifier(timeout_seconds=timeout_seconds)

        # provider_id -> BaseProvider
        self._providers: Dict[str, BaseProvider] = {}
        # model_id -> ModelVerificationRecord
        self._records: Dict[str, ModelVerificationRecord] = {}
        # Set of explicitly activated model_ids
        self._active_model_ids: Set[str] = set()
        # In-flight lock to prevent duplicate concurrent probes
        self._in_flight_probes: Set[str] = set()

        # Initialize default standard providers
        for p_id, p_conf in DEFAULT_PROVIDERS.items():
            self.register_provider(ProviderFactory.create_provider(p_conf))

    def register_provider(self, provider: BaseProvider) -> None:
        """Registers a provider instance with the verification manager."""
        self._providers[provider.provider_id] = provider

    def get_provider(self, provider_id: str) -> Optional[BaseProvider]:
        return self._providers.get(provider_id)

    def set_model_status(
        self,
        model_id: str,
        provider_id: str,
        status: ModelAvailabilityStatus,
        error_message: Optional[str] = None,
        verification_method: str = "manual_override"
    ) -> ModelVerificationRecord:
        """Manually updates or sets a model verification status."""
        record = ModelVerificationRecord(
            model_id=model_id,
            provider_id=provider_id,
            status=status,
            last_verified_at=time.time(),
            verification_method=verification_method,
            error_message=error_message,
            is_stale=False
        )
        self._records[model_id] = record

        # If transitioning to an unavailable or failed state, automatically deactivate
        if status in (
            ModelAvailabilityStatus.UNAVAILABLE,
            ModelAvailabilityStatus.AUTHENTICATION_FAILED,
            ModelAvailabilityStatus.PROVIDER_OFFLINE,
            ModelAvailabilityStatus.RATE_LIMITED
        ):
            self._active_model_ids.discard(model_id)

        return record

    async def verify_model(
        self,
        provider_id: str,
        model_id: str,
        run_inference: bool = False,
        force: bool = False
    ) -> ModelVerificationRecord:
        """
        Verifies an individual model's actual availability with caching and deduplication.
        """
        now = time.time()
        record_key = f"{provider_id}:{model_id}"

        # 1. Check existing cache unless force=True
        existing = self._records.get(model_id)
        if existing and not force and not run_inference:
            if (now - existing.last_verified_at) < self.cache_ttl_seconds:
                return existing

        # 2. Prevent duplicate concurrent in-flight verification requests
        if record_key in self._in_flight_probes:
            logger.info(f"Verification already in-flight for {record_key}; awaiting existing probe.")
            for _ in range(20):
                await asyncio.sleep(0.1)
                if record_key not in self._in_flight_probes:
                    break
            if model_id in self._records:
                return self._records[model_id]

        self._in_flight_probes.add(record_key)
        try:
            # 3. Resolve provider instance
            provider = self._providers.get(provider_id)
            if not provider:
                default_conf = DEFAULT_PROVIDERS.get(provider_id)
                if default_conf:
                    provider = ProviderFactory.create_provider(default_conf)
                    self._providers[provider_id] = provider
                else:
                    rec = ModelVerificationRecord(
                        model_id=model_id,
                        provider_id=provider_id,
                        status=ModelAvailabilityStatus.UNAVAILABLE,
                        last_verified_at=now,
                        verification_method="catalog_check",
                        error_message=f"Provider '{provider_id}' is not registered."
                    )
                    self._records[model_id] = rec
                    return rec

            # Inject active key from MultiKeyVault if available
            try:
                active_key = self.vault.select_active_key(provider_id)
                if active_key and active_key.api_key_plaintext:
                    provider.config.api_keys = [active_key.api_key_plaintext]
            except Exception:
                pass

            # 4. Delegate verification
            if provider.config.is_local:
                record = await self.verifier.verify_local_model(
                    provider=provider,
                    model_id=model_id,
                    run_inference=run_inference
                )
            else:
                record = await self.verifier.verify_cloud_model(
                    provider=provider,
                    model_id=model_id,
                    run_inference=run_inference
                )

            # 5. Store record and handle auto-deactivation
            self._records[model_id] = record
            if record.status in (
                ModelAvailabilityStatus.UNAVAILABLE,
                ModelAvailabilityStatus.AUTHENTICATION_FAILED,
                ModelAvailabilityStatus.PROVIDER_OFFLINE,
                ModelAvailabilityStatus.RATE_LIMITED
            ):
                self._active_model_ids.discard(model_id)

            return record

        finally:
            self._in_flight_probes.discard(record_key)

    async def verify_provider(
        self,
        provider_id: str,
        run_inference: bool = False
    ) -> List[ModelVerificationRecord]:
        """Verifies all models associated with a provider."""
        provider = self._providers.get(provider_id)
        if not provider:
            return []

        models: List[str] = []
        try:
            conn = await provider.test_connection()
            if conn.success:
                models = conn.available_models
            if not models and provider.config.default_model:
                models = [provider.config.default_model]
        except Exception:
            pass

        tasks = [self.verify_model(provider_id, m_id, run_inference=run_inference, force=True) for m_id in models]
        results = await asyncio.gather(*tasks, return_exceptions=True)
        valid_records = [r for r in results if isinstance(r, ModelVerificationRecord)]
        return valid_records

    async def verify_all(self, run_inference: bool = False) -> Dict[str, ModelVerificationRecord]:
        """Probes all registered providers and updates status for known models."""
        tasks = [self.verify_provider(p_id, run_inference=run_inference) for p_id in self._providers.keys()]
        await asyncio.gather(*tasks, return_exceptions=True)
        return dict(self._records)

    def activate_model(self, model_id: str) -> bool:
        """
        Activates a model for routing and system use.
        Strictly enforces that a model CANNOT be activated unless its status
        is AVAILABLE, VERIFIED, or LOADED.
        """
        record = self._records.get(model_id)
        if not record:
            # Not verified yet; cannot activate an unverified model
            logger.warning(f"Cannot activate model '{model_id}': No verification record exists.")
            return False

        if record.status not in (
            ModelAvailabilityStatus.AVAILABLE,
            ModelAvailabilityStatus.VERIFIED,
            ModelAvailabilityStatus.LOADED,
            ModelAvailabilityStatus.ACTIVE
        ):
            logger.warning(
                f"Cannot activate model '{model_id}': Current status is {record.status.value} "
                f"(Error: {record.error_message})"
            )
            return False

        self._active_model_ids.add(model_id)
        record.status = ModelAvailabilityStatus.ACTIVE
        return True

    def deactivate_model(self, model_id: str) -> bool:
        """Deactivates a model."""
        if model_id in self._active_model_ids:
            self._active_model_ids.remove(model_id)
            record = self._records.get(model_id)
            if record and record.status == ModelAvailabilityStatus.ACTIVE:
                # Revert back to AVAILABLE or VERIFIED
                record.status = ModelAvailabilityStatus.VERIFIED if record.verification_method == "inference_probe" else ModelAvailabilityStatus.AVAILABLE
            return True
        return False

    def is_model_active(self, model_id: str) -> bool:
        return model_id in self._active_model_ids

    def get_active_models(self) -> List[str]:
        return list(self._active_model_ids)

    def record_inference_failure(
        self,
        provider_id: str,
        model_id: str,
        error: Exception
    ) -> ModelVerificationRecord:
        """
        Called when an inference call fails in the runtime.
        Immediately updates model status to UNAVAILABLE, RATE_LIMITED, or AUTHENTICATION_FAILED,
        and excludes the model from active routing.
        """
        err_str = str(error).lower()
        now = time.time()

        if "401" in err_str or "unauthorized" in err_str or "forbidden" in err_str or "403" in err_str:
            new_status = ModelAvailabilityStatus.AUTHENTICATION_FAILED
        elif "429" in err_str or "rate limit" in err_str or "quota" in err_str:
            new_status = ModelAvailabilityStatus.RATE_LIMITED
        elif "connection" in err_str or "timeout" in err_str:
            new_status = ModelAvailabilityStatus.PROVIDER_OFFLINE
        else:
            new_status = ModelAvailabilityStatus.UNAVAILABLE

        rec = ModelVerificationRecord(
            model_id=model_id,
            provider_id=provider_id,
            status=new_status,
            last_verified_at=now,
            verification_method="runtime_inference_failure",
            error_message=str(error),
            is_stale=False,
            details={"runtime_failure": True}
        )
        self._records[model_id] = rec
        self._active_model_ids.discard(model_id)
        logger.warning(f"Model '{model_id}' failed during inference. Status updated to {new_status.value}.")
        return rec

    def get_model_status(self, model_id: str) -> ModelAvailabilityStatus:
        """Returns the current availability status of a model (defaults to UNKNOWN)."""
        record = self._records.get(model_id)
        if not record:
            return ModelAvailabilityStatus.UNKNOWN

        # Check if record has expired past TTL
        if (time.time() - record.last_verified_at) > self.cache_ttl_seconds:
            record.is_stale = True

        return record.status

    def get_verification_record(self, model_id: str) -> Optional[ModelVerificationRecord]:
        record = self._records.get(model_id)
        if record and (time.time() - record.last_verified_at) > self.cache_ttl_seconds:
            record.is_stale = True
        return record

    def get_dashboard_stats(self, discovered_count: int = 0) -> Dict[str, int]:
        """
        Returns real-world verification dashboard metrics directly derived from backend state.
        Zero fabricated statistics.
        """
        connected_providers = 0
        for p in self._providers.values():
            if p.is_available:
                connected_providers += 1

        verified_count = 0
        active_count = len(self._active_model_ids)
        unavailable_count = 0
        rate_limited_count = 0
        local_installed = 0
        local_loaded = 0

        for r in self._records.values():
            if r.status == ModelAvailabilityStatus.VERIFIED:
                verified_count += 1
            elif r.status in (ModelAvailabilityStatus.UNAVAILABLE, ModelAvailabilityStatus.AUTHENTICATION_FAILED, ModelAvailabilityStatus.PROVIDER_OFFLINE):
                unavailable_count += 1
            elif r.status == ModelAvailabilityStatus.RATE_LIMITED:
                rate_limited_count += 1
            elif r.status == ModelAvailabilityStatus.LOADED:
                local_loaded += 1
                local_installed += 1
            elif r.status == ModelAvailabilityStatus.AVAILABLE and r.details.get("is_installed"):
                local_installed += 1

        return {
            "total_discovered": max(discovered_count, len(self._records)),
            "connected_providers": connected_providers,
            "verified_models": verified_count,
            "active_models": active_count,
            "unavailable_models": unavailable_count,
            "rate_limited_models": rate_limited_count,
            "local_models_installed": local_installed,
            "local_models_loaded": local_loaded,
        }

    def export_status_payload(self) -> List[Dict[str, Any]]:
        """Exports all tracked model records for frontend consumption."""
        return [r.to_dict() for r in self._records.values()]
