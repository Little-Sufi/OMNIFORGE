import json
import pytest
from pathlib import Path

from omniforge_engine.engine.coding_agent import (
    CodingAgentEngine,
    build_agent_system_prompt,
    load_workspace_config,
)
from omniforge_engine.types import ExecutionMode


class _DummyClient:
    async def stream_completion(self, **kwargs):
        if False:
            yield None


@pytest.mark.asyncio
async def test_coding_agent_folder_move_multiedit_delete_and_config(tmp_path):
    (tmp_path / ".omniforge.json").write_text(
        json.dumps({
            "execution_mode": "unrestricted",
            "max_steps": 12,
            "custom_instructions": "Always keep helper functions small.",
        }),
        encoding="utf-8",
    )
    cfg = load_workspace_config(tmp_path)
    assert cfg["max_steps"] == 12

    agent = CodingAgentEngine(tmp_path, _DummyClient(), execution_mode=ExecutionMode.UNRESTRICTED)
    assert agent.max_steps == 12
    assert "Always keep helper functions small." in build_agent_system_prompt(tmp_path, custom_instructions=agent.custom_instructions)

    r_dir = await agent.execute_tool("create_directory", {"path": "src/core"})
    assert r_dir["success"] is True
    assert (tmp_path / "src" / "core").is_dir()

    r_write = await agent.execute_tool("write_to_file", {"path": "src/core/app.py", "content": "a = 1\nb = 2\n"})
    assert r_write["success"] is True

    r_multi = await agent.execute_tool(
        "multi_edit_file",
        {
            "path": "src/core/app.py",
            "edits": [
                {"search_text": "a = 1", "replace_text": "a = 10"},
                {"search_text": "b = 2", "replace_text": "b = 20"},
            ],
        },
    )
    assert r_multi["success"] is True
    assert (tmp_path / "src" / "core" / "app.py").read_text(encoding="utf-8") == "a = 10\nb = 20\n"

    r_move = await agent.execute_tool("move_path", {"src": "src/core/app.py", "dst": "src/core/main.py"})
    assert r_move["success"] is True
    assert (tmp_path / "src" / "core" / "main.py").is_file()

    r_del = await agent.execute_tool("delete_path", {"path": "src/core/main.py"})
    assert r_del["success"] is True
    assert not (tmp_path / "src" / "core" / "main.py").exists()
