#!/usr/bin/env python3
"""
OMNIFORGE Native OS CLI & Interactive Agentic Coding Workbench.
Supports autonomous multi-file workspace editing, native tool calling,
persistent directory navigation, hybrid agent swarm orchestration,
security scanning, GitHub publishing, and full theme/provider customization.
"""

from __future__ import annotations

import argparse
import asyncio
import json
import os
import re
import subprocess
import sys
import urllib.error
import urllib.request
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

ROOT_DIR = Path(__file__).resolve().parent.parent.parent.parent
# Prevent omniforge_engine/platform from shadowing Python stdlib 'platform'
_self_dir = os.path.abspath(str(Path(__file__).resolve().parent))
sys.path[:] = [p for p in sys.path if os.path.abspath(p or ".") != _self_dir]
for _pkg in ("agent-engine", "ai-engine", "connectors", "plugins", "core-engine", "shared"):
    _p = ROOT_DIR / "packages" / _pkg
    if _p.exists() and str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

try:
    import readline  # Enables arrow-key history navigation & Tab completion in terminal REPL
    HAS_READLINE = True
except ImportError:
    readline = None  # type: ignore
    HAS_READLINE = False

try:
    from rich.console import Console
    from rich.markdown import Markdown
    from rich.panel import Panel
    from rich.table import Table
    HAS_RICH = True
except ImportError:
    HAS_RICH = False

try:
    from prompt_toolkit import PromptSession
    from prompt_toolkit.completion import WordCompleter
    from prompt_toolkit.history import FileHistory
    HAS_PT = True
except ImportError:
    HAS_PT = False

from omniforge_engine.engine.coding_agent import parse_xml_tool_calls
from omniforge_engine.filesystem import CodeSearcher, FileEditor

SLASH_COMMANDS = [
    "/help", "/workspace", "/cd", "/ls", "/pwd", "/read", "/search",
    "/model", "/providers", "/swarm", "/agent", "/scan", "/publish",
    "/config", "/theme", "/root", "/clear", "/gui", "/exit",
]

THEME_COLORS = {
    "cyan": "bright_cyan",
    "emerald": "bright_green",
    "amber": "bright_yellow",
    "crimson": "bright_red",
    "violet": "bright_magenta",
}

DEFAULT_CONFIG: Dict[str, Any] = {
    "theme": "cyan",
    "provider": "ollama",
    "model": "",
    "ollama_url": "http://127.0.0.1:11434",
    "workspace": str(Path.cwd()),
    "root_enabled": False,
    "github_username": "",
}


def _resolve_omniforge_home() -> Path:
    """Resolve ~/.omniforge, checking SUDO_USER home when invoked via sudo/root."""
    own_home = Path.home() / ".omniforge"
    if own_home.exists() and (own_home / "config.json").is_file():
        return own_home
    sudo_user = os.environ.get("SUDO_USER", "").strip()
    if sudo_user and sys.platform != "win32":
        sudo_home = Path(f"/home/{sudo_user}") / ".omniforge"
        if sudo_home.exists():
            return sudo_home
    own_home.mkdir(parents=True, exist_ok=True)
    return own_home


CONFIG_PATH = _resolve_omniforge_home() / "config.json"


def _is_effective_root(cfg: Dict[str, Any]) -> bool:
    is_uid0 = sys.platform != "win32" and hasattr(os, "geteuid") and os.geteuid() == 0
    return bool(cfg.get("root_enabled")) or is_uid0


def load_cli_config() -> Dict[str, Any]:
    CONFIG_PATH.parent.mkdir(parents=True, exist_ok=True)
    cfg = dict(DEFAULT_CONFIG)
    if CONFIG_PATH.is_file():
        try:
            loaded = json.loads(CONFIG_PATH.read_text(encoding="utf-8"))
            if isinstance(loaded, dict):
                cfg.update(loaded)
        except Exception:
            pass
    # Keep launch CWD if current workspace wasn't explicitly overridden or is /opt/omniforge
    if str(cfg.get("workspace") or "") in ("", ".", "/opt/omniforge"):
        cfg["workspace"] = str(Path.cwd())
    return cfg


def save_cli_config(cfg: Dict[str, Any]) -> None:
    CONFIG_PATH.parent.mkdir(parents=True, exist_ok=True)
    CONFIG_PATH.write_text(json.dumps(cfg, indent=2), encoding="utf-8")


def _query_ollama_models(ollama_url: str) -> List[str]:
    try:
        with urllib.request.urlopen(f"{ollama_url.rstrip('/')}/api/tags", timeout=3) as resp:
            data = json.loads(resp.read().decode("utf-8"))
            return [m.get("name", "") for m in data.get("models", []) if m.get("name")]
    except Exception:
        return []


