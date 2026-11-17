"""
Unit and Integration Tests for OMNIFORGE Key Vault and Intelligent Model Router.
Covers multi-key management, selection strategies, exponential backoff, quota respect,
model routing strategies, and automatic provider failover.
"""

import time
import pytest

from omniforge_ai.vault import (
    CredentialsExhaustedError,
    KeyHealthStatus,
    KeySelectionStrategy,
    KeyVault,
)
from omniforge_ai.routing import (
    AllProvidersFailedError,
    IntelligentModelRouter,
    RoutingCriteria,
    RoutingStrategy,
)


def test_multi_key_registration_and_masking():
    vault = KeyVault()

    # User registers 3 Gemini keys with distinct accounts/labels
    k1 = vault.register_key("google", "AIzaSy_KeyA_Alpha12345", label="Personal Workspace", priority_weight=100)
    k2 = vault.register_key("google", "AIzaSy_KeyB_Beta67890", label="Team Prod Account", priority_weight=80)
    k3 = vault.register_key("google", "AIzaSy_KeyC_Gamma11223", label="Research Grant Tier", priority_weight=50)

    keys = vault.get_keys_for_provider("google")
    assert len(keys) == 3

    # Check key masking
    assert k1.api_key_masked.startswith("AIzaS...")
    assert k1.api_key_masked.endswith("2345")
    assert k1.label == "Personal Workspace"


def test_key_selection_strategies():
    vault = KeyVault()
    k1 = vault.register_key("openai", "sk-proj-Key1_111111", label="Key 1")
    k2 = vault.register_key("openai", "sk-proj-Key2_222222", label="Key 2")

    # 1. Round Robin
    vault.set_selection_strategy("openai", KeySelectionStrategy.ROUND_ROBIN)
    pick1 = vault.select_active_key("openai")
    pick2 = vault.select_active_key("openai")
    pick3 = vault.select_active_key("openai")
    assert pick1.key_id != pick2.key_id
    assert pick1.key_id == pick3.key_id

    # 2. Lowest Usage
    vault.set_selection_strategy("openai", KeySelectionStrategy.LOWEST_USAGE)
    vault.record_usage(k1.key_id, input_tokens=1000, output_tokens=500, success=True)
    vault.record_usage(k2.key_id, input_tokens=100, output_tokens=50, success=True)
    # k2 has lower usage -> must be selected
    lowest_pick = vault.select_active_key("openai")
    assert lowest_pick.key_id == k2.key_id

    # 3. Manual Key Selection
    vault.set_selection_strategy("openai", KeySelectionStrategy.MANUAL)
    vault.set_manual_key("openai", k1.key_id)
    manual_pick = vault.select_active_key("openai")
    assert manual_pick.key_id == k1.key_id


def test_rate_limit_exponential_backoff_and_recovery():
    vault = KeyVault()
    k1 = vault.register_key("anthropic", "sk-ant-api01_KeyA", label="Key A")

    # 1. First 429 encounters base backoff (e.g. 5.0s)
    b1 = vault.mark_rate_limited(k1.key_id, base_backoff_seconds=1.0, max_backoff_seconds=10.0)
    assert b1 == 1.0
    assert k1.health_status == KeyHealthStatus.COOLING_DOWN
    assert k1.backoff_attempts == 1

    # In backoff window -> cannot be selected
    with pytest.raises(CredentialsExhaustedError):
        vault.select_active_key("anthropic")

    # 2. Second 429 doubles backoff (exponential 2x)
    b2 = vault.mark_rate_limited(k1.key_id, base_backoff_seconds=1.0, max_backoff_seconds=10.0)
    assert b2 == 2.0
    assert k1.backoff_attempts == 2

    # Fast-forward recovery timer
    k1.recovery_scheduled_at = time.time() - 1.0
    recovered = vault.check_scheduled_recoveries()
    assert k1.key_id in recovered
    assert k1.health_status == KeyHealthStatus.HEALTHY


def test_quota_exhaustion_compliance_no_bypass():
    vault = KeyVault()
    k1 = vault.register_key("deepseek", "sk-dsk-Key1_Account1", label="Account 1")
    k2 = vault.register_key("deepseek", "sk-dsk-Key2_Account2", label="Account 2")

    # Account 1 hits hard quota limit
    vault.mark_quota_exhausted(k1.key_id, reason="Insufficient balance / payment required")
    assert k1.health_status == KeyHealthStatus.QUOTA_EXHAUSTED

    # Account 1 must NOT be selected
    selected = vault.select_active_key("deepseek")
    assert selected.key_id == k2.key_id

    # Account 2 also hits quota exhaustion
    vault.mark_quota_exhausted(k2.key_id, reason="Monthly tier exceeded")
    assert k2.health_status == KeyHealthStatus.QUOTA_EXHAUSTED

    # Both exhausted: must raise CredentialsExhaustedError, NEVER rotate to bypass
    with pytest.raises(CredentialsExhaustedError, match="exhausted"):
        vault.select_active_key("deepseek")


