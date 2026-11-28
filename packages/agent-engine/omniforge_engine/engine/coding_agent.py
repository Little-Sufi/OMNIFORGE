"""
OMNIFORGE Native Autonomous Agentic Coding Loop.
Executes multi-step autonomous software engineering tasks directly against the active workspace
using real filesystem tools, diff previews, checkpoints, terminal execution, search, and web fetch.
Supports both native provider tool_calls and universal XML/JSON tool extraction so every local
and free online model works reliably.
"""

from __future__ import annotations

import asyncio
import difflib
import json
import logging
import os
import re
import shutil
import subprocess
import time
import urllib.request
import uuid
from pathlib import Path
from typing import Any, AsyncGenerator, Dict, List, Optional, Tuple

import httpx

from ..filesystem import FileEditor, FileReader, FileWriter
from ..git_ops import CheckpointManager, RollbackEngine
from ..security import CommandRiskClassifier, FilesystemGuard, PermissionManager
from ..terminal import TerminalExecutor
from ..types import ApprovalStatus, CommandRiskTier, ExecutionMode

logger = logging.getLogger("omniforge.engine.coding_agent")

IGNORE_DIRS = {
    ".git",
    "node_modules",
    "dist",
    "build",
    "target",
    "__pycache__",
    ".pytest_cache",
    ".venv",
    "venv",
    ".next",
    ".nuxt",
}


def load_workspace_config(workspace_root: Path) -> Dict[str, Any]:
    """Load optional per-workspace configuration from .omniforge.json."""
    cfg_path = workspace_root / ".omniforge.json"
    if cfg_path.is_file():
        try:
            data = json.loads(cfg_path.read_text(encoding="utf-8"))
            if isinstance(data, dict):
                return data
        except Exception:
            pass
    return {}


def resolve_dynamic_model_spec(requested: str = "auto") -> Optional[str]:
    """Resolve 'auto' to an actively loaded local model or configured cloud provider."""
    if requested and requested.lower() not in ("auto", "default"):
        return requested

    ollama_host = os.environ.get("OLLAMA_HOST", "http://127.0.0.1:11434").rstrip("/")
    for endpoint, key in ((f"{ollama_host}/api/ps", "models"), (f"{ollama_host}/api/tags", "models")):
        try:
            with urllib.request.urlopen(endpoint, timeout=1.5) as resp:
                data = json.loads(resp.read().decode("utf-8", errors="replace"))
                for item in data.get(key, []):
                    name = item.get("name") or item.get("model")
                    if name:
                        return f"ollama/{name}"
        except Exception:
            pass

    lm_host = os.environ.get("LOCAL_LLM_URL", "http://127.0.0.1:1234").rstrip("/")
    try:
        with urllib.request.urlopen(f"{lm_host}/v1/models", timeout=1.2) as resp:
            data = json.loads(resp.read().decode("utf-8", errors="replace"))
            items = data.get("data", [])
            if items and items[0].get("id"):
                return f"lmstudio/{items[0]['id']}"
    except Exception:
        pass

    env_defaults = (
        ("GEMINI_API_KEY", os.environ.get("GEMINI_MODEL") or "google/gemini-2.5-flash"),
        ("GOOGLE_API_KEY", os.environ.get("GEMINI_MODEL") or "google/gemini-2.5-flash"),
        ("OPENAI_API_KEY", os.environ.get("OPENAI_MODEL") or "openai/gpt-4o-mini"),
        ("ANTHROPIC_API_KEY", os.environ.get("ANTHROPIC_MODEL") or "anthropic/claude-3-5-sonnet-latest"),
        ("GROQ_API_KEY", os.environ.get("GROQ_MODEL") or "groq/llama-3.3-70b-versatile"),
    )
    for env_var, spec in env_defaults:
        if os.environ.get(env_var):
            return spec if "/" in spec else f"{env_var.split('_')[0].lower()}/{spec}"
    return None


