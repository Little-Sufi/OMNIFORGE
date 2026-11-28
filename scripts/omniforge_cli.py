#!/usr/bin/env python3
"""OMNIFORGE Terminal Agent CLI — Configurable Agentic File, Folder & Shell Runner."""
import argparse
import asyncio
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "packages" / "ai-engine"))
sys.path.insert(0, str(ROOT / "packages" / "agent-engine"))

from omniforge_ai.types import Message, Role
from omniforge_ai.universal_client import UniversalModelClient
from omniforge_engine.engine.coding_agent import (
    CodingAgentEngine,
    load_workspace_config,
    resolve_dynamic_model_spec,
)
from omniforge_engine.types import ExecutionMode


async def run_mission(workspace: Path, prompt: str, model: str, mode: str, max_steps: int):
    exec_mode = ExecutionMode.SUPERVISED if mode == "sandboxed" else ExecutionMode.UNRESTRICTED
    client = UniversalModelClient()
    engine = CodingAgentEngine(
        workspace_root=workspace,
        model_client=client,
        execution_mode=exec_mode,
        max_steps=max_steps,
    )
    async for ev in engine.run_stream([Message(role=Role.USER, content=prompt)], model_spec=model):
        if ev.get("delta"):
            print(ev["delta"], end="", flush=True)
        elif ev.get("tool_event"):
            te = ev["tool_event"]
            if te.get("status") in ("completed", "failed"):
                print(f"\n[{te['status'].upper()}] {te['name']} -> {te.get('output', '')[:240]}")
        elif ev.get("done"):
            print(f"\n\n[DONE] checkpoints={ev.get('checkpoints', [])}")


def main():
    parser = argparse.ArgumentParser(description="OMNIFORGE Autonomous Workspace Coding CLI")
    parser.add_argument("--workspace", "-w", type=Path, default=Path("."), help="Target project workspace directory")
    parser.add_argument("--model", "-m", default="auto", help="Model spec (e.g. ollama/..., google/..., openai/..., or 'auto')")
    parser.add_argument("--mode", choices=["unrestricted", "sandboxed"], default="unrestricted")
    parser.add_argument("--max-steps", type=int, default=16)
    parser.add_argument("--discover", action="store_true", help="Print auto-resolved model & workspace config")
    parser.add_argument("--prompt", "-p", help="Coding/file/folder engineering instruction")
    args = parser.parse_args()

    ws = args.workspace.resolve()
    if args.discover:
        print(json.dumps({
            "workspace": str(ws),
            "workspace_config": load_workspace_config(ws),
            "auto_resolved_model": resolve_dynamic_model_spec(args.model),
        }, indent=2))
        return

    if not args.prompt:
        parser.error("--prompt is required unless --discover is set")

    asyncio.run(run_mission(ws, args.prompt, args.model, args.mode, args.max_steps))


if __name__ == "__main__":
    main()
