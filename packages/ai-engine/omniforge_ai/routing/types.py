"""
OMNIFORGE Intelligent Model Router - Types, Criteria, and Route Decision Models.
"""

from __future__ import annotations

from enum import Enum
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field


class RoutingStrategy(str, Enum):
    """Intelligent Model Routing Strategies."""
    BEST_QUALITY = "best_quality"    # Maximizes reasoning, code accuracy, and benchmark tier
    BEST_SPEED = "best_speed"        # Minimizes time-to-first-token and maximizes tokens/sec
    LOWEST_COST = "lowest_cost"      # Minimizes USD token expenditure (prefers free local and low-cost tiers)
    LOCAL_FIRST = "local_first"      # Prioritizes on-premise local runtimes (Ollama, vLLM, LM Studio)
    CLOUD_FIRST = "cloud_first"      # Prioritizes cloud frontier foundation models
    BALANCED = "balanced"            # Weighted balance between quality, latency, and cost
    USER_DEFINED = "user_defined"    # Adheres strictly to the user's manual cascade order


class RoutingCriteria(BaseModel):
    """Requirements and constraints for a model dispatch."""
    task_type: str = "general"                 # "code_generation", "architectural_planning", "quick_query", "review"
    min_context_window: int = 16384
    requires_tools: bool = True
    requires_vision: bool = False
    requires_structured_output: bool = False
    requires_reasoning: bool = False
    prefer_offline: bool = False
    max_latency_budget_ms: Optional[float] = None
    max_cost_budget_usd: Optional[float] = None


class RouteDecision(BaseModel):
    """The chosen model route and failover cascade."""
    primary_provider_id: str
    primary_model_id: str
    strategy_used: RoutingStrategy
    rationale: str
    failover_chain: List[Dict[str, str]] = Field(default_factory=list)  # [{"provider": "openai", "model": "gpt-4o"}]
    estimated_cost_per_1m_tokens: float = 0.0
    expected_latency_ms: float = 0.0


class FailoverEvent(BaseModel):
    """Audit log entry when a provider failover occurs."""
    timestamp: float
    failed_provider_id: str
    failed_model_id: str
    error_reason: str
    failover_to_provider_id: str
    failover_to_model_id: str
    attempt_number: int
