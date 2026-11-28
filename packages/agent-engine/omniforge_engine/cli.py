#!/usr/bin/env python3
"""
OMNIFORGE Native OS CLI & Customizable Interactive Agentic Shell
Supports autonomous multi-file workspace editing, terminal execution,
security scanning, GitHub publishing, hybrid swarm orchestration,
and full visual/provider customization from Linux, macOS, and Windows terminals.
"""

from __future__ import annotations

import argparse
import asyncio
import json
import os
import re
import subprocess
import sys
import urllib.request
from pathlib import Path
from typing import Any, Dict, List, Optional

ROOT_DIR = Path(__file__).resolve().parent.parent.parent.parent
# Prevent omniforge_engine/platform from shadowing Python stdlib 'platform'
_self_dir = os.path.abspath(str(Path(__file__).resolve().parent))
sys.path[:] = [p for p in sys.path if os.path.abspath(p or ".") != _self_dir]
for _pkg in ("agent-engine", "ai-engine", "connectors", "plugins", "core-engine", "shared"):
    _p = ROOT_DIR / "packages" / _pkg
    if _p.exists() and str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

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
    from prompt_toolkit.history import FileHistory
    HAS_PT = True
except ImportError:
    HAS_PT = False

CONFIG_PATH = Path.home() / ".omniforge" / "config.json"
DEFAULT_CONFIG: Dict[str, Any] = {
    "theme": "cyan",
    "provider": "ollama",
    "model": "",
    "ollama_url": "http://127.0.0.1:11434",
    "workspace": str(Path.cwd()),
    "root_enabled": False,
    "github_username": "",
}
THEME_COLORS = {
    "cyan": "bright_cyan",
    "emerald": "bright_green",
    "amber": "bright_yellow",
    "crimson": "bright_red",
    "violet": "bright_magenta",
}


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
    return cfg


def save_cli_config(cfg: Dict[str, Any]) -> None:
    CONFIG_PATH.parent.mkdir(parents=True, exist_ok=True)
    CONFIG_PATH.write_text(json.dumps(cfg, indent=2), encoding="utf-8")


