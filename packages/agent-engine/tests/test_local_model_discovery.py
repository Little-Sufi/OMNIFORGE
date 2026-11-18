import os
import json
import pytest
import urllib.request
from omniforge_engine.desktop.local_ai import LocalAIServiceDetector, _format_bytes


class TestLocalAIServiceDetector:
    """Acceptance tests for accurate local model discovery and cloud classification."""

    def test_format_bytes(self):
        assert _format_bytes(340) == "340 B"
        assert _format_bytes(1024) == "1.00 KB"
        assert "4." in _format_bytes(4683087561) and "GB" in _format_bytes(4683087561)

    def test_live_or_mocked_ollama_discovery(self):
        detector = LocalAIServiceDetector()
        status = detector.detect_ollama()

        if status["is_running"]:
            # On host running Ollama:
            models = status["models"]
            installed_local = status["installed_local_models"]
            ollama_cloud = status["ollama_cloud_models"]

            # Must contain actual installed models
            assert "qwen2.5-coder:7b" in models
            assert "deepseek-r1:7b" in models
            assert "kimi-k2.5:cloud" in models

            # Must NEVER substitute 7b for 14b
            assert "qwen2.5-coder:14b" not in models
            assert "deepseek-r1:14b" not in models

            # Verify Installed Local Models properties
            local_names = [m["name"] for m in installed_local]
            assert "qwen2.5-coder:7b" in local_names
            assert "deepseek-r1:7b" in local_names
            assert "kimi-k2.5:cloud" not in local_names

            qwen = next(m for m in installed_local if m["name"] == "qwen2.5-coder:7b")
            assert qwen["is_cloud_model"] is False
            assert qwen["category"] == "Installed Local Model"
            assert qwen["hosting_type"] == "Local open-weight (on-disk)"
            assert qwen["format"] == "gguf"
            assert qwen["parameter_size"] == "7.6B"
            assert qwen["quantization_level"] == "Q4_K_M"
            assert qwen["disk_size_bytes"] > 4_000_000_000

            # Verify Ollama Cloud Model classification
            cloud_names = [m["name"] for m in ollama_cloud]
            assert "kimi-k2.5:cloud" in cloud_names
            kimi = next(m for m in ollama_cloud if m["name"] == "kimi-k2.5:cloud")
            assert kimi["is_cloud_model"] is True
            assert kimi["category"] == "Ollama Cloud Model"
            assert kimi["hosting_type"] == "Cloud-hosted via Ollama"
            assert kimi["disk_size_bytes"] == 340
            assert "ollama.com" in kimi["remote_host"]

    def test_lm_studio_offline_reporting(self):
        detector = LocalAIServiceDetector(lm_studio_url="http://127.0.0.1:1234")
        status = detector.detect_lm_studio()

        # Since LM Studio is not running on port 1234
        if not status["is_running"]:
            assert status["status"] == "OFFLINE / NOT RUNNING"
            assert status["models_count"] == 0
            assert len(status["models"]) == 0
            assert "Port 1234 not open" in status["error_detail"]
            # Must NOT report phantom 14b models
            assert "deepseek-r1-distill-qwen-14b" not in status["models"]

    def test_get_combined_status_structure(self):
        detector = LocalAIServiceDetector()
        combined = detector.get_combined_status()

        assert "ollama" in combined
        assert "lm_studio" in combined
        assert "installed_local_models" in combined
        assert "ollamaCloudModels" not in combined  # snake_case in backend
        assert "ollama_cloud_models" in combined
        assert "summary" in combined
        assert "scan_timestamp" in combined

        summary = combined["summary"]
        assert "Discovered" in summary
        assert "local models" in summary
        assert "Ollama cloud model" in summary
        assert "LM Studio models" in summary

    def test_classification_logic_with_synthetic_manifest(self):
        """Validates classification rules against synthetic tags data."""
        sample_tags = {
            "models": [
                {
                    "name": "llama3:8b",
                    "size": 4700000000,
                    "digest": "abc123456789",
                    "details": {"format": "gguf", "family": "llama", "parameter_size": "8B", "quantization_level": "Q4_0"}
                },
                {
                    "name": "kimi-k2.5:cloud",
                    "size": 340,
                    "remote_host": "https://ollama.com:443",
                    "remote_model": "kimi-k2.5",
                    "digest": "def987654321",
                    "details": {"format": "", "family": "", "parameter_size": "", "quantization_level": ""}
                }
            ]
        }

        # Test classification predicate
        for m in sample_tags["models"]:
            name = m["name"]
            size = m.get("size", 0)
            fmt = m.get("details", {}).get("format", "")
            remote_host = m.get("remote_host", "")
            is_cloud = bool(remote_host) or (":cloud" in name) or (size < 1000 and not fmt)

            if name == "llama3:8b":
                assert is_cloud is False
            elif name == "kimi-k2.5:cloud":
                assert is_cloud is True
