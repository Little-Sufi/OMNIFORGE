import pytest
from omniforge_ai.discovery import (
    ModelCategory,
    FreeAccessClassification,
    ModelClassifier,
    UniversalModelDiscoveryEngine,
    DiscoveredModel,
    LicenseMetadata,
)


def test_model_classification_categories():
    # 1. Coding Model
    cats, access, desc, lic = ModelClassifier.classify(
        model_id="qwen2.5-coder-32b",
        name="Qwen 2.5 Coder 32B",
        provider_id="openrouter",
        context_window=32768,
        input_cost=0.0,
        output_cost=0.0,
        supports_tools=True,
        supports_vision=False,
        supports_reasoning=False,
        is_local=False,
        description="A specialized coding model for software engineers."
    )
    assert ModelCategory.FREE_CODING in cats
    assert ModelCategory.AGENT_COMPATIBLE in cats
    assert ModelCategory.FREE_CLOUD in cats

    # 2. Reasoning Model
    cats, access, desc, lic = ModelClassifier.classify(
        model_id="deepseek-r1",
        name="DeepSeek R1",
        provider_id="groq",
        context_window=65536,
        input_cost=0.0,
        output_cost=0.0,
        supports_tools=False,
        supports_vision=False,
        supports_reasoning=True,
        is_local=False,
        description="Open reasoning model competing with OpenAI o1."
    )
    assert ModelCategory.ADVANCED_REASONING in cats
    assert ModelCategory.LARGE_CONTEXT in cats

    # 3. Defensive Security Model
    cats, access, desc, lic = ModelClassifier.classify(
        model_id="meta/llama-guard-3-8b",
        name="Llama Guard 3 8B",
        provider_id="cloudflare",
        context_window=8192,
        input_cost=0.0,
        output_cost=0.0,
        supports_tools=False,
        supports_vision=False,
        supports_reasoning=False,
        is_local=False,
        description="Safety and guardrail model for defense."
    )
    assert ModelCategory.CYBERSECURITY in cats
    assert ModelCategory.DEFENSIVE_SECURITY in cats
    assert ModelCategory.LIGHTWEIGHT in cats

    # 4. Penetration Testing Model
    cats, access, desc, lic = ModelClassifier.classify(
        model_id="whitehat-ai/pentest-llama3-8b",
        name="PenTest Llama 3 8B",
        provider_id="huggingface",
        context_window=8192,
        input_cost=0.0,
        output_cost=0.0,
        supports_tools=True,
        supports_vision=False,
        supports_reasoning=True,
        is_local=False,
        description="Penetration testing research and exploit discovery."
    )
    assert ModelCategory.CYBERSECURITY in cats
    assert ModelCategory.PENETRATION_TESTING in cats


def test_free_access_classification_labels():
    # Local model -> Local Inference Required
    _, access_local, _, _ = ModelClassifier.classify(
        "qwen2.5-coder:7b", "Qwen Coder", "ollama", 32768, 0.0, 0.0, True, False, False, True
    )
    assert access_local == FreeAccessClassification.LOCAL_INFERENCE_REQUIRED

    # Google -> Free with Daily Limits
    _, access_google, desc_google, _ = ModelClassifier.classify(
        "gemini-2.0-flash", "Gemini Flash", "google", 1048576, 0.0, 0.0, True, True, True, False
    )
    assert access_google == FreeAccessClassification.FREE_WITH_DAILY_LIMITS
    assert "1,500 RPD" in desc_google

    # Groq -> Free with Daily Limits
    _, access_groq, _, _ = ModelClassifier.classify(
        "llama-3.3-70b-versatile", "Llama 3.3 70B", "groq", 128000, 0.0, 0.0, True, False, False, False
    )
    assert access_groq == FreeAccessClassification.FREE_WITH_DAILY_LIMITS

    # OpenRouter :free -> Free Cloud API
    _, access_openrouter, _, _ = ModelClassifier.classify(
        "deepseek/deepseek-r1:free", "DeepSeek R1 Free", "openrouter", 65536, 0.0, 0.0, False, False, True, False
    )
    assert access_openrouter == FreeAccessClassification.FREE_CLOUD_API

    # NVIDIA NIM -> Free Trial (never advertised as permanently free)
    _, access_nim, desc_nim, _ = ModelClassifier.classify(
        "meta/llama-3.3-70b-instruct", "NIM Llama", "nvidia_nim", 131072, 0.0, 0.0, True, False, False, False
    )
    assert access_nim == FreeAccessClassification.FREE_TRIAL
    assert "Not permanently free" in desc_nim


