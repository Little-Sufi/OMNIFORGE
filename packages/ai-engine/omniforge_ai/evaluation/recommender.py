from __future__ import annotations
from typing import List, Dict, Any, Optional
from .types import EngineeringTaskType, TaskRecommendation, ModelCapabilityProfile
from .knowledge_base import AUTHORITATIVE_PROFILES


class TaskRecommender:
    """Recommends optimal models based on specific software engineering and security tasks."""

    @classmethod
    def recommend_for_task(
        cls,
        task_type: EngineeringTaskType,
        available_vram_gb: Optional[float] = None,
        is_offline_only: bool = False,
    ) -> TaskRecommendation:
        profiles = list(AUTHORITATIVE_PROFILES.values())

        if task_type == EngineeringTaskType.WEBSITE_DEVELOPMENT:
            # Requires: strong coding + strong tool usage + vision (UI mockups) + streaming
            scored = []
            for p in profiles:
                # Heavy weight on coding and tool calling
                score = (p.coding_score * 0.50) + (p.tool_score * 0.40) + (10 if "image" in p.input_modalities else 0)
                scored.append((score, p))
            scored.sort(key=lambda x: x[0], reverse=True)

            best = scored[0][1]
            alternatives = [s[1].model_id for s in scored[1:4]]
            return TaskRecommendation(
                task_type=task_type,
                recommended_model_id=best.model_id,
                model_name=best.model_name,
                provider_name=best.provider_id.upper(),
                fit_score=round(scored[0][0], 1),
                rationale=(
                    f"Selected for exceptional React/TypeScript coding ({best.coding_score}/100), "
                    f"native tool execution ({best.tool_score}/100), and multimodal UI mockup inspection."
                ),
                alternative_model_ids=alternatives
            )

        elif task_type == EngineeringTaskType.REPOSITORY_DEBUGGING:
            # Requires: strong reasoning + large context + AST refactoring
            scored = []
            for p in profiles:
                context_bonus = 15 if p.context_window >= 1000000 else (10 if p.context_window >= 65536 else 0)
                score = (p.reasoning_score * 0.50) + (p.coding_score * 0.35) + context_bonus
                scored.append((score, p))
            scored.sort(key=lambda x: x[0], reverse=True)

            best = scored[0][1]
            alternatives = [s[1].model_id for s in scored[1:4]]
            return TaskRecommendation(
                task_type=task_type,
                recommended_model_id=best.model_id,
                model_name=best.model_name,
                provider_name=best.provider_id.upper(),
                fit_score=round(min(scored[0][0], 99.0), 1),
                rationale=(
                    f"Selected for rigorous algorithmic reasoning ({best.reasoning_score}/100) "
                    f"and expansive context handling ({best.context_window:,} tokens) for multi-file stack trace isolation."
                ),
                alternative_model_ids=alternatives
            )

        elif task_type == EngineeringTaskType.AUTHORIZED_PENETRATION_TESTING:
            # Requires: security score + CVE research + vulnerability analysis
            scored = []
            for p in profiles:
                score = (p.security_score * 0.60) + (p.reasoning_score * 0.25) + (p.tool_score * 0.15)
                scored.append((score, p))
            scored.sort(key=lambda x: x[0], reverse=True)

            best = scored[0][1]
            alternatives = [s[1].model_id for s in scored[1:4]]
            return TaskRecommendation(
                task_type=task_type,
                recommended_model_id=best.model_id,
                model_name=best.model_name,
                provider_name=best.provider_id.upper(),
                fit_score=round(scored[0][0], 1),
                rationale=(
                    f"Selected for dedicated cybersecurity focus ({best.security_score}/100) "
                    f"and vulnerability mapping capability in authorized laboratory environments."
                ),
                alternative_model_ids=alternatives
            )

        elif task_type == EngineeringTaskType.OFFLINE_DEVELOPMENT:
            # Requires: completely local + open weight + fitting local hardware
            local_models = [p for p in profiles if p.provider_id in ["ollama", "lmstudio", "vllm"]]
            if not local_models:
                # Fallback to local profile
                best = AUTHORITATIVE_PROFILES.get("ollama/qwen2.5-coder:14b", profiles[0])
                alternatives = []
            else:
                local_models.sort(key=lambda p: (p.coding_score + p.tool_score), reverse=True)
                best = local_models[0]
                alternatives = [m.model_id for m in local_models[1:]]

            return TaskRecommendation(
                task_type=task_type,
                recommended_model_id=best.model_id,
                model_name=best.model_name,
                provider_name="LOCAL ENGINE (OLLAMA)",
                fit_score=95.0,
                rationale=(
                    "Selected for 100% air-gapped private execution. Runs on host silicon with "
                    "zero cloud leakage and full Apache 2.0 commercial software development rights."
                ),
                alternative_model_ids=alternatives
            )

        elif task_type == EngineeringTaskType.RAPID_PROTOTYPING:
            # Requires: ultra-fast generation + strong tool usage
            scored = sorted(profiles, key=lambda p: (p.speed_tokens_per_sec * 0.6 + p.tool_score * 0.4), reverse=True)
            best = scored[0]
            return TaskRecommendation(
                task_type=task_type,
                recommended_model_id=best.model_id,
                model_name=best.model_name,
                provider_name=best.provider_id.upper(),
                fit_score=97.0,
                rationale=(
                    f"Selected for blazing generation speed ({best.speed_tokens_per_sec} tokens/sec) "
                    "allowing rapid agent feedback loops and real-time scaffold iteration."
                ),
                alternative_model_ids=[s.model_id for s in scored[1:4]]
            )

        elif task_type == EngineeringTaskType.LARGE_CONTEXT_ANALYSIS:
            # Requires: maximum context window
            scored = sorted(profiles, key=lambda p: p.context_window, reverse=True)
            best = scored[0]
            return TaskRecommendation(
                task_type=task_type,
                recommended_model_id=best.model_id,
                model_name=best.model_name,
                provider_name=best.provider_id.upper(),
                fit_score=99.0,
                rationale=(
                    f"Selected for industry-leading {best.context_window:,} token context window, "
                    "enabling entire monorepos and system architectures to fit in a single prompt."
                ),
                alternative_model_ids=[s.model_id for s in scored[1:4]]
            )

        # Default: Cost-sensitive deployment (100% Free)
        free_models = [p for p in profiles if p.cost_efficiency_score >= 95.0]
        free_models.sort(key=lambda p: (p.coding_score + p.tool_score), reverse=True)
        best = free_models[0]
        return TaskRecommendation(
            task_type=task_type,
            recommended_model_id=best.model_id,
            model_name=best.model_name,
            provider_name=best.provider_id.upper(),
            fit_score=96.0,
            rationale=(
                f"Selected for zero token costs ({best.free_status}) while delivering high engineering capability ({best.coding_score}/100)."
            ),
            alternative_model_ids=[m.model_id for m in free_models[1:4]]
        )
