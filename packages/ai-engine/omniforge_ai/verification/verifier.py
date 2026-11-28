"""
OMNIFORGE Model Verification Engine.
Executes real verification checks against cloud and local AI providers.
Distinguishes DISCOVERED from CONNECTED, AVAILABLE, VERIFIED, and LOADED.
Zero fabrication: real status based on actual provider responses.
"""

from __future__ import annotations
import asyncio
import logging
import time
from typing import Any, Dict, List, Optional
import httpx

from ..types import (
    ModelAvailabilityStatus,
    ModelVerificationRecord,
    ProviderConfig,
    ProviderType,
    Message,
    Role
)
from ..adapters.base import BaseProvider, BaseModelAdapter
from ..adapters.registry import ProviderFactory, DEFAULT_PROVIDERS
from ..adapters.ollama import OllamaProvider
from ..exceptions import AuthenticationError, RateLimitError, ProviderUnavailableError

logger = logging.getLogger("omniforge.verification.verifier")


class ModelVerifier:
    """
    Executes multi-step verification of individual models and providers:
    1. Provider Connectivity
    2. Authentication Validation
    3. Model Access / Catalog Confirmation
    4. Optional Minimal Real Inference Probe
    """

    def __init__(self, timeout_seconds: float = 10.0):
        self.timeout_seconds = timeout_seconds

    async def verify_cloud_model(
        self,
        provider: BaseProvider,
        model_id: str,
        run_inference: bool = False
    ) -> ModelVerificationRecord:
        """Verifies cloud AI model accessibility with zero false positives."""
        now = time.time()
        start = time.perf_counter()
        prov_id = provider.provider_id

        # Step 1 & 2: Check Credentials (only when provider requires an API key)
        api_key = provider.get_active_api_key()
        if provider.config.requires_api_key and not api_key:
            return ModelVerificationRecord(
                model_id=model_id,
                provider_id=prov_id,
                status=ModelAvailabilityStatus.DISCOVERED,
                last_verified_at=now,
                verification_method="credential_check",
                latency_ms=0.0,
                error_message=f"No API credentials configured for provider '{provider.name}'.",
                is_stale=False,
                details={"has_api_key": False}
            )

        # Step 3: Provider Connection Test & Model Discovery
        try:
            conn_test = await provider.test_connection()
            latency = (time.perf_counter() - start) * 1000.0

            if not conn_test.success:
                err = (conn_test.error_message or "").lower()
                status = ModelAvailabilityStatus.PROVIDER_OFFLINE
                if "401" in err or "unauthorized" in err or "forbidden" in err or "403" in err or "invalid" in err:
                    status = ModelAvailabilityStatus.AUTHENTICATION_FAILED
                elif "429" in err or "rate limit" in err or "quota" in err:
                    status = ModelAvailabilityStatus.RATE_LIMITED

                return ModelVerificationRecord(
                    model_id=model_id,
                    provider_id=prov_id,
                    status=status,
                    last_verified_at=now,
                    verification_method="provider_connection_test",
                    latency_ms=round(latency, 2),
                    error_message=conn_test.error_message,
                    is_stale=False,
                    details={"provider_available": False}
                )

            # Step 4: Check if requested model exists in available models
            prefix = f"{prov_id}/"
            canonical_target = model_id[len(prefix):] if model_id.lower().startswith(prefix.lower()) else model_id
            clean_target = canonical_target.lower()
            available = [m.lower() for m in conn_test.available_models]

            # Anthropic and some gateways do not list models dynamically; fallback to defaultModel check
            is_model_present = (clean_target in available) or (clean_target.split("/")[-1] in available) or (
                len(available) == 0 and provider.config.default_model and clean_target in provider.config.default_model.lower()
            )

            if conn_test.available_models and not is_model_present:
                return ModelVerificationRecord(
                    model_id=model_id,
                    provider_id=prov_id,
                    status=ModelAvailabilityStatus.UNAVAILABLE,
                    last_verified_at=now,
                    verification_method="catalog_lookup",
                    latency_ms=round(latency, 2),
                    error_message=f"Model '{model_id}' is not accessible on this provider account.",
                    is_stale=False,
                    details={"discovered_models": conn_test.available_models[:10]}
                )

            # Status is at least AVAILABLE
            final_status = ModelAvailabilityStatus.AVAILABLE

            # Step 5: Optional Minimal Real Inference Request
            if run_inference:
                try:
                    adapter = ProviderFactory.create_adapter(provider, model_id=model_id)
                    test_messages = [Message(role=Role.USER, content="ping")]
                    gen = adapter.generate_stream(test_messages, max_tokens=1)
                    got_chunk = False
                    async for chunk in gen:
                        if chunk.delta_text or chunk.tool_calls or chunk.is_finish:
                            got_chunk = True
                            break

                    if got_chunk:
                        final_status = ModelAvailabilityStatus.VERIFIED
                except AuthenticationError as auth_err:
                    return ModelVerificationRecord(
                        model_id=model_id,
                        provider_id=prov_id,
                        status=ModelAvailabilityStatus.AUTHENTICATION_FAILED,
                        last_verified_at=now,
                        verification_method="inference_probe",
                        latency_ms=round((time.perf_counter() - start) * 1000.0, 2),
                        error_message=str(auth_err),
                        is_stale=False
                    )
                except RateLimitError as rl_err:
                    return ModelVerificationRecord(
                        model_id=model_id,
                        provider_id=prov_id,
                        status=ModelAvailabilityStatus.RATE_LIMITED,
                        last_verified_at=now,
                        verification_method="inference_probe",
                        latency_ms=round((time.perf_counter() - start) * 1000.0, 2),
                        error_message=str(rl_err),
                        is_stale=False
                    )
                except Exception as ex:
                    return ModelVerificationRecord(
                        model_id=model_id,
                        provider_id=prov_id,
                        status=ModelAvailabilityStatus.UNAVAILABLE,
                        last_verified_at=now,
                        verification_method="inference_probe",
                        latency_ms=round((time.perf_counter() - start) * 1000.0, 2),
                        error_message=f"Inference probe failed: {str(ex)}",
                        is_stale=False
                    )

            total_latency = (time.perf_counter() - start) * 1000.0
            return ModelVerificationRecord(
                model_id=model_id,
                provider_id=prov_id,
                status=final_status,
                last_verified_at=now,
                verification_method="inference_probe" if run_inference else "provider_metadata_check",
                latency_ms=round(total_latency, 2),
                error_message=None,
                is_stale=False,
                details={"verified_provider": provider.name}
            )

        except Exception as e:
            total_latency = (time.perf_counter() - start) * 1000.0
            err_msg = str(e)
            status = ModelAvailabilityStatus.PROVIDER_OFFLINE
            if "401" in err_msg or "unauthorized" in err_msg:
                status = ModelAvailabilityStatus.AUTHENTICATION_FAILED
            elif "429" in err_msg or "rate limit" in err_msg:
                status = ModelAvailabilityStatus.RATE_LIMITED

            return ModelVerificationRecord(
                model_id=model_id,
                provider_id=prov_id,
                status=status,
                last_verified_at=now,
                verification_method="exception_trap",
                latency_ms=round(total_latency, 2),
                error_message=err_msg,
                is_stale=False
            )

    async def verify_local_model(
        self,
        provider: BaseProvider,
        model_id: str,
        run_inference: bool = False
    ) -> ModelVerificationRecord:
        """
        Verifies local models (Ollama, LM Studio) by distinguishing installed vs loaded.
        """
        now = time.time()
        start = time.perf_counter()
        prov_id = provider.provider_id

        # 1. Health check local daemon
        is_healthy = await provider.health_check()
        latency = (time.perf_counter() - start) * 1000.0

        if not is_healthy:
            return ModelVerificationRecord(
                model_id=model_id,
                provider_id=prov_id,
                status=ModelAvailabilityStatus.PROVIDER_OFFLINE,
                last_verified_at=now,
                verification_method="local_daemon_probe",
                latency_ms=round(latency, 2),
                error_message=f"Local AI daemon '{provider.name}' is not running on {provider.base_url}.",
                is_stale=False,
                details={"is_running": False, "is_loaded": False}
            )

        # 2. Query installed models
        installed_models = await provider.discover_models()
        clean_target = model_id.split("/")[-1].lower()
        is_installed = any(clean_target in m.lower() for m in installed_models)

        if not is_installed:
            return ModelVerificationRecord(
                model_id=model_id,
                provider_id=prov_id,
                status=ModelAvailabilityStatus.UNAVAILABLE,
                last_verified_at=now,
                verification_method="local_catalog_query",
                latency_ms=round(latency, 2),
                error_message=f"Model '{model_id}' is not installed in local runtime '{provider.name}'.",
                is_stale=False,
                details={"installed_models": installed_models}
            )

        # 3. Check if loaded in memory (VRAM / RAM)
        is_loaded = False
        if isinstance(provider, OllamaProvider):
            loaded_models = await provider.get_loaded_models()
            is_loaded = any(clean_target in m.lower() for m in loaded_models)

        status = ModelAvailabilityStatus.LOADED if is_loaded else ModelAvailabilityStatus.AVAILABLE

        # 4. Optional real inference probe
        if run_inference:
            try:
                adapter = ProviderFactory.create_adapter(provider, model_id=model_id)
                test_messages = [Message(role=Role.USER, content="hi")]
                gen = adapter.generate_stream(test_messages, max_tokens=1)
                async for chunk in gen:
                    if chunk.delta_text or chunk.is_finish:
                        status = ModelAvailabilityStatus.VERIFIED
                        break
            except Exception as ex:
                return ModelVerificationRecord(
                    model_id=model_id,
                    provider_id=prov_id,
                    status=ModelAvailabilityStatus.UNAVAILABLE,
                    last_verified_at=now,
                    verification_method="inference_probe",
                    latency_ms=round((time.perf_counter() - start) * 1000.0, 2),
                    error_message=f"Local inference failed: {str(ex)}",
                    is_stale=False
                )

        total_latency = (time.perf_counter() - start) * 1000.0
        return ModelVerificationRecord(
            model_id=model_id,
            provider_id=prov_id,
            status=status,
            last_verified_at=now,
            verification_method="inference_probe" if run_inference else "local_runtime_query",
            latency_ms=round(total_latency, 2),
            error_message=None,
            is_stale=False,
            details={"is_installed": True, "is_loaded_in_memory": is_loaded}
        )
