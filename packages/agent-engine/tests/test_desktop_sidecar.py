import json
import time
import urllib.request
import urllib.error
import pytest

from omniforge_engine.desktop import DesktopSidecarServer, LocalAIServiceDetector


def test_local_ai_detector_graceful_when_offline():
    """Verify local AI detector handles offline Ollama and LM Studio gracefully."""
    # Point to unused local ports
    detector = LocalAIServiceDetector(
        ollama_url="http://127.0.0.1:54321",
        lm_studio_url="http://127.0.0.1:54322"
    )

    ollama = detector.detect_ollama()
    assert ollama["is_running"] is False
    assert ollama["models_count"] == 0
    assert "https://ollama.com" in ollama["setup_guide"]

    lm_studio = detector.detect_lm_studio()
    assert lm_studio["is_running"] is False
    assert lm_studio["models_count"] == 0
    assert "https://lmstudio.ai" in lm_studio["setup_guide"]

    combined = detector.get_combined_status()
    assert combined["any_local_ai_active"] is False


def test_desktop_sidecar_auth_and_endpoints():
    """Verify sidecar requires token auth and serves endpoints on 127.0.0.1."""
    test_port = 8899
    test_token = "secret-test-token-12345"

    server = DesktopSidecarServer(port=test_port, auth_token=test_token, is_headless=False)
    server.start()
    time.sleep(0.3)

    base_url = f"http://127.0.0.1:{test_port}"

    try:
        # 1. Unauthenticated request must receive HTTP 401
        with pytest.raises(urllib.error.HTTPError) as exc_info:
            req = urllib.request.Request(f"{base_url}/health")
            urllib.request.urlopen(req)
        assert exc_info.value.code == 401

        # 2. Authenticated request with X-Omniforge-Token
        req = urllib.request.Request(
            f"{base_url}/health",
            headers={"X-Omniforge-Token": test_token}
        )
        with urllib.request.urlopen(req) as resp:
            assert resp.status == 200
            data = json.loads(resp.read().decode("utf-8"))
            assert data["status"] == "healthy"
            assert data["mode"] == "desktop-sidecar"

        # 3. Authenticated request with Authorization: Bearer
        req = urllib.request.Request(
            f"{base_url}/api/system",
            headers={"Authorization": f"Bearer {test_token}"}
        )
        with urllib.request.urlopen(req) as resp:
            assert resp.status == 200
            data = json.loads(resp.read().decode("utf-8"))
            assert "os_type" in data
            assert "architecture" in data

        # 4. Check /api/tools endpoint
        req = urllib.request.Request(
            f"{base_url}/api/tools",
            headers={"X-Omniforge-Token": test_token}
        )
        with urllib.request.urlopen(req) as resp:
            assert resp.status == 200
            data = json.loads(resp.read().decode("utf-8"))
            assert "tools" in data
            assert len(data["tools"]) >= 14

        # 5. Check /api/chat/completions missing auth
        with pytest.raises(urllib.error.HTTPError) as exc_info:
            req = urllib.request.Request(
                f"{base_url}/api/chat/completions",
                data=json.dumps({"prompt": "hi"}).encode("utf-8"),
                headers={"Content-Type": "application/json"}
            )
            urllib.request.urlopen(req)
        assert exc_info.value.code == 401

        # 6. Check /api/swarm/status endpoint with auth
        req = urllib.request.Request(
            f"{base_url}/api/swarm/status",
            headers={"X-Omniforge-Token": test_token}
        )
        with urllib.request.urlopen(req) as resp:
            assert resp.status == 200
            data = json.loads(resp.read().decode("utf-8"))
            assert "agents" in data
            assert data["total_agents"] == 12
            assert "active_locks" in data
            assert "blackboard" in data

        # 7. Check /api/terminal/exec endpoint with auth
        req = urllib.request.Request(
            f"{base_url}/api/terminal/exec",
            data=json.dumps({"command": "echo omniforge_test"}).encode("utf-8"),
            headers={"Content-Type": "application/json", "X-Omniforge-Token": test_token}
        )
        with urllib.request.urlopen(req) as resp:
            assert resp.status == 200
            data = json.loads(resp.read().decode("utf-8"))
            assert data["exit_code"] == 0
            assert "omniforge_test" in data["stdout"]

    finally:
        server.stop()
        time.sleep(0.2)
        assert server.is_running() is False


def test_desktop_sidecar_headless_mode():
    """Verify headless server configuration."""
    server = DesktopSidecarServer(port=8898, is_headless=True)
    assert server.is_headless is True
    assert len(server.auth_token) >= 24
    assert server.host == "127.0.0.1"
