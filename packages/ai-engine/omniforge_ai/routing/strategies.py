"""
OMNIFORGE Routing Strategy Algorithms.
Implements Best Quality, Best Speed, Lowest Cost, Local First, Cloud First, Balanced, and User Defined.
"""

from __future__ import annotations

from typing import Dict, List, Optional, Tuple
from ..pricing import MODEL_PRICING
from .types import RouteDecision, RoutingCriteria, RoutingStrategy


# Baseline empirical quality rating (0-100)
QUALITY_RATINGS: Dict[str, float] = {
    # Frontier reasoning & code
    "claude-3-5-sonnet-20241022": 98.0,
    "gpt-4o": 96.0,
    "gemini-1.5-pro": 95.0,
    "deepseek-reasoner": 96.0,
    "o3-mini": 95.0,
    "deepseek-chat": 92.0,
    "qwen2.5-coder:32b": 91.0,
    # Fast / balanced tiers
    "claude-3-5-haiku-20241022": 88.0,
    "gemini-1.5-flash": 86.0,
    "gpt-4o-mini": 85.0,
    "qwen2.5-coder:14b": 85.0,
    "mistral-large-latest": 90.0,
    "groq-llama-3.3-70b": 89.0,
    # Lightweight local
    "qwen2.5-coder:7b": 76.0,
    "llama3.2:3b": 68.0,
}

# Baseline empirical latency rating (lower ms = faster)
ESTIMATED_LATENCIES_MS: Dict[str, float] = {
    "groq-llama-3.3-70b": 180.0,
    "cerebras-llama3.1-70b": 150.0,
    "gemini-1.5-flash": 320.0,
    "claude-3-5-haiku-20241022": 380.0,
    "gpt-4o-mini": 400.0,
    "qwen2.5-coder:7b": 450.0,
    "qwen2.5-coder:14b": 650.0,
    "deepseek-chat": 700.0,
    "gemini-1.5-pro": 850.0,
    "gpt-4o": 900.0,
    "claude-3-5-sonnet-20241022": 950.0,
    "deepseek-reasoner": 1800.0,
}


class ModelCandidate:
    def __init__(
        self,
        provider_id: str,
        model_id: str,
        is_local: bool,
        context_window: int,
        supports_tools: bool,
        supports_vision: bool,
        supports_reasoning: bool,
        latency_ms: float = 500.0,
    ):
        self.provider_id = provider_id
        self.model_id = model_id
        self.is_local = is_local
        self.context_window = context_window
        self.supports_tools = supports_tools
        self.supports_vision = supports_vision
        self.supports_reasoning = supports_reasoning
        self.latency_ms = latency_ms

        pricing = MODEL_PRICING.get(model_id)
        if pricing:
            self.cost_per_1m = pricing[0] + pricing[1]
        elif is_local:
            self.cost_per_1m = 0.0
        else:
            self.cost_per_1m = 2.0  # conservative fallback

        self.quality_score = QUALITY_RATINGS.get(model_id, 80.0 if not is_local else 75.0)

    def matches_criteria(self, c: RoutingCriteria) -> bool:
        if self.context_window < c.min_context_window:
            return False
        if c.requires_tools and not self.supports_tools:
            return False
        if c.requires_vision and not self.supports_vision:
            return False
        if c.requires_reasoning and not self.supports_reasoning:
            return False
        if c.prefer_offline and not self.is_local:
            return False
        return True


def rank_candidates(
    candidates: List[ModelCandidate],
    strategy: RoutingStrategy,
    criteria: RoutingCriteria,
    user_failover_order: Optional[List[str]] = None,
) -> List[ModelCandidate]:
    """
    Filters and ranks model candidates according to the active RoutingStrategy.
    """
    # 1. Filter out candidates failing hard criteria
    eligible = [c for c in candidates if c.matches_criteria(criteria)]
    if not eligible:
        # Fallback to relax context window if possible
        eligible = [c for c in candidates if (not criteria.requires_tools or c.supports_tools)]
    if not eligible:
        return candidates  # absolute fallback

    # 2. Rank according to strategy
    if strategy == RoutingStrategy.BEST_QUALITY:
        return sorted(eligible, key=lambda c: -c.quality_score)

    elif strategy == RoutingStrategy.BEST_SPEED:
        return sorted(eligible, key=lambda c: c.latency_ms)

    elif strategy == RoutingStrategy.LOWEST_COST:
        # 0 cost local first, then ascending USD
        return sorted(eligible, key=lambda c: (c.cost_per_1m, -c.quality_score))

    elif strategy == RoutingStrategy.LOCAL_FIRST:
        # Local models first, then ranked by quality
        return sorted(eligible, key=lambda c: (0 if c.is_local else 1, -c.quality_score))

    elif strategy == RoutingStrategy.CLOUD_FIRST:
        # Cloud models first, then ranked by quality
        return sorted(eligible, key=lambda c: (0 if not c.is_local else 1, -c.quality_score))

    elif strategy == RoutingStrategy.BALANCED:
        # Composite score: 45% quality, 30% speed, 25% cost efficiency
        def composite_score(c: ModelCandidate) -> float:
            cost_norm = max(0.0, 100.0 - (c.cost_per_1m * 5.0))
            speed_norm = max(0.0, 100.0 - (c.latency_ms / 20.0))
            return (0.45 * c.quality_score) + (0.30 * speed_norm) + (0.25 * cost_norm)

        return sorted(eligible, key=lambda c: -composite_score(c))

    elif strategy == RoutingStrategy.USER_DEFINED and user_failover_order:
        # Strict user-specified cascade order (e.g. ["gemini-1.5-pro", "gpt-4o", "deepseek-chat", "ollama"])
        def user_order(c: ModelCandidate) -> int:
            for idx, pattern in enumerate(user_failover_order):
                if pattern.lower() in c.provider_id.lower() or pattern.lower() in c.model_id.lower():
                    return idx
            return 999

        return sorted(eligible, key=user_order)

    # Fallback default
    return sorted(eligible, key=lambda c: -c.quality_score)