def test_license_metadata():
    _, _, _, lic_llama = ModelClassifier.classify(
        "meta-llama/llama-3.3-70b-instruct", "Llama 3.3", "groq", 128000, 0.0, 0.0, True, False, False, False
    )
    assert "Llama" in lic_llama.license_name
    assert lic_llama.commercial_use_allowed is True
    assert lic_llama.model_origin == "Meta AI"

    _, _, _, lic_deepseek = ModelClassifier.classify(
        "deepseek-ai/deepseek-r1", "DeepSeek R1", "huggingface", 65536, 0.0, 0.0, False, False, True, False
    )
    assert lic_deepseek.license_name == "MIT License"
    assert lic_deepseek.commercial_use_allowed is True


@pytest.mark.asyncio
async def test_discovery_engine_sync_all():
    engine = UniversalModelDiscoveryEngine(cache_ttl_seconds=10.0)
    models = await engine.sync_all(force=True)

    assert len(models) >= 20
    # Verify models from key providers exist
    providers = {m.provider_id for m in models}
    assert "google" in providers
    assert "groq" in providers
    assert "openrouter" in providers
    assert "cloudflare" in providers
    assert "ollama" in providers

    # Verify categories exist
    all_cats = {cat for m in models for cat in m.categories}
    assert ModelCategory.FREE_CODING in all_cats
    assert ModelCategory.ADVANCED_REASONING in all_cats
    assert ModelCategory.LOCAL_OPEN_WEIGHT in all_cats
    assert ModelCategory.CYBERSECURITY in all_cats
    assert ModelCategory.LARGE_CONTEXT in all_cats


@pytest.mark.asyncio
async def test_discovery_engine_filtering():
    engine = UniversalModelDiscoveryEngine(cache_ttl_seconds=10.0)
    await engine.sync_all(force=True)

    # Filter Coding
    coding_models = engine.get_models(category=ModelCategory.FREE_CODING.value)
    assert len(coding_models) > 0
    for m in coding_models:
        assert any(c == ModelCategory.FREE_CODING for c in m.categories)

    # Filter Free Only
    free_models = engine.get_models(free_only=True)
    assert len(free_models) > 0
    for m in free_models:
        assert m.access_classification != FreeAccessClassification.PAID

    # Filter by Search Query
    r1_models = engine.get_models(search_query="DeepSeek R1")
    assert len(r1_models) > 0
    assert any("deepseek" in m.id.lower() or "deepseek" in m.name.lower() for m in r1_models)


@pytest.mark.asyncio
async def test_discovery_engine_favorites_and_agents():
    engine = UniversalModelDiscoveryEngine(cache_ttl_seconds=10.0)
    await engine.sync_all(force=True)

    test_model = "google/gemini-2.0-flash"
    assert engine.get_model(test_model) is not None

    # Toggle favorite
    is_fav = engine.toggle_favorite(test_model)
    assert is_fav is True
    assert engine.get_model(test_model).is_favorite is True

    is_fav_again = engine.toggle_favorite(test_model)
    assert is_fav_again is False
    assert engine.get_model(test_model).is_favorite is False

    # Assign to agent role
    engine.assign_to_agent_role(test_model, "backend_developer")
    assert "backend_developer" in engine.get_model(test_model).assigned_agent_roles

    engine.unassign_from_agent_role(test_model, "backend_developer")
    assert "backend_developer" not in engine.get_model(test_model).assigned_agent_roles


@pytest.mark.asyncio
async def test_discovery_engine_model_comparison():
    engine = UniversalModelDiscoveryEngine(cache_ttl_seconds=10.0)
    await engine.sync_all(force=True)

    compare_results = engine.compare_models(["google/gemini-2.0-flash", "groq/llama-3.3-70b-versatile"])
    assert len(compare_results) == 2
    assert compare_results[0]["id"] == "google/gemini-2.0-flash"
    assert compare_results[1]["id"] == "groq/llama-3.3-70b-versatile"
    assert "context_window" in compare_results[0]
    assert "access_classification" in compare_results[0]
    assert "license_info" in compare_results[0]


@pytest.mark.asyncio
async def test_discovery_engine_connection_probe():
    engine = UniversalModelDiscoveryEngine(cache_ttl_seconds=10.0)
    await engine.sync_all(force=True)

    # Without an API key, key-gated cloud models MUST NOT fabricate online status
    result_no_key = await engine.test_model_connection("google/gemini-2.0-flash")
    assert result_no_key["success"] is False
    assert result_no_key["health_status"] == "offline"
    assert result_no_key["availability_status"] == "DISCOVERED"

    # Zero-key provider (Pollinations) probes real endpoint without fabricating when offline/online
    if engine.get_model("pollinations/openai-fast"):
        poll_res = await engine.test_model_connection("pollinations/openai-fast")
        assert "health_status" in poll_res
        assert poll_res["availability_status"] in ("AVAILABLE", "VERIFIED", "PROVIDER_OFFLINE", "UNAVAILABLE", "RATE_LIMITED")
