"""OMNIFORGE Universal AI Provider Engine."""

from .types import (
    Role,
    ProviderType,
    ToolDefinition,
    ToolCall,
    Message,
    StreamChunk,
    ModelCapabilities,
    TokenUsage,
    CostEstimate,
    ConnectionTestResult,
    ProviderConfig
)
from .exceptions import (
    AIProviderError,
    AuthenticationError,
    RateLimitError,
    ContextLengthExceededError,
    ProviderUnavailableError,
    ModelNotFoundError,
    CapabilityUnsupportedError,
    ToolCallError
)
from .pricing import CostEstimator
from .capabilities import CapabilityDetector
from .adapters.base import BaseProvider, BaseModelAdapter
from .adapters.registry import DEFAULT_PROVIDERS, ProviderFactory
from .universal_client import UniversalModelClient
from .health import ProviderHealthMonitor
from .vault import (
    KeyAccount,
    KeyHealthStatus,
    KeySelectionStrategy,
    KeyVault,
)
from .routing import (
    AllProvidersFailedError,
    FailoverEvent,
    IntelligentModelRouter,
    RouteDecision,
    RoutingCriteria,
    RoutingStrategy,
)
from .discovery import (
    ModelCategory,
    FreeAccessClassification,
    LicenseMetadata,
    DiscoveredModel,
    ModelClassifier,
    UniversalModelDiscoveryEngine,
)
from .evaluation import (
    BenchmarkSourceType,
    EngineeringTaskType,
    RankingCategory,
    BenchmarkScore,
    ModelCapabilityProfile,
    TaskRecommendation,
    RankedModelEntry,
    ModelIntelligenceEngine,
)

__all__ = [
    "Role",
    "ProviderType",
    "ToolDefinition",
    "ToolCall",
    "Message",
    "StreamChunk",
    "ModelCapabilities",
    "TokenUsage",
    "CostEstimate",
    "ConnectionTestResult",
    "ProviderConfig",
    "AIProviderError",
    "AuthenticationError",
    "RateLimitError",
    "ContextLengthExceededError",
    "ProviderUnavailableError",
    "ModelNotFoundError",
    "CapabilityUnsupportedError",
    "ToolCallError",
    "CostEstimator",
    "CapabilityDetector",
    "BaseProvider",
    "BaseModelAdapter",
    "DEFAULT_PROVIDERS",
    "ProviderFactory",
    "UniversalModelClient",
    "ProviderHealthMonitor",
    "KeyAccount",
    "KeyHealthStatus",
    "KeySelectionStrategy",
    "KeyVault",
    "AllProvidersFailedError",
    "FailoverEvent",
    "IntelligentModelRouter",
    "RouteDecision",
    "RoutingCriteria",
    "RoutingStrategy",
    "ModelCategory",
    "FreeAccessClassification",
    "LicenseMetadata",
    "DiscoveredModel",
    "ModelClassifier",
    "UniversalModelDiscoveryEngine",
    "BenchmarkSourceType",
    "EngineeringTaskType",
    "RankingCategory",
    "BenchmarkScore",
    "ModelCapabilityProfile",
    "TaskRecommendation",
    "RankedModelEntry",
    "ModelIntelligenceEngine",
]
