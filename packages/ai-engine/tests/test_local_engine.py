import pytest
from omniforge_ai.local.types import (
    LocalEndpointStatus,
    LocalModelParameters,
    LocalServerType
)
from omniforge_ai.local.detector import LocalEndpointDetector
from omniforge_ai.local.manager import LocalModelManager
from omniforge_ai.local.offline_mode import (
    OfflineInferenceUnavailableError,
    OfflineModeController
)
from omniforge_ai.exceptions import AIProviderError


def test_hardware_assessment():
    hw = LocalEndpointDetector.assess_hardware()
    assert hw.total_ram_gb > 0
    assert hw.available_ram_gb > 0
    assert hw.recommended_quantization.startswith("Q")
    assert hw.max_recommended_param_size in ["70B", "32B", "14B", "7B / 3B"]


def test_local_model_parameters_configuration():
    mgr = LocalModelManager()
    default_params = mgr.get_parameters("qwen2.5-coder:14b")
    assert default_params.context_length == 32768
    assert default_params.temperature == 0.2

    # Configure custom parameters
    custom_params = LocalModelParameters(
        context_length=65536,
        temperature=0.0,
        gpu_layers=33,
        threads=8
    )
    mgr.configure_parameters("qwen2.5-coder:14b", custom_params)
    retrieved = mgr.get_parameters("qwen2.5-coder:14b")
    assert retrieved.context_length == 65536
    assert retrieved.gpu_layers == 33
    assert retrieved.threads == 8


def test_agent_role_model_mappings():
    mgr = LocalModelManager()
    mappings = mgr.list_role_mappings()
    assert "planner" in mappings
    assert "coder" in mappings
    assert "reviewer" in mappings
    assert "terminal" in mappings

    # Assign custom local model to coding agent
    mgr.set_role_mapping("coder", "lmstudio", "deepseek-r1-distill-qwen-14b")
    coder_map = mgr.get_role_mapping("coder")
    assert coder_map.assigned_provider_id == "lmstudio"
    assert coder_map.assigned_model_id == "deepseek-r1-distill-qwen-14b"


def test_offline_mode_controller():
    ctrl = OfflineModeController(is_enabled=False)
    # Allowed when disabled
    ctrl.validate_request("anthropic", is_provider_local=False)
    ctrl.validate_request("ollama", is_provider_local=True)

    # Enable offline mode
    ctrl.enable()
    assert ctrl.is_enabled is True

    # Local is allowed
    ctrl.validate_request("ollama", is_provider_local=True)
    ctrl.validate_request("lmstudio", is_provider_local=True)

    # Cloud is blocked
    with pytest.raises(AIProviderError) as exc_info:
        ctrl.validate_request("anthropic", is_provider_local=False)
    assert "Offline Engineering Mode is active" in str(exc_info.value)


def test_offline_inference_unavailable_error_formatting():
    endpoints = [
        LocalEndpointStatus(
            server_type=LocalServerType.OLLAMA,
            name="Ollama Local Daemon",
            base_url="http://127.0.0.1:11434",
            is_running=False,
            error_detail="Connection refused"
        ),
        LocalEndpointStatus(
            server_type=LocalServerType.LMSTUDIO,
            name="LM Studio Local Server",
            base_url="http://127.0.0.1:1234/v1",
            is_running=False,
            error_detail="Port not open"
        )
    ]

    err = OfflineInferenceUnavailableError(endpoints, requested_model="qwen2.5-coder:14b")
    msg = str(err)
    assert "OMNIFORGE OFFLINE ENGINEERING MODE" in msg
    assert "ollama pull qwen2.5-coder:14b" in msg
    assert "Ollama Local Daemon" in msg
    assert "LM Studio Local Server" in msg
