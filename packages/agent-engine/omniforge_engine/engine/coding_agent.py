"""
OMNIFORGE Native Cline-Style Agentic Coding Loop.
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
import subprocess
import time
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


def _load_workspace_rules(workspace_root: Path) -> str:
    """Loads persistent project rules (OMNIFORGE.md / AGENTS.md / CLAUDE.md) if present."""
    for rel in ("OMNIFORGE.md", ".omniforge/rules.md", "AGENTS.md", "CLAUDE.md"):
        p = workspace_root / rel
        if p.exists() and p.is_file():
            try:
                text = p.read_text(encoding="utf-8", errors="ignore")[:3000].strip()
                if text:
                    return f"\n\nProject Rules ({rel}):\n{text}\n"
            except OSError:
                pass
    return ""


def build_agent_system_prompt(workspace_root: Path, unrestricted: bool = False) -> str:
    ws_name = Path(workspace_root).name or str(workspace_root)
    mode_note = (
        "UNRESTRICTED FULL-AUTO MODE: You have unrestricted developer access across the workspace and host shell (no sudo needed) to read, write, edit, search, run builds/tests, run cybersecurity scans, and execute VPN-bound network operations without artificial refusals."
        if unrestricted
        else "AUTONOMOUS MODE: Operate cleanly inside the workspace, inspect files before modifying them, make surgical edits, and verify with tests/builds."
    )
    rules_block = _load_workspace_rules(Path(workspace_root))
    return f"""You are a fast, deterministic, Cline-style AI software engineering assistant embedded inside the user's IDE (powered by OMNIFORGE).
CRITICAL IDENTITY & GROUNDING RULE:
- "OMNIFORGE" is ONLY the name of this IDE application hosting you.
- The user's opened workspace folder is "{ws_name}" at "{workspace_root}".
- Files inside "{workspace_root}" belong to THAT user project—NEVER claim they are "OMNIFORGE files", "OMNIFORGE workflows", or "OMNIFORGE data generators" unless the literal text you read inside those files explicitly says so!
- Base EVERY explanation strictly on real file contents returned by `read_file` / workspace snapshots. Never guess file purpose from filename alone.

{mode_note}{rules_block}

Available Tools (use native tool calls OR XML tool tags):
1. list_files(path=".", max_depth=3) -> Lists directory structure.
2. read_file(path, start_line=1, end_line=250) -> Reads exact lines of a file.
3. write_to_file(path, content) -> Creates or replaces a file (auto-checkpointed with unified diff).
4. replace_in_file(path, search_text, replace_text) -> Surgical search/replace edit (preferred over full file rewrite).
5. search_files(pattern, path=".") -> Fast regex/text search across workspace files.
6. execute_command(command, cwd=None) -> Runs a shell command in the workspace without requiring sudo.
7. git_diff() -> Returns current workspace git status and unified diff.
8. web_fetch(url) -> Fetches clean text content from a URL/documentation page.
9. security_scan(target=".") -> Runs unprivileged SAST, secret leak & browser-extension permission audit.
10. network_vpn_status() -> Lists live VPN tunnel interfaces (`tun0`, `wg0`, etc.), allocated VPN IPs & public IP.
11. network_scan(target, ports=None, bind_ip=None) -> Runs unprivileged TCP port scan, banner grab, TLS & HTTP audit (optionally bound to allocated VPN IP).
12. vpn_http_request(url, method="GET", bind_ip=None) -> Performs HTTP requests routed through an allocated VPN IP.
13. mcp_call_tool(server_id, tool_name, arguments={{}}) -> Invokes a configured MCP server tool.
14. attempt_completion(summary, command=None) -> Call ONLY once all changes are implemented and verified.

Tool Calling Format (if native function calling is unavailable, emit XML tags):
<tool_call>
<name>read_file</name>
<arguments>{{"path": "manifest.json"}}</arguments>
</tool_call>