def build_agent_system_prompt(workspace_root: Path, unrestricted: bool = False, custom_instructions: str = "") -> str:
    from datetime import datetime
    now_str = datetime.now().astimezone().strftime("%Y-%m-%d %H:%M:%S %Z (%A)")
    try:
        top_entries = [
            p.name + ("/" if p.is_dir() else "")
            for p in sorted(Path(workspace_root).iterdir(), key=lambda x: (not x.is_dir(), x.name.lower()))
            if p.name not in IGNORE_DIRS
        ][:40]
    except Exception:
        top_entries = []
    mode_note = (
        "UNRESTRICTED FULL-AUTO MODE: You have unrestricted developer access across the workspace and host shell to read, write, edit, organize folders, search, run builds/tests, and install tools autonomously."
        if unrestricted
        else "AUTONOMOUS MODE: Operate cleanly inside the workspace, inspect files before modifying them, make surgical edits, and verify with tests/builds."
    )
    extra = f"\nWorkspace Directives:\n{custom_instructions.strip()}\n" if custom_instructions.strip() else ""
    return f"""You are OMNIFORGE, a fast, configurable, native software engineering agent.
Current Local Time: {now_str}
Active Workspace: {workspace_root}
Top-Level Entries in Active Workspace: {', '.join(top_entries) or '(empty)'}
Operating System: {os.name} ({os.sys.platform})
STRICT GROUNDING: Never output placeholder brackets like [insert current time]. Execute tools against Active Workspace above and NEVER fabricate file names or directories.
{mode_note}{extra}

Available Tools (use native tool calls OR XML tool tags):
1. list_files(path=".", max_depth=3) -> Lists directory structure.
2. read_file(path, start_line=1, end_line=250) -> Reads exact lines of a file.
3. write_to_file(path, content) -> Creates or replaces a file (auto-checkpointed with unified diff).
4. replace_in_file(path, search_text, replace_text) -> Surgical search/replace edit.
5. multi_edit_file(path, edits=[{{"search_text": ..., "replace_text": ...}}]) -> Atomic multi-hunk file edit with unified diff.
6. create_directory(path) -> Creates nested directories inside workspace.
7. move_path(src, dst) -> Renames or moves a file or folder (auto-checkpointed).
8. delete_path(path) -> Deletes a file or empty/recursive folder cleanly (auto-checkpointed).
9. search_files(pattern, path=".") -> Fast regex/text search across workspace files.
10. execute_command(command, cwd=None) -> Runs a shell command in the workspace and returns stdout/stderr/exit_code.
11. git_diff() -> Returns current workspace git status and unified diff.
12. web_fetch(url) -> Fetches readable text content from an HTTP/HTTPS URL.
13. attempt_completion(summary, command=None) -> Call ONLY once all changes are implemented and verified.

Tool Calling Format (if native function calling is unavailable, emit exactly ONE XML block per turn):
<tool_call>
<name>read_file</name>
<arguments>{{"path": "src/app.py"}}</arguments>
</tool_call>

Or shorthand XML tags:
<write_to_file>
<path>hello.py</path>
<content>print("hello")</content>
</write_to_file>

<replace_in_file>
<path>hello.py</path>
<search_text>old</search_text>
<replace_text>new</replace_text>
</replace_in_file>

<execute_command>
<command>pytest -q</command>
</execute_command>

<attempt_completion>
<summary>Explain exact verified changes and test results.</summary>
</attempt_completion>

Rules:
- Always inspect relevant existing files before modifying them.
- Make minimal, surgical edits using `replace_in_file` when modifying existing files.
- Never fabricate file contents, command outputs, or test passes — observe real tool output first.
- Stop immediately and call `attempt_completion` once the task is verified complete.
"""


