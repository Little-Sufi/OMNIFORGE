"""
End-to-end tests for OMNIFORGE Autonomous CodingAgentEngine, Unrestricted mode,
persistent encrypted KeyVault, zero-hallucination discovery, and DesktopSidecarServer APIs.
"""

import json
import tempfile
import time
import urllib.request
from pathlib import Path
from typing import AsyncGenerator, List, Optional

import pytest

from omniforge_ai.types import Message, StreamChunk, ToolCall
from omniforge_ai.vault.key_vault import KeyVault
from omniforge_engine.desktop import DesktopSidecarServer
from omniforge_engine.engine.coding_agent import CodingAgentEngine, parse_xml_tool_calls
from omniforge_engine.security import FilesystemGuard, PermissionManager
from omniforge_engine.types import ApprovalStatus, CommandRiskTier, ExecutionMode


class _ScriptedModelClient:
    """Deterministic scripted model client driving real CodingAgentEngine file & command tools."""

    def __init__(self, turns: List[List[StreamChunk]]):
        self._turns = turns
        self._idx = 0

    async def stream_completion(
        self,
        messages: List[Message],
        model_spec: Optional[str] = None,
        tools=None,
        temperature: float = 0.2,
        max_tokens=None,
        json_schema=None,
    ) -> AsyncGenerator[StreamChunk, None]:
        turn = self._turns[min(self._idx, len(self._turns) - 1)]
        self._idx += 1
        for chunk in turn:
            yield chunk


def test_unrestricted_mode_permissions_and_filesystem():
    with tempfile.TemporaryDirectory() as tmpdir:
        ws = Path(tmpdir).resolve()
        guard = FilesystemGuard(ws, unrestricted=True)
        # Unrestricted mode permits dotfiles and explicit user paths without artificial blocks
        env_path = guard.validate_path(".env", for_writing=True)
        assert env_path == ws / ".env"

        pm = PermissionManager(mode=ExecutionMode.UNRESTRICTED)
        req = pm.request_authorization("terminal_command", "rm -rf temp_build", "Cleanup", CommandRiskTier.RED)
        assert req.status == ApprovalStatus.AUTO_APPROVED
        req_del = pm.request_authorization("file_delete", "old.py", "Remove obsolete file", CommandRiskTier.RED)
        assert req_del.status == ApprovalStatus.AUTO_APPROVED


def test_xml_tool_call_parser():
    xml = """Let's fix that file.
<replace_in_file>
<path>app.py</path>
<search_text>return a - b</search_text>
<replace_text>return a + b</replace_text>
</replace_in_file>"""
    calls = parse_xml_tool_calls(xml)
    assert len(calls) == 1
    assert calls[0]["name"] == "replace_in_file"
    assert calls[0]["arguments"]["path"] == "app.py"
    assert calls[0]["arguments"]["replace_text"] == "return a + b"


@pytest.mark.asyncio
async def test_autonomous_coding_agent_real_edit_test_and_complete():
    with tempfile.TemporaryDirectory() as tmpdir:
        ws = Path(tmpdir).resolve()
        (ws / "calc.py").write_text("def add(a, b):\n    return a - b\n", encoding="utf-8")
        (ws / "test_calc.py").write_text("from calc import add\ndef test_add():\n    assert add(2, 3) == 5\n", encoding="utf-8")

        turns = [
            [
                StreamChunk(delta_text="Reading calc.py...\n"),
                StreamChunk(
                    tool_calls=[ToolCall(id="c1", name="read_file", arguments={"path": "calc.py"})],
                    is_finish=True,
                    finish_reason="tool_calls",
                ),
            ],
            [
                StreamChunk(delta_text="Patching bug in calc.py...\n"),
                StreamChunk(
                    tool_calls=[ToolCall(id="c2", name="replace_in_file", arguments={"path": "calc.py", "search_text": "return a - b", "replace_text": "return a + b"})],
                    is_finish=True,
                    finish_reason="tool_calls",
                ),
            ],
            [
                StreamChunk(delta_text="Running pytest...\n"),
                StreamChunk(
                    tool_calls=[ToolCall(id="c3", name="execute_command", arguments={"command": "python3 -m pytest -q"})],
                    is_finish=True,
                    finish_reason="tool_calls",
                ),
            ],
            [
                StreamChunk(
                    tool_calls=[ToolCall(id="c4", name="attempt_completion", arguments={"summary": "Fixed add() in calc.py and verified tests pass."})],
                    is_finish=True,
                    finish_reason="tool_calls",
                ),
            ],
        ]
        client = _ScriptedModelClient(turns)
        agent = CodingAgentEngine(ws, model_client=client, execution_mode=ExecutionMode.UNRESTRICTED)

        events = []
        async for ev in agent.run_stream([Message(role="user", content="Fix calc.py")], model_spec="ollama/test"):
            events.append(ev)

        assert (ws / "calc.py").read_text(encoding="utf-8") == "def add(a, b):\n    return a + b\n"
        assert any(e.get("file_modified") == "calc.py" for e in events)
        assert any(e.get("done") is True for e in events)
        assert len(events[-1].get("checkpoints", [])) == 1


