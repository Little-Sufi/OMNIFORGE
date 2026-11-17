from __future__ import annotations
from typing import List, Dict, Any, Optional
from .types import RankingCategory, RankedModelEntry, ModelCapabilityProfile
from .knowledge_base import AUTHORITATIVE_PROFILES


class ModelRankingEngine:
    """Calculates transparent, formula-driven leaderboards without commercial bias."""

    @classmethod
    def get_leaderboard(
        cls,
        category: RankingCategory,
        custom_weights: Optional[Dict[str, float]] = None
    ) -> List[RankedModelEntry]:
        profiles = list(AUTHORITATIVE_PROFILES.values())

        if category == RankingCategory.BEST_FREE:
            # Criteria: Zero-cost or free quota + high composite score (Coding + Tool + Reasoning)
            scored = []
            for p in profiles:
                # Disqualify paid-only or non-free
                if p.cost_efficiency_score < 90.0:
                    continue
                score = (p.coding_score * 0.4) + (p.reasoning_score * 0.3) + (p.tool_score * 0.3)
                scored.append((score, p))
            scored.sort(key=lambda x: x[0], reverse=True)

            return [
                RankedModelEntry(
                    rank=i + 1,
                    model_id=p.model_id,
                    model_name=p.model_name,
                    provider_name=p.provider_id.upper(),
                    score=round(score, 1),
                    badge="Free Tier",
                    primary_metric=f"Composite Score: {round(score, 1)}/100"
                )
                for i, (score, p) in enumerate(scored)
            ]

        elif category == RankingCategory.BEST_CODING:
            # Criteria: HumanEval, SWE-bench, and Tool integration
            scored = sorted(
                profiles,
                key=lambda p: (p.coding_score * 0.6 + p.tool_score * 0.4),
                reverse=True
            )
            return [
                RankedModelEntry(
                    rank=i + 1,
                    model_id=p.model_id,
                    model_name=p.model_name,
                    provider_name=p.provider_id.upper(),
                    score=p.coding_score,
                    badge="Top Coder",
                    primary_metric=f"Coding Index: {p.coding_score}/100"
                )
                for i, p in enumerate(scored)
            ]

        elif category == RankingCategory.BEST_LOCAL:
            # Criteria: Local Open Weight + Hardware Practicality
            local_models = [p for p in profiles if p.provider_id in ["ollama", "lmstudio", "vllm"]]
            local_models.sort(
                key=lambda p: (p.coding_score * 0.5 + p.tool_score * 0.3 + p.cost_efficiency_score * 0.2),
                reverse=True
            )
            return [
                RankedModelEntry(
                    rank=i + 1,
                    model_id=p.model_id,
                    model_name=p.model_name,
                    provider_name="LOCAL ENGINE",
                    score=p.coding_score,
                    badge="Air-Gapped",
                    primary_metric=f"Local Score: {p.coding_score}/100"
                )
                for i, p in enumerate(local_models)
            ]

        elif category == RankingCategory.BEST_SECURITY:
            # Criteria: Vulnerability detection, false-positive resistance, CVE mapping
            scored = sorted(profiles, key=lambda p: p.security_score, reverse=True)
            return [
                RankedModelEntry(
                    rank=i + 1,
                    model_id=p.model_id,
                    model_name=p.model_name,
                    provider_name=p.provider_id.upper(),
                    score=p.security_score,
                    badge="SecAudit",
                    primary_metric=f"Security Index: {p.security_score}/100"
                )
                for i, p in enumerate(scored)
            ]

        elif category == RankingCategory.BEST_REASONING:
            # Criteria: Chain of thought, MATH500, AIME, Codeforces percentiles
            scored = sorted(profiles, key=lambda p: p.reasoning_score, reverse=True)
            return [
                RankedModelEntry(
                    rank=i + 1,
                    model_id=p.model_id,
                    model_name=p.model_name,
                    provider_name=p.provider_id.upper(),
                    score=p.reasoning_score,
                    badge="Chain-of-Thought",
                    primary_metric=f"Reasoning Index: {p.reasoning_score}/100"
                )
                for i, p in enumerate(scored)
            ]

        elif category == RankingCategory.BEST_FAST:
            # Criteria: Tokens per second throughput
            scored = sorted(profiles, key=lambda p: p.speed_tokens_per_sec, reverse=True)
            return [
                RankedModelEntry(
                    rank=i + 1,
                    model_id=p.model_id,
                    model_name=p.model_name,
                    provider_name=p.provider_id.upper(),
                    score=round(p.speed_tokens_per_sec, 1),
                    badge="High TPS",
                    primary_metric=f"{p.speed_tokens_per_sec} tokens/sec"
                )
                for i, p in enumerate(scored)
            ]

        # Default: Best Value Model (Capability / Cost ratio)
        scored = sorted(
            profiles,
            key=lambda p: ((p.coding_score + p.reasoning_score + p.tool_score) / 3.0) * (p.cost_efficiency_score / 100.0),
            reverse=True
        )
        return [
            RankedModelEntry(
                rank=i + 1,
                model_id=p.model_id,
                model_name=p.model_name,
                provider_name=p.provider_id.upper(),
                score=round(((p.coding_score + p.reasoning_score) / 2.0), 1),
                badge="Max ROI",
                primary_metric=f"Value Score: {round(((p.coding_score + p.reasoning_score) / 2.0), 1)}/100"
            )
            for i, p in enumerate(scored)
        ]
