"""
OMNIFORGE Comprehensive Model Availability and Verification Test Suite.
Tests the 11-tier status architecture, real verification probes, activation gating,
cache freshness, router failover, and local vs. cloud distinction.
"""

import asyncio
import time
from unittest.mock import AsyncMock, MagicMock, patch
import pytest

from omniforge_ai.types import (
    ModelAvailabilityStatus,
    ModelVerificationRecord,
    ProviderConfig,
    ProviderType,
)
from omniforge_ai.discovery.types import DiscoveredModel
from omniforge_ai.vault.key_vault import KeyVault
from omniforge_ai.vault.types import KeyHealthStatus
from omniforge_ai.verification.verifier import ModelVerifier
from omniforge_ai.verification.manager import ModelVerificationManager
from omniforge_ai.routing.intelligent_router import (
    IntelligentModelRouter,
    NoEligibleModelAvailableError,
    AllProvidersFailedError,
)
from omniforge_ai.routing.types import RoutingStrategy, RoutingCriteria
from omniforge_ai.adapters.base import BaseProvider, ConnectionTestResult


class MockProvider(BaseProvider):
    def __init__(self, provider_id: str, is_local: bool = False, is_available: bool = True):
        config = ProviderConfig(
            id=provider_id,
            name=provider_id,
            provider_type=ProviderType.CUSTOM,
            base_url="https://api.example.com/v1",
            api_keys=["test-key"] if not is_local else [],
            is_local=is_local,
            default_model="model-1",
        )
        super().__init__(config)
        self._mock_available = is_available
        self.mock_models = ["model-1", "model-2"]

    @property
    def is_available(self) -> bool:
        return self._mock_available

    async def initialize(self) -> None:
        pass

    async def generate(self, prompt, **kwargs):
        pass

    async def generate_stream(self, prompt, **kwargs):
        pass

    async def health_check(self) -> bool:
        return self._mock_available

    async def test_connection(self) -> ConnectionTestResult:
        if self._mock_available:
            return ConnectionTestResult(
                success=True,
                latency_ms=45.0,
                available_models=self.mock_models,
                details={"status": "ok"}
            )
        return ConnectionTestResult(
            success=False,
            error_message="Provider unreachable"
        )

    async def discover_models(self):
        return self.mock_models if self._mock_available else []


# -----------------------------------------------------------------------------
# TEST 1: Discovered model is not automatically active
# -----------------------------------------------------------------------------
def test_discovered_model_is_not_automatically_active():
    model = DiscoveredModel(
        id="google/gemini-2.0-flash",
        name="Gemini 2.0 Flash",
        provider_id="google",
        provider_name="Google AI Studio",
        description="Fast multimodal model",
    )
    assert model.availability_status == ModelAvailabilityStatus.DISCOVERED
    assert model.is_active is False
    assert model.is_loaded is False
    assert model.health_status == "untested"
    assert model.verification_record is None


# -----------------------------------------------------------------------------
# TEST 2: Connected provider does not mean every model is available
# -----------------------------------------------------------------------------
@pytest.mark.asyncio
async def test_connected_provider_does_not_mean_every_model_available():
    manager = ModelVerificationManager()
    provider = MockProvider("google", is_available=True)
    provider.mock_models = ["gemini-1.5-pro", "gemini-1.5-flash"]
    manager.register_provider(provider)

    # Provider is reachable, but "gemini-nonexistent" is not in its catalog
    with patch.object(manager.verifier, "verify_cloud_model") as mock_verify:
        mock_verify.return_value = ModelVerificationRecord(
            model_id="gemini-nonexistent",
            provider_id="google",
            status=ModelAvailabilityStatus.UNAVAILABLE,
            last_verified_at=time.time(),
            verification_method="catalog_probe",
            error_message="Model not found in provider catalog (HTTP 404)"
        )
        record = await manager.verify_model("google", "gemini-nonexistent", force=True)

    assert record.status == ModelAvailabilityStatus.UNAVAILABLE
    assert manager.is_model_active("gemini-nonexistent") is False
    # Activation must be strictly rejected
    assert manager.activate_model("gemini-nonexistent") is False


