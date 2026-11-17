from __future__ import annotations
from typing import List, Dict, Any, Optional

from .types import (
    ModelCapabilityProfile,
    BenchmarkScore,
    EngineeringTaskType,
    TaskRecommendation,
    RankingCategory,
    RankedModelEntry,
)
from .knowledge_base import ModelKnowledgeBase
from .recommender import TaskRecommender
from .rankings import ModelRankingEngine


class ModelIntelligenceEngine:
    """Intelligent model capability evaluation, comparison, and recommendation engine."""

    def __init__(self):
        self.kb = ModelKnowledgeBase()
        self.recommender = TaskRecommender()
        self.ranker = ModelRankingEngine()

    def get_profile(self, model_id: str) -> Optional[ModelCapabilityProfile]:
        return self.kb.get_profile(model_id)

    def list_all_profiles(self) -> List[ModelCapabilityProfile]:
        return self.kb.list_all_profiles()

    def recommend_for_task(
        self,
        task_type: EngineeringTaskType,
        available_vram_gb: Optional[float] = None,
        is_offline_only: bool = False,
    ) -> TaskRecommendation:
        return self.recommender.recommend_for_task(
            task_type=task_type,
            available_vram_gb=available_vram_gb,
            is_offline_only=is_offline_only,
        )

    def get_rankings(
        self,
        category: RankingCategory,
        custom_weights: Optional[Dict[str, float]] = None,
    ) -> List[RankedModelEntry]:
        return self.ranker.get_leaderboard(category=category, custom_weights=custom_weights)

    def compare_capability_profiles(self, model_ids: List[str]) -> List[Dict[str, Any]]:
        results = []
        for m_id in model_ids:
            prof = self.get_profile(m_id)
            if prof:
                results.append(prof.to_dict())
        return results