def _resolve_active_model(cfg: Dict[str, Any], facade: Any = None) -> str:
    """Resolve and cache the exact active model identifier."""
    provider = str(cfg.get("provider") or "ollama").lower()
    model = str(cfg.get("model") or "").strip()
    if model and model.lower() not in ("auto", "auto-detect", "none"):
        return model

    ollama_url = str(cfg.get("ollama_url") or "http://127.0.0.1:11434")
    if provider == "ollama":
        tags = _query_ollama_models(ollama_url)
        if tags:
            chosen = next((m for m in tags if "coder" in m.lower()), tags[0])
            cfg["model"] = chosen
            return chosen
        return "(none detected)"

    if facade and getattr(facade, "universal_client", None):
        prov = facade.universal_client.get_provider(provider)
        if prov and prov.config.default_model:
            cfg["model"] = prov.config.default_model
            return prov.config.default_model
    return model or "default"


class OmniPrinter:
    def __init__(self, theme: str = "cyan") -> None:
        self.theme = theme if theme in THEME_COLORS else "cyan"
        self.color = THEME_COLORS[self.theme]
        self.console = Console() if HAS_RICH else None

    def set_theme(self, theme: str) -> None:
        if theme in THEME_COLORS:
            self.theme = theme
            self.color = THEME_COLORS[theme]

    def banner(self, cfg: Dict[str, Any], facade: Any = None) -> None:
        resolved_model = _resolve_active_model(cfg, facade)
        is_uid0 = sys.platform != "win32" and hasattr(os, "geteuid") and os.geteuid() == 0
        root_label = "ACTIVE (UID 0)" if is_uid0 else ("GRANTED" if cfg.get("root_enabled") else "USER")
        title = "OMNIFORGE CLI v1.0.1 // Interactive Agentic Engineering & Security Workbench"
        body = (
            f"Workspace : {facade.workspace_root if facade else cfg.get('workspace')}\n"
            f"Provider  : {cfg.get('provider')} | Model: {resolved_model}\n"
            f"Theme     : {self.theme} | Root Mode: {root_label}\n"
            "Commands  : /help  /cd  /model  /swarm  /workspace  /scan  /publish  /providers  /config  /gui"
        )
        if self.console:
            self.console.print(Panel(body, title=f"[bold {self.color}]{title}[/]", border_style=self.color))
        else:
            print(f"=== {title} ===\n{body}\n")

    def md(self, text: str, title: Optional[str] = None) -> None:
        if self.console:
            content = Markdown(text)
            if title:
                self.console.print(Panel(content, title=f"[bold {self.color}]{title}[/]", border_style=self.color))
            else:
                self.console.print(content)
        else:
            if title:
                print(f"\n--- {title} ---")
            print(text)

    def info(self, msg: str) -> None:
        if self.console:
            self.console.print(f"[{self.color}]{msg}[/]")
        else:
            print(msg)

    def error(self, msg: str) -> None:
        if self.console:
            self.console.print(f"[bold red]{msg}[/]")
        else:
            print(f"ERROR: {msg}", file=sys.stderr)


def _create_sidecar_facade(workspace: str):
    from omniforge_engine.desktop.sidecar import DesktopSidecarServer
    ws = workspace if Path(workspace).expanduser().is_dir() else str(Path.cwd())
    return DesktopSidecarServer(port=8484, auth_token="cli-local", is_headless=True, workspace_root=ws)


def _cli_tool_schemas() -> List[Dict[str, Any]]:
    return [
        {
            "type": "function",
            "function": {
                "name": "list_files",
                "description": "List files and directories inside the current workspace.",
                "parameters": {"type": "object", "properties": {"max_depth": {"type": "integer"}}, "required": []},
            },
        },
        {
            "type": "function",
            "function": {
                "name": "read_file",
                "description": "Read contents of a workspace file.",
                "parameters": {"type": "object", "properties": {"path": {"type": "string"}}, "required": ["path"]},
            },
        },
        {
            "type": "function",
            "function": {
                "name": "edit_file",
                "description": "Surgically replace exact target text in a file and produce a diff.",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "path": {"type": "string"},
                        "search_text": {"type": "string"},
                        "replace_text": {"type": "string"},
                    },
                    "required": ["path", "search_text", "replace_text"],
                },
            },
        },
        {
            "type": "function",
            "function": {
                "name": "write_to_file",
                "description": "Create or overwrite a file in the workspace.",
                "parameters": {
                    "type": "object",
                    "properties": {"path": {"type": "string"}, "content": {"type": "string"}},
                    "required": ["path", "content"],
                },
            },
        },
        {
            "type": "function",
            "function": {
                "name": "search_files",
                "description": "Search code or text across all workspace files.",
                "parameters": {"type": "object", "properties": {"query": {"type": "string"}}, "required": ["query"]},
            },
        },
        {
            "type": "function",
            "function": {
                "name": "run_terminal",
                "description": "Execute a shell command on the host OS in the active workspace.",
                "parameters": {"type": "object", "properties": {"command": {"type": "string"}}, "required": ["command"]},
            },
        },
        {
            "type": "function",
            "function": {
                "name": "change_directory",
                "description": "Switch the active workspace directory (e.g. Desktop, ../project, /path/to/dir).",
                "parameters": {"type": "object", "properties": {"path": {"type": "string"}}, "required": ["path"]},
            },
        },
        {
            "type": "function",
            "function": {
                "name": "attempt_completion",
                "description": "Finish the task with a concise, accurate summary.",
                "parameters": {"type": "object", "properties": {"summary": {"type": "string"}}, "required": ["summary"]},
            },
        },
    ]