# -----------------------------------------------------------------------------
# TEST 3: Invalid API key produces AUTHENTICATION_FAILED
# -----------------------------------------------------------------------------
@pytest.mark.asyncio
async def test_invalid_api_key_produces_authentication_failed():
    manager = ModelVerificationManager()
    provider = MockProvider("openai", is_available=False)
    provider.config.api_keys = ["invalid-key"]
    manager.register_provider(provider)

    with patch.object(manager.verifier, "verify_cloud_model") as mock_verify:
        mock_verify.return_value = ModelVerificationRecord(
            model_id="gpt-4o",
            provider_id="openai",
            status=ModelAvailabilityStatus.AUTHENTICATION_FAILED,
            last_verified_at=time.time(),
            verification_method="credentials_probe",
            error_message="HTTP 401: Invalid API Key provided."
        )
        record = await manager.verify_model("openai", "gpt-4o", force=True)

    assert record.status == ModelAvailabilityStatus.AUTHENTICATION_FAILED
    assert manager.is_model_active("gpt-4o") is False
    assert manager.activate_model("gpt-4o") is False


# -----------------------------------------------------------------------------
# TEST 4: HTTP 404 produces model UNAVAILABLE
# -----------------------------------------------------------------------------
@pytest.mark.asyncio
async def test_http_404_produces_model_unavailable():
    manager = ModelVerificationManager()
    provider = MockProvider("anthropic", is_available=True)
    manager.register_provider(provider)

    with patch.object(manager.verifier, "verify_cloud_model") as mock_verify:
        mock_verify.return_value = ModelVerificationRecord(
            model_id="claude-deprecated-v1",
            provider_id="anthropic",
            status=ModelAvailabilityStatus.UNAVAILABLE,
            last_verified_at=time.time(),
            verification_method="catalog_probe",
            error_message="Model deprecated or not found (HTTP 404)"
        )
        record = await manager.verify_model("anthropic", "claude-deprecated-v1", force=True)

    assert record.status == ModelAvailabilityStatus.UNAVAILABLE
    assert manager.activate_model("claude-deprecated-v1") is False


# -----------------------------------------------------------------------------
# TEST 5: HTTP 429 produces RATE_LIMITED
# -----------------------------------------------------------------------------
@pytest.mark.asyncio
async def test_http_429_produces_rate_limited():
    manager = ModelVerificationManager()
    provider = MockProvider("groq", is_available=True)
    manager.register_provider(provider)

    with patch.object(manager.verifier, "verify_cloud_model") as mock_verify:
        mock_verify.return_value = ModelVerificationRecord(
            model_id="llama-3.3-70b-versatile",
            provider_id="groq",
            status=ModelAvailabilityStatus.RATE_LIMITED,
            last_verified_at=time.time(),
            verification_method="inference_probe",
            error_message="HTTP 429: Rate limit exceeded or quota exhausted"
        )
        record = await manager.verify_model("groq", "llama-3.3-70b-versatile", run_inference=True, force=True)

    assert record.status == ModelAvailabilityStatus.RATE_LIMITED
    # Must not be activated while rate-limited
    assert manager.activate_model("llama-3.3-70b-versatile") is False


# -----------------------------------------------------------------------------
# TEST 6: Provider timeout produces PROVIDER_OFFLINE
# -----------------------------------------------------------------------------
@pytest.mark.asyncio
async def test_provider_timeout_produces_provider_offline():
    manager = ModelVerificationManager()
    provider = MockProvider("custom-local", is_local=True, is_available=False)
    manager.register_provider(provider)

    with patch.object(manager.verifier, "verify_local_model") as mock_verify:
        mock_verify.return_value = ModelVerificationRecord(
            model_id="custom-gguf",
            provider_id="custom-local",
            status=ModelAvailabilityStatus.PROVIDER_OFFLINE,
            last_verified_at=time.time(),
            verification_method="daemon_probe",
            error_message="Connection timed out; daemon is offline"
        )
        record = await manager.verify_model("custom-local", "custom-gguf", force=True)

    assert record.status == ModelAvailabilityStatus.PROVIDER_OFFLINE
    assert manager.activate_model("custom-gguf") is False


