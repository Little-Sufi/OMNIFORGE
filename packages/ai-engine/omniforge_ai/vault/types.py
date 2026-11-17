"""
OMNIFORGE Key Vault - Types, Enums, and Contracts for Multi-Key Management.
"""

from __future__ import annotations

from enum import Enum
from typing import Dict, List, Optional
from pydantic import BaseModel, Field


class KeySelectionStrategy(str, Enum):
    """Algorithms for choosing an API key from a multi-key provider pool."""
    ROUND_ROBIN = "round_robin"                  # Cycles sequentially through healthy keys
    LEAST_RECENTLY_USED = "least_recently_used"  # Dispatches to the key idle for the longest duration
    LOWEST_USAGE = "lowest_usage"                # Prioritizes keys with lowest total token volume
    HEALTH_BASED = "health_based"                # Prefers keys with lowest error rate and lowest latency
    MANUAL = "manual"                            # Uses a user-designated primary key ID
    PROVIDER_RECOMMENDED = "provider_recommended"# Respects rate-limit tier weighting and provider defaults


class KeyHealthStatus(str, Enum):
    """Real-time operational health state of an individual API credential."""
    HEALTHY = "healthy"                # Fully operational with recent successful requests
    TESTING = "testing"                # Connection test in flight
    RATE_LIMITED = "rate_limited"      # Temporary 429 backoff; automatic recovery scheduled
    QUOTA_EXHAUSTED = "quota_exhausted"# Account-level billing limit or hard quota reached; DO NOT ROTATE TO BYPASS
    INVALID = "invalid"                # Authentication failed (HTTP 401/403 Invalid API Key)
    COOLING_DOWN = "cooling_down"      # In exponential backoff window


class KeyUsageStats(BaseModel):
    """Usage and token accounting per individual credential."""
    total_requests: int = 0
    successful_requests: int = 0
    failed_requests: int = 0
    rate_limited_count: int = 0
    input_tokens: int = 0
    output_tokens: int = 0
    total_tokens: int = 0
    estimated_cost_usd: float = 0.0
    last_used_at: float = 0.0
    last_error_at: float = 0.0
    last_error_message: Optional[str] = None
    consecutive_errors: int = 0


class KeyAccount(BaseModel):
    """An individual API credential account registered under a provider."""
    key_id: str
    provider_id: str                   # e.g. "google", "openai", "anthropic"
    label: str                         # e.g. "Personal Workspace", "Team Prod Key", "Free Tier A"
    api_key_masked: str                # e.g. "AIzaSy...4x9f"
    api_key_plaintext: str             # Secure stored credential
    organization_id: Optional[str] = None
    health_status: KeyHealthStatus = KeyHealthStatus.HEALTHY
    rate_limit_rpm: Optional[int] = None
    priority_weight: int = 100         # 1-100 (higher = preferred in weighted selection)
    stats: KeyUsageStats = Field(default_factory=KeyUsageStats)
    backoff_attempts: int = 0
    recovery_scheduled_at: float = 0.0 # Unix timestamp when cooling down expires
    created_at: float = Field(default_factory=lambda: 0.0)
    is_active: bool = True