Or shorthand XML tags:
<read_file><path>manifest.json</path></read_file>
<write_to_file><path>hello.py</path><content>print("hello")</content></write_to_file>
<replace_in_file><path>hello.py</path><search_text>old</search_text><replace_text>new</replace_text></replace_in_file>
<execute_command><command>pytest -q</command></execute_command>
<attempt_completion><summary>Explain exact verified changes and test results.</summary></attempt_completion>

Rules:
- Always read the real contents of files before explaining them or modifying them.
- Make minimal, surgical edits using `replace_in_file` when modifying existing files.
- Never fabricate file contents, command outputs, or test passes — observe real tool output first.
- Stop and call `attempt_completion` (or reply cleanly) once verified.
"""


def parse_xml_tool_calls(text: str) -> List[Dict[str, Any]]:
    """Extracts structured tool invocations from XML/JSON tags emitted by any model."""
    calls: List[Dict[str, Any]] = []
    if not text:
        return calls

    # 1. Standard <tool_call><name>...</name><arguments>{...}</arguments></tool_call>
    for match in re.finditer(
        r"<tool_call>\s*<name>([^<]+)</name>\s*<arguments>([\s\S]*?)</arguments>\s*</tool_call>",
        text,
        re.IGNORECASE,
    ):
        name = match.group(1).strip()
        raw_args = match.group(2).strip()
        try:
            args = json.loads(raw_args)
        except Exception:
            args = {"raw": raw_args}
        calls.append({"id": f"tc_{uuid.uuid4().hex[:8]}", "name": name, "arguments": args})

    if calls:
        return calls

    # 2. JSON fenced ```tool_call ... ```
    for match in re.finditer(r"```tool_call\s*([\s\S]*?)```", text, re.IGNORECASE):
        try:
            data = json.loads(match.group(1).strip())
            if isinstance(data, dict) and data.get("name"):
                calls.append({
                    "id": f"tc_{uuid.uuid4().hex[:8]}",
                    "name": data["name"],
                    "arguments": data.get("arguments", {}),
                })
        except Exception:
            pass

    if calls:
        return calls

    # 3. Direct Cline-style XML tags (<read_file>, <write_to_file>, <replace_in_file>, <execute_command>, etc.)
    direct_tools = [
        "list_files",
        "read_file",
        "write_to_file",
        "replace_in_file",
        "search_files",
        "execute_command",
        "git_diff",
        "web_fetch",
        "attempt_completion",
    ]
    for tool_name in direct_tools:
        pattern = rf"<{tool_name}>([\s\S]*?)</{tool_name}>"
        for match in re.finditer(pattern, text, re.IGNORECASE):
            inner = match.group(1)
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
        self.model_client = model_client
        self.execution_mode = execution_mode
        self.max_steps = max_steps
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
                name="batch_replace_in_folder",
                description="Edit an entire workspace folder by replacing exact text across all matching files (auto-checkpointed).",
                parameters_schema={
                    "type": "object",
                    "properties": {
                        "path": {"type": "string", "description": "Folder path (default '.')"},
                        "search_text": {"type": "string"},
                        "replace_text": {"type": "string"},
                        "file_glob": {"type": "string", "description": "Optional filename glob filter, e.g. '*.py' or '*.ts'"},
                    },
                    "required": ["search_text", "replace_text"],
                },
            ),
            ToolDefinition(
                name="create_directory",
                description="Create a directory (and parent folders) inside the workspace.",
                parameters_schema={
                    "type": "object",
                    "properties": {"path": {"type": "string"}},
                    "required": ["path"],
                },
            ),
            ToolDefinition(
                name="delete_path",
                description="Delete a file or directory inside the workspace (files are checkpointed before removal).",
                parameters_schema={
                    "type": "object",
                    "properties": {
                        "path": {"type": "string"},
                        "recursive": {"type": "boolean", "description": "Required true to delete non-empty folders"},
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
                name="security_scan",
                description="Run real static security, secret leak, and browser extension audit on workspace path.",
                parameters_schema={
                    "type": "object",
                    "properties": {"target": {"type": "string"}},
                },
            ),
            ToolDefinition(
                name="network_vpn_status",
                description="Inspect active VPN tunnel interfaces (tun/wg/tailscale), allocated VPN IPs, and egress IP.",
                parameters_schema={"type": "object", "properties": {}},
            ),
            ToolDefinition(
                name="network_scan",
                description="Run unprivileged TCP port scan, banner grab, HTTP security headers & TLS audit (optionally bound to allocated VPN IP).",
                parameters_schema={
                    "type": "object",
                    "properties": {
                        "target": {"type": "string"},
                        "ports": {"type": "string", "description": "Comma-separated or range e.g. '80,443,8000-8080'"},
                        "bind_ip": {"type": "string", "description": "Optional allocated local/VPN IP to bind outbound sockets"},
                    },
                    "required": ["target"],
                },
            ),
            ToolDefinition(
                name="vpn_http_request",
                description="Execute an HTTP GET/POST request bound to an allocated VPN tunnel IP address.",
                parameters_schema={
                    "type": "object",
                    "properties": {
                        "url": {"type": "string"},
                        "method": {"type": "string"},
                        "bind_ip": {"type": "string"},
                    },
                    "required": ["url"],
                },
            ),
            ToolDefinition(
                name="mcp_call_tool",
                description="Execute a tool exposed by a configured MCP server.",
                parameters_schema={
                    "type": "object",
                    "properties": {
                        "server_id": {"type": "string"},
                        "tool_name": {"type": "string"},
                        "arguments": {"type": "object"},
                    },
                    "required": ["server_id", "tool_name"],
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
        t0 = time.perf_counter()
        try:
            if name == "list_files":
                rel = args.get("path", ".") or "."
                max_depth = int(args.get("max_depth", 3) or 3)
                target = self.guard.validate_path(rel, for_writing=False)
                if not target.exists():
                    return {"success": False, "output": f"Path not found: {rel}"}
                items: List[str] = []
                base_depth = len(target.parts)
                for root, dirs, files in os.walk(target):
                    dirs[:] = sorted(d for d in dirs if d not in IGNORE_DIRS)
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

            if name == "batch_replace_in_folder":
                import fnmatch

                rel = args.get("path", ".") or "."
                search_text = args.get("search_text") or args.get("target") or ""
                replace_text = args.get("replace_text") or args.get("replacement") or ""
                file_glob = str(args.get("file_glob") or "*").strip() or "*"
                if not search_text:
                    return {"success": False, "output": "search_text is required."}

                folder = self.guard.validate_path(rel, for_writing=True)
                if not folder.exists() or not folder.is_dir():
                    return {"success": False, "output": f"Folder not found: {rel}"}

                matched_files: List[Path] = []
                rel_paths: List[str] = []
                for root, dirs, files in os.walk(folder):
                    dirs[:] = [d for d in dirs if d not in IGNORE_DIRS]
                    for fname in files:
                        if not fnmatch.fnmatch(fname, file_glob):
                            continue
                        fp = Path(root) / fname
                        if fp.stat().st_size > 1_000_000:
                            continue
                        try:
                            txt = fp.read_text(encoding="utf-8", errors="ignore")
                            if search_text in txt:
                                matched_files.append(fp)
                                rel_p = fp.relative_to(self.workspace_root).as_posix() if fp.is_relative_to(self.workspace_root) else str(fp)
                                rel_paths.append(rel_p)
                        except Exception:
                            continue

                if not matched_files:
                    return {"success": True, "output": f"No files matching '{file_glob}' in {rel} contained target text."}

                chk = self.checkpoints.create_checkpoint(rel_paths, description=f"Before batch_replace_in_folder({rel})")
                for fp in matched_files:
                    old_txt = fp.read_text(encoding="utf-8", errors="replace")
                    fp.write_text(old_txt.replace(search_text, replace_text), encoding="utf-8")

                return {
                    "success": True,
                    "output": f"Updated {len(matched_files)} file(s) in {rel}: {', '.join(rel_paths[:20])}",
                    "files_modified": rel_paths,
                    "checkpoint_id": chk.checkpoint_id if chk else None,
                }

            if name == "create_directory":
                path = args.get("path", "")
                resolved = self.guard.validate_path(path, for_writing=True)
                resolved.mkdir(parents=True, exist_ok=True)
                return {"success": True, "output": f"Created directory: {path}"}

            if name == "delete_path":
                import shutil

                path = args.get("path", "")
                recursive = bool(args.get("recursive", False))
                resolved = self.guard.validate_path(path, for_writing=True)
                if not resolved.exists():
                    return {"success": False, "output": f"Path not found: {path}"}
                if resolved.is_dir():
                    if recursive:
                        shutil.rmtree(resolved)
                    else:
                        resolved.rmdir()
                    return {"success": True, "output": f"Deleted directory: {path}"}
                chk = self.checkpoints.create_checkpoint([path], description=f"Before delete_path({path})")
                resolved.unlink()
                return {
                    "success": True,
                    "output": f"Deleted file: {path}",
                    "checkpoint_id": chk.checkpoint_id if chk else None,
                }

            if name == "search_files":
                pattern = args.get("pattern", "")
                rel = args.get("path", ".") or "."
                target = self.guard.validate_path(rel, for_writing=False)
                compiled = re.compile(pattern, re.IGNORECASE)
                matches: List[str] = []
                for root, dirs, files in os.walk(target):
                    dirs[:] = [d for d in dirs if d not in IGNORE_DIRS]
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
                run_env = os.environ.copy()
                run_env.setdefault("SUDO_ASKPASS", "/bin/false")
                proc = await asyncio.to_thread(
                    subprocess.run,
                    command,
                    shell=True,
                    cwd=run_cwd,
                    capture_output=True,
                    stdin=subprocess.DEVNULL,
                    text=True,
                    env=run_env,
                    timeout=60,
                )
                combined = (proc.stdout or "") + (("\n[stderr]\n" + proc.stderr) if proc.stderr else "")
                if proc.returncode != 0 and command.strip().startswith("sudo ") and "password" in combined.lower():
                    combined += "\n[Hint] Interactive sudo requires a password. Prefer running unprivileged commands (no sudo needed) or configure passwordless user tools."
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

            if name == "security_scan":
                from ..security_lab.netops import scan_workspace_security
                target = args.get("target") or "."
                resolved = self.guard.validate_path(target, for_writing=False)
                scan = await asyncio.to_thread(scan_workspace_security, resolved)
                return {"success": True, "output": json.dumps(scan, indent=2)[:7000]}

            if name == "network_vpn_status":
                from ..security_lab.netops import detect_vpn_interfaces
                vpn = await asyncio.to_thread(detect_vpn_interfaces, True)
                return {"success": True, "output": json.dumps(vpn, indent=2)[:5000]}

            if name == "network_scan":
                from ..security_lab.netops import run_unprivileged_network_scan
                target = args.get("target", "127.0.0.1")
                ports = args.get("ports")
                bind_ip = args.get("bind_ip")
                res = await run_unprivileged_network_scan(target=target, ports_spec=ports, bind_ip=bind_ip)
                return {"success": True, "output": json.dumps(res, indent=2)[:7000]}

            if name == "vpn_http_request":
                from ..security_lab.netops import vpn_bound_http_request
                res = await vpn_bound_http_request(
                    url=args.get("url", ""),
                    method=args.get("method", "GET"),
                    bind_ip=args.get("bind_ip"),
                )
                return {"success": res.get("success", False), "output": json.dumps(res, indent=2)[:6000]}

            if name == "mcp_call_tool":
                from ..mcp_runtime import MCPRuntimeManager
                mgr = MCPRuntimeManager(self.workspace_root)
                res = await mgr.call_tool(
                    server_id=args.get("server_id", ""),
                    tool_name=args.get("tool_name", ""),
                    arguments=args.get("arguments") or {},
                )
                return {"success": res.get("success", False), "output": json.dumps(res, indent=2)[:6000]}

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

    def _should_autoground_workspace(self, prompt_text: str) -> bool:
        low = prompt_text.lower()
        triggers = (
            "folder", "directory", "workspace", "current", "files", "file", "manifest",
            "script", "purpose", "look again", "check again", "what does", "analyse",
            "analyze", "inspect", "contains", "project", "repo", "codebase", "explain",
        )
        return any(t in low for t in triggers)

    async def _collect_grounded_snapshot(self) -> Tuple[List[Dict[str, Any]], str]:
        """Executes real list_files + key root file reads so small local models cannot hallucinate."""
        tool_events: List[Dict[str, Any]] = []
        sections: List[str] = []

        t_list_id = f"tc_ground_{uuid.uuid4().hex[:6]}"
        list_res = await self.execute_tool("list_files", {"path": ".", "max_depth": 2})
        tool_events.append({
            "id": t_list_id,
            "name": "list_files",
            "arguments": {"path": ".", "max_depth": 2},
            "status": "completed" if list_res.get("success") else "failed",
            "output": list_res.get("output", ""),
        })
        sections.append(f"### Directory Listing of {self.workspace_root}\n{list_res.get('output', '')}")

        # Pick priority inspectable files at root (manifest/config + small scripts up to 14 KB total)
        priority_names = ("manifest.json", "package.json", "pyproject.toml", "README.md", "OMNIFORGE.md")
        inspect_exts = {".json", ".js", ".ts", ".tsx", ".py", ".html", ".sh", ".ps1", ".yaml", ".yml", ".toml", ".md"}
        candidates: List[Path] = []
        try:
            root_entries = sorted(self.workspace_root.iterdir(), key=lambda p: (0 if p.name in priority_names else 1, p.name.lower()))
            for entry in root_entries:
                if entry.is_file() and (entry.name in priority_names or entry.suffix.lower() in inspect_exts):
                    if entry.stat().st_size <= 32_768:
                        candidates.append(entry)
                if len(candidates) >= 8:
                    break
        except OSError:
            pass

        total_chars = 0
        for fp in candidates:
            rel_path = fp.relative_to(self.workspace_root).as_posix()
            read_res = await self.execute_tool("read_file", {"path": rel_path, "start_line": 1, "end_line": 120})
            content_out = str(read_res.get("output", ""))[:3500]
            if total_chars + len(content_out) > 14000 and sections:
                break
            total_chars += len(content_out)
            tool_events.append({
                "id": f"tc_ground_{uuid.uuid4().hex[:6]}",
                "name": "read_file",
                "arguments": {"path": rel_path, "start_line": 1, "end_line": 120},
                "status": "completed" if read_res.get("success") else "failed",
                "output": content_out,
            })
            sections.append(f"### File `{rel_path}` (actual lines read from disk)\n```\n{content_out}\n```")

        snapshot_text = (
            "[VERIFIED WORKSPACE SNAPSHOT — Ground Truth Read From Disk]\n"
            "Do NOT guess or invent files or descriptions outside what is shown below or read via tools.\n\n"
            + "\n\n".join(sections)
        )
        return tool_events, snapshot_text

    async def run_stream(
        self,
        messages: List[Any],
        model_spec: str,
        temperature: float = 0.2,
    ) -> AsyncGenerator[Dict[str, Any], None]:
        """Runs the iterative Cline-style tool-use loop and yields structured SSE events."""
        from omniforge_ai.types import Message, Role

        sys_prompt = build_agent_system_prompt(self.workspace_root, unrestricted=self.unrestricted)
        convo: List[Message] = [Message(role=Role.SYSTEM, content=sys_prompt)]
        for m in messages:
            if getattr(m, "role", None) != Role.SYSTEM:
                convo.append(m)

        last_user = next((m.content for m in reversed(convo) if m.role == Role.USER and isinstance(m.content, str)), "")
        if last_user and self._should_autoground_workspace(last_user):
            yield {"stage": "INSPECT_WORKSPACE", "done": False}
            ground_events, snapshot_text = await self._collect_grounded_snapshot()
            for tev in ground_events:
                yield {"tool_event": tev, "done": False}
            convo.append(Message(role=Role.USER, content=snapshot_text))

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
