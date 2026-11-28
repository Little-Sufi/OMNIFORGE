"""
OMNIFORGE Secure Key Vault & Multi-Key Manager.
Supports multiple accounts per provider, usage tracking, exponential backoff, and quota gating.
"""

from __future__ import annotations

import json
import os
import time
import uuid
from pathlib import Path
from typing import Dict, List, Optional
import httpx

from .types import (
    KeyAccount,
    KeyHealthStatus,
    KeySelectionStrategy,
    KeyUsageStats,
)
from .selection_strategies import (
    BaseKeySelector,
    CredentialsExhaustedError,
    HealthBasedSelector,
    LeastRecentlyUsedSelector,
    LowestUsageSelector,
    ManualSelector,
    ProviderRecommendedSelector,
    RoundRobinSelector,
)


class KeyVault:
    """
    Central repository for multi-key management across AI providers.
    Supports optional encrypted on-disk persistence (~/.omniforge/vault.json).
    """

    def __init__(self, storage_path: Optional[Path | str] = None):
        # provider_id -> List[KeyAccount]
        self._provider_keys: Dict[str, List[KeyAccount]] = {}
        # provider_id -> KeySelectionStrategy
        self._strategies: Dict[str, KeySelectionStrategy] = {}
        # provider_id -> designated manual key ID
        self._manual_assignments: Dict[str, str] = {}
        self.storage_path: Optional[Path] = Path(storage_path) if storage_path else None

        self._selectors: Dict[KeySelectionStrategy, BaseKeySelector] = {
            KeySelectionStrategy.ROUND_ROBIN: RoundRobinSelector(),
            KeySelectionStrategy.LEAST_RECENTLY_USED: LeastRecentlyUsedSelector(),
            KeySelectionStrategy.LOWEST_USAGE: LowestUsageSelector(),
            KeySelectionStrategy.HEALTH_BASED: HealthBasedSelector(),
            KeySelectionStrategy.MANUAL: ManualSelector(),
            KeySelectionStrategy.PROVIDER_RECOMMENDED: ProviderRecommendedSelector(),
        }

        if self.storage_path:
            self.load_from_disk()

    def _get_fernet(self):
        if not self.storage_path:
            return None
        try:
            from cryptography.fernet import Fernet
            key_file = self.storage_path.parent / ".vault_key"
            self.storage_path.parent.mkdir(parents=True, exist_ok=True)
            if key_file.exists():
                key_bytes = key_file.read_bytes().strip()
            else:
                key_bytes = Fernet.generate_key()
                key_file.write_bytes(key_bytes)
                try:
                    os.chmod(key_file, 0o600)
                except Exception:
                    pass
            return Fernet(key_bytes)
        except Exception:
            return None

    def save_to_disk(self) -> None:
        if not self.storage_path:
            return
        self.storage_path.parent.mkdir(parents=True, exist_ok=True)
        payload = {
            "strategies": {k: v.value for k, v in self._strategies.items()},
            "manual_assignments": self._manual_assignments,
            "keys": [
                {
                    "key_id": k.key_id,
                    "provider_id": k.provider_id,
                    "label": k.label,
                    "api_key": k.api_key_plaintext,
                    "organization_id": k.organization_id,
                    "rate_limit_rpm": k.rate_limit_rpm,
                    "priority_weight": k.priority_weight,
                    "created_at": k.created_at,
                }
                for keys in self._provider_keys.values()
                for k in keys
            ],
        }
        raw = json.dumps(payload).encode("utf-8")
        fernet = self._get_fernet()
        if fernet:
            raw = fernet.encrypt(raw)
        self.storage_path.write_bytes(raw)
        try:
            os.chmod(self.storage_path, 0o600)
        except Exception:
            pass

    def load_from_disk(self) -> None:
        if not self.storage_path or not self.storage_path.exists():
            return
        try:
            raw = self.storage_path.read_bytes()
            fernet = self._get_fernet()
            if fernet:
                try:
                    raw = fernet.decrypt(raw)
                except Exception:
                    pass
            data = json.loads(raw.decode("utf-8"))
            for p_id, strat in data.get("strategies", {}).items():
                try:
                    self._strategies[p_id] = KeySelectionStrategy(strat)
                except ValueError:
                    pass
            self._manual_assignments = data.get("manual_assignments", {})
            for item in data.get("keys", []):
                account = KeyAccount(
                    key_id=item["key_id"],
                    provider_id=item["provider_id"],
                    label=item.get("label", "Default Account"),
                    api_key_masked=self._mask_key(item["api_key"]),
                    api_key_plaintext=item["api_key"],
                    organization_id=item.get("organization_id"),
                    rate_limit_rpm=item.get("rate_limit_rpm"),
                    priority_weight=item.get("priority_weight", 100),
                    created_at=item.get("created_at", time.time()),
                )
                self._provider_keys.setdefault(account.provider_id, []).append(account)
        except Exception:
            pass

    def _mask_key(self, key_text: str) -> str:
        """Masks key for secure display: keeps first 5 and last 4 characters."""
        clean = key_text.strip()
        if len(clean) <= 10:
            return "***"
        return f"{clean[:5]}...{clean[-4:]}"

    def register_key(
        self,
        provider_id: str,
        api_key: str,
        label: str = "Default Account",
        organization_id: Optional[str] = None,
        rate_limit_rpm: Optional[int] = None,
        priority_weight: int = 100,
    ) -> KeyAccount:
        """Registers a new API key account under a provider."""
        key_id = f"key_{provider_id}_{uuid.uuid4().hex[:8]}"
        account = KeyAccount(
            key_id=key_id,
            provider_id=provider_id,
            label=label,
            api_key_masked=self._mask_key(api_key),
            api_key_plaintext=api_key,
            organization_id=organization_id,
            rate_limit_rpm=rate_limit_rpm,
            priority_weight=priority_weight,
            created_at=time.time(),
        )

        self._provider_keys.setdefault(provider_id, []).append(account)
        if provider_id not in self._strategies:
            self._strategies[provider_id] = KeySelectionStrategy.ROUND_ROBIN

        self.save_to_disk()
        return account

    def remove_key(self, provider_id: str, key_id: str) -> bool:
        """Removes a key from a provider pool."""
        keys = self._provider_keys.get(provider_id, [])
        initial_len = len(keys)
        self._provider_keys[provider_id] = [k for k in keys if k.key_id != key_id]
        removed = len(self._provider_keys[provider_id]) < initial_len
        if removed:
            self.save_to_disk()
        return removed

    def get_keys_for_provider(self, provider_id: str) -> List[KeyAccount]:
        """Returns all registered keys for a provider."""
        return list(self._provider_keys.get(provider_id, []))

    def get_all_keys(self) -> List[KeyAccount]:
        """Returns all registered keys across all providers."""
        all_keys = []
        for keys in self._provider_keys.values():
            all_keys.extend(keys)
        return all_keys

    def set_selection_strategy(self, provider_id: str, strategy: KeySelectionStrategy) -> None:
        """Sets the active key selection algorithm for a provider."""
        self._strategies[provider_id] = strategy
        self.save_to_disk()

    def get_selection_strategy(self, provider_id: str) -> KeySelectionStrategy:
        return self._strategies.get(provider_id, KeySelectionStrategy.ROUND_ROBIN)

    def set_manual_key(self, provider_id: str, key_id: str) -> None:
        """Designates a specific manual key to be used when strategy is MANUAL."""
        self._manual_assignments[provider_id] = key_id
        self.save_to_disk()

    def select_active_key(self, provider_id: str) -> KeyAccount:
        """
        Selects the best available key for an outbound request.
        Applies exponential backoff check and respects quota restrictions.
        """
        keys = self._provider_keys.get(provider_id, [])
        if not keys:
            raise CredentialsExhaustedError(f"No API credentials configured for provider '{provider_id}'.")

        strategy = self._strategies.get(provider_id, KeySelectionStrategy.ROUND_ROBIN)
        selector = self._selectors[strategy]
        manual_id = self._manual_assignments.get(provider_id)

        selected = selector.select_key(keys, manual_key_id=manual_id)
        selected.stats.last_used_at = time.time()
        return selected

    def record_usage(
        self,
        key_id: str,
        input_tokens: int,
        output_tokens: int,
        cost_usd: float = 0.0,
        success: bool = True,
        error_message: Optional[str] = None,
    ) -> None:
        """Records token metrics, request counts, and error states for a key."""
        now = time.time()
        for keys in self._provider_keys.values():
            for k in keys:
                if k.key_id == key_id:
                    k.stats.total_requests += 1
                    k.stats.last_used_at = now
                    if success:
                        k.stats.successful_requests += 1
                        k.stats.consecutive_errors = 0
                        k.stats.input_tokens += input_tokens
                        k.stats.output_tokens += output_tokens
                        k.stats.total_tokens += (input_tokens + output_tokens)
                        k.stats.estimated_cost_usd += cost_usd
                        if k.health_status == KeyHealthStatus.COOLING_DOWN:
                            k.health_status = KeyHealthStatus.HEALTHY
                    else:
                        k.stats.failed_requests += 1
                        k.stats.consecutive_errors += 1
                        k.stats.last_error_at = now
                        k.stats.last_error_message = error_message
                    return

    def mark_rate_limited(
        self,
        key_id: str,
        base_backoff_seconds: float = 5.0,
        max_backoff_seconds: float = 300.0,
    ) -> float:
        """
        Applies exponential backoff when a key encounters HTTP 429.
        Returns the scheduled backoff duration in seconds.
        """
        now = time.time()
        for keys in self._provider_keys.values():
            for k in keys:
                if k.key_id == key_id:
                    k.stats.rate_limited_count += 1
                    k.stats.last_error_at = now
                    k.backoff_attempts += 1
                    k.health_status = KeyHealthStatus.COOLING_DOWN

                    # Exponential backoff: base * (2 ** (attempts - 1))
                    backoff = min(max_backoff_seconds, base_backoff_seconds * (2 ** (k.backoff_attempts - 1)))
                    k.recovery_scheduled_at = now + backoff
                    return backoff
        return base_backoff_seconds

    def mark_quota_exhausted(self, key_id: str, reason: str = "Insufficient quota or billing limit exceeded") -> None:
        """
        Permanently halts key dispatch upon account quota exhaustion.
        DOES NOT ROTATE TO BYPASS TERMS OF SERVICE.
        """
        for keys in self._provider_keys.values():
            for k in keys:
                if k.key_id == key_id:
                    k.health_status = KeyHealthStatus.QUOTA_EXHAUSTED
                    k.stats.last_error_at = time.time()
                    k.stats.last_error_message = f"Quota Exhausted: {reason}"
                    return

    def check_scheduled_recoveries(self) -> List[str]:
        """
        Checks all cooling-down keys and restores those whose backoff timer has elapsed.
        Returns list of recovered key IDs.
        """
        now = time.time()
        recovered = []
        for keys in self._provider_keys.values():
            for k in keys:
                if k.health_status == KeyHealthStatus.COOLING_DOWN and now >= k.recovery_scheduled_at:
                    k.health_status = KeyHealthStatus.HEALTHY
                    k.backoff_attempts = 0
                    recovered.append(k.key_id)
        return recovered