def _resolve_directory_target(current_ws: Path, target: str) -> Path:
    """Resolve cd targets intelligently, including user Desktop/Downloads shorthands."""
    clean = (target or "").strip().strip('"').strip("'")
    if not clean or clean == "~":
        return Path.home().resolve()
    if clean.startswith("~"):
        return Path(clean).expanduser().resolve()
    cand = (current_ws / clean).resolve()
    if cand.is_dir():
        return cand
    # Support jumping directly to Desktop/Downloads/Documents if not present under current_ws
    home_cand = (Path.home() / clean).resolve()
    if home_cand.is_dir():
        return home_cand
    sudo_user = os.environ.get("SUDO_USER", "").strip()
    if sudo_user:
        sudo_cand = (Path(f"/home/{sudo_user}") / clean).resolve()
        if sudo_cand.is_dir():
            return sudo_cand
    if clean.lower() == "desktop" and sys.platform != "win32":
        try:
            r = subprocess.run(["xdg-user-dir", "DESKTOP"], capture_output=True, text=True, timeout=2)
            out = Path(r.stdout.strip())
            if out.is_dir():
                return out.resolve()
        except Exception:
            pass
    return cand


def _cli_chat_turn(
    facade: Any, cfg: Dict[str, Any], messages: List[Dict[str, Any]], use_tools: bool = True
) -> Dict[str, Any]:
    """Perform one LLM turn returning {'content': str, 'tool_calls': list}."""
    provider = str(cfg.get("provider") or "ollama").lower()
    model = _resolve_active_model(cfg, facade)
    ollama_url = str(cfg.get("ollama_url") or "http://127.0.0.1:11434").rstrip("/")
    tools = _cli_tool_schemas() if use_tools else None

    if provider == "ollama":
        if model.startswith("("):
            raise RuntimeError(
                "No local Ollama models found. Start Ollama (`ollama serve`) or pick a provider in `/providers`."
            )
        body_obj: Dict[str, Any] = {"model": model, "messages": messages, "stream": False}
        if tools:
            body_obj["tools"] = tools
        payload = json.dumps(body_obj).encode("utf-8")
        req = urllib.request.Request(
            f"{ollama_url}/api/chat", data=payload, headers={"Content-Type": "application/json"}, method="POST"
        )
        try:
            with urllib.request.urlopen(req, timeout=120) as resp:
                data = json.loads(resp.read().decode("utf-8"))
        except urllib.error.HTTPError:
            # Retry cleanly without tools if a particular local model doesn't support Ollama tool schemas
            body_obj.pop("tools", None)
            req2 = urllib.request.Request(
                f"{ollama_url}/api/chat",
                data=json.dumps(body_obj).encode("utf-8"),
                headers={"Content-Type": "application/json"},
                method="POST",
            )
            with urllib.request.urlopen(req2, timeout=120) as resp:
                data = json.loads(resp.read().decode("utf-8"))
        msg = data.get("message", {}) or {}
        return {
            "content": str(msg.get("content", "")),
            "tool_calls": list(msg.get("tool_calls") or []),
        }

    # Cloud / OpenAI-compatible via facade universal_client
    if getattr(facade, "universal_client", None):
        prov = facade.universal_client.get_provider(provider)
        key = ""
        if getattr(facade, "vault", None):
            try:
                key = facade.vault.select_active_key(provider).api_key_plaintext
            except Exception:
                key = ""
        if prov and prov.config.base_url:
            base = prov.config.base_url.rstrip("/")
            target_model = model if model and model != "default" else (prov.config.default_model or "openai-fast")
            hdrs = {"Content-Type": "application/json"}
            if key:
                hdrs["Authorization"] = f"Bearer {key}"
            body_obj = {"model": target_model, "messages": messages}
            if tools:
                body_obj["tools"] = tools
            req = urllib.request.Request(
                f"{base}/chat/completions", data=json.dumps(body_obj).encode("utf-8"), headers=hdrs, method="POST"
            )
            with urllib.request.urlopen(req, timeout=120) as resp:
                data = json.loads(resp.read().decode("utf-8"))
            choice_msg = (data.get("choices") or [{}])[0].get("message", {}) or {}
            return {
                "content": str(choice_msg.get("content", "") or ""),
                "tool_calls": list(choice_msg.get("tool_calls") or []),
            }
    raise RuntimeError(f"Provider '{provider}' could not be reached. Run `/providers` or `/config`.")


def _extract_all_tool_calls(reply_text: str, native_calls: List[Dict[str, Any]]) -> List[Tuple[str, Dict[str, Any]]]:
    """Unify native JSON tool_calls, <tool_call> tags, and shorthand XML tags from CodingAgentEngine."""
    extracted: List[Tuple[str, Dict[str, Any]]] = []

    for tc in native_calls:
        fn = tc.get("function") or tc
        name = str(fn.get("name") or "").strip()
        raw_args = fn.get("arguments", {})
        if isinstance(raw_args, str):
            try:
                args = json.loads(raw_args or "{}")
            except Exception:
                args = {}
        elif isinstance(raw_args, dict):
            args = raw_args
        else:
            args = {}
        if name:
            extracted.append((name, args))

    if extracted:
        return extracted

    for xml_call in parse_xml_tool_calls(reply_text or ""):
        extracted.append((xml_call["name"], xml_call["arguments"]))

    return extracted


