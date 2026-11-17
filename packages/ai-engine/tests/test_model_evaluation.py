import pytest
from omniforge_ai.evaluation import (
    ModelIntelligenceEngine,
    BenchmarkSourceType,
    EngineeringTaskType,
    RankingCategory,
)


def test_capability_profile_retrieval():
    engine = ModelIntelligenceEngine()
    profile = engine.get_profile("google/gemini-2.0-flash")

    assert profile is not None
    assert profile.model_name == "Gemini 2.0 Flash"
    assert profile.context_window == 1048576
    assert "image" in profile.input_modalities
    assert profile.supports_tools is True
    assert profile.supports_structured_output is True


def test_strengths_and_weaknesses_documented():
    engine = ModelIntelligenceEngine()
    profile = engine.get_profile("groq/llama-3.3-70b-versatile")

    assert profile is not None
    assert len(profile.strengths) >= 3
    assert len(profile.weaknesses) >= 2
    # Verify specific documented attributes exist
    assert any("speed" in s.lower() or "throughput" in s.lower() for s in profile.strengths)
    assert any("limit" in w.lower() or "text-only" in w.lower() for w in profile.weaknesses)


def test_benchmarks_distinguish_sources():
    engine = ModelIntelligenceEngine()
    profile = engine.get_profile("google/gemini-2.0-flash")

    assert len(profile.benchmarks) >= 3

    sources = {b.source_type for b in profile.benchmarks}
    assert BenchmarkSourceType.OFFICIAL_BENCHMARK in sources
    assert BenchmarkSourceType.INDEPENDENT_BENCHMARK in sources

    for b in profile.benchmarks:
        assert b.verified_date != ""
        assert b.source_reference != ""
        assert b.score > 0.0


def test_task_based_recommendations():
    engine = ModelIntelligenceEngine()

    # 1. Website Development (requires coding + tools)
    rec_web = engine.recommend_for_task(EngineeringTaskType.WEBSITE_DEVELOPMENT)
    assert rec_web.recommended_model_id in [
        "google/gemini-2.0-flash", "openrouter/qwen/qwen-2.5-coder-32b-instruct:free"
    ]
    assert rec_web.fit_score >= 85.0
    assert "coding" in rec_web.rationale.lower()

    # 2. Repository Debugging (requires reasoning)
    rec_debug = engine.recommend_for_task(EngineeringTaskType.REPOSITORY_DEBUGGING)
    assert rec_debug.recommended_model_id in [
        "openrouter/deepseek/deepseek-r1:free", "google/gemini-2.0-flash", "google/gemini-1.5-pro"
    ]
    assert "reasoning" in rec_debug.rationale.lower()

    # 3. Authorized Penetration Testing (requires security)
    rec_sec = engine.recommend_for_task(EngineeringTaskType.AUTHORIZED_PENETRATION_TESTING)
    assert rec_sec.recommended_model_id in [
        "cloudflare/@cf/meta/llama-guard-3-8b", "huggingface/whitehat-ai/pentest-llama3-8b"
    ]
    assert "security" in rec_sec.rationale.lower()

    # 4. Offline Development (requires local execution)
    rec_offline = engine.recommend_for_task(EngineeringTaskType.OFFLINE_DEVELOPMENT)
    assert "ollama" in rec_offline.recommended_model_id
    assert "air-gapped" in rec_offline.rationale.lower() or "local" in rec_offline.rationale.lower()


def test_model_rankings_transparent_criteria():
    engine = ModelIntelligenceEngine()

    # Best Free
    best_free = engine.get_rankings(RankingCategory.BEST_FREE)
    assert len(best_free) > 0
    assert best_free[0].rank == 1

    # Best Coding
    best_coding = engine.get_rankings(RankingCategory.BEST_CODING)
    assert len(best_coding) > 0
    assert best_coding[0].score >= 85.0

    # Best Local
    best_local = engine.get_rankings(RankingCategory.BEST_LOCAL)
    assert len(best_local) > 0
    assert "LOCAL" in best_local[0].provider_name

    # Best Security
    best_security = engine.get_rankings(RankingCategory.BEST_SECURITY)
    assert len(best_security) > 0
    assert best_security[0].score >= 90.0

    # Best Fast
    best_fast = engine.get_rankings(RankingCategory.BEST_FAST)
    assert len(best_fast) > 0
    assert "groq" in best_fast[0].model_id.lower()


def test_model_comparison_profiles():
    engine = ModelIntelligenceEngine()
    comparison = engine.compare_capability_profiles([
        "google/gemini-2.0-flash",
        "groq/llama-3.3-70b-versatile"
    ])

    assert len(comparison) == 2
    assert comparison[0]["model_id"] == "google/gemini-2.0-flash"
    assert comparison[1]["model_id"] == "groq/llama-3.3-70b-versatile"
    assert "coding_score" in comparison[0]
    assert "reasoning_score" in comparison[0]
    assert "benchmarks" in comparison[0]
