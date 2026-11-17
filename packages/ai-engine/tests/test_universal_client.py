import pytest
from omniforge_ai.types import (
    Message,
    ProviderConfig,
    ProviderType,
    Role
)
from omniforge_ai.universal_client import UniversalModelClient
from omniforge_ai.exceptions import ProviderUnavailableError


def test_universal_client_initialization():
    client = UniversalModelClient()
    providers = client.list_providers()
    assert len(providers) >= 20

    # Check key providers
    assert client.get_provider("openai") is not None
    assert client.get_provider("anthropic") is not None
    assert client.get_provider("google") is not None
    assert client.get_provider("ollama") is not None


def test_universal_client_model_resolution():
    client = UniversalModelClient()

    # 1. Spec with slash: provider_id/model_id
    adapt, model_id = client.resolve_adapter("anthropic/claude-3-5-sonnet-20241022")
    assert model_id == "claude-3-5-sonnet-20241022"
    assert adapt.provider.provider_id == "anthropic"

    # 2. Spec as provider ID directly
    adapt_ollama, model_id_ollama = client.resolve_adapter("ollama")
    assert adapt_ollama.provider.provider_id == "ollama"

    # 3. Invalid provider raises ProviderUnavailableError
    with pytest.raises(ProviderUnavailableError):
        client.resolve_adapter("nonexistent_provider/some_model")


def test_custom_provider_registration():
    client = UniversalModelClient()

    custom_config = ProviderConfig(
        id="private_vllm_cluster",
        name="Private vLLM H100 Cluster",
        provider_type=ProviderType.VLLM,
        base_url="http://10.0.0.45:8000/v1",
        default_model="meta-llama/Llama-3.1-70B-Instruct",
        is_local=True
    )

    client.register_provider(custom_config)
    retrieved = client.get_provider("private_vllm_cluster")
    assert retrieved is not None
    assert retrieved.name == "Private vLLM H100 Cluster"

    adapt, model_id = client.resolve_adapter("private_vllm_cluster/meta-llama/Llama-3.1-70B-Instruct")
    assert model_id == "meta-llama/Llama-3.1-70B-Instruct"

    # Unregister
    assert client.unregister_provider("private_vllm_cluster") is True
    assert client.get_provider("private_vllm_cluster") is None