# -----------------------------------------------------------------------------
# TEST 7: Successful real inference produces VERIFIED
# -----------------------------------------------------------------------------
@pytest.mark.asyncio
async def test_successful_real_inference_produces_verified():
    manager = ModelVerificationManager()
    provider = MockProvider("google", is_available=True)
    manager.register_provider(provider)

    with patch.object(manager.verifier, "verify_cloud_model") as mock_verify:
        mock_verify.return_value = ModelVerificationRecord(
            model_id="gemini-1.5-flash",
            provider_id="google",
            status=ModelAvailabilityStatus.VERIFIED,
            last_verified_at=time.time(),
            verification_method="inference_probe",
            latency_ms=120.0,
            details={"inference_verified": True}
        )
        record = await manager.verify_model("google", "gemini-1.5-flash", run_inference=True, force=True)

    assert record.status == ModelAvailabilityStatus.VERIFIED
    assert record.latency_ms == 120.0
    # Now eligible for activation!
    assert manager.activate_model("gemini-1.5-flash") is True
    assert manager.is_model_active("gemini-1.5-flash") is True


# -----------------------------------------------------------------------------
# TEST 8: Failed inference removes model from active routing
# -----------------------------------------------------------------------------
@pytest.mark.asyncio
async def test_failed_inference_removes_model_from_active_routing():
    manager = ModelVerificationManager()
    # 1. Establish model as verified and active
    manager.set_model_status("qwen-test", "ollama", ModelAvailabilityStatus.VERIFIED)
    assert manager.activate_model("qwen-test") is True
    assert manager.is_model_active("qwen-test") is True

    # 2. Simulate inference failure during runtime execution
    runtime_error = RuntimeError("CUDA Out of Memory: failed to allocate 12GB VRAM")
    record = manager.record_inference_failure("ollama", "qwen-test", runtime_error)

    # 3. Model must immediately be deactivated and marked UNAVAILABLE
    assert record.status == ModelAvailabilityStatus.UNAVAILABLE
    assert manager.is_model_active("qwen-test") is False
    assert manager.get_model_status("qwen-test") == ModelAvailabilityStatus.UNAVAILABLE


# -----------------------------------------------------------------------------
# TEST 9: Offline Ollama does not show local models as loaded
# -----------------------------------------------------------------------------
@pytest.mark.asyncio
async def test_offline_ollama_does_not_show_local_models_as_loaded():
    verifier = ModelVerifier(timeout_seconds=2.0)
    provider = MockProvider("ollama", is_local=True, is_available=False)

    record = await verifier.verify_local_model(provider, "llama3.1:8b")

    assert record.status == ModelAvailabilityStatus.PROVIDER_OFFLINE
    assert record.details.get("is_running") is False
    assert record.details.get("is_loaded") is False


# -----------------------------------------------------------------------------
# TEST 10: Installed Ollama model is distinguished from loaded model
# -----------------------------------------------------------------------------
@pytest.mark.asyncio
async def test_installed_ollama_model_is_distinguished_from_loaded_model():
    manager = ModelVerificationManager()

    # Model A is installed on disk but NOT loaded in memory
    rec_installed = manager.set_model_status(
        "qwen2.5-coder:14b",
        "ollama",
        ModelAvailabilityStatus.AVAILABLE
    )
    rec_installed.details = {"is_installed": True, "is_loaded": False}

    # Model B is actively running in VRAM/RAM
    rec_loaded = manager.set_model_status(
        "deepseek-r1:14b",
        "ollama",
        ModelAvailabilityStatus.LOADED
    )
    rec_loaded.details = {"is_installed": True, "is_loaded": True}

    assert manager.get_model_status("qwen2.5-coder:14b") == ModelAvailabilityStatus.AVAILABLE
    assert manager.get_model_status("deepseek-r1:14b") == ModelAvailabilityStatus.LOADED

    # Dashboard metrics must correctly distinguish installed vs loaded
    stats = manager.get_dashboard_stats()
    assert stats["local_models_installed"] >= 2
    assert stats["local_models_loaded"] >= 1


# -----------------------------------------------------------------------------
# TEST 11: Expired cached availability becomes stale
# -----------------------------------------------------------------------------
def test_expired_cached_availability_becomes_stale():
    # Manager with 1-second cache TTL
    manager = ModelVerificationManager(cache_ttl_seconds=1.0)
    manager.set_model_status("fast-model", "google", ModelAvailabilityStatus.VERIFIED)

    record = manager.get_verification_record("fast-model")
    assert record is not None
    assert record.is_stale is False

    # Simulate passage of time past TTL
    record.last_verified_at = time.time() - 10.0
    stale_record = manager.get_verification_record("fast-model")
    assert stale_record.is_stale is True