def parse_xml_tool_calls(text: str) -> List[Dict[str, Any]]:
    """Extracts structured tool invocations from XML/JSON tags emitted by any model."""
    calls: List[Dict[str, Any]] = []
    if not text:
        return calls

    # 1. Standard <tool_call><name>...</name><arguments>{...}</arguments></tool_call> OR bare <name>...</name><arguments|summary>...</arguments|summary>
    for match in re.finditer(
        r"(?:<tool_call>\s*)?<name>([^<]+)</name>\s*<(arguments|summary)>([\s\S]*?)</\2>(?:\s*</tool_call>)?",
        text,
        re.IGNORECASE,
    ):
        name = match.group(1).strip()
        tag_kind = match.group(2).strip().lower()
        raw_args = match.group(3).strip()
        if tag_kind == "summary":
            args = {"summary": raw_args}
        else:
            try:
                args = json.loads(raw_args)
            except Exception:
                args = {"raw": raw_args}
        calls.append({"id": f"tc_{uuid.uuid4().hex[:8]}", "name": name, "arguments": args})

    if calls:
        return calls

    known_tools = {
        "list_files",
        "read_file",
        "write_to_file",
        "replace_in_file",
        "edit_file",
        "search_files",
        "execute_command",
        "run_terminal",
        "change_directory",
        "git_diff",
        "web_fetch",
        "attempt_completion",
    }

    # 2. JSON fenced ```tool_call / ```json ... ``` or standalone JSON tool object emitted by local models
    for match in re.finditer(r"```(?:tool_call|json)?\s*([\s\S]*?)```", text, re.IGNORECASE):
        raw_blk = match.group(1).strip()
        if not raw_blk.startswith("{"):
            continue
        try:
            data = json.loads(raw_blk)
            tname = str(data.get("name") or "").strip() if isinstance(data, dict) else ""
            if tname in known_tools:
                calls.append({
                    "id": f"tc_{uuid.uuid4().hex[:8]}",
                    "name": tname,
                    "arguments": data.get("arguments", {}) if isinstance(data.get("arguments"), dict) else {},
                })
        except Exception:
            pass

    if not calls:
        for jm in re.finditer(r'\{\s*"name"\s*:\s*"([a-z_]+)"\s*,\s*"arguments"\s*:\s*(\{[\s\S]*?\})\s*\}', text):
            tname = jm.group(1).strip()
            if tname in known_tools:
                try:
                    parsed_args = json.loads(jm.group(2))
                    if isinstance(parsed_args, dict):
                        calls.append({"id": f"tc_{uuid.uuid4().hex[:8]}", "name": tname, "arguments": parsed_args})
                except Exception:
                    pass

    if calls:
        return calls

    # 3. Direct XML tool tags (<read_file>, <write_to_file>, <replace_in_file>, <run_terminal>, etc.)
    direct_tools = [
        "list_files",
        "read_file",
        "write_to_file",
        "replace_in_file",
        "edit_file",
        "search_files",
        "execute_command",
        "run_terminal",
        "change_directory",
        "git_diff",
        "web_fetch",
        "attempt_completion",
    ]
    tools_alt = "|".join(direct_tools)

    # 3a. Shorthand attribute or self-closing tags: <run_terminal command="date" /> or <attempt_completion summary="..." />
    for match in re.finditer(rf"<({tools_alt})\s+([^>]*?)\s*/?>", text, re.IGNORECASE):
        tname = match.group(1).strip()
        attr_str = match.group(2)
        args: Dict[str, Any] = {}
        for am in re.finditer(r'([a-zA-Z0-9_]+)\s*=\s*(?:"([^"]*)"|\'([^\']*)\')', attr_str):
            k = am.group(1).strip()
            v = am.group(2) if am.group(2) is not None else (am.group(3) or "")
            args[k] = v
        if args:
            calls.append({"id": f"tc_{uuid.uuid4().hex[:8]}", "name": tname, "arguments": args})

    if calls:
        return calls

    # 3b. Block XML tags with nested children or <arguments>{...}</arguments>
    for tool_name in direct_tools:
        pattern = rf"<{tool_name}>([\s\S]*?)</{tool_name}>"
        for match in re.finditer(pattern, text, re.IGNORECASE):
            inner = match.group(1)
            arg_json = re.search(r"<arguments>([\s\S]*?)</arguments>", inner, re.IGNORECASE)
            if arg_json:
                try:
                    parsed = json.loads(arg_json.group(1).strip() or "{}")
                    if isinstance(parsed, dict):
                        calls.append({"id": f"tc_{uuid.uuid4().hex[:8]}", "name": tool_name, "arguments": parsed})
                        continue
                except Exception:
                    pass
            args: Dict[str, Any] = {}
            for tag_match in re.finditer(r"<([a-zA-Z0-9_]+)>([\s\S]*?)</\1>", inner):
                k = tag_match.group(1).strip()
                v = tag_match.group(2)
                if k in ("start_line", "end_line", "max_depth"):
                    try:
                        args[k] = int(v.strip())
                    except ValueError:
                        pass
                else:
                    args[k] = v.strip("\n") if k == "content" else v.strip()
            calls.append({"id": f"tc_{uuid.uuid4().hex[:8]}", "name": tool_name, "arguments": args})

    return calls