def _execute_cli_tool(
    facade: Any, cfg: Dict[str, Any], printer: OmniPrinter, tname: str, args: Dict[str, Any], step_idx: int
) -> Tuple[str, bool]:
    """Execute one workspace/terminal/directory tool call and return (observation, is_done)."""
    alias = {
        "replace_in_file": "edit_file",
        "execute_command": "run_terminal",
    }.get(tname, tname)

    printer.info(f"[Step {step_idx}] -> {alias} {json.dumps(args)[:120]}")
    ws = Path(str(facade.workspace_root)).resolve()

    if alias == "list_files":
        depth = int(args.get("max_depth", 2) or 2)
        return json.dumps(facade.build_workspace_tree(max_depth=depth), indent=2)[:5000], False

    if alias == "read_file":
        try:
            return facade.read_workspace_file(str(args.get("path", "")))[:10000], False
        except Exception as exc:
            return f"Error reading file: {exc}", False

    if alias == "edit_file":
        try:
            editor = FileEditor(ws)
            res = editor.edit_file(
                str(args.get("path", "")),
                str(args.get("search_text", "")),
                str(args.get("replace_text", "")),
            )
            diff = res.get("diff") or ""
            if diff:
                printer.md(f"```diff\n{diff[:2500]}\n```", title=f"Edited {res['path']}")
            return f"Edited {res['path']} ({res['replacements_count']} replacement(s)).\n{diff[:3000]}", False
        except Exception as exc:
            return f"Error editing file: {exc}", False

    if alias == "write_to_file":
        try:
            facade.write_workspace_file(str(args.get("path", "")), str(args.get("content", "")))
            return f"Successfully wrote {args.get('path')}", False
        except Exception as exc:
            return f"Error writing file: {exc}", False

    if alias == "search_files":
        try:
            searcher = CodeSearcher(ws)
            hits = searcher.search(str(args.get("query", "")), max_results=30)
            return json.dumps(hits, indent=2)[:5000] if hits else "No matches found.", False
        except Exception as exc:
            return f"Search error: {exc}", False

    if alias == "change_directory":
        target = _resolve_directory_target(ws, str(args.get("path", "")))
        if not target.is_dir():
            return f"Directory does not exist: {target}", False
        s = facade.set_workspace_root(str(target))
        cfg["workspace"] = s["root_path"]
        save_cli_config(cfg)
        printer.info(f"Workspace switched to: {s['root_path']}")
        return f"Workspace directory changed to {s['root_path']} ({s['files_count']} files).", False

    if alias == "run_terminal":
        cmd = str(args.get("command", "")).strip()
        if not cmd:
            return "Empty command.", False
        r = facade.exec_native_terminal(cmd, as_root=_is_effective_root(cfg))
        out = (r.get("stdout") or "").rstrip()
        err = (r.get("stderr") or "").rstrip()
        code = r.get("exit_code", 0)
        preview = "\n".join(part for part in (out, f"[stderr]\n{err}" if err else "") if part) or f"(exit {code}, no output)"
        printer.md(f"```\n{preview[:2500]}\n```", title=f"$ {cmd}")
        return f"Executed `{cmd}` (exit {code}). Exact stdout/stderr:\n{preview[:5000]}", False

    if alias == "attempt_completion":
        return str(args.get("summary") or "Completed."), True

    return f"Unknown tool: {tname}", False


def _build_grounded_system_prompt(facade: Any, cfg: Dict[str, Any]) -> str:
    ws = Path(str(facade.workspace_root)).resolve()
    now_str = datetime.now().astimezone().strftime("%Y-%m-%d %H:%M:%S %Z (%A)")
    provider = str(cfg.get("provider") or "ollama")
    active_model = _resolve_active_model(cfg, facade)
    local_tags = _query_ollama_models(str(cfg.get("ollama_url") or "http://127.0.0.1:11434"))
    entries = [n.get("path", "") for n in facade.build_workspace_tree(max_depth=2)[:35]]
    root_flag = "ACTIVE (UID 0 / ROOT)" if _is_effective_root(cfg) else "USER"

    return (
        f"You are OMNIFORGE CLI Agent, a real interactive software engineering and OS automation coder.\n"
        f"Current Local Time: {now_str}\n"
        f"Active Provider: {provider} | Active Model: {active_model}\n"
        f"Detected Ollama Models: {', '.join(local_tags) if local_tags else 'none'}\n"
        f"Active Workspace Directory: {ws}\n"
        f"Privilege Mode: {root_flag} | OS: {sys.platform}\n"
        f"Top Workspace Entries: {', '.join(entries) or '(empty)'}\n\n"
        "STRICT RULES:\n"
        "1. NEVER invent placeholder text like '[insert current time]' or lie about model names — use exact facts above.\n"
        "2. For general Q&A (current time/date, biography, concepts, your active model name), reply DIRECTLY in plain Markdown WITHOUT calling any tools.\n"
        "3. Use tools ONLY when asked to inspect/read/edit/create workspace files, search code, change directory, or execute shell commands.\n"
        "4. After receiving a tool output, base your answer strictly on that observed output.\n"
    )