class OmniPrinter:
    def __init__(self, theme: str = "cyan") -> None:
        self.theme = theme if theme in THEME_COLORS else "cyan"
        self.color = THEME_COLORS[self.theme]
        self.console = Console() if HAS_RICH else None

    def set_theme(self, theme: str) -> None:
        if theme in THEME_COLORS:
            self.theme = theme
            self.color = THEME_COLORS[theme]

    def banner(self, cfg: Dict[str, Any]) -> None:
        title = "OMNIFORGE CLI v1.0.1 // Autonomous Engineering & Security Workbench"
        body = (
            f"Workspace : {cfg.get('workspace')}\n"
            f"Provider  : {cfg.get('provider')} ({cfg.get('model') or 'auto-detect'})\n"
            f"Theme     : {self.theme} | Root Mode: {'GRANTED' if cfg.get('root_enabled') else 'USER'}\n"
            "Commands  : /help  /workspace  /agent  /scan  /publish  /providers  /config  /gui"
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
    return DesktopSidecarServer(port=8484, auth_token="cli-local", is_headless=True, workspace_root=workspace)


def _query_ollama_models(ollama_url: str) -> List[str]:
    try:
        with urllib.request.urlopen(f"{ollama_url.rstrip('/')}/api/tags", timeout=3) as resp:
            data = json.loads(resp.read().decode("utf-8"))
            return [m.get("name", "") for m in data.get("models", []) if m.get("name")]
    except Exception:
        return []


def _cli_chat_turn(facade, cfg: Dict[str, Any], messages: List[Dict[str, str]]) -> str:
    provider = str(cfg.get("provider") or "ollama").lower()
    model = str(cfg.get("model") or "").strip()
    ollama_url = str(cfg.get("ollama_url") or "http://127.0.0.1:11434").rstrip("/")

    if provider == "ollama":
        if not model:
            tags = _query_ollama_models(ollama_url)
            if not tags:
                raise RuntimeError("No local Ollama models found. Start Ollama (`ollama serve`) or select a cloud provider in `omniforge config`.")
            model = next((m for m in tags if "coder" in m.lower()), tags[0])
            cfg["model"] = model
        payload = json.dumps({"model": model, "messages": messages, "stream": False}).encode("utf-8")
        req = urllib.request.Request(f"{ollama_url}/api/chat", data=payload, headers={"Content-Type": "application/json"}, method="POST")
        with urllib.request.urlopen(req, timeout=120) as resp:
            data = json.loads(resp.read().decode("utf-8"))
            return str(data.get("message", {}).get("content", ""))

    # Cloud / OpenAI-compatible via facade universal_client
    if facade.universal_client:
        prov = facade.universal_client.get_provider(provider)
        key = ""
        if facade.vault:
            try:
                key = facade.vault.select_active_key(provider).api_key_plaintext
            except Exception:
                key = ""
        if prov and prov.config.base_url:
            base = prov.config.base_url.rstrip("/")
            target_model = model or prov.config.default_model or "openai-fast"
            hdrs = {"Content-Type": "application/json"}
            if key:
                hdrs["Authorization"] = f"Bearer {key}"
            body = json.dumps({"model": target_model, "messages": messages}).encode("utf-8")
            req = urllib.request.Request(f"{base}/chat/completions", data=body, headers=hdrs, method="POST")
            with urllib.request.urlopen(req, timeout=120) as resp:
                data = json.loads(resp.read().decode("utf-8"))
                return str(data.get("choices", [{}])[0].get("message", {}).get("content", ""))
    raise RuntimeError(f"Provider '{provider}' could not be reached. Check configuration via `omniforge config`.")


def run_cli_agentic_task(facade, cfg: Dict[str, Any], printer: OmniPrinter, task: str, max_steps: int = 8) -> str:
    ws = str(facade.workspace_root)
    files_sample = [n.get("path", "") for n in facade.build_workspace_tree(max_depth=2)[:30]]
    sys_prompt = (
        f"You are OMNIFORGE CLI Agent working in '{ws}'.\n"
        f"Top workspace entries: {', '.join(files_sample) or '(empty)'}\n"
        "Tools available using XML tags:\n"
        '<tool_call><name>list_files</name><arguments>{}</arguments></tool_call>\n'
        '<tool_call><name>read_file</name><arguments>{"path":"file.py"}</arguments></tool_call>\n'
        '<tool_call><name>write_to_file</name><arguments>{"path":"file.py","content":"..."}</arguments></tool_call>\n'
        '<tool_call><name>run_terminal</name><arguments>{"command":"pytest -q"}</arguments></tool_call>\n'
        '<tool_call><name>attempt_completion</name><arguments>{"summary":"Done"}</arguments></tool_call>\n'
        "For normal questions respond in clean Markdown without tools."
    )
    history: List[Dict[str, str]] = [{"role": "system", "content": sys_prompt}, {"role": "user", "content": task}]
    last_reply = ""
    for step in range(max_steps):
        reply = _cli_chat_turn(facade, cfg, history)
        last_reply = reply
        history.append({"role": "assistant", "content": reply})
        stripped = re.sub(r"```[\s\S]*?```", "", reply)
        calls = list(re.finditer(r"<tool_call>\s*<name>([^<]+)</name>\s*<arguments>([\s\S]*?)</arguments>\s*</tool_call>", stripped, re.I))
        if not calls:
            return reply
        obs: List[str] = []
        done = False
        for m in calls:
            tname = m.group(1).strip()
            try:
                args = json.loads(m.group(2).strip() or "{}")
            except Exception:
                args = {}
            printer.info(f"[Tool Step {step+1}] -> {tname}")
            if tname == "list_files":
                res = json.dumps(facade.build_workspace_tree(max_depth=2), indent=2)[:4000]
            elif tname == "read_file":
                try:
                    res = facade.read_workspace_file(str(args.get("path", "")))[:8000]
                except Exception as exc:
                    res = f"Error: {exc}"
            elif tname == "write_to_file":
                try:
                    facade.write_workspace_file(str(args.get("path", "")), str(args.get("content", "")))
                    res = f"Written to {args.get('path')}"
                except Exception as exc:
                    res = f"Error: {exc}"
            elif tname == "run_terminal":
                r = facade.exec_native_terminal(str(args.get("command", "")), as_root=bool(cfg.get("root_enabled")))
                res = (r.get("stdout") or "") + (f"\n[stderr] {r.get('stderr')}" if r.get("stderr") else "")
            elif tname == "attempt_completion":
                done = True
                return str(args.get("summary") or reply)
            else:
                res = f"Unknown tool: {tname}"
            obs.append(f"Tool `{tname}` result:\n{res}")
        if done:
            break
        history.append({"role": "user", "content": "\n\n".join(obs) + "\nContinue or call attempt_completion."})
    return last_reply


def launch_gui(workspace: str) -> int:
    launcher = ROOT_DIR / "apps" / "desktop" / "desktop_launcher.py"
    if not launcher.exists():
        print(f"Desktop launcher not found at {launcher}", file=sys.stderr)
        return 1
    cmd = [sys.executable, str(launcher), "--workspace", str(Path(workspace).resolve())]
    return subprocess.call(cmd)


def interactive_repl(cfg: Dict[str, Any]) -> int:
    printer = OmniPrinter(cfg.get("theme", "cyan"))
    facade = _create_sidecar_facade(cfg.get("workspace") or str(Path.cwd()))
    printer.banner(cfg)
    hist_path = Path.home() / ".omniforge" / "cli_history.txt"
    hist_path.parent.mkdir(parents=True, exist_ok=True)
    session = PromptSession(history=FileHistory(str(hist_path))) if HAS_PT else None

    while True:
        ws_name = Path(str(facade.workspace_root)).name or str(facade.workspace_root)
        prompt_str = f"omniforge ({ws_name})> "
        try:
            raw = session.prompt(prompt_str) if session else input(prompt_str)
        except (EOFError, KeyboardInterrupt):
            print()
            return 0
        line = raw.strip()
        if not line:
            continue

        if line in ("/exit", "/quit", "exit", "quit"):
            return 0
        if line == "/help":
            printer.md(
                "- `/workspace <dir>` — Switch active coding folder\n"
                "- `/ls` — List files in active folder\n"
                "- `/read <file>` — Read workspace file\n"
                "- `/agent <task>` — Autonomous workspace coding & terminal execution\n"
                "- `/scan [target]` — Run real SAST/Web/Network security scan\n"
                "- `/publish <repo_url>` — Commit & push workspace to GitHub\n"
                "- `/providers` — List providers & test configured keys\n"
                "- `/config [key=val]` — Customize `theme`, `provider`, `model`, `ollama_url`, `root_enabled`\n"
                "- `/theme <cyan|emerald|amber|crimson|violet>` — Switch CLI color theme\n"
                "- `/root <on|off>` — Toggle root execution authorization\n"
                "- `/gui` — Open OMNIFORGE Desktop GUI\n"
                "- Any plain text message chats with your active model."
            )
            continue
        if line == "/clear":
            os.system("cls" if sys.platform == "win32" else "clear")
            printer.banner(cfg)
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
            printer.info(f"Root mode set to: {'GRANTED' if cfg['root_enabled'] else 'USER'}")
            continue
        if line.startswith("/workspace"):
            target = line.split(maxsplit=1)[1].strip() if " " in line else ""
            if not target:
                res = facade.browse_workspace_folder()
                target = res.get("path") or ""
            if target:
                try:
                    s = facade.set_workspace_root(target)
                    cfg["workspace"] = s["root_path"]
                    save_cli_config(cfg)
                    printer.info(f"Workspace switched to: {s['root_path']} ({s['files_count']} files)")
                except Exception as exc:
                    printer.error(str(exc))
            continue
        if line == "/ls":
            items = facade.build_workspace_tree(max_depth=2)
            for it in items[:50]:
                print(f"{'[DIR]' if it['type'] == 'directory' else '[FILE]'} {it['path']}")
            continue
        if line.startswith("/read "):
            fp = line[6:].strip()
            try:
                print(facade.read_workspace_file(fp)[:8000])
            except Exception as exc:
                printer.error(str(exc))
            continue
        if line.startswith("/scan"):
            tgt = line.split(maxsplit=1)[1].strip() if " " in line else str(facade.workspace_root)
            res = facade.scan_security_target(tgt, scan_type="auto", as_root=bool(cfg.get("root_enabled")))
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
            r = facade.exec_native_terminal(line[1:].strip(), as_root=bool(cfg.get("root_enabled")))
            print(r.get("stdout", ""), r.get("stderr", ""))
            continue

        task = line[7:].strip() if line.startswith("/agent ") else line
        try:
            out = run_cli_agentic_task(facade, cfg, printer, task)
            printer.md(out, title="OMNIFORGE")
        except Exception as exc:
            printer.error(str(exc))
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(prog="omniforge", description="OMNIFORGE CLI & Autonomous Coding Studio")
    parser.add_argument("--version", action="version", version="OMNIFORGE Studio 1.0.1")
    parser.add_argument("--workspace", "-w", default=None, help="Workspace directory")
    parser.add_argument("--theme", choices=list(THEME_COLORS.keys()), default=None, help="CLI color theme")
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
        res = facade.scan_security_target(args.target, scan_type=args.type, as_root=bool(cfg.get("root_enabled")))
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
            printer.md(out, title="OMNIFORGE")
            return 0

    return interactive_repl(cfg)


if __name__ == "__main__":
    raise SystemExit(main())
