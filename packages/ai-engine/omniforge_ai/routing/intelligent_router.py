"""
OMNIFORGE Intelligent Model Router with Automatic Provider Failover.
Independent of the agent engine.
"""

from __future__ import annotations

import asyncio
import time
from typing import Any, Callable, Dict, List, Optional

from ..vault.key_vault import KeyVault
from ..vault.types import KeyAccount, KeyHealthStatus
from .strategies import ModelCandidate, rank_candidates
from .types import (
    FailoverEvent,
    RouteDecision,
    RoutingCriteria,
    RoutingStrategy,
)


class AllProvidersFailedError(Exception):
    """
    Raised when all candidate providers in the failover chain fail.
    Preserves task state and returns actionable diagnostic telemetry.
    """
    def __init__(self, message: str, task_state: Dict[str, Any], failover_events: List[FailoverEvent]):
        super().__init__(message)
        self.task_state = task_state
        self.failover_events = failover_events


class IntelligentModelRouter:
    """
    Independent Routing and Failover Engine.
    Dispatches prompts across cloud providers and local runtimes based on
    Quality, Speed, Cost, Local-First, and User-Defined failover orders.
    """

    def __init__(
        self,
        vault: Optional[KeyVault] = None,
        default_strategy: RoutingStrategy = RoutingStrategy.BALANCED,
    ):
        self.vault = vault or KeyVault()
        self.default_strategy = default_strategy
        self.user_failover_order: List[str] = [
            "google", "openai", "anthropic", "deepseek", "ollama"
        ]
        self._registered_candidates: Dict[str, ModelCandidate] = {}
        self.failover_audit_log: List[FailoverEvent] = []

    def set_strategy(self, strategy: RoutingStrategy) -> None:
        self.default_strategy = strategy

    def set_user_failover_order(self, order: List[str]) -> None:
        """Sets user-defined priority cascade (e.g. ['gemini', 'openai', 'deepseek', 'ollama'])."""
        self.user_failover_order = order

    def register_candidate(
        self,
        provider_id: str,
        model_id: str,
        is_local: bool = False,
        context_window: int = 32768,
        supports_tools: bool = True,
        supports_vision: bool = False,
        supports_reasoning: bool = False,
        latency_ms: float = 500.0,
    ) -> None:
        """Registers an available model candidate in the router registry."""
        key = f"{provider_id}:{model_id}"
        self._registered_candidates[key] = ModelCandidate(
            provider_id=provider_id,
            model_id=model_id,
            is_local=is_local,
            context_window=context_window,
            supports_tools=supports_tools,
            supports_vision=supports_vision,
            supports_reasoning=supports_reasoning,
            latency_ms=latency_ms,
        )

    def route(
        self,
        criteria: Optional[RoutingCriteria] = None,
        strategy: Optional[RoutingStrategy] = None,
    ) -> RouteDecision:
        """
        Determines the optimal model route and ordered failover chain.
        """
        active_criteria = criteria or RoutingCriteria()
        active_strategy = strategy or self.default_strategy

        candidates = list(self._registered_candidates.values())
        if not candidates:
            # Fallback default candidate if none registered
            return RouteDecision(
                primary_provider_id="google",
                primary_model_id="gemini-1.5-pro",
                strategy_used=active_strategy,
                rationale="Fallback default route (registry empty).",
                failover_chain=[{"provider": "google", "model": "gemini-1.5-pro"}],
            )

        # Rank candidates based on strategy and criteria
        ranked = rank_candidates(
            candidates=candidates,
            strategy=active_strategy,
            criteria=active_criteria,
            user_failover_order=self.user_failover_order,
        )

        primary = ranked[0]
        chain = [{"provider": c.provider_id, "model": c.model_id} for c in ranked[1:5]]

        rationale = (
            f"Selected {primary.provider_id}:{primary.model_id} via {active_strategy.value.upper()} strategy "
            f"(Quality: {primary.quality_score:.1f}, Est Latency: {primary.latency_ms:.0f}ms, Cost: ${primary.cost_per_1m:.2f}/1M)."
        )

        return RouteDecision(
            primary_provider_id=primary.provider_id,
            primary_model_id=primary.model_id,
            strategy_used=active_strategy,
            rationale=rationale,
            failover_chain=chain,
            estimated_cost_per_1m_tokens=primary.cost_per_1m,
            expected_latency_ms=primary.latency_ms,
        )

    async def execute_with_failover(
        self,
        dispatch_fn: Callable[[str, str, Optional[str]], Any],
        criteria: Optional[RoutingCriteria] = None,
        strategy: Optional[RoutingStrategy] = None,
        task_state_to_preserve: Optional[Dict[str, Any]] = None,
    ) -> Any:
        """
        Executes an inference dispatch with automatic provider failover.
        Cascades through the failover chain if primary encounters rate limit,
        network timeout, or quota exhaustion.
        """
        decision = self.route(criteria=criteria, strategy=strategy)
        cascade = [{"provider": decision.primary_provider_id, "model": decision.primary_model_id}]
        cascade.extend(decision.failover_chain)

        failover_events: List[FailoverEvent] = []

        for attempt, target in enumerate(cascade, start=1):
            prov_id = target["provider"]
            model_id = target["model"]

            # Select active key from vault
            api_key: Optional[str] = None
            key_account: Optional[KeyAccount] = None
            try:
                key_account = self.vault.select_active_key(prov_id)
                api_key = key_account.api_key_plaintext
            except Exception:
                # Local runtimes like Ollama don't require an API key
                api_key = "local_runtime"

            try:
                # Attempt dispatch
                result = await dispatch_fn(prov_id, model_id, api_key)

                # Record success on key vault
                if key_account:
                    self.vault.record_usage(key_account.key_id, input_tokens=100, output_tokens=100, success=True)

                return result

            except Exception as ex:
                err_str = str(ex).lower()

                # Detect Rate Limit (HTTP 429)
                if "429" in err_str or "rate limit" in err_str:
                    if key_account:
                        backoff = self.vault.mark_rate_limited(key_account.key_id)
                # Detect Quota Exhaustion
                elif "quota" in err_str or "billing" in err_str or "insufficient_quota" in err_str:
                    if key_account:
                        self.vault.mark_quota_exhausted(key_account.key_id, reason=str(ex))
                else:
                    if key_account:
                        self.vault.record_usage(key_account.key_id, input_tokens=0, output_tokens=0, success=False, error_message=str(ex))

                # If there is another provider in the cascade, log failover and proceed
                if attempt < len(cascade):
                    next_target = cascade[attempt]
                    event = FailoverEvent(
                        timestamp=time.time(),
                        failed_provider_id=prov_id,
                        failed_model_id=model_id,
                        error_reason=str(ex)[:150],
                        failover_to_provider_id=next_target["provider"],
                        failover_to_model_id=next_target["model"],
                        attempt_number=attempt,
                    )
                    failover_events.append(event)
                    self.failover_audit_log.append(event)
                    # Brief pause before failover retry
                    await asyncio.sleep(0.05)
                    continue

        # All candidate providers failed: Preserve task state and inform user!
        saved_state = task_state_to_preserve or {"status": "preserved_at_exhaustion", "timestamp": time.time()}
        error_msg = (
            f"All {len(cascade)} providers in the failover cascade failed. "
            f"Primary: {decision.primary_provider_id}:{decision.primary_model_id}. "
            f"Task state has been preserved. Check API credentials or activate local inference."
        )
        raise AllProvidersFailedError(error_msg, task_state=saved_state, failover_events=failover_events)
