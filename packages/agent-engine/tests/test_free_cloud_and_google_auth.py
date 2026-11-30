"""
Tests for Google Account Verification gating, Free Cloud Models catalog,
OpenRouter OAuth PKCE callback, and PollinationsCrawler verified model list.
"""

import io
import json
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any, Dict

import pytest

from omniforge_ai.discovery.crawlers import PollinationsCrawler
from omniforge_engine.desktop import DesktopSidecarServer


class _FakeHTTPResponse:
    def __init__(self, payload: Dict[str, Any]):
        self._data = json.dumps(payload).encode("utf-8")

    def read(self) -> bytes:
        return self._data

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, tb):
        return False


def _http_req(url: str, token: str, method: str = "GET", body: Dict[str, Any] | None = None):
    data = json.dumps(body).encode("utf-8") if body is not None else None
    headers = {"X-Omniforge-Token": token}
    if data is not None:
        headers["Content-Type"] = "application/json"
    req = urllib.request.Request(url, data=data, headers=headers, method=method)
    try:
        with urllib.request.urlopen(req, timeout=8) as resp:
            return resp.status, json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as he:
        return he.code, json.loads(he.read().decode("utf-8"))


def test_free_cloud_requires_google_verification_and_unlocks_on_token(tmp_path, monkeypatch):
    monkeypatch.setattr(Path, "home", staticmethod(lambda: tmp_path))
    ws = tmp_path / "ws"
    ws.mkdir()

    server = DesktopSidecarServer(port=18581, auth_token="test-token-123", is_headless=True, workspace_root=ws)
    server.start()
    base = "http://127.0.0.1:18581"
    try:
        # 1. Default state must be unverified
        st_code, st = _http_req(f"{base}/api/auth/status", "test-token-123")
        assert st_code == 200
        assert st["verified"] is False

        # 2. Free-cloud test endpoint must enforce 401 when unverified
        t_code, t_res = _http_req(
            f"{base}/api/free-cloud/test",
            "test-token-123",
            method="POST",
            body={"model_id": "pollinations/openai-fast"},
        )
        assert t_code == 401
        assert t_res["code"] == "GOOGLE_AUTH_REQUIRED"

        # 3. Chat endpoint must also block unverified free cloud model usage
        c_code, c_res = _http_req(
            f"{base}/api/chat/completions",
            "test-token-123",
            method="POST",
            body={"model": "pollinations/openai-fast", "messages": [{"role": "user", "content": "hi"}], "stream": False},
        )
        assert c_code == 401
        assert c_res["code"] == "GOOGLE_AUTH_REQUIRED"

        # 4. Empty Google token must fail verification
        v_empty_code, v_empty = _http_req(
            f"{base}/api/auth/google/verify-token",
            "test-token-123",
            method="POST",
            body={"id_token": ""},
        )
        assert v_empty_code == 401
        assert v_empty["verified"] is False

        # 5. Valid Google tokeninfo payload unlocks verified status & Pollinations zero-key catalog
        orig_urlopen = urllib.request.urlopen

        def fake_urlopen(req_or_url, *args, **kwargs):
            target = req_or_url.full_url if hasattr(req_or_url, "full_url") else str(req_or_url)
            if "oauth2.googleapis.com/tokeninfo" in target:
                return _FakeHTTPResponse({
                    "email": "developer@gmail.com",
                    "email_verified": "true",
                    "name": "Developer",
                    "sub": "google-sub-123",
                })
            if "openrouter.ai/api/v1/models" in target:
                return _FakeHTTPResponse({
                    "data": [
                        {"id": "google/gemma-4-31b-it:free", "name": "Gemma 4 31B Free", "context_length": 131072, "pricing": {"prompt": "0", "completion": "0"}}
                    ]
                })
            return orig_urlopen(req_or_url, *args, **kwargs)

        monkeypatch.setattr(urllib.request, "urlopen", fake_urlopen)
        v_code, v_ok = _http_req(
            f"{base}/api/auth/google/verify-token",
            "test-token-123",
            method="POST",
            body={"id_token": "fake.valid.jwt"},
        )
        assert v_code == 200
        assert v_ok["verified"] is True
        assert v_ok["email"] == "developer@gmail.com"

        cat_code, cat = _http_req(f"{base}/api/free-cloud/catalog?force=true", "test-token-123")
        assert cat_code == 200
        assert cat["verified"] is True
        pol_srv = next(s for s in cat["servers"] if s["id"] == "pollinations")
        assert pol_srv["unlocked"] is True
        model_ids = {m["id"]: m for m in cat["models"]}
        assert model_ids["pollinations/openai-fast"]["unlocked"] is True
        assert model_ids["pollinations/gpt-oss"]["unlocked"] is True
        assert "openrouter/google/gemma-4-31b-it:free" in model_ids

        # 6. Logout re-locks access cleanly
        l_code, l_res = _http_req(f"{base}/api/auth/logout", "test-token-123", method="POST", body={})
        assert l_code == 200
        assert l_res["verified"] is False
    finally:
        server.stop()


def test_openrouter_oauth_pkce_callback_unlocks_account_and_vault(tmp_path, monkeypatch):
    monkeypatch.setattr(Path, "home", staticmethod(lambda: tmp_path))
    ws = tmp_path / "ws"
    ws.mkdir()

    server = DesktopSidecarServer(port=18582, auth_token="test-token-456", is_headless=True, workspace_root=ws)
    started = server.start_openrouter_oauth(open_browser=False)
    assert started["success"] is True
    assert "code_challenge=" in started["auth_url"]

    def fake_urlopen(req_or_url, *args, **kwargs):
        target = req_or_url.full_url if hasattr(req_or_url, "full_url") else str(req_or_url)
        if "openrouter.ai/api/v1/auth/keys" in target:
            return _FakeHTTPResponse({"key": "sk-or-v1-test-pkce-key", "user_id": "user@gmail.com"})
        if "openrouter.ai/api/v1/auth/key" in target:
            return _FakeHTTPResponse({"data": {"label": "user@gmail.com"}})
        raise AssertionError(f"Unexpected network call: {target}")

    monkeypatch.setattr(urllib.request, "urlopen", fake_urlopen)
    status_code, html = server.handle_openrouter_oauth_callback(code="auth-code-123", state=started["state"])
    assert status_code == 200
    assert "Verified" in html

    auth = server.get_google_auth_status()
    assert auth["verified"] is True
    assert auth["email"] == "user@gmail.com"
    assert auth["openrouter_linked"] is True


@pytest.mark.asyncio
async def test_pollinations_crawler_exposes_verified_models_only(monkeypatch):
    class _MockAsyncResp:
        status_code = 200

        def json(self):
            return [
                {
                    "name": "openai-fast",
                    "description": "GPT-6 Luna, no reasoning (Azure)",
                    "aliases": ["openai", "gpt-oss", "gpt-oss-20b", "ovh-reasoning"],
                }
            ]

    class _MockAsyncClient:
        def __init__(self, *args, **kwargs):
            pass

        async def __aenter__(self):
            return self

        async def __aexit__(self, *args):
            return False

        async def get(self, url, **kwargs):
            return _MockAsyncResp()

    import httpx

    monkeypatch.setattr(httpx, "AsyncClient", _MockAsyncClient)
    models = await PollinationsCrawler().crawl()
    ids = {m.id for m in models}
    assert ids == {"pollinations/openai-fast", "pollinations/openai", "pollinations/gpt-oss"}
    assert "pollinations/ovh-reasoning" not in ids
    assert "pollinations/gpt-oss-20b" not in ids