# -----------------------------------------------------------------------------
# TEST 12: Frontend counters match backend state
# -----------------------------------------------------------------------------
def test_frontend_counters_match_backend_state():
    manager = ModelVerificationManager()
    manager.set_model_status("m-verified-1", "google", ModelAvailabilityStatus.VERIFIED)
    manager.set_model_status("m-verified-2", "openai", ModelAvailabilityStatus.VERIFIED)
    manager.set_model_status("m-unavail", "google", ModelAvailabilityStatus.UNAVAILABLE)
    manager.set_model_status("m-rate-limited", "groq", ModelAvailabilityStatus.RATE_LIMITED)
    manager.set_model_status("m-loaded", "ollama", ModelAvailabilityStatus.LOADED)

    # Activate one verified model
    manager.activate_model("m-verified-1")

    stats = manager.get_dashboard_stats(discovered_count=10)

    assert stats["verified_models"] == 1
    assert stats["active_models"] == 1
    assert stats["unavailable_models"] == 1
    assert stats["rate_limited_models"] == 1
    assert stats["local_models_loaded"] == 1
    assert stats["total_discovered"] == 10


# -----------------------------------------------------------------------------
# TEST 13: A successful fallback is correctly identified
# -----------------------------------------------------------------------------
@pytest.mark.asyncio
async def test_successful_fallback_is_correctly_identified():
    vault = KeyVault()
    vault.register_key("google", "AIzaSy_Key")
    vault.register_key("openai", "sk-OpenAIKey")

    manager = ModelVerificationManager(vault=vault)
    manager.set_model_status("gemini-1.5-pro", "google", ModelAvailabilityStatus.VERIFIED)
    manager.set_model_status("gpt-4o", "openai", ModelAvailabilityStatus.VERIFIED)

    router = IntelligentModelRouter(vault=vault, verification_manager=manager)
    router.register_candidate("google", "gemini-1.5-pro", latency_ms=850)
    router.register_candidate("openai", "gpt-4o", latency_ms=900)
    router.set_user_failover_order(["google", "openai"])

    attempts = []

    async def fail_primary_dispatch(provider_id: str, model_id: str, api_key: str):
        attempts.append(f"{provider_id}:{model_id}")
        if provider_id == "google":
            raise RuntimeError("HTTP 429: Google Gemini Rate Limited")
        return f"Success response from {provider_id}:{model_id}"

    result = await router.execute_with_failover(
        dispatch_fn=fail_primary_dispatch,
        strategy=RoutingStrategy.USER_DEFINED
    )

    assert "Success response from openai:gpt-4o" in result
    assert attempts == ["google:gemini-1.5-pro", "openai:gpt-4o"]

    # Verify that failover audit event was properly logged
    assert len(router.failover_audit_log) == 1
    event = router.failover_audit_log[0]
    assert event.failed_provider_id == "google"
    assert event.failed_model_id == "gemini-1.5-pro"
    assert event.failover_to_provider_id == "openai"
    assert event.failover_to_model_id == "gpt-4o"
    assert "429" in event.error_reason

    # Primary model status was updated on verification manager
    assert manager.get_model_status("gemini-1.5-pro") == ModelAvailabilityStatus.RATE_LIMITED


# -----------------------------------------------------------------------------
# TEST 14: Mock responses cannot accidentally establish production availability
# -----------------------------------------------------------------------------
@pytest.mark.asyncio
async def test_mock_responses_cannot_accidentally_establish_production_availability():
    manager = ModelVerificationManager()
    provider = MockProvider("unauth-provider", is_available=False)
    provider.config.api_keys = []  # No key configured
    manager.register_provider(provider)

    # When no key is configured, verify_cloud_model immediately identifies lack of credentials
    record = await manager.verifier.verify_cloud_model(provider, "test-cloud-model")

    # Status must NOT be AVAILABLE, VERIFIED, LOADED, or ACTIVE
    assert record.status not in (
        ModelAvailabilityStatus.AVAILABLE,
        ModelAvailabilityStatus.VERIFIED,
        ModelAvailabilityStatus.ACTIVE,
        ModelAvailabilityStatus.LOADED,
    )
    assert manager.activate_model("test-cloud-model") is False