def test_intelligent_model_routing_strategies():
    router = IntelligentModelRouter()

    # Register candidate models across providers
    router.register_candidate("google", "gemini-1.5-pro", is_local=False, context_window=1000000, supports_tools=True, supports_vision=True, latency_ms=850.0)
    router.register_candidate("anthropic", "claude-3-5-sonnet-20241022", is_local=False, context_window=200000, supports_tools=True, supports_vision=True, latency_ms=900.0)
    router.register_candidate("groq", "groq-llama-3.3-70b", is_local=False, context_window=128000, supports_tools=True, supports_vision=False, latency_ms=180.0)
    router.register_candidate("ollama", "qwen2.5-coder:14b", is_local=True, context_window=32768, supports_tools=True, supports_vision=False, latency_ms=600.0)

    # 1. Best Quality Strategy -> Claude 3.5 Sonnet
    dec_quality = router.route(strategy=RoutingStrategy.BEST_QUALITY)
    assert dec_quality.primary_model_id == "claude-3-5-sonnet-20241022"

    # 2. Best Speed Strategy -> Groq LPU (180ms)
    dec_speed = router.route(strategy=RoutingStrategy.BEST_SPEED)
    assert dec_speed.primary_provider_id == "groq"
    assert dec_speed.primary_model_id == "groq-llama-3.3-70b"

    # 3. Lowest Cost Strategy -> Ollama Local ($0/1M)
    dec_cost = router.route(strategy=RoutingStrategy.LOWEST_COST)
    assert dec_cost.primary_provider_id == "ollama"
    assert dec_cost.estimated_cost_per_1m_tokens == 0.0

    # 4. Local First Strategy -> Ollama Local
    dec_local = router.route(strategy=RoutingStrategy.LOCAL_FIRST)
    assert dec_local.primary_provider_id == "ollama"

    # 5. User Defined Strategy
    router.set_user_failover_order(["gemini", "claude", "ollama"])
    dec_user = router.route(strategy=RoutingStrategy.USER_DEFINED)
    assert dec_user.primary_provider_id == "google"


@pytest.mark.asyncio
async def test_automatic_provider_failover():
    vault = KeyVault()
    vault.register_key("google", "AIzaSy_GeminiKey")
    vault.register_key("openai", "sk-OpenAIKey")
    vault.register_key("deepseek", "sk-DeepSeekKey")

    router = IntelligentModelRouter(vault=vault)
    router.register_candidate("google", "gemini-1.5-pro", latency_ms=850)
    router.register_candidate("openai", "gpt-4o", latency_ms=900)
    router.register_candidate("deepseek", "deepseek-chat", latency_ms=700)
    router.register_candidate("ollama", "qwen2.5-coder:14b", is_local=True, latency_ms=600)

    router.set_user_failover_order(["google", "openai", "deepseek", "ollama"])

    # Simulate: Google fails (HTTP 429), OpenAI succeeds
    attempts = []

    async def mock_dispatch(provider_id: str, model_id: str, api_key: str):
        attempts.append(provider_id)
        if provider_id == "google":
            raise RuntimeError("HTTP 429: Rate limit exceeded")
        return f"Response generated by {provider_id}:{model_id}"

    res = await router.execute_with_failover(
        dispatch_fn=mock_dispatch,
        strategy=RoutingStrategy.USER_DEFINED,
    )

    assert "openai:gpt-4o" in res
    assert attempts == ["google", "openai"]
    assert len(router.failover_audit_log) == 1
    assert router.failover_audit_log[0].failed_provider_id == "google"
    assert router.failover_audit_log[0].failover_to_provider_id == "openai"


@pytest.mark.asyncio
async def test_all_providers_failed_preserves_task_state():
    vault = KeyVault()
    vault.register_key("google", "AIzaSy_Key")
    router = IntelligentModelRouter(vault=vault)
    router.register_candidate("google", "gemini-1.5-pro")

    async def broken_dispatch(provider_id: str, model_id: str, api_key: str):
        raise ConnectionError("Network unreachable")

    task_state = {"step_id": 42, "code_patch": "def foo(): pass", "uncommitted_files": ["app.py"]}

    # All providers fail: must raise AllProvidersFailedError with preserved state
    with pytest.raises(AllProvidersFailedError) as exc_info:
        await router.execute_with_failover(
            dispatch_fn=broken_dispatch,
            task_state_to_preserve=task_state,
        )

    err = exc_info.value
    assert err.task_state["step_id"] == 42
    assert "code_patch" in err.task_state
    assert "All 1 providers in the failover cascade failed" in str(err)
