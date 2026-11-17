"""
OMNIFORGE Key Selection Strategies.
Implements Round Robin, LRU, Lowest Usage, Health-Based, Manual, and Provider Recommended.
Enforces strict quota respect and backoff compliance.
"""

from __future__ import annotations

import time
from abc import ABC, abstractmethod
from typing import List, Optional
from .types import KeyAccount, KeyHealthStatus


class CredentialsExhaustedError(Exception):
    """Raised when all credentials for a provider are exhausted, invalid, or currently in backoff."""
    pass


class BaseKeySelector(ABC):
    """Abstract interface for key selection algorithms."""

    @abstractmethod
    def select_key(self, keys: List[KeyAccount], manual_key_id: Optional[str] = None) -> KeyAccount:
        """Selects the eligible KeyAccount according to the strategy."""
        pass

    def filter_eligible_keys(self, keys: List[KeyAccount]) -> List[KeyAccount]:
        """
        Filters keys that are active and not disqualified by quota exhaustion or active backoff.
        Strictly complies with provider terms of service:
        - Never rotates to quota-exhausted keys.
        - Respects exponential backoff cool-down windows.
        """
        now = time.time()
        eligible = []
        for k in keys:
            if not k.is_active:
                continue

            # Hard stop on quota exhaustion
            if k.health_status == KeyHealthStatus.QUOTA_EXHAUSTED:
                continue

            # Hard stop on invalid credentials
            if k.health_status == KeyHealthStatus.INVALID:
                continue

            # Check backoff expiration
            if k.health_status in {KeyHealthStatus.RATE_LIMITED, KeyHealthStatus.COOLING_DOWN}:
                if now < k.recovery_scheduled_at:
                    # Still in backoff window
                    continue
                else:
                    # Backoff expired: restore to healthy
                    k.health_status = KeyHealthStatus.HEALTHY
                    k.backoff_attempts = 0

            eligible.append(k)

        return eligible


class RoundRobinSelector(BaseKeySelector):
    """Cycles sequentially through eligible keys."""

    def __init__(self):
        self._index_tracker: dict[str, int] = {}

    def select_key(self, keys: List[KeyAccount], manual_key_id: Optional[str] = None) -> KeyAccount:
        eligible = self.filter_eligible_keys(keys)
        if not eligible:
            raise CredentialsExhaustedError(
                "All configured API credentials are currently exhausted, rate-limited, or invalid."
            )

        provider_id = eligible[0].provider_id
        idx = self._index_tracker.get(provider_id, 0) % len(eligible)
        selected = eligible[idx]
        self._index_tracker[provider_id] = (idx + 1) % len(eligible)
        return selected


class LeastRecentlyUsedSelector(BaseKeySelector):
    """Selects the key that has been idle for the longest duration."""

    def select_key(self, keys: List[KeyAccount], manual_key_id: Optional[str] = None) -> KeyAccount:
        eligible = self.filter_eligible_keys(keys)
        if not eligible:
            raise CredentialsExhaustedError("All API credentials are exhausted or in backoff.")

        # Sort by last_used_at ascending (oldest first)
        return min(eligible, key=lambda k: k.stats.last_used_at)


class LowestUsageSelector(BaseKeySelector):
    """Prioritizes keys with the lowest cumulative token volume."""

    def select_key(self, keys: List[KeyAccount], manual_key_id: Optional[str] = None) -> KeyAccount:
        eligible = self.filter_eligible_keys(keys)
        if not eligible:
            raise CredentialsExhaustedError("All API credentials are exhausted or in backoff.")

        return min(eligible, key=lambda k: k.stats.total_tokens)


class HealthBasedSelector(BaseKeySelector):
    """Prefers keys with zero recent errors, highest success rate, and lowest consecutive failures."""

    def select_key(self, keys: List[KeyAccount], manual_key_id: Optional[str] = None) -> KeyAccount:
        eligible = self.filter_eligible_keys(keys)
        if not eligible:
            raise CredentialsExhaustedError("All API credentials are exhausted or in backoff.")

        def score(k: KeyAccount) -> float:
            total = k.stats.total_requests
            if total == 0:
                return 100.0  # Fresh key gets high score
            success_rate = (k.stats.successful_requests / total) * 100.0
            error_penalty = k.stats.consecutive_errors * 25.0
            return success_rate - error_penalty

        return max(eligible, key=score)


class ManualSelector(BaseKeySelector):
    """Dispatches exclusively to a user-designated key ID."""

    def select_key(self, keys: List[KeyAccount], manual_key_id: Optional[str] = None) -> KeyAccount:
        if not manual_key_id:
            # Fallback to first active key
            eligible = self.filter_eligible_keys(keys)
            if not eligible:
                raise CredentialsExhaustedError("No active credentials available.")
            return eligible[0]

        for k in keys:
            if k.key_id == manual_key_id:
                if k.health_status == KeyHealthStatus.QUOTA_EXHAUSTED:
                    raise CredentialsExhaustedError(
                        f"Manually selected key '{k.label}' has exhausted its account quota."
                    )
                return k

        raise KeyError(f"Key with ID '{manual_key_id}' not found in provider credential pool.")


class ProviderRecommendedSelector(BaseKeySelector):
    """
    Selects key based on weighted priority and rate-limit tiers configured for the account.
    """

    def select_key(self, keys: List[KeyAccount], manual_key_id: Optional[str] = None) -> KeyAccount:
        eligible = self.filter_eligible_keys(keys)
        if not eligible:
            raise CredentialsExhaustedError("All API credentials are exhausted or in backoff.")

        # Sort by priority_weight descending, then total_requests ascending
        eligible_sorted = sorted(
            eligible,
            key=lambda k: (-k.priority_weight, k.stats.total_requests)
        )
        return eligible_sorted[0]