def run_cli_agentic_task(
    facade: Any,
    cfg: Dict[str, Any],
    printer: OmniPrinter,
    task: str,
    session_history: Optional[List[Dict[str, Any]]] = None,
    max_steps: int = 12,
) -> str:
    sys_prompt = _build_grounded_system_prompt(facade, cfg)
    prior = (session_history or [])[-12:]
    history: List[Dict[str, Any]] = [{"role": "system", "content": sys_prompt}, *prior, {"role": "user", "content": task}]
    last_reply = ""

    for step in range(1, max_steps + 1):
        turn = _cli_chat_turn(facade, cfg, history, use_tools=True)
        reply = turn.get("content", "") or ""
        native_calls = turn.get("tool_calls") or []
        last_reply = reply

        calls = _extract_all_tool_calls(reply, native_calls)
        if not calls:
            if session_history is not None:
                session_history.append({"role": "user", "content": task})
                session_history.append({"role": "assistant", "content": reply})
            return reply

        history.append({"role": "assistant", "content": reply or "(executing tool calls)"})
        observations: List[str] = []
        finished_summary: Optional[str] = None

        for tname, args in calls:
            obs_text, is_done = _execute_cli_tool(facade, cfg, printer, tname, args, step)
            if is_done:
                finished_summary = obs_text
                break
            observations.append(f"Tool `{tname}` output:\n{obs_text}")

        if finished_summary is not None:
            if session_history is not None:
                session_history.append({"role": "user", "content": task})
                session_history.append({"role": "assistant", "content": finished_summary})
            return finished_summary

        history.append({"role": "user", "content": "\n\n".join(observations) + "\nNow answer concisely or invoke next tool."})

    if session_history is not None:
        session_history.append({"role": "user", "content": task})
        session_history.append({"role": "assistant", "content": last_reply})
    return last_reply


def launch_gui(workspace: str) -> int:
    launcher = ROOT_DIR / "apps" / "desktop" / "desktop_launcher.py"
    if not launcher.exists():
        print(f"Desktop launcher not found at {launcher}", file=sys.stderr)
        return 1
    cmd = [sys.executable, str(launcher), "--workspace", str(Path(workspace).resolve())]
    return subprocess.call(cmd)


def _setup_readline_and_history(hist_path: Path) -> None:
    if not HAS_READLINE or readline is None:
        return
    try:
        if hist_path.is_file():
            readline.read_history_file(str(hist_path))
        readline.set_history_length(1000)

        def _completer(text: str, state: int) -> Optional[str]:
            if text.startswith("/"):
                matches = [c + " " for c in SLASH_COMMANDS if c.startswith(text)]
            else:
                base = Path(text).expanduser()
                parent = base.parent if str(base.parent) != "." else Path.cwd()
                prefix = base.name
                matches = []
                if parent.is_dir():
                    for item in parent.iterdir():
                        if item.name.startswith(prefix):
                            suffix = "/" if item.is_dir() else ""
                            matches.append(str((base.parent / item.name) if "/" in text else item.name) + suffix)
            return matches[state] if state < len(matches) else None

        readline.set_completer_delims(" \t\n;")
        readline.set_completer(_completer)
        readline.parse_and_bind("tab: complete")
    except Exception:
        pass


def _print_help(printer: OmniPrinter) -> None:
    printer.md(
        "- `/` or `/help` — Show all OMNIFORGE interactive commands\n"
        "- `cd <dir>` or `/cd <dir>` — Change active coding folder (supports `~`, `Desktop`, relative paths)\n"
        "- `pwd` / `ls` — Show current folder or list files directly\n"
        "- `/read <file>` — View file contents\n"
        "- `/search <query>` — Search across workspace source code\n"
        "- `/model [name]` — List available Ollama/Cloud models or switch active model\n"
        "- `/swarm <task>` — Run Parallel Hybrid Agent Swarm (Architect + Coder + Security + Verifier)\n"
        "- `/workspace [dir]` — Open folder picker or attach workspace path\n"
        "- `/scan [target]` — Run real SAST/Web/Network security scan\n"
        "- `/publish <repo_url>` — Commit & push workspace to GitHub\n"
        "- `/providers` — List 24 providers & test Vault API keys\n"
        "- `/config [key=val]` — Set `theme`, `provider`, `model`, `ollama_url`, `root_enabled`, `api_key=PROVIDER:SECRET`\n"
        "- `/theme <cyan|emerald|amber|crimson|violet>` — Switch CLI color theme\n"
        "- `/root <on|off>` — Toggle root execution mode\n"
        "- `!<shell_cmd>` — Execute raw shell command directly\n"
        "- `/gui` — Open OMNIFORGE Desktop Studio GUI | `/clear` — Clear screen | `/exit` — Quit",
        title="OMNIFORGE Slash Commands",
    )


