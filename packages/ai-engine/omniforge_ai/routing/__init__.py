"""
OMNIFORGE Intelligent Model Routing Package.
"""

from .types import (
    FailoverEvent,
    RouteDecision,
    RoutingCriteria,
    RoutingStrategy,
)
from .strategies import ModelCandidate, rank_candidates
from .intelligent_router import (
    AllProvidersFailedError,
    IntelligentModelRouter,
)

__all__ = [
    "FailoverEvent",
    "RouteDecision",
    "RoutingCriteria",
    "RoutingStrategy",
    "ModelCandidate",
    "rank_candidates",
    "AllProvidersFailedError",
    "IntelligentModelRouter",
]