def test_encrypted_key_vault_persistence():
    with tempfile.TemporaryDirectory() as tmpdir:
        vault_file = Path(tmpdir) / "vault.json"
        v1 = KeyVault(storage_path=vault_file)
        v1.register_key("groq", "gsk_live_test_secret_123456", label="Primary Groq")
        assert vault_file.exists()
        raw_bytes = vault_file.read_bytes()
        assert b"gsk_live_test_secret_123456" not in raw_bytes

        v2 = KeyVault(storage_path=vault_file)
        keys = v2.get_keys_for_provider("groq")
        assert len(keys) == 1
        assert keys[0].api_key_plaintext == "gsk_live_test_secret_123456"
        assert keys[0].api_key_masked != keys[0].api_key_plaintext


def test_sidecar_workspace_and_providers_api():
    with tempfile.TemporaryDirectory() as tmpdir:
        ws = Path(tmpdir).resolve()
        (ws / "hello.py").write_text("print('hi')\n", encoding="utf-8")

        port = 8901
        token = "sidecar-e2e-token-999"
        server = DesktopSidecarServer(port=port, auth_token=token, workspace_root=ws)
        server.start()
        time.sleep(0.3)
        base = f"http://127.0.0.1:{port}"

        try:
            def _req(path: str, method: str = "GET", payload=None):
                data = json.dumps(payload).encode("utf-8") if payload is not None else None
                headers = {"X-Omniforge-Token": token}
                if data is not None:
                    headers["Content-Type"] = "application/json"
                r = urllib.request.Request(f"{base}{path}", data=data, headers=headers, method=method)
                with urllib.request.urlopen(r, timeout=10) as resp:
                    return json.loads(resp.read().decode("utf-8"))

            ws_info = _req("/api/workspace")
            assert ws_info["root_path"] == str(ws)

            tree = _req("/api/workspace/tree")
            assert any(n["name"] == "hello.py" for n in tree["tree"])

            write_res = _req("/api/workspace/file", method="POST", payload={"path": "hello.py", "content": "print('updated')\n"})
            assert write_res["success"] is True
            assert write_res["checkpoint_id"] is not None

            file_res = _req("/api/workspace/file?path=hello.py")
            assert "updated" in file_res["content"]

            rb = _req("/api/workspace/rollback", method="POST", payload={"checkpoint_id": write_res["checkpoint_id"]})
            assert rb["success"] is True
            assert (ws / "hello.py").read_text(encoding="utf-8") == "print('hi')\n"

            provs = _req("/api/providers")
            prov_ids = {p["id"] for p in provs["providers"]}
            assert "pollinations" in prov_ids
            assert "openrouter" in prov_ids
            assert "github_models" in prov_ids
            assert "ollama" in prov_ids

            telemetry = _req("/api/telemetry")
            assert "hardware" in telemetry
            assert telemetry["hardware"]["cpu_cores_logical"] >= 1
            assert telemetry["hardware"]["ram_total_gb"] > 0
            assert telemetry["http"]["requests_total"] >= 1
            assert telemetry["workspace_stats"]["total_files"] >= 1
            assert any(lang["ext"] == ".py" for lang in telemetry["workspace_stats"]["languages"])
        finally:
            server.stop()