def interactive_repl(cfg: Dict[str, Any]) -> int:
    printer = OmniPrinter(cfg.get("theme", "cyan"))
    facade = _create_sidecar_facade(cfg.get("workspace") or str(Path.cwd()))
    printer.banner(cfg, facade)

    hist_path = _resolve_omniforge_home() / "cli_history.txt"
    hist_path.parent.mkdir(parents=True, exist_ok=True)
    session_history: List[Dict[str, Any]] = []

    if HAS_PT:
        pt_session = PromptSession(
            history=FileHistory(str(hist_path)),
            completer=WordCompleter(SLASH_COMMANDS, ignore_case=True),
        )
    else:
        pt_session = None
        _setup_readline_and_history(hist_path)

    try:
        while True:
            ws_name = Path(str(facade.workspace_root)).name or str(facade.workspace_root)
            prompt_str = f"omniforge ({ws_name})> "
            try:
                raw = pt_session.prompt(prompt_str) if pt_session else input(prompt_str)
            except (EOFError, KeyboardInterrupt):
                print()
                return 0
            line = raw.strip()
            if not line:
                continue

            if HAS_READLINE and readline is not None and not pt_session:
                try:
                    readline.write_history_file(str(hist_path))
                except Exception:
                    pass

            if line in ("/exit", "/quit", "exit", "quit"):
                return 0
            if line in ("/", "/help", "?"):
                _print_help(printer)
                continue
            if line in ("/clear", "clear"):
                os.system("cls" if sys.platform == "win32" else "clear")
                printer.banner(cfg, facade)
                continue
            if line in ("/pwd", "pwd"):
                print(facade.workspace_root)
                continue
            if line in ("/ls", "ls", "ll"):
                items = facade.build_workspace_tree(max_depth=2)
                for it in items[:60]:
                    print(f"{'[DIR]' if it['type'] == 'directory' else '[FILE]'} {it['path']}")
                continue

            if line == "/cd" or line.startswith("/cd ") or line == "cd" or line.startswith("cd "):
                arg = line.split(maxsplit=1)[1].strip() if " " in line else "~"
                target = _resolve_directory_target(Path(str(facade.workspace_root)), arg)
                if not target.is_dir():
                    printer.error(f"Directory not found: {target}")
                else:
                    s = facade.set_workspace_root(str(target))
                    cfg["workspace"] = s["root_path"]
                    save_cli_config(cfg)
                    printer.info(f"Workspace switched to: {s['root_path']} ({s['files_count']} files)")
                continue

            if line.startswith("/theme"):
                val = line.split(maxsplit=1)[1].strip().lower() if " " in line else ""
                if val in THEME_COLORS:
                    cfg["theme"] = val
                    save_cli_config(cfg)
                    printer.set_theme(val)
                    printer.info(f"Theme updated to '{val}'.")
                else:
                    printer.info(f"Available themes: {', '.join(THEME_COLORS.keys())}")
                continue

            if line.startswith("/root"):
                arg = line.split(maxsplit=1)[1].strip().lower() if " " in line else ""
                cfg["root_enabled"] = arg in ("on", "true", "1", "yes")
                save_cli_config(cfg)
                printer.info(f"Root mode set to: {'GRANTED' if _is_effective_root(cfg) else 'USER'}")
                continue

            if line.startswith("/model"):
                arg = line.split(maxsplit=1)[1].strip() if " " in line else ""
                ollama_url = str(cfg.get("ollama_url") or "http://127.0.0.1:11434")
                tags = _query_ollama_models(ollama_url)
                if not arg:
                    current = _resolve_active_model(cfg, facade)
                    printer.md(
                        f"**Active Provider:** `{cfg.get('provider')}` | **Active Model:** `{current}`\n"
                        f"**Detected Ollama Models ({len(tags)}):** " + (", ".join(f"`{t}`" for t in tags) or "_none_"),
                        title="Model Selector (`/model <name>` to switch)",
                    )
                else:
                    if "/" in arg and arg.split("/", 1)[0] != "ollama":
                        p_id, m_name = arg.split("/", 1)
                        cfg["provider"] = p_id.strip()
                        cfg["model"] = m_name.strip()
                    else:
                        cfg["model"] = arg.replace("ollama/", "", 1)
                        if cfg["model"] in tags:
                            cfg["provider"] = "ollama"
                    save_cli_config(cfg)
                    printer.info(f"Switched model -> {cfg['provider']}::{cfg['model']}")
                continue

            if line.startswith("/workspace"):
                target = line.split(maxsplit=1)[1].strip() if " " in line else ""
                if not target:
                    res = facade.browse_workspace_folder()
                    target = res.get("path") or ""
                if target:
                    try:
                        resolved = _resolve_directory_target(Path(str(facade.workspace_root)), target)
                        s = facade.set_workspace_root(str(resolved))
                        cfg["workspace"] = s["root_path"]
                        save_cli_config(cfg)
                        printer.info(f"Workspace switched to: {s['root_path']} ({s['files_count']} files)")
                    except Exception as exc:
                        printer.error(str(exc))
                continue

            if line.startswith("/read "):
                fp = line[6:].strip()
                try:
                    print(facade.read_workspace_file(fp)[:8000])
                except Exception as exc:
                    printer.error(str(exc))
                continue

            if line.startswith("/search "):
                q = line[8:].strip()
                try:
                    hits = CodeSearcher(Path(str(facade.workspace_root))).search(q, max_results=30)
                    if not hits:
                        printer.info(f"No matches found for '{q}'.")
                    else:
                        for h in hits:
                            print(f"{h['file']}:{h['line']}: {h['text']}")
                except Exception as exc:
                    printer.error(str(exc))
                continue

            if line.startswith("/swarm "):
                swarm_task = line[7:].strip()
                try:
                    out_ev = asyncio.run(
                        facade.run_swarm_task_sync(swarm_task)
                    ) if hasattr(facade, "run_swarm_task_sync") else None
                    if out_ev is not None:
                        printer.md(json.dumps(out_ev, indent=2), title="Hybrid Agent Swarm")
                    else:
                        printer.md(run_cli_agentic_task(facade, cfg, printer, f"[SWARM TASK] {swarm_task}", session_history), title="OMNIFORGE Swarm")
                except Exception as exc:
                    printer.error(str(exc))
                continue

            if line.startswith("/scan"):
                tgt = line.split(maxsplit=1)[1].strip() if " " in line else str(facade.workspace_root)
                res = facade.scan_security_target(tgt, scan_type="auto", as_root=_is_effective_root(cfg))
                printer.md(
                    f"**Target:** `{res['target']}` | **Scanners:** `{', '.join(res['scanner_used'])}` | **Findings:** `{len(res['findings'])}`\n\n```\n{res['raw_output']}\n```",
                    title="Security Scan Result",
                )
                continue

            if line.startswith("/publish"):
                repo = line.split(maxsplit=1)[1].strip() if " " in line else ""
                token = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN") or ""
                if not token:
                    try:
                        import getpass
                        token = getpass.getpass("GitHub PAT (leave blank to use local git credentials): ")
                    except Exception:
                        token = ""
                res = facade.publish_workspace_to_github(repo_url=repo, token=token, username=str(cfg.get("github_username") or ""))
                if res.get("success"):
                    printer.info(f"Published cleanly to {res.get('repo_url')} ({res.get('branch')})")
                else:
                    printer.error(str(res.get("error") or "Publish failed"))
                continue

            if line == "/providers":
                provs = facade.list_providers_payload()
                if HAS_RICH:
                    tbl = Table(title="OMNIFORGE Configured Providers")
                    tbl.add_column("ID")
                    tbl.add_column("Name")
                    tbl.add_column("Key")
                    tbl.add_column("Default Model")
                    for p in provs:
                        tbl.add_row(p["id"], p["name"], "YES" if p["has_key"] else ("LOCAL" if p["is_local"] else "NO"), str(p.get("default_model") or ""))
                    printer.console.print(tbl)
                else:
                    print(json.dumps(provs, indent=2))
                continue

            if line.startswith("/config"):
                parts = line.split(maxsplit=1)
                if len(parts) == 2 and "=" in parts[1]:
                    k, v = parts[1].split("=", 1)
                    k = k.strip()
                    v = v.strip()
                    if k == "api_key" and ":" in v:
                        prov_id, secret = v.split(":", 1)
                        facade.register_vault_key(prov_id.strip(), secret.strip(), label="CLI Key")
                        printer.info(f"Saved encrypted API key for provider '{prov_id.strip()}'.")
                    else:
                        cfg[k] = (v.lower() in ("true", "1", "on")) if k == "root_enabled" else v
                        save_cli_config(cfg)
                        if k == "theme":
                            printer.set_theme(v)
                        printer.info(f"Updated config '{k}'.")
                else:
                    print(json.dumps(cfg, indent=2))
                continue

            if line == "/gui":
                launch_gui(str(facade.workspace_root))
                continue

            if line.startswith("!"):
                r = facade.exec_native_terminal(line[1:].strip(), as_root=_is_effective_root(cfg))
                print(r.get("stdout", ""), r.get("stderr", ""))
                continue

            task = line[7:].strip() if line.startswith("/agent ") else line
            try:
                out = run_cli_agentic_task(facade, cfg, printer, task, session_history=session_history)
                printer.md(out, title=f"OMNIFORGE ({_resolve_active_model(cfg, facade)})")
            except Exception as exc:
                printer.error(str(exc))
    finally:
        if HAS_READLINE and readline is not None and not pt_session:
            try:
                readline.write_history_file(str(hist_path))
            except Exception:
                pass
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(prog="omniforge", description="OMNIFORGE CLI & Autonomous Coding Studio")
    parser.add_argument("--version", action="version", version="OMNIFORGE Studio 1.0.1")
    parser.add_argument("--workspace", "-w", default=None, help="Workspace directory")
    parser.add_argument("--theme", choices=list(THEME_COLORS.keys()), default=None, help="CLI color theme")
    parser.add_argument("--provider", default=None, help="AI provider override (e.g. ollama, openai, gemini)")
    parser.add_argument("--model", default=None, help="Model override (e.g. coder:3b-fast-gpu)")
    sub = parser.add_subparsers(dest="cmd")

    sub.add_parser("gui", help="Launch OMNIFORGE Desktop Studio GUI")
    sub.add_parser("studio", help="Launch OMNIFORGE Desktop Studio GUI")

    p_chat = sub.add_parser("chat", help="Send a prompt or start autonomous coding agent")
    p_chat.add_argument("prompt", nargs="*", help="Prompt text")

    p_scan = sub.add_parser("scan", help="Run real security scan on folder, URL, or host")
    p_scan.add_argument("target", nargs="?", default=".")
    p_scan.add_argument("--type", default="auto", choices=["auto", "code", "web", "network"])

    p_pub = sub.add_parser("publish", help="Commit and push active workspace to GitHub")
    p_pub.add_argument("--repo", required=True, help="GitHub repository HTTPS URL")
    p_pub.add_argument("--branch", default="main")
    p_pub.add_argument("--message", default="Publish via OMNIFORGE CLI")
    p_pub.add_argument("--token", default="")
    p_pub.add_argument("--username", default="")

    p_cfg = sub.add_parser("config", help="Customize OMNIFORGE CLI & provider settings")
    p_cfg.add_argument("--theme", choices=list(THEME_COLORS.keys()))
    p_cfg.add_argument("--provider")
    p_cfg.add_argument("--model")
    p_cfg.add_argument("--ollama-url")
    p_cfg.add_argument("--api-key", help="Save API key as PROVIDER:KEY into Vault")
    p_cfg.add_argument("--root", choices=["on", "off"])
    p_cfg.add_argument("--show", action="store_true")

    p_bridge = sub.add_parser("bridge", help="Manage always-active OS/Root Terminal Bridge")
    p_bridge.add_argument("action", nargs="?", default="status", choices=["status", "install", "run"])

    args = parser.parse_args()
    cfg = load_cli_config()
    if args.workspace:
        cfg["workspace"] = str(Path(args.workspace).expanduser().resolve())
        save_cli_config(cfg)
    if args.theme:
        cfg["theme"] = args.theme
        save_cli_config(cfg)
    if getattr(args, "provider", None):
        cfg["provider"] = args.provider
        save_cli_config(cfg)
    if getattr(args, "model", None):
        cfg["model"] = args.model
        save_cli_config(cfg)

    printer = OmniPrinter(cfg.get("theme", "cyan"))

    if args.cmd in ("gui", "studio"):
        return launch_gui(cfg.get("workspace") or ".")

    if args.cmd == "config":
        changed = False
        for attr, key in [("theme", "theme"), ("provider", "provider"), ("model", "model"), ("ollama_url", "ollama_url")]:
            val = getattr(args, attr, None)
            if val is not None:
                cfg[key] = val
                changed = True
        if args.root:
            cfg["root_enabled"] = args.root == "on"
            changed = True
        if args.api_key and ":" in args.api_key:
            p_id, sec = args.api_key.split(":", 1)
            facade = _create_sidecar_facade(cfg.get("workspace") or ".")
            facade.register_vault_key(p_id.strip(), sec.strip(), label="CLI Key")
            printer.info(f"Stored encrypted API key for '{p_id.strip()}' in Vault.")
        if changed:
            save_cli_config(cfg)
        print(json.dumps(cfg, indent=2))
        return 0

    if args.cmd == "bridge":
        installer = ROOT_DIR / "scripts" / "install_bridge_service.py"
        bridge = ROOT_DIR / "scripts" / "omniforge_terminal_bridge.py"
        if args.action == "install":
            return subprocess.call([sys.executable, str(installer), "--port", "8765"])
        if args.action == "run":
            return subprocess.call([sys.executable, str(bridge), "--port", "8765"])
        import socket
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
            s.settimeout(0.5)
            up = s.connect_ex(("127.0.0.1", 8765)) == 0
        printer.info(f"OS Bridge (ws://127.0.0.1:8765): {'ACTIVE' if up else 'OFFLINE'}")
        return 0 if up else 1

    facade = _create_sidecar_facade(cfg.get("workspace") or ".")

    if args.cmd == "scan":
        res = facade.scan_security_target(args.target, scan_type=args.type, as_root=_is_effective_root(cfg))
        printer.md(
            f"**Target:** `{res['target']}` | **Scanners:** `{', '.join(res['scanner_used'])}` | **Findings:** `{len(res['findings'])}`\n\n```\n{res['raw_output']}\n```",
            title="OMNIFORGE Security Scan",
        )
        return 0

    if args.cmd == "publish":
        res = facade.publish_workspace_to_github(
            repo_url=args.repo,
            branch=args.branch,
            commit_message=args.message,
            token=args.token or os.environ.get("GITHUB_TOKEN", ""),
            username=args.username or str(cfg.get("github_username") or ""),
        )
        if res.get("success"):
            printer.info(f"Published to {res['repo_url']} ({res['branch']})")
            return 0
        printer.error(str(res.get("error") or "Publish failed"))
        return 1

    if args.cmd == "chat":
        prompt_text = " ".join(args.prompt).strip()
        if prompt_text:
            out = run_cli_agentic_task(facade, cfg, printer, prompt_text)
            printer.md(out, title=f"OMNIFORGE ({_resolve_active_model(cfg, facade)})")
            return 0

    return interactive_repl(cfg)


if __name__ == "__main__":
    raise SystemExit(main())