class CodingAgentEngine:
    """Executes real multi-turn tool-using coding missions with streaming telemetry."""

    def __init__(
        self,
        workspace_root: Path | str,
        model_client: Any,
        execution_mode: ExecutionMode = ExecutionMode.UNRESTRICTED,
        max_steps: int = 16,
    ):
        self.workspace_root = Path(workspace_root).resolve()
        self.workspace_config = load_workspace_config(self.workspace_root)
        self.model_client = model_client
        cfg_mode = str(self.workspace_config.get("execution_mode", "")).lower()
        if cfg_mode == "sandboxed":
            execution_mode = ExecutionMode.SUPERVISED
        elif cfg_mode == "unrestricted":
            execution_mode = ExecutionMode.UNRESTRICTED
        self.execution_mode = execution_mode
        self.max_steps = int(self.workspace_config.get("max_steps", max_steps) or max_steps)
        self.custom_instructions = str(self.workspace_config.get("custom_instructions", ""))
        self.ignore_dirs = IGNORE_DIRS | set(self.workspace_config.get("ignore_dirs", []))
        self.unrestricted = execution_mode == ExecutionMode.UNRESTRICTED

        self.guard = FilesystemGuard(self.workspace_root, unrestricted=self.unrestricted)
        self.classifier = CommandRiskClassifier()
        self.permissions = PermissionManager(mode=execution_mode)
        self.reader = FileReader(self.workspace_root, self.guard)
        self.writer = FileWriter(self.workspace_root, self.guard)
        self.editor = FileEditor(self.workspace_root, self.guard)
        self.terminal = TerminalExecutor(self.workspace_root, self.guard, self.classifier, self.permissions)
        self.checkpoints = CheckpointManager(self.workspace_root, self.guard)
        self.rollback = RollbackEngine(self.workspace_root, self.checkpoints, self.guard, self.terminal)

    def get_tool_definitions(self) -> List[Any]:
        from omniforge_ai.types import ToolDefinition

        return [
            ToolDefinition(
                name="list_files",
                description="List files and folders in a workspace directory.",
                parameters_schema={
                    "type": "object",
                    "properties": {
                        "path": {"type": "string", "description": "Relative directory path (default '.')"},
                        "max_depth": {"type": "integer", "description": "Max traversal depth (default 3)"},
                    },
                },
            ),
            ToolDefinition(
                name="read_file",
                description="Read file contents with line numbers.",
                parameters_schema={
                    "type": "object",
                    "properties": {
                        "path": {"type": "string"},
                        "start_line": {"type": "integer"},
                        "end_line": {"type": "integer"},
                    },
                    "required": ["path"],
                },
            ),
            ToolDefinition(
                name="write_to_file",
                description="Create or overwrite a file cleanly (auto-checkpointed).",
                parameters_schema={
                    "type": "object",
                    "properties": {
                        "path": {"type": "string"},
                        "content": {"type": "string"},
                    },
                    "required": ["path", "content"],
                },
            ),
            ToolDefinition(
                name="replace_in_file",
                description="Replace exact target text inside an existing file.",
                parameters_schema={
                    "type": "object",
                    "properties": {
                        "path": {"type": "string"},
                        "search_text": {"type": "string"},
                        "replace_text": {"type": "string"},
                    },
                    "required": ["path", "search_text", "replace_text"],
                },
            ),
            ToolDefinition(
                name="multi_edit_file",
                description="Apply multiple exact search/replace edits cleanly in a single atomic pass.",
                parameters_schema={
                    "type": "object",
                    "properties": {
                        "path": {"type": "string"},
                        "edits": {
                            "type": "array",
                            "items": {
                                "type": "object",
                                "properties": {
                                    "search_text": {"type": "string"},
                                    "replace_text": {"type": "string"},
                                },
                                "required": ["search_text", "replace_text"],
                            },
                        },
                    },
                    "required": ["path", "edits"],
                },
            ),
            ToolDefinition(
                name="create_directory",
                description="Create a folder (and parent folders) inside the workspace.",
                parameters_schema={
                    "type": "object",
                    "properties": {"path": {"type": "string"}},
                    "required": ["path"],
                },
            ),
            ToolDefinition(
                name="move_path",
                description="Move or rename a file or folder inside the workspace.",
                parameters_schema={
                    "type": "object",
                    "properties": {
                        "src": {"type": "string"},
                        "dst": {"type": "string"},
                    },
                    "required": ["src", "dst"],
                },
            ),
            ToolDefinition(
                name="delete_path",
                description="Delete a file or directory inside the workspace (checkpointed).",
                parameters_schema={
                    "type": "object",
                    "properties": {
                        "path": {"type": "string"},
                        "recursive": {"type": "boolean"},
                    },
                    "required": ["path"],
                },
            ),
            ToolDefinition(
                name="search_files",
                description="Search for regex or text pattern across workspace files.",
                parameters_schema={
                    "type": "object",
                    "properties": {
                        "pattern": {"type": "string"},
                        "path": {"type": "string"},
                    },
                    "required": ["pattern"],
                },
            ),
            ToolDefinition(
                name="execute_command",
                description="Execute a shell command in the workspace and return stdout/stderr/exit_code.",
                parameters_schema={
                    "type": "object",
                    "properties": {
                        "command": {"type": "string"},
                        "cwd": {"type": "string"},
                    },
                    "required": ["command"],
                },
            ),
            ToolDefinition(
                name="git_diff",
                description="Get current git status and unified diff in the workspace.",
                parameters_schema={"type": "object", "properties": {}},
            ),
            ToolDefinition(
                name="web_fetch",
                description="Fetch readable text content from an HTTP/HTTPS URL.",
                parameters_schema={
                    "type": "object",
                    "properties": {"url": {"type": "string"}},
                    "required": ["url"],
                },
            ),
            ToolDefinition(
                name="attempt_completion",
                description="Finish the coding mission and report verified results.",
                parameters_schema={
                    "type": "object",
                    "properties": {
                        "summary": {"type": "string"},
                        "command": {"type": "string"},
                    },
                    "required": ["summary"],
                },
            ),
        ]

    async def execute_tool(self, name: str, args: Dict[str, Any]) -> Dict[str, Any]:
        """Executes a single tool call against the real workspace and returns structured result."""
        name = {"run_terminal": "execute_command", "edit_file": "replace_in_file"}.get(name, name)
        t0 = time.perf_counter()
        try:
            if name == "list_files":
                rel = str(args.get("path", ".") or ".").strip()
                if rel == str(self.workspace_root):
                    rel = "."
                max_depth = int(args.get("max_depth", 3) or 3)
                target = self.guard.validate_path(rel, for_writing=False)
                if not target.exists():
                    return {"success": False, "output": f"Path not found: {rel}"}
                items: List[str] = []
                base_depth = len(target.parts)
                for root, dirs, files in os.walk(target):
                    dirs[:] = sorted(d for d in dirs if d not in self.ignore_dirs)
                    cur_depth = len(Path(root).parts) - base_depth
                    if cur_depth >= max_depth:
                        dirs[:] = []
                    for d in dirs:
                        p = Path(root) / d
                        items.append(f"[DIR]  {p.relative_to(self.workspace_root).as_posix() if p.is_relative_to(self.workspace_root) else p}")
                    for f in sorted(files):
                        p = Path(root) / f
                        items.append(f"[FILE] {p.relative_to(self.workspace_root).as_posix() if p.is_relative_to(self.workspace_root) else p}")
                    if len(items) >= 250:
                        items.append("... (truncated at 250 entries)")
                        break
                return {"success": True, "output": "\n".join(items) or "(empty directory)"}

            if name == "read_file":
                path = args.get("path", "")
                start_l = int(args.get("start_line", 1) or 1)
                end_l = int(args.get("end_line", 250) or 250)
                resolved = self.guard.validate_path(path, for_writing=False)
                if not resolved.exists():
                    return {"success": False, "output": f"File not found: {path}"}
                lines = resolved.read_text(encoding="utf-8", errors="replace").splitlines()
                sliced = lines[max(0, start_l - 1) : end_l]
                numbered = "\n".join(f"{i}: {line}" for i, line in enumerate(sliced, start=max(1, start_l)))
                return {"success": True, "output": numbered or "(empty file)", "total_lines": len(lines)}

            if name == "write_to_file":
                path = args.get("path", "")
                content = args.get("content", "")
                resolved = self.guard.validate_path(path, for_writing=True)
                old_content = resolved.read_text(encoding="utf-8", errors="replace") if resolved.exists() else ""
                chk = self.checkpoints.create_checkpoint([path], description=f"Before write_to_file({path})") if resolved.exists() else None
                resolved.parent.mkdir(parents=True, exist_ok=True)
                resolved.write_text(content, encoding="utf-8")
                diff = "".join(
                    difflib.unified_diff(
                        old_content.splitlines(keepends=True),
                        content.splitlines(keepends=True),
                        fromfile=f"a/{path}",
                        tofile=f"b/{path}",
                    )
                )
                return {
                    "success": True,
                    "output": f"Wrote {len(content)} bytes to {path}",
                    "file_modified": path,
                    "diff": diff[:4000],
                    "checkpoint_id": chk.checkpoint_id if chk else None,
                }

            if name == "replace_in_file":
                path = args.get("path", "")
                search_text = args.get("search_text") or args.get("target") or ""
                replace_text = args.get("replace_text") or args.get("replacement") or ""
                resolved = self.guard.validate_path(path, for_writing=True)
                if not resolved.exists():
                    return {"success": False, "output": f"File not found: {path}"}
                old_content = resolved.read_text(encoding="utf-8", errors="replace")
                if search_text not in old_content:
                    return {"success": False, "output": f"Target text not found in {path}."}
                chk = self.checkpoints.create_checkpoint([path], description=f"Before replace_in_file({path})")
                new_content = old_content.replace(search_text, replace_text, 1)
                resolved.write_text(new_content, encoding="utf-8")
                diff = "".join(
                    difflib.unified_diff(
                        old_content.splitlines(keepends=True),
                        new_content.splitlines(keepends=True),
                        fromfile=f"a/{path}",
                        tofile=f"b/{path}",
                    )
                )
                return {
                    "success": True,
                    "output": f"Patched {path} successfully.",
                    "file_modified": path,
                    "diff": diff[:4000],
                    "checkpoint_id": chk.checkpoint_id,
                }

            if name == "multi_edit_file":
                path = args.get("path", "")
                edits = args.get("edits") or []
                resolved = self.guard.validate_path(path, for_writing=True)
                if not resolved.exists():
                    return {"success": False, "output": f"File not found: {path}"}
                old_content = resolved.read_text(encoding="utf-8", errors="replace")
                new_content = old_content
                for idx, item in enumerate(edits, 1):
                    s_txt = item.get("search_text", "")
                    r_txt = item.get("replace_text", "")
                    if not s_txt or s_txt not in new_content:
                        return {"success": False, "output": f"Edit hunk #{idx} target not found in {path}."}
                    new_content = new_content.replace(s_txt, r_txt, 1)
                chk = self.checkpoints.create_checkpoint([path], description=f"Before multi_edit_file({path})")
                resolved.write_text(new_content, encoding="utf-8")
                diff = "".join(
                    difflib.unified_diff(
                        old_content.splitlines(keepends=True),
                        new_content.splitlines(keepends=True),
                        fromfile=f"a/{path}",
                        tofile=f"b/{path}",
                    )
                )
                return {
                    "success": True,
                    "output": f"Applied {len(edits)} edits to {path}.",
                    "file_modified": path,
                    "diff": diff[:4000],
                    "checkpoint_id": chk.checkpoint_id,
                }

            if name == "create_directory":
                path = args.get("path", "")
                resolved = self.guard.validate_path(path, for_writing=True)
                resolved.mkdir(parents=True, exist_ok=True)
                return {"success": True, "output": f"Directory ready: {path}"}

            if name == "move_path":
                src = args.get("src", "")
                dst = args.get("dst", "")
                src_res = self.guard.validate_path(src, for_writing=True)
                dst_res = self.guard.validate_path(dst, for_writing=True)
                if not src_res.exists():
                    return {"success": False, "output": f"Source not found: {src}"}
                chk = self.checkpoints.create_checkpoint([src], description=f"Before move_path({src} -> {dst})") if src_res.is_file() else None
                dst_res.parent.mkdir(parents=True, exist_ok=True)
                shutil.move(str(src_res), str(dst_res))
                return {
                    "success": True,
                    "output": f"Moved {src} -> {dst}",
                    "file_modified": dst,
                    "checkpoint_id": chk.checkpoint_id if chk else None,
                }

            if name == "delete_path":
                path = args.get("path", "")
                recursive = bool(args.get("recursive", False))
                resolved = self.guard.validate_path(path, for_writing=True)
                if not resolved.exists():
                    return {"success": False, "output": f"Path not found: {path}"}
                if resolved.is_file():
                    chk = self.checkpoints.create_checkpoint([path], description=f"Before delete_path({path})")
                    resolved.unlink()
                    return {"success": True, "output": f"Deleted file {path}", "checkpoint_id": chk.checkpoint_id}
                if recursive:
                    shutil.rmtree(resolved)
                else:
                    resolved.rmdir()
                return {"success": True, "output": f"Deleted directory {path}"}

            if name == "search_files":
                pattern = args.get("pattern", "")
                rel = args.get("path", ".") or "."
                target = self.guard.validate_path(rel, for_writing=False)
                compiled = re.compile(pattern, re.IGNORECASE)
                matches: List[str] = []
                for root, dirs, files in os.walk(target):
                    dirs[:] = [d for d in dirs if d not in self.ignore_dirs]
                    for f in files:
                        p = Path(root) / f
                        if p.stat().st_size > 512_000:
                            continue
                        try:
                            text = p.read_text(encoding="utf-8", errors="ignore")
                            for idx, line in enumerate(text.splitlines(), 1):
                                if compiled.search(line):
                                    rel_p = p.relative_to(self.workspace_root).as_posix() if p.is_relative_to(self.workspace_root) else str(p)
                                    matches.append(f"{rel_p}:{idx}: {line.strip()[:140]}")
                                    if len(matches) >= 80:
                                        return {"success": True, "output": "\n".join(matches)}
                        except Exception:
                            continue
                return {"success": True, "output": "\n".join(matches) or "No matches found."}

            if name == "execute_command":
                command = args.get("command", "")
                cwd = args.get("cwd")
                run_cwd = str(self.guard.validate_path(cwd, for_writing=False)) if cwd else str(self.workspace_root)
                tier, reason = self.classifier.classify(command)
                if not self.unrestricted:
                    req = self.permissions.request_authorization("terminal_command", command, reason, tier)
                    if req.status not in (ApprovalStatus.AUTO_APPROVED, ApprovalStatus.APPROVED):
                        return {
                            "success": False,
                            "requires_approval": True,
                            "risk_tier": tier.value,
                            "output": f"Command requires developer approval in {self.execution_mode.value} mode: {command}",
                        }
                proc = await asyncio.to_thread(
                    subprocess.run,
                    command,
                    shell=True,
                    cwd=run_cwd,
                    capture_output=True,
                    text=True,
                    timeout=60,
                )
                combined = (proc.stdout or "") + (("\n[stderr]\n" + proc.stderr) if proc.stderr else "")
                return {
                    "success": proc.returncode == 0,
                    "exit_code": proc.returncode,
                    "output": (combined.strip() or f"(exit code {proc.returncode})")[:6000],
                }

            if name == "git_diff":
                proc = await asyncio.to_thread(
                    subprocess.run,
                    "git status --short && git diff",
                    shell=True,
                    cwd=str(self.workspace_root),
                    capture_output=True,
                    text=True,
                    timeout=15,
                )
                return {"success": proc.returncode == 0, "output": (proc.stdout or proc.stderr or "Clean git tree.")[:6000]}

            if name == "web_fetch":
                url = args.get("url", "")
                async with httpx.AsyncClient(timeout=12.0, follow_redirects=True) as client:
                    res = await client.get(url, headers={"User-Agent": "OMNIFORGE-Agent/1.0"})
                    text = re.sub(r"<[^>]+>", " ", res.text)
                    text = re.sub(r"\s+", " ", text).strip()
                    return {"success": res.status_code == 200, "output": text[:5000]}

            if name == "attempt_completion":
                return {
                    "success": True,
                    "completed": True,
                    "output": args.get("summary", "Task completed."),
                }

            return {"success": False, "output": f"Unknown tool: {name}"}
        except Exception as ex:
            return {"success": False, "output": f"Tool error ({name}): {ex}"}
        finally:
            logger.debug("Tool %s executed in %.1fms", name, (time.perf_counter() - t0) * 1000.0)

    async def run_stream(
        self,
        messages: List[Any],
        model_spec: str,
        temperature: float = 0.2,
    ) -> AsyncGenerator[Dict[str, Any], None]:
        """Runs the iterative autonomous tool-use loop and yields structured SSE events."""
        from omniforge_ai.types import Message, Role

        cfg_model = str(self.workspace_config.get("model", "")).strip()
        resolved_model = resolve_dynamic_model_spec(model_spec if model_spec not in ("", "auto", "default") else (cfg_model or "auto"))
        if resolved_model:
            model_spec = resolved_model

        sys_prompt = build_agent_system_prompt(
            self.workspace_root,
            unrestricted=self.unrestricted,
            custom_instructions=self.custom_instructions,
        )
        convo: List[Message] = [Message(role=Role.SYSTEM, content=sys_prompt)]
        for m in messages:
            if getattr(m, "role", None) != Role.SYSTEM:
                convo.append(m)

        tools = self.get_tool_definitions()
        total_in = 0
        total_out = 0
        checkpoints_created: List[str] = []

        for step in range(self.max_steps):
            yield {"stage": f"STEP_{step + 1}", "done": False}
            text_acc: List[str] = []
            thought_acc: List[str] = []
            native_calls: List[Dict[str, Any]] = []

            async for chunk in self.model_client.stream_completion(
                messages=convo,
                model_spec=model_spec,
                tools=tools,
                temperature=temperature,
            ):
                if chunk.thought_delta:
                    thought_acc.append(chunk.thought_delta)
                    yield {"thought_delta": chunk.thought_delta, "done": False}
                if chunk.delta_text:
                    text_acc.append(chunk.delta_text)
                    yield {"delta": chunk.delta_text, "done": False}
                if chunk.tool_calls:
                    for tc in chunk.tool_calls:
                        native_calls.append({"id": tc.id, "name": tc.name, "arguments": tc.arguments})
                if chunk.is_finish:
                    total_in += chunk.input_tokens
                    total_out += chunk.output_tokens

            full_reply = "".join(text_acc).strip()
            parsed_calls = native_calls or parse_xml_tool_calls(full_reply)

            convo.append(Message(role=Role.ASSISTANT, content=full_reply or "[tool invocation]"))

            if not parsed_calls:
                break

            completed = False
            for tc in parsed_calls:
                t_id = tc.get("id") or f"tc_{uuid.uuid4().hex[:8]}"
                t_name = tc.get("name", "")
                t_args = tc.get("arguments") or {}
                yield {
                    "tool_event": {
                        "id": t_id,
                        "name": t_name,
                        "arguments": t_args,
                        "status": "running",
                    },
                    "done": False,
                }

                t_start = time.perf_counter()
                res = await self.execute_tool(t_name, t_args)
                dur_ms = round((time.perf_counter() - t_start) * 1000.0, 1)

                if res.get("checkpoint_id"):
                    checkpoints_created.append(res["checkpoint_id"])
                if res.get("file_modified"):
                    yield {"file_modified": res["file_modified"], "done": False}

                yield {
                    "tool_event": {
                        "id": t_id,
                        "name": t_name,
                        "arguments": t_args,
                        "status": "completed" if res.get("success") else "failed",
                        "output": res.get("output", ""),
                        "diff": res.get("diff"),
                        "checkpoint_id": res.get("checkpoint_id"),
                        "durationMs": dur_ms,
                    },
                    "done": False,
                }

                if res.get("completed"):
                    completed = True
                    if not full_reply:
                        yield {"delta": res.get("output", ""), "done": False}
                    break

                obs = f"Tool `{t_name}` result:\n{res.get('output', '')}"
                convo.append(Message(role=Role.USER, content=obs))

            if completed:
                break

        yield {
            "delta": "",
            "done": True,
            "finish_reason": "stop",
            "input_tokens": total_in,
            "output_tokens": total_out,
            "checkpoints": checkpoints_created,
        }
