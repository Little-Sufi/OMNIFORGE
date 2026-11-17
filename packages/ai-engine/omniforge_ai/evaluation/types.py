from __future__ import annotations
from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Dict, List, Optional


class BenchmarkSourceType(str, Enum):
    OFFICIAL_BENCHMARK = "Official benchmark results"
    INDEPENDENT_BENCHMARK = "Independent benchmark results"
    COMMUNITY_EVALUATION = "Community evaluations"
    INTERNAL_OMNIFORGE_TEST = "Internal OMNIFORGE testing"
    ESTIMATED_CAPABILITY = "Estimated capability assessments"


class EngineeringTaskType(str, Enum):
    WEBSITE_DEVELOPMENT = "Website development"
    REPOSITORY_DEBUGGING = "Repository debugging"
    AUTHORIZED_PENETRATION_TESTING = "Authorized penetration testing"
    OFFLINE_DEVELOPMENT = "Offline development"
    RAPID_PROTOTYPING = "Rapid prototyping"
    LARGE_CONTEXT_ANALYSIS = "Large context analysis"
    COST_SENSITIVE_DEPLOYMENT = "Cost-sensitive deployment"


class RankingCategory(str, Enum):
    BEST_FREE = "Best Free Model"
    BEST_CODING = "Best Coding Model"
    BEST_LOCAL = "Best Local Model"
    BEST_SECURITY = "Best Security Research Model"
    BEST_REASONING = "Best Reasoning Model"
    BEST_FAST = "Best Fast Model"
    BEST_VALUE = "Best Value Model"


@dataclass
class BenchmarkScore:
    suite_name: str           # e.g. "HumanEval", "SWE-bench Verified", "MATH500", "BFCL v3"
    score: float              # percentage (0-100) or raw score
    metric: str               # "pass@1", "accuracy %", "detection rate %"
    source_type: BenchmarkSourceType
    source_reference: str     # e.g. "Google DeepMind Technical Report", "Berkeley BFCL Leaderboard"
    verified_date: str        # e.g. "2024-12-15"

    def to_dict(self) -> Dict[str, Any]:
        return {
            "suite_name": self.suite_name,
            "score": self.score,
            "metric": self.metric,
            "source_type": self.source_type.value,
            "source_reference": self.source_reference,
            "verified_date": self.verified_date,
        }


@dataclass
class ModelCapabilityProfile:
    model_id: str
    model_name: str
    provider_id: str
    version: str
    model_size: Optional[str] = None
    context_window: int = 32768
    input_modalities: List[str] = field(default_factory=lambda: ["text"])
    output_modalities: List[str] = field(default_factory=lambda: ["text"])
    supports_tools: bool = True
    supports_structured_output: bool = True
    supports_streaming: bool = True
    licence: str = "Unknown"
    hosting_requirements: str = "Cloud API"
    free_status: str = "Free Cloud API"
    strengths: List[str] = field(default_factory=list)
    weaknesses: List[str] = field(default_factory=list)
    benchmarks: List[BenchmarkScore] = field(default_factory=list)
    
    # Normalized Composite Evaluation Scores (0-100)
    coding_score: float = 70.0
    reasoning_score: float = 70.0
    security_score: float = 70.0
    tool_score: float = 70.0
    speed_tokens_per_sec: float = 60.0
    cost_efficiency_score: float = 90.0

    def to_dict(self) -> Dict[str, Any]:
        return {
            "model_id": self.model_id,
            "model_name": self.model_name,
            "provider_id": self.provider_id,
            "version": self.version,
            "model_size": self.model_size,
            "context_window": self.context_window,
            "input_modalities": self.input_modalities,
            "output_modalities": self.output_modalities,
            "supports_tools": self.supports_tools,
            "supports_structured_output": self.supports_structured_output,
            "supports_streaming": self.supports_streaming,
            "licence": self.licence,
            "hosting_requirements": self.hosting_requirements,
            "free_status": self.free_status,
            "strengths": self.strengths,
            "weaknesses": self.weaknesses,
            "benchmarks": [b.to_dict() for b in self.benchmarks],
            "coding_score": self.coding_score,
            "reasoning_score": self.reasoning_score,
            "security_score": self.security_score,
            "tool_score": self.tool_score,
            "speed_tokens_per_sec": self.speed_tokens_per_sec,
            "cost_efficiency_score": self.cost_efficiency_score,
        }


@dataclass
class TaskRecommendation:
    task_type: EngineeringTaskType
    recommended_model_id: str
    model_name: str
    provider_name: str
    fit_score: float                 # 0-100 match score
    rationale: str
    alternative_model_ids: List[str] = field(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "task_type": self.task_type.value,
            "recommended_model_id": self.recommended_model_id,
            "model_name": self.model_name,
            "provider_name": self.provider_name,
            "fit_score": self.fit_score,
            "rationale": self.rationale,
            "alternative_model_ids": self.alternative_model_ids,
        }


@dataclass
class RankedModelEntry:
    rank: int
    model_id: str
    model_name: str
    provider_name: str
    score: float
    badge: str
    primary_metric: str

    def to_dict(self) -> Dict[str, Any]:
        return {
            "rank": self.rank,
            "model_id": self.model_id,
            "model_name": self.model_name,
            "provider_name": self.provider_name,
            "score": self.score,
            "badge": self.badge,
            "primary_metric": self.primary_metric,
        }
