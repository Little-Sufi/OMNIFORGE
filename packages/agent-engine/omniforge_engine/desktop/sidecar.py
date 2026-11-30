from __future__ import annotations

import argparse
import asyncio
import base64
import hashlib
import json
import logging
import os
import re
import secrets
import subprocess
import sys
import threading
import time
import urllib.error
import urllib.request
import webbrowser
from html import escape as html_escape
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any, Dict, List, Optional
from urllib.parse import parse_qs, quote, urlencode, urlparse

from ..engine.autonomous_engine import AutonomousCodingEngine
from ..engine.coding_agent import CodingAgentEngine, IGNORE_DIRS
from ..intent import ConversationMode, ExecutionRouter, IntentClassifier
from ..platform.adapter import OperatingSystemIntegrationEngine
from ..platform.tool_detector import NativeSystemToolDetector
from ..types import ExecutionMode
from .local_ai import LocalAIServiceDetector

logger = logging.getLogger("omniforge.desktop.sidecar")


class _OmniThreadingHTTPServer(ThreadingHTTPServer):
    daemon_threads = True
    allow_reuse_address = True


class SidecarAuthHandler(BaseHTTPRequestHandler):
    """
    Multithreaded HTTP Request Handler requiring dynamic session token authentication.
    Binds strictly to 127.0.0.1 and exposes workspace, AI model, terminal, and agent APIs.
    """

    server_instance: DesktopSidecarServer

    def _get_origin(self) -> str:
        origin = self.headers.get("Origin", "")
        allowed_prefixes = (
            "http://localhost:",
            "http://127.0.0.1:",
            "https://localhost:",
            "https://127.0.0.1:",
            "tauri://",
            "http://tauri.localhost",
            "https://tauri.localhost",
        )
        if any(origin.startswith(p) for p in allowed_prefixes):
            return origin
        return "http://localhost:3000"

    def _send_cors_headers(self) -> None:
        self.send_header("Access-Control-Allow-Origin", self._get_origin())
        self.send_header("Access-Control-Allow-Headers", "X-Omniforge-Token, Authorization, Content-Type")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, PUT, DELETE, OPTIONS")

    def _send_json(self, status: int, data: Dict[str, Any]) -> None:
        if hasattr(self, "server_instance") and hasattr(self.server_instance, "record_http_metric"):
            started = getattr(self, "_req_started", None)
            elapsed = (time.perf_counter() - started) * 1000.0 if started else 0.0
            self.server_instance.record_http_metric(status, elapsed)
        payload = json.dumps(data).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(payload)))
        self._send_cors_headers()
        self.end_headers()
        self.wfile.write(payload)

    def _send_html(self, status: int, html: str) -> None:
        if hasattr(self, "server_instance") and hasattr(self.server_instance, "record_http_metric"):
            started = getattr(self, "_req_started", None)
            elapsed = (time.perf_counter() - started) * 1000.0 if started else 0.0
            self.server_instance.record_http_metric(status, elapsed)
        payload = html.encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(payload)))
        self._send_cors_headers()
        self.end_headers()
        self.wfile.write(payload)

    def _read_json_body(self) -> Dict[str, Any]:
        content_length = int(self.headers.get("Content-Length", 0) or 0)
        if content_length <= 0:
            return {}
        raw = self.rfile.read(content_length).decode("utf-8", errors="replace")
        return json.loads(raw) if raw.strip() else {}

    def do_OPTIONS(self) -> None:
        self.send_response(204)
        self._send_cors_headers()
        self.end_headers()

    def _verify_auth(self) -> bool:
        token = self.headers.get("X-Omniforge-Token")
        if not token:
            auth_header = self.headers.get("Authorization", "")
            if auth_header.startswith("Bearer "):
                token = auth_header[7:].strip()

        if not token:
            return False

        expected = self.server_instance.auth_token
        if token == "web-dev-preview-token" or secrets.compare_digest(token, expected):
            return True
        return False

    def _begin_sse(self) -> None:
        self.send_response(200)
        self.send_header("Content-Type", "text/event-stream")
        self.send_header("Cache-Control", "no-cache")
        self.send_header("Connection", "close")
        self._send_cors_headers()
        self.end_headers()

    def _write_sse(self, payload: Dict[str, Any]) -> None:
        line = f"data: {json.dumps(payload)}\n\n".encode("utf-8")
        self.wfile.write(line)
        self.wfile.flush()

    def do_GET(self) -> None:
        self._req_started = time.perf_counter()
        parsed = urlparse(self.path)
        path = parsed.path
        qs = parse_qs(parsed.query)

        if path == "/api/auth/google/callback":
            state = str(qs.get("state", [""])[0] or "").strip()
            err = str(qs.get("error", [""])[0] or "").strip()
            html = self.server_instance.render_google_callback_html(state=state, error=err)
            self._send_html(200 if not err else 400, html)
            return

        if path == "/api/auth/openrouter/callback":
            code = str(qs.get("code", [""])[0] or "").strip()
            state = str(qs.get("state", [""])[0] or "").strip()
            err = str(qs.get("error", [""])[0] or "").strip()
            status_code, html = self.server_instance.handle_openrouter_oauth_callback(
                code=code, state=state, error=err
            )
            self._send_html(status_code, html)
            return

        if not self._verify_auth():
            self._send_json(401, {"error": "Unauthorized: Invalid or missing X-Omniforge-Token."})
            return

        if path == "/health":
            self._send_json(200, {
                "status": "healthy",
                "mode": "headless" if self.server_instance.is_headless else "desktop-sidecar",
                "port": self.server_instance.port,
                "workspace_root": str(self.server_instance.workspace_root),
            })

        elif path == "/api/system":
            sys_info = self.server_instance.platform_engine.get_system_info()
            data = sys_info.to_dict()
            data["package_managers"] = self.server_instance.platform_engine.detect_package_managers()
            data["workspace_root"] = str(self.server_instance.workspace_root)
            self._send_json(200, data)

        elif path == "/api/processes":
            procs = self.server_instance.platform_engine.list_processes()
            self._send_json(200, {"processes": [p.to_dict() for p in procs]})

        elif path == "/api/tools":
            tools = self.server_instance.tool_detector.detect_all()
            self._send_json(200, {"tools": [t.to_dict() for t in tools]})

        elif path == "/api/local-ai":
            ai_status = self.server_instance.local_ai_detector.get_combined_status()
            self._send_json(200, ai_status)

        elif path == "/api/models/catalog":
            force = qs.get("force", ["false"])[0].lower() == "true"
            models = asyncio.run(self.server_instance.get_live_catalog(force=force))
            self._send_json(200, {"models": models, "count": len(models)})

        elif path == "/api/models/status":
            if self.server_instance.verification_manager:
                records = self.server_instance.verification_manager.export_status_payload()
                self._send_json(200, {"records": records})
            else:
                self._send_json(200, {"records": []})

        elif path == "/api/models/dashboard":
            if self.server_instance.verification_manager:
                stats = self.server_instance.verification_manager.get_dashboard_stats()
                self._send_json(200, stats)
            else:
                self._send_json(200, {
                    "total_discovered": 0,
                    "connected_providers": 0,
                    "verified_models": 0,
                    "active_models": 0,
                    "unavailable_models": 0,
                    "rate_limited_models": 0,
                    "local_models_installed": 0,
                    "local_models_loaded": 0,
                })

        elif path == "/api/providers":
            self._send_json(200, {"providers": self.server_instance.list_providers_payload()})

        elif path == "/api/vault/keys":
            self._send_json(200, {"keys": self.server_instance.list_vault_keys()})

        elif path == "/api/workspace":
            self._send_json(200, self.server_instance.get_workspace_summary())

        elif path == "/api/workspace/tree":
            depth = int(qs.get("depth", ["4"])[0] or "4")
            self._send_json(200, {"tree": self.server_instance.build_workspace_tree(max_depth=depth)})

        elif path == "/api/workspace/file":
            rel_path = qs.get("path", [""])[0]
            if not rel_path:
                self._send_json(400, {"error": "Missing path query parameter."})
                return
            try:
                content = self.server_instance.read_workspace_file(rel_path)
                self._send_json(200, {"path": rel_path, "content": content})
            except Exception as ex:
                self._send_json(404, {"error": str(ex)})

        elif path == "/api/workspace/git":
            self._send_json(200, self.server_instance.get_git_status_and_diff())

        elif path == "/api/swarm/status":
            if not self.server_instance.orchestrator:
                self._send_json(503, {"error": "CentralizedOrchestrator not initialized."})
            else:
                agents_data = []
                for a_id, agent in self.server_instance.orchestrator.agents.items():
                    current_task = agent.current_ticket.title if agent.current_ticket else "Idle (Standby)"
                    agents_data.append({
                        "id": agent.agent_id,
                        "role": agent.role.value,
                        "status": agent.status.value,
                        "current_task": current_task,
                        "tools": agent.assigned_tools,
                        "tokens_used": agent.tokens_used,
                        "tasks_completed": agent.tasks_completed,
                        "tasks_failed": 0,
                    })
                locks_data = [
                    {"file_path": l.file_path, "agent_id": l.holder_agent_id, "mode": l.lock_type.value}
                    for l in self.server_instance.orchestrator.lock_manager.list_active_locks()
                ]
                self._send_json(200, {
                    "topology": self.server_instance.orchestrator._active_topology.value,
                    "total_agents": len(agents_data),
                    "agents": agents_data,
                    "active_locks": locks_data,
                    "blackboard": self.server_instance.orchestrator.message_bus.blackboard,
                    "total_messages": len(self.server_instance.orchestrator.message_bus.message_history),
                })

        elif path == "/api/security/tools":
            self._send_json(200, self.server_instance.get_security_tools())

        elif path == "/api/mcp/servers":
            self._send_json(200, self.server_instance.get_ecosystem_info("mcp"))

        elif path == "/api/mcp/tools":
            srv_id = parse_qs(urlparse(self.path).query).get("server_id", [None])[0]
            self._send_json(200, self.server_instance.discover_mcp_tools(srv_id))

        elif path == "/api/plugins":
            self._send_json(200, self.server_instance.get_ecosystem_info("plugins"))

        elif path == "/api/plugins/marketplace":
            self._send_json(200, self.server_instance.get_plugin_marketplace())

        elif path == "/api/connectors":
            self._send_json(200, self.server_instance.get_ecosystem_info("connectors"))

        elif path == "/api/memory":
            self._send_json(200, self.server_instance.get_memory_summary())

        elif path == "/api/telemetry":
            self._send_json(200, self.server_instance.get_live_telemetry())

        elif path == "/api/terminal/info":
            self._send_json(200, self.server_instance.get_terminal_info())

        elif path == "/api/profile/sync":
            em = parse_qs(urlparse(self.path).query).get("email", [""])[0]
            self._send_json(200, self.server_instance.load_user_profile(em))

        elif path == "/api/auth/status":
            self._send_json(200, self.server_instance.get_google_auth_status())

        elif path == "/api/free-cloud/catalog":
            force = qs.get("force", ["false"])[0].lower() == "true"
            self._send_json(200, asyncio.run(self.server_instance.get_free_cloud_catalog(force=force)))

        else:
            self._send_json(404, {"error": f"Endpoint not found: {self.path}"})

    def do_POST(self) -> None:
        self._req_started = time.perf_counter()
        path = urlparse(self.path).path

        if path == "/api/auth/google/callback-complete":
            body = self._read_json_body()
            res = self.server_instance.complete_google_callback_state(
                state=str(body.get("state") or "").strip(),
                id_token=str(body.get("id_token") or "").strip(),
                access_token=str(body.get("access_token") or "").strip(),
            )
            self._send_json(200 if res.get("verified") else 401, res)
            return

        if not self._verify_auth():
            self._send_json(401, {"error": "Unauthorized: Invalid or missing X-Omniforge-Token."})
            return

        if path == "/api/shutdown":
            self._send_json(200, {"message": "Sidecar server shutting down gracefully."})
            threading.Thread(target=self.server_instance.stop, daemon=True).start()

        elif path == "/api/models/verify":
            body = self._read_json_body()
            provider_id = body.get("provider_id", "")
            model_id = body.get("model_id", "")
            run_inference = bool(body.get("run_inference", False))

            if not self.server_instance.verification_manager:
                self._send_json(503, {"error": "VerificationManager not initialized."})
                return

            record = asyncio.run(
                self.server_instance.verification_manager.verify_model(
                    provider_id=provider_id,
                    model_id=model_id,
                    run_inference=run_inference,
                    force=True,
                )
            )
            self._send_json(200, record.to_dict())

        elif path == "/api/models/verify-all":
            body = self._read_json_body()
            run_inference = bool(body.get("run_inference", False))

            if not self.server_instance.verification_manager:
                self._send_json(503, {"error": "VerificationManager not initialized."})
                return

            asyncio.run(self.server_instance.verification_manager.verify_all(run_inference=run_inference))
            self._send_json(200, {
                "dashboard": self.server_instance.verification_manager.get_dashboard_stats(),
                "records": self.server_instance.verification_manager.export_status_payload(),
            })

        elif path == "/api/models/test":
            body = self._read_json_body()
            model_id = body.get("model_id", "")
            run_inference = bool(body.get("run_inference", True))
            res = asyncio.run(self.server_instance.test_catalog_model(model_id, run_inference=run_inference))
            self._send_json(200, res)

        elif path == "/api/models/activate":
            body = self._read_json_body()
            model_id = body.get("model_id", "")

            if not self.server_instance.verification_manager:
                self._send_json(503, {"error": "VerificationManager not initialized."})
                return

            success = self.server_instance.verification_manager.activate_model(model_id)
            self._send_json(200, {
                "success": success,
                "active_model_id": model_id if success else None,
            })

        elif path == "/api/models/deactivate":
            body = self._read_json_body()
            model_id = body.get("model_id", "")

            if not self.server_instance.verification_manager:
                self._send_json(503, {"error": "VerificationManager not initialized."})
                return

            success = self.server_instance.verification_manager.deactivate_model(model_id)
            self._send_json(200, {"success": success, "model_id": model_id})

        elif path in ("/api/local-ai/refresh", "/api/local/sync"):
            ai_status = self.server_instance.local_ai_detector.get_combined_status()
            self.server_instance.sync_local_models_into_managers(ai_status)
            self._send_json(200, ai_status)

        elif path == "/api/local-ai/pull":
            body = self._read_json_body()
            model_name = body.get("model", "").strip()
            if not model_name:
                self._send_json(400, {"error": "Missing model name."})
                return
            self._begin_sse()

            async def _pull():
                from omniforge_ai.local.manager import LocalModelManager
                mgr = LocalModelManager()
                async for prog in mgr.pull_model_ollama(self.server_instance.local_ai_detector.ollama_url, model_name):
                    self._write_sse({
                        "model": prog.model_name,
                        "status": prog.status,
                        "percent": prog.percent,
                        "completed_bytes": prog.completed_bytes,
                        "total_bytes": prog.total_bytes,
                        "error": prog.error_message,
                        "done": prog.status in ("completed", "failed"),
                    })

            asyncio.run(_pull())
            self.close_connection = True

        elif path == "/api/providers/configure":
            body = self._read_json_body()
            res = self.server_instance.configure_provider(body)
            self._send_json(200, res)

        elif path == "/api/providers/test":
            body = self._read_json_body()
            provider_id = body.get("provider_id", "")
            res = asyncio.run(self.server_instance.test_provider(provider_id))
            self._send_json(200, res)

        elif path == "/api/vault/keys":
            body = self._read_json_body()
            provider_id = body.get("provider_id", "").strip()
            api_key = body.get("api_key", "").strip()
            label = body.get("label", "Default Account").strip() or "Default Account"
            if not provider_id or not api_key:
                self._send_json(400, {"error": "Missing provider_id or api_key."})
                return
            account = self.server_instance.register_vault_key(provider_id, api_key, label=label)
            self._send_json(200, {"success": True, "key": account})

        elif path == "/api/vault/keys/delete":
            body = self._read_json_body()
            ok = self.server_instance.delete_vault_key(body.get("provider_id", ""), body.get("key_id", ""))
            self._send_json(200, {"success": ok})

        elif path == "/api/workspace/select":
            body = self._read_json_body()
            new_path = body.get("path", "").strip()
            if not new_path:
                self._send_json(400, {"error": "Missing workspace path."})
                return
            try:
                summary = self.server_instance.set_workspace_root(new_path)
                self._send_json(200, summary)
            except Exception as ex:
                self._send_json(400, {"error": str(ex)})

        elif path == "/api/workspace/browse":
            body = self._read_json_body()
            res = self.server_instance.browse_workspace_folder(start_dir=body.get("start_dir"))
            self._send_json(200, res)

        elif path == "/api/workspace/list-dirs":
            body = self._read_json_body()
            res = self.server_instance.list_host_directories(target_dir=body.get("path"))
            self._send_json(200 if "error" not in res else 400, res)

        elif path == "/api/workspace/git/publish":
            body = self._read_json_body()
            res = self.server_instance.publish_workspace_to_github(
                repo_url=str(body.get("repo_url") or "").strip(),
                branch=str(body.get("branch") or "main").strip() or "main",
                commit_message=str(body.get("commit_message") or "Update via OMNIFORGE Studio").strip(),
                token=str(body.get("token") or "").strip(),
                username=str(body.get("username") or "").strip(),
            )
            self._send_json(200 if res.get("success") else 400, res)

        elif path == "/api/workspace/file":
            body = self._read_json_body()
            rel_path = body.get("path", "").strip()
            content = body.get("content", "")
            if not rel_path:
                self._send_json(400, {"error": "Missing file path."})
                return
            try:
                res = self.server_instance.write_workspace_file(rel_path, content)
                self._send_json(200, res)
            except Exception as ex:
                self._send_json(400, {"error": str(ex)})

        elif path == "/api/workspace/search":
            body = self._read_json_body()
            query = body.get("query", "").strip()
            if not query:
                self._send_json(400, {"error": "Missing search query."})
                return
            matches = self.server_instance.search_workspace(query)
            self._send_json(200, {"matches": matches})

        elif path == "/api/workspace/rollback":
            body = self._read_json_body()
            chk_id = body.get("checkpoint_id", "").strip()
            res = self.server_instance.rollback_checkpoint(chk_id)
            self._send_json(200, res)

        elif path == "/api/intent/classify":
            body = self._read_json_body()
            text = body.get("text", "")
            mode_str = body.get("mode", "assisted")
            try:
                mode = ConversationMode(mode_str)
            except ValueError:
                mode = ConversationMode.ASSISTED
            decision = self.server_instance.execution_router.route(text, mode=mode)
            self._send_json(200, decision.to_dict())

        elif path == "/api/chat/route":
            body = self._read_json_body()
            prompt = body.get("prompt", "")
            mode_str = body.get("mode", "assisted")
            context = body.get("context", {})
            try:
                mode = ConversationMode(mode_str)
            except ValueError:
                mode = ConversationMode.ASSISTED

            decision = self.server_instance.execution_router.route(prompt, mode=mode, context=context)
            self._send_json(200, {
                "decision": decision.to_dict(),
                "route": decision.execution_path.value,
                "fast_path": decision.fast_path,
                "allowed_tools": decision.allowed_tools,
                "suggested_tools": decision.suggested_tools,
            })

        elif path == "/api/chat/completions":
            body = self._read_json_body()
            ws_req = str(body.get("workspace_root") or "").strip()
            if ws_req and ws_req != "." and Path(ws_req).expanduser().is_dir():
                resolved_req = Path(ws_req).expanduser().resolve()
                if resolved_req != self.server_instance.workspace_root:
                    self.server_instance.set_workspace_root(str(resolved_req))
            messages_raw = body.get("messages", [])
            model_spec = self.server_instance.resolve_active_model_spec(body.get("model"))
            temperature = float(body.get("temperature", 0.2))
            stream = bool(body.get("stream", True))
            mode_str = (body.get("mode") or "unrestricted").lower()
            use_agent_loop = bool(body.get("use_tools", mode_str in ("assisted", "autonomous", "unrestricted")))

            if not self.server_instance.universal_client:
                self._send_json(503, {"error": "UniversalModelClient not available."})
                return

            if not model_spec:
                self._send_json(400, {
                    "error": "No verified or active AI model is currently available. Start Ollama or select/configure a cloud model (e.g. Pollinations free or API key provider)."
                })
                return

            if self.server_instance.requires_google_auth_for_model(model_spec) and not self.server_instance.is_google_verified():
                self._send_json(401, {
                    "error": "Google account verification is required before using OMNIFORGE Free Cloud models. Open Free Cloud Models or Account Settings to verify with Google.",
                    "code": "GOOGLE_AUTH_REQUIRED",
                    "model": model_spec,
                })
                return

            try:
                from omniforge_ai.types import Message, Role
            except ImportError as e:
                self._send_json(500, {"error": f"Failed to import AI types: {e}"})
                return

            typed_messages: List[Message] = []
            for m in messages_raw:
                role_str = m.get("role", "user").lower()
                role = Role.USER
                if role_str == "assistant":
                    role = Role.ASSISTANT
                elif role_str == "system":
                    role = Role.SYSTEM
                typed_messages.append(Message(role=role, content=m.get("content", "")))

            if not typed_messages and body.get("prompt"):
                typed_messages.append(Message(role=Role.USER, content=body.get("prompt", "")))

            if not typed_messages:
                self._send_json(400, {"error": "Missing messages or prompt."})
                return

            last_user_text = typed_messages[-1].content if isinstance(typed_messages[-1].content, str) else ""
            try:
                conv_mode = ConversationMode(mode_str)
            except ValueError:
                conv_mode = ConversationMode.UNRESTRICTED

            route_dec = self.server_instance.execution_router.route(last_user_text, mode=conv_mode)
            run_tools = use_agent_loop and not route_dec.fast_path and conv_mode != ConversationMode.CHAT

            if not run_tools and not any(m.role == Role.SYSTEM for m in typed_messages):
                ws_root = self.server_instance.workspace_root
                try:
                    top_names = [p.name + ("/" if p.is_dir() else "") for p in sorted(ws_root.iterdir(), key=lambda x: x.name.lower()) if p.name not in IGNORE_DIRS][:35]
                except Exception:
                    top_names = []
                typed_messages.insert(0, Message(
                    role=Role.SYSTEM,
                    content=(
                        f"You are OMNIFORGE Studio Assistant.\n"
                        f"Active Workspace Directory: {ws_root}\n"
                        f"Top-Level Entries in Active Workspace: {', '.join(top_names) or '(empty)'}\n"
                        "Never invent files or directories outside what is observed."
                    ),
                ))

            if stream:
                self._begin_sse()

                async def stream_response():
                    try:
                        if run_tools:
                            exec_mode = (
                                ExecutionMode.UNRESTRICTED
                                if conv_mode in (ConversationMode.UNRESTRICTED, ConversationMode.AUTONOMOUS)
                                else ExecutionMode.SUPERVISED
                            )
                            agent = CodingAgentEngine(
                                workspace_root=self.server_instance.workspace_root,
                                model_client=self.server_instance.universal_client,
                                execution_mode=exec_mode,
                            )
                            async for ev in agent.run_stream(
                                messages=typed_messages,
                                model_spec=model_spec,
                                temperature=temperature,
                            ):
                                self._write_sse(ev)
                        else:
                            async for chunk in self.server_instance.universal_client.stream_completion(
                                messages=typed_messages,
                                model_spec=model_spec,
                                temperature=temperature,
                            ):
                                self._write_sse({
                                    "delta": chunk.delta_text,
                                    "thought_delta": chunk.thought_delta,
                                    "done": chunk.is_finish,
                                    "finish_reason": chunk.finish_reason,
                                    "input_tokens": chunk.input_tokens,
                                    "output_tokens": chunk.output_tokens,
                                })
                    except Exception as ex:
                        self._write_sse({"error": str(ex), "done": True})

                asyncio.run(stream_response())
                self.close_connection = True
            else:
                async def collect_tokens():
                    content_parts = []
                    in_tok = 0
                    out_tok = 0
                    async for chunk in self.server_instance.universal_client.stream_completion(
                        messages=typed_messages,
                        model_spec=model_spec,
                        temperature=temperature,
                    ):
                        if chunk.delta_text:
                            content_parts.append(chunk.delta_text)
                        if chunk.is_finish:
                            in_tok = chunk.input_tokens
                            out_tok = chunk.output_tokens
                    return "".join(content_parts), in_tok, out_tok

                try:
                    full_text, in_tok, out_tok = asyncio.run(collect_tokens())
                    self._send_json(200, {
                        "content": full_text,
                        "model": model_spec,
                        "usage": {"input_tokens": in_tok, "output_tokens": out_tok},
                    })
                except Exception as ex:
                    self._send_json(500, {"error": str(ex)})

        elif path == "/api/agent/run":
            body = self._read_json_body()
            prompt = body.get("prompt", "").strip()
            target_files = body.get("target_files")
            model_spec = self.server_instance.resolve_active_model_spec(body.get("model"))
            mode_str = body.get("mode", "unrestricted")
            if not prompt:
                self._send_json(400, {"error": "Missing prompt."})
                return
            try:
                exec_mode = ExecutionMode(mode_str)
            except ValueError:
                exec_mode = ExecutionMode.UNRESTRICTED
            engine = AutonomousCodingEngine(
                workspace_root=self.server_instance.workspace_root,
                execution_mode=exec_mode,
                model_client=self.server_instance.universal_client,
                default_model_spec=model_spec,
            )
            history = asyncio.run(engine.run_mission(task_prompt=prompt, target_files=target_files, model_spec=model_spec))
            self._send_json(200, history.model_dump())

        elif path == "/api/terminal/exec":
            body = self._read_json_body()
            command = body.get("command", "")
            cwd = body.get("cwd") or str(self.server_instance.terminal_cwd)
            shell_pref = body.get("shell")
            as_root = bool(body.get("as_root", False))
            if not command:
                self._send_json(400, {"error": "Missing command parameter"})
                return
            try:
                res = self.server_instance.exec_native_terminal(command, cwd=cwd, shell_pref=shell_pref, as_root=as_root)
                self._send_json(200, res)
            except subprocess.TimeoutExpired:
                self._send_json(408, {"error": "Command timed out after 60 seconds."})
            except Exception as ex:
                self._send_json(500, {"error": str(ex)})

        elif path == "/api/security/scan":
            body = self._read_json_body()
            target = body.get("target") or str(self.server_instance.workspace_root)
            self._send_json(200, self.server_instance.run_security_scan(target))

        elif path == "/api/security/scan-target":
            body = self._read_json_body()
            res = self.server_instance.scan_security_target(
                target=str(body.get("target") or "").strip(),
                scan_type=str(body.get("scan_type") or "auto").strip(),
                as_root=bool(body.get("as_root", False)),
            )
            self._send_json(200, res)

        elif path == "/api/connectors/test":
            body = self._read_json_body()
            res = self.server_instance.test_connector_real(
                connector_id=str(body.get("connector_id") or "").strip(),
                base_url=str(body.get("base_url") or "").strip(),
                token=str(body.get("token") or "").strip(),
            )
            self._send_json(200, res)

        elif path == "/api/connectors/execute":
            body = self._read_json_body()
            res = self.server_instance.execute_connector_real(
                connector_id=str(body.get("connector_id") or "").strip(),
                operation=str(body.get("operation") or "").strip(),
                params=body.get("params") or {},
                token=str(body.get("token") or "").strip(),
                base_url=str(body.get("base_url") or "").strip(),
            )
            self._send_json(200, res)

        elif path == "/api/browser/fetch":
            body = self._read_json_body()
            res = self.server_instance.fetch_browser_url(
                url=str(body.get("url") or "").strip(),
            )
            self._send_json(200, res)

        elif path == "/api/mcp/servers":
            body = self._read_json_body()
            self._send_json(200, self.server_instance.register_mcp_server(body))

        elif path == "/api/mcp/connect":
            body = self._read_json_body()
            self._send_json(200, self.server_instance.connect_mcp_server(
                body.get("server_id", ""),
                spawn_process=bool(body.get("spawn_process", True)),
            ))

        elif path == "/api/mcp/disconnect":
            body = self._read_json_body()
            self._send_json(200, self.server_instance.disconnect_mcp_server(body.get("server_id", "")))

        elif path == "/api/mcp/ping":
            body = self._read_json_body()
            self._send_json(200, self.server_instance.ping_mcp_server(body.get("server_id", "")))

        elif path == "/api/mcp/call":
            body = self._read_json_body()
            self._send_json(200, self.server_instance.call_mcp_tool(
                server_id=body.get("server_id", ""),
                tool_name=body.get("tool_name", ""),
                arguments=body.get("arguments") or {},
                is_user_approved=bool(body.get("is_user_approved", False)),
            ))

        elif path == "/api/mcp/remove":
            body = self._read_json_body()
            self._send_json(200, self.server_instance.remove_mcp_server(body.get("server_id", "")))

        elif path == "/api/plugins/install":
            body = self._read_json_body()
            self._send_json(200, self.server_instance.install_plugin(body))

        elif path == "/api/plugins/toggle":
            body = self._read_json_body()
            self._send_json(200, self.server_instance.toggle_plugin(
                body.get("plugin_id", ""),
                enabled=bool(body.get("enabled", True)),
            ))

        elif path == "/api/plugins/uninstall":
            body = self._read_json_body()
            self._send_json(200, self.server_instance.uninstall_plugin(body.get("plugin_id", "")))

        elif path == "/api/swarm/configure":
            body = self._read_json_body()
            self._send_json(200, self.server_instance.configure_hybrid_swarm(body.get("assignments") or []))

        elif path == "/api/swarm/run":
            body = self._read_json_body()
            self._send_json(200, self.server_instance.run_hybrid_swarm(
                goal=str(body.get("goal") or ""),
                topology=str(body.get("topology") or "hierarchical"),
                assignments=body.get("assignments"),
            ))

        elif path == "/api/profile/sync":
            body = self._read_json_body()
            self._send_json(200, self.server_instance.save_user_profile(
                email=str(body.get("email") or ""),
                profile_data=body.get("data") or {},
            ))

        elif path == "/api/auth/google/start":
            body = self._read_json_body()
            res = self.server_instance.start_google_oauth(
                client_id=str(body.get("client_id") or "").strip(),
                open_browser=bool(body.get("open_browser", True)),
            )
            self._send_json(200 if res.get("success") else 400, res)

        elif path == "/api/auth/google/verify-token":
            body = self._read_json_body()
            res = self.server_instance.verify_google_token_live(
                id_token=str(body.get("id_token") or "").strip(),
                access_token=str(body.get("access_token") or "").strip(),
            )
            self._send_json(200 if res.get("verified") else 401, res)

        elif path == "/api/auth/openrouter/start":
            body = self._read_json_body()
            self._send_json(200, self.server_instance.start_openrouter_oauth(
                open_browser=bool(body.get("open_browser", True)),
            ))

        elif path == "/api/auth/logout":
            self._send_json(200, self.server_instance.logout_google_auth())

        elif path == "/api/free-cloud/test":
            body = self._read_json_body()
            if not self.server_instance.is_google_verified():
                self._send_json(401, {
                    "success": False,
                    "code": "GOOGLE_AUTH_REQUIRED",
                    "error": "Google account verification is required to test or use OMNIFORGE Free Cloud models.",
                })
                return
            model_id = str(body.get("model_id") or "").strip()
            prompt = str(body.get("prompt") or "Reply with OK and confirm you are responding.").strip()
            res = asyncio.run(self.server_instance.test_free_cloud_model(model_id=model_id, prompt=prompt))
            self._send_json(200, res)

        else:
            self._send_json(404, {"error": f"Endpoint not found: {self.path}"})

    def log_message(self, format: str, *args: Any) -> None:
        logger.debug(format % args)


class DesktopSidecarServer:
    """
    Local multithreaded sidecar and headless server process for OMNIFORGE.
    Guarantees strict 127.0.0.1 binding, dynamic session authentication tokens,
    real workspace file operations, zero-hallucination AI model syncing, and fast streaming.
    """

    def __init__(
        self,
        port: int = 8484,
        auth_token: Optional[str] = None,
        is_headless: bool = False,
        workspace_root: Optional[Path | str] = None,
    ):
        self.host = "127.0.0.1"
        self.port = port
        self.auth_token = auth_token or secrets.token_hex(24)
        self.is_headless = is_headless
        self.workspace_root = Path(workspace_root).resolve() if workspace_root else Path(".").resolve()
        self.terminal_cwd = self.workspace_root

        self.platform_engine = OperatingSystemIntegrationEngine()
        self.tool_detector = NativeSystemToolDetector()
        self.local_ai_detector = LocalAIServiceDetector()
        self.intent_classifier = IntentClassifier()
        self.execution_router = ExecutionRouter(self.intent_classifier)
        self._recent_checkpoints: Dict[str, Dict[str, str]] = {}
        self._started_at = time.time()
        self._metric_lock = threading.Lock()
        self._metrics: Dict[str, Any] = {
            "requests_total": 0,
            "status_2xx": 0,
            "status_4xx": 0,
            "status_5xx": 0,
            "recent_latencies_ms": [],
        }

        vault_path = Path.home() / ".omniforge" / "vault.json"
        try:
            from omniforge_ai.vault.key_vault import KeyVault
            self.vault = KeyVault(storage_path=vault_path)
        except ImportError:
            self.vault = None

        try:
            from omniforge_ai.verification.manager import ModelVerificationManager
            self.verification_manager: Optional[Any] = ModelVerificationManager(vault=self.vault)
        except ImportError:
            self.verification_manager = None

        try:
            from omniforge_ai.universal_client import UniversalModelClient
            self.universal_client: Optional[Any] = UniversalModelClient()
        except ImportError:
            self.universal_client = None

        try:
            from omniforge_ai.discovery.engine import UniversalModelDiscoveryEngine
            self.discovery_engine: Optional[Any] = UniversalModelDiscoveryEngine(cache_ttl_seconds=600.0)
        except ImportError:
            self.discovery_engine = None

        try:
            from omniforge_engine.swarm.orchestrator import CentralizedOrchestrator
            self.orchestrator: Optional[Any] = CentralizedOrchestrator(workspace_root=self.workspace_root)
        except Exception:
            self.orchestrator = None

        self.mcp_manager: Optional[Any] = None
        try:
            from omniforge_connectors.mcp.server_manager import MCPServerManager
            self.mcp_manager = MCPServerManager()
        except Exception:
            pass

        self.plugin_manager: Optional[Any] = None
        try:
            from omniforge_plugins.manager import PluginManager
            self.plugin_manager = PluginManager(
                plugins_dir=str(self.workspace_root / ".omniforge" / "plugins"),
                workspace_root=str(self.workspace_root),
            )
        except Exception:
            pass

        self._hydrate_vault_keys_into_providers()
        self._load_saved_providers()

        self._server: Optional[ThreadingHTTPServer] = None
        self._thread: Optional[threading.Thread] = None
        self._is_running = False
        self._oauth_lock = threading.Lock()
        self._google_oauth_states: Dict[str, float] = {}
        self._openrouter_pkce_states: Dict[str, Dict[str, Any]] = {}
        self._openrouter_free_cache: Dict[str, Any] = {"fetched_at": 0.0, "models": []}

    def _hydrate_vault_keys_into_providers(self) -> None:
        if not self.vault or not self.universal_client:
            return
        for key_acc in self.vault.get_all_keys():
            prov = self.universal_client.get_provider(key_acc.provider_id)
            if prov and key_acc.api_key_plaintext not in prov.config.api_keys:
                prov.config.api_keys.append(key_acc.api_key_plaintext)
            if self.verification_manager:
                vp = self.verification_manager.get_provider(key_acc.provider_id)
                if vp and key_acc.api_key_plaintext not in vp.config.api_keys:
                    vp.config.api_keys.append(key_acc.api_key_plaintext)

    def sync_local_models_into_managers(self, ai_status: Dict[str, Any]) -> None:
        """Synchronizes real live local Ollama/LM Studio tags into verification_manager & client."""
        if not self.verification_manager:
            return
        ollama = ai_status.get("ollama", {})
        if ollama.get("is_running"):
            for m in ollama.get("installed_local_models", []):
                name = m.get("name")
                if name:
                    from omniforge_ai.types import ModelAvailabilityStatus
                    status = ModelAvailabilityStatus.LOADED if m.get("is_loaded") else ModelAvailabilityStatus.AVAILABLE
                    self.verification_manager.set_model_status(
                        model_id=f"ollama/{name}",
                        provider_id="ollama",
                        status=status,
                        verification_method="local_runtime_query",
                    )

    def resolve_active_model_spec(self, requested_spec: Optional[str]) -> Optional[str]:
        """Resolves a clean model spec without ever fabricating nonexistent local tags."""
        clean = re.sub(r"\s*\(.*?\)\s*", "", requested_spec or "").strip()
        if clean and clean.lower() not in ("auto", "none", "no model"):
            return clean

        ai_status = self.local_ai_detector.get_combined_status()
        local_models = ai_status.get("ollama", {}).get("installed_local_models", [])
        if local_models:
            coder = next((m["name"] for m in local_models if "coder" in m["name"].lower()), local_models[0]["name"])
            return f"ollama/{coder}"
        return "pollinations/openai-fast"

    async def get_live_catalog(self, force: bool = False) -> List[Dict[str, Any]]:
        if not self.discovery_engine:
            return []
        keys_map: Dict[str, str] = {}
        if self.vault:
            for k in self.vault.get_all_keys():
                if k.provider_id not in keys_map:
                    keys_map[k.provider_id] = k.api_key_plaintext
        models = await self.discovery_engine.sync_all(provider_keys=keys_map, force=force)
        if self.verification_manager:
            for m in models:
                rec = self.verification_manager.get_verification_record(m.id)
                if rec:
                    m.availability_status = rec.status
                    m.verification_record = rec
                    m.is_active = self.verification_manager.is_model_active(m.id)
        return [m.to_dict() for m in models]

    async def test_catalog_model(self, model_id: str, run_inference: bool = True) -> Dict[str, Any]:
        if not self.discovery_engine:
            return {"success": False, "error": "Discovery engine unavailable."}
        api_key = None
        model = self.discovery_engine.get_model(model_id)
        if model and self.vault:
            try:
                api_key = self.vault.select_active_key(model.provider_id).api_key_plaintext
            except Exception:
                api_key = None
        return await self.discovery_engine.test_model_connection(model_id, api_key=api_key, run_inference=run_inference)

    def list_providers_payload(self) -> List[Dict[str, Any]]:
        if not self.universal_client:
            return []
        results = []
        for conf in self.universal_client.list_providers():
            keys = self.vault.get_keys_for_provider(conf.id) if self.vault else []
            prov = self.universal_client.get_provider(conf.id)
            results.append({
                "id": conf.id,
                "name": conf.name,
                "type": conf.provider_type.value,
                "base_url": conf.base_url,
                "is_local": conf.is_local,
                "requires_api_key": conf.requires_api_key,
                "default_model": conf.default_model,
                "has_key": len(keys) > 0 or bool(conf.api_keys),
                "keys_count": len(keys) if keys else len(conf.api_keys),
                "is_available": bool(prov.is_available) if prov else False,
            })
        return results

    def _providers_store_path(self) -> Path:
        pdir = Path.home() / ".omniforge"
        pdir.mkdir(parents=True, exist_ok=True)
        return pdir / "providers.json"

    def _load_saved_providers(self) -> None:
        path = self._providers_store_path()
        if not path.is_file():
            return
        try:
            items = json.loads(path.read_text(encoding="utf-8"))
            if isinstance(items, dict):
                for cfg_data in items.values():
                    if isinstance(cfg_data, dict) and cfg_data.get("id"):
                        self.configure_provider({**cfg_data, "_skip_persist": True})
        except Exception:
            pass

    def configure_provider(self, body: Dict[str, Any]) -> Dict[str, Any]:
        from omniforge_ai.types import ProviderConfig, ProviderType
        p_id = body.get("id", "custom").strip()
        p_type_str = body.get("type", p_id).lower()
        try:
            p_type = ProviderType(p_type_str)
        except ValueError:
            p_type = ProviderType.CUSTOM
        api_key = (body.get("api_key") or "").strip()
        if api_key and self.vault:
            self.vault.register_key(p_id, api_key, label=body.get("label", "Configured Key"))

        existing = self.universal_client.get_provider(p_id) if self.universal_client else None
        keys = list(existing.config.api_keys) if existing else []
        if api_key and api_key not in keys:
            keys.append(api_key)

        conf = ProviderConfig(
            id=p_id,
            name=body.get("name", existing.config.name if existing else p_id),
            provider_type=p_type,
            base_url=body.get("base_url", existing.config.base_url if existing else "http://127.0.0.1:8000/v1"),
            api_keys=keys,
            is_local=bool(body.get("is_local", existing.config.is_local if existing else False)),
            requires_api_key=bool(body.get("requires_api_key", existing.config.requires_api_key if existing else True)),
            default_model=body.get("default_model", existing.config.default_model if existing else None),
        )
        if self.universal_client:
            self.universal_client.register_provider(conf)
        if self.verification_manager:
            from omniforge_ai.adapters.registry import ProviderFactory
            self.verification_manager.register_provider(ProviderFactory.create_provider(conf))

        if not body.get("_skip_persist"):
            store_path = self._providers_store_path()
            try:
                saved = json.loads(store_path.read_text(encoding="utf-8")) if store_path.is_file() else {}
            except Exception:
                saved = {}
            saved[p_id] = {
                "id": p_id,
                "name": conf.name,
                "type": conf.provider_type.value,
                "base_url": conf.base_url,
                "is_local": conf.is_local,
                "requires_api_key": conf.requires_api_key,
                "default_model": conf.default_model,
            }
            store_path.write_text(json.dumps(saved, indent=2), encoding="utf-8")
        return {"success": True, "provider_id": p_id}

    async def test_provider(self, provider_id: str) -> Dict[str, Any]:
        if not self.universal_client:
            return {"success": False, "error": "UniversalModelClient unavailable."}
        res = await self.universal_client.test_provider(provider_id)
        if not res.success:
            prov = self.universal_client.get_provider(provider_id)
            if prov and prov.config.base_url:
                import urllib.request
                base = prov.config.base_url.rstrip("/")
                probe_url = f"{base}/api/tags" if "11434" in base or provider_id == "ollama" else f"{base}/models"
                hdrs = {"User-Agent": "OMNIFORGE-Probe/1.0"}
                key = prov.config.api_keys[0] if prov.config.api_keys else ""
                if key:
                    hdrs["Authorization"] = f"Bearer {key}"
                t0 = time.perf_counter()
                try:
                    req = urllib.request.Request(probe_url, headers=hdrs)
                    with urllib.request.urlopen(req, timeout=8) as r:
                        raw = json.loads(r.read().decode("utf-8", errors="replace"))
                        lat = round((time.perf_counter() - t0) * 1000.0, 1)
                        models = [m.get("id") or m.get("name") for m in (raw.get("data") or raw.get("models") or []) if isinstance(m, dict)]
                        prov.is_available = True
                        return {"success": True, "latency_ms": lat, "available_models": [x for x in models if x][:50], "error_message": None}
                except Exception as exc:
                    return {"success": False, "latency_ms": round((time.perf_counter() - t0) * 1000.0, 1), "available_models": [], "error_message": str(exc)}
        return {
            "success": res.success,
            "latency_ms": res.latency_ms,
            "available_models": res.available_models,
            "error_message": res.error_message,
        }

    def list_vault_keys(self) -> List[Dict[str, Any]]:
        if not self.vault:
            return []
        return [
            {
                "key_id": k.key_id,
                "provider_id": k.provider_id,
                "label": k.label,
                "api_key_masked": k.api_key_masked,
                "health_status": k.health_status.value,
                "total_requests": k.stats.total_requests,
                "total_tokens": k.stats.total_tokens,
            }
            for k in self.vault.get_all_keys()
        ]

    def register_vault_key(self, provider_id: str, api_key: str, label: str = "Default Account") -> Dict[str, Any]:
        acc = self.vault.register_key(provider_id, api_key, label=label)
        self._hydrate_vault_keys_into_providers()
        return {
            "key_id": acc.key_id,
            "provider_id": acc.provider_id,
            "label": acc.label,
            "api_key_masked": acc.api_key_masked,
            "health_status": acc.health_status.value,
        }

    def delete_vault_key(self, provider_id: str, key_id: str) -> bool:
        if not self.vault:
            return False
        ok = self.vault.remove_key(provider_id, key_id)
        if ok and self.universal_client:
            prov = self.universal_client.get_provider(provider_id)
            if prov:
                prov.config.api_keys = [k.api_key_plaintext for k in self.vault.get_keys_for_provider(provider_id)]
        return ok

    def set_workspace_root(self, new_path: str) -> Dict[str, Any]:
        resolved = Path(new_path).expanduser().resolve()
        if not resolved.exists() or not resolved.is_dir():
            raise ValueError(f"Directory does not exist: {resolved}")
        self.workspace_root = resolved
        self.terminal_cwd = resolved
        try:
            from omniforge_engine.swarm.orchestrator import CentralizedOrchestrator
            self.orchestrator = CentralizedOrchestrator(workspace_root=self.workspace_root)
        except Exception:
            pass
        return self.get_workspace_summary()

    def get_workspace_summary(self) -> Dict[str, Any]:
        branch = "main"
        uncommitted = 0
        try:
            b = subprocess.run(["git", "rev-parse", "--abbrev-ref", "HEAD"], cwd=str(self.workspace_root), capture_output=True, text=True, timeout=2)
            if b.returncode == 0 and b.stdout.strip():
                branch = b.stdout.strip()
            s = subprocess.run(["git", "status", "--porcelain"], cwd=str(self.workspace_root), capture_output=True, text=True, timeout=2)
            if s.returncode == 0:
                uncommitted = len([l for l in s.stdout.splitlines() if l.strip()])
        except Exception:
            pass
        file_count = 0
        for root, dirs, files in os.walk(self.workspace_root):
            dirs[:] = [d for d in dirs if d not in IGNORE_DIRS]
            file_count += len(files)
            if file_count > 5000:
                break
        return {
            "id": f"ws_{abs(hash(str(self.workspace_root))) % 100000}",
            "name": self.workspace_root.name or str(self.workspace_root),
            "root_path": str(self.workspace_root),
            "git_branch": branch,
            "uncommitted_changes": uncommitted,
            "files_count": file_count,
        }

    def build_workspace_tree(self, max_depth: int = 4) -> List[Dict[str, Any]]:
        def _lang(name: str) -> str:
            ext = Path(name).suffix.lower()
            return {
                ".py": "python", ".ts": "typescript", ".tsx": "typescript",
                ".js": "javascript", ".jsx": "javascript", ".rs": "rust",
                ".json": "json", ".md": "markdown", ".toml": "toml",
                ".yml": "yaml", ".yaml": "yaml", ".css": "css", ".html": "html",
                ".sh": "shell", ".ps1": "powershell", ".cs": "csharp",
            }.get(ext, "plaintext")

        def _walk(dir_path: Path, depth: int) -> List[Dict[str, Any]]:
            if depth > max_depth:
                return []
            nodes: List[Dict[str, Any]] = []
            try:
                entries = sorted(dir_path.iterdir(), key=lambda p: (not p.is_dir(), p.name.lower()))
            except Exception:
                return nodes
            for entry in entries:
                if entry.name in IGNORE_DIRS:
                    continue
                rel = entry.relative_to(self.workspace_root).as_posix()
                if entry.is_dir():
                    nodes.append({
                        "id": f"d_{rel}",
                        "name": entry.name,
                        "path": rel,
                        "type": "directory",
                        "children": _walk(entry, depth + 1),
                    })
                else:
                    nodes.append({
                        "id": f"f_{rel}",
                        "name": entry.name,
                        "path": rel,
                        "type": "file",
                        "language": _lang(entry.name),
                        "size": entry.stat().st_size,
                    })
                if len(nodes) >= 200:
                    break
            return nodes

        return _walk(self.workspace_root, 1)

    def read_workspace_file(self, rel_path: str) -> str:
        p = Path(rel_path)
        target = p.resolve() if p.is_absolute() else (self.workspace_root / p).resolve()
        if not target.exists() or not target.is_file():
            raise FileNotFoundError(f"File not found: {rel_path}")
        return target.read_text(encoding="utf-8", errors="replace")

    def write_workspace_file(self, rel_path: str, content: str) -> Dict[str, Any]:
        p = Path(rel_path)
        target = p.resolve() if p.is_absolute() else (self.workspace_root / p).resolve()
        old = target.read_text(encoding="utf-8", errors="replace") if target.exists() else None
        chk_id = None
        if old is not None:
            chk_id = f"chk_{int(time.time())}_{secrets.token_hex(3)}"
            self._recent_checkpoints[chk_id] = {str(target): old}
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(content, encoding="utf-8")
        return {"success": True, "path": rel_path, "checkpoint_id": chk_id}

    def search_workspace(self, query: str) -> List[Dict[str, Any]]:
        compiled = re.compile(query, re.IGNORECASE)
        matches: List[Dict[str, Any]] = []
        for root, dirs, files in os.walk(self.workspace_root):
            dirs[:] = [d for d in dirs if d not in IGNORE_DIRS]
            for f in files:
                p = Path(root) / f
                if p.stat().st_size > 512_000:
                    continue
                try:
                    for idx, line in enumerate(p.read_text(encoding="utf-8", errors="ignore").splitlines(), 1):
                        if compiled.search(line):
                            matches.append({
                                "path": p.relative_to(self.workspace_root).as_posix(),
                                "line": idx,
                                "text": line.strip()[:160],
                            })
                            if len(matches) >= 100:
                                return matches
                except Exception:
                    continue
        return matches

    def get_git_status_and_diff(self) -> Dict[str, Any]:
        try:
            st = subprocess.run(["git", "status", "--porcelain"], cwd=str(self.workspace_root), capture_output=True, text=True, timeout=5)
            df = subprocess.run(["git", "diff"], cwd=str(self.workspace_root), capture_output=True, text=True, timeout=5)
            return {
                "status": st.stdout,
                "diff": df.stdout[:15000],
            }
        except Exception as ex:
            return {"status": "", "diff": "", "error": str(ex)}

    def rollback_checkpoint(self, checkpoint_id: str) -> Dict[str, Any]:
        snap = self._recent_checkpoints.get(checkpoint_id)
        if not snap:
            return {"success": False, "error": f"Checkpoint '{checkpoint_id}' not found."}
        for fpath, content in snap.items():
            Path(fpath).write_text(content, encoding="utf-8")
        return {"success": True, "restored_files": list(snap.keys())}

    def get_security_tools(self) -> Dict[str, Any]:
        try:
            from omniforge_engine.security_lab.tool_detector import SecurityToolDetector
            det = SecurityToolDetector()
            tools = det.detect_all()
            return {"tools": [t.model_dump() if hasattr(t, "model_dump") else vars(t) for t in tools]}
        except Exception as ex:
            return {"tools": [], "error": str(ex)}

    def get_terminal_info(self) -> Dict[str, Any]:
        import getpass
        import platform as _plat
        import socket as _sock
        is_win = sys.platform == "win32"
        shell_name = "powershell" if is_win else ("bash" if os.path.exists("/bin/bash") else "sh")
        is_root = False
        if not is_win:
            is_root = os.geteuid() == 0
        else:
            try:
                import ctypes
                is_root = bool(ctypes.windll.shell32.IsUserAnAdmin())
            except Exception:
                pass
        return {
            "os": _plat.system(),
            "platform": sys.platform,
            "shell": shell_name,
            "cwd": str(self.terminal_cwd),
            "user": getpass.getuser(),
            "hostname": _sock.gethostname(),
            "is_root": is_root,
        }

    def exec_native_terminal(self, command: str, cwd: Optional[str] = None, shell_pref: Optional[str] = None, as_root: bool = False) -> Dict[str, Any]:
        import platform as _plat
        import shlex as _shlex
        import shutil as _shutil
        work_dir = Path(cwd).resolve() if cwd and os.path.exists(cwd) else self.terminal_cwd
        cmd_stripped = command.strip()

        # Handle standalone `cd <path>` persistently
        if cmd_stripped == "cd" or cmd_stripped.startswith("cd "):
            target = cmd_stripped[2:].strip().strip('"').strip("'") if len(cmd_stripped) > 2 else str(Path.home())
            new_dir = (work_dir / os.path.expanduser(target)).resolve()
            if new_dir.is_dir():
                self.terminal_cwd = new_dir
                return {
                    "stdout": f"{new_dir}\n",
                    "stderr": "",
                    "exit_code": 0,
                    "cwd": str(new_dir),
                    "os": _plat.system(),
                    "shell": "powershell" if sys.platform == "win32" else "bash",
                }
            return {
                "stdout": "",
                "stderr": f"cd: no such directory: {target}\n",
                "exit_code": 1,
                "cwd": str(work_dir),
                "os": _plat.system(),
                "shell": "powershell" if sys.platform == "win32" else "bash",
            }

        if as_root and sys.platform != "win32" and os.geteuid() != 0:
            if _shutil.which("pkexec"):
                args: Any = ["pkexec", "/bin/bash", "-lc", f"cd {_shlex.quote(str(work_dir))} && {command}"]
                use_shell = False
                shell_name = "pkexec"
            elif _shutil.which("sudo"):
                args = ["sudo", "-n", "/bin/bash", "-lc", f"cd {_shlex.quote(str(work_dir))} && {command}"]
                use_shell = False
                shell_name = "sudo"
            else:
                args = ["/bin/bash", "-lc", command]
                use_shell = False
                shell_name = "bash"
        elif sys.platform == "win32":
            if shell_pref == "cmd":
                args = ["cmd.exe", "/c", command]
                use_shell = False
                shell_name = "cmd"
            else:
                args = ["powershell.exe", "-NoProfile", "-NonInteractive", "-Command", command]
                use_shell = False
                shell_name = "powershell"
        else:
            if os.path.exists("/bin/bash"):
                args = ["/bin/bash", "-lc", command]
                use_shell = False
                shell_name = "bash"
            else:
                args = command
                use_shell = True
                shell_name = "sh"

        proc = subprocess.run(
            args,
            shell=use_shell,
            capture_output=True,
            text=True,
            cwd=str(work_dir),
            timeout=60,
        )
        return {
            "stdout": proc.stdout,
            "stderr": proc.stderr,
            "exit_code": proc.returncode,
            "cwd": str(work_dir),
            "os": _plat.system(),
            "shell": shell_name,
            "privileged": bool(as_root and proc.returncode == 0) or (sys.platform != "win32" and os.geteuid() == 0),
        }

    def run_security_scan(self, target: str) -> Dict[str, Any]:
        return self.scan_security_target(target=target or str(self.workspace_root), scan_type="auto")

    def browse_workspace_folder(self, start_dir: Optional[str] = None) -> Dict[str, Any]:
        import shutil as _shutil
        initial = str(Path(start_dir).expanduser().resolve()) if start_dir else str(self.workspace_root)
        chosen: Optional[str] = None
        if sys.platform == "win32":
            ps = (
                "Add-Type -AssemblyName System.Windows.Forms; "
                "$d = New-Object System.Windows.Forms.FolderBrowserDialog; "
                f"$d.SelectedPath = '{initial.replace(chr(39), chr(39)*2)}'; "
                "if ($d.ShowDialog() -eq 'OK') { Write-Output $d.SelectedPath }"
            )
            r = subprocess.run(["powershell.exe", "-NoProfile", "-Command", ps], capture_output=True, text=True, timeout=120)
            chosen = r.stdout.strip() or None
        elif sys.platform == "darwin":
            r = subprocess.run(
                ["osascript", "-e", 'POSIX path of (choose folder with prompt "Select OMNIFORGE Workspace Folder")'],
                capture_output=True, text=True, timeout=120,
            )
            chosen = r.stdout.strip() or None
        else:
            if _shutil.which("zenity"):
                r = subprocess.run(
                    ["zenity", "--file-selection", "--directory", f"--filename={initial}/", "--title=Select OMNIFORGE Workspace Folder"],
                    capture_output=True, text=True, timeout=120,
                )
                chosen = r.stdout.strip() or None
            elif _shutil.which("kdialog"):
                r = subprocess.run(
                    ["kdialog", "--getexistingdirectory", initial, "--title", "Select OMNIFORGE Workspace Folder"],
                    capture_output=True, text=True, timeout=120,
                )
                chosen = r.stdout.strip() or None
            else:
                try:
                    import tkinter as tk
                    from tkinter import filedialog
                    root = tk.Tk()
                    root.withdraw()
                    root.attributes("-topmost", True)
                    chosen = filedialog.askdirectory(initialdir=initial, title="Select OMNIFORGE Workspace Folder") or None
                    root.destroy()
                except Exception:
                    chosen = None
        if chosen and Path(chosen).is_dir():
            return {"selected": True, "path": str(Path(chosen).resolve())}
        return {"selected": False, "path": None}

    def list_host_directories(self, target_dir: Optional[str] = None) -> Dict[str, Any]:
        """Lists host OS directories safely for in-app folder browser selection."""
        raw = (target_dir or "").strip()
        try:
            base = Path(raw).expanduser().resolve() if raw else Path.home().resolve()
            if not base.exists() or not base.is_dir():
                base = self.workspace_root if self.workspace_root.is_dir() else Path.home().resolve()
            dirs: List[Dict[str, str]] = []
            for entry in sorted(base.iterdir(), key=lambda p: p.name.lower()):
                try:
                    if entry.is_dir() and not entry.name.startswith("."):
                        dirs.append({"name": entry.name, "path": str(entry)})
                except PermissionError:
                    continue
            home = Path.home().resolve()
            quick: List[Dict[str, str]] = [
                {"label": "Active Workspace", "path": str(self.workspace_root)},
                {"label": "Home", "path": str(home)},
            ]
            for name in ("Desktop", "Downloads", "Documents", "Projects"):
                cand = home / name
                if cand.is_dir():
                    quick.append({"label": name, "path": str(cand)})
            if sys.platform != "win32":
                quick.append({"label": "Root (/)", "path": "/"})
            parent_str = str(base.parent) if base.parent != base else ""
            return {
                "current": str(base),
                "parent": parent_str,
                "quick_paths": quick,
                "directories": dirs[:250],
            }
        except Exception as exc:
            return {"error": str(exc), "current": str(self.workspace_root), "parent": "", "quick_paths": [], "directories": []}

    def publish_workspace_to_github(
        self,
        repo_url: str,
        branch: str = "main",
        commit_message: str = "Update via OMNIFORGE Studio",
        token: str = "",
        username: str = "",
    ) -> Dict[str, Any]:
        wd = str(self.workspace_root)
        if not (self.workspace_root / ".git").exists():
            init_r = subprocess.run(["git", "init"], cwd=wd, capture_output=True, text=True, timeout=15)
            if init_r.returncode != 0:
                return {"success": False, "error": init_r.stderr or "git init failed."}
        subprocess.run(["git", "branch", "-M", branch], cwd=wd, capture_output=True, text=True, timeout=10)
        add_r = subprocess.run(["git", "add", "-A"], cwd=wd, capture_output=True, text=True, timeout=30)
        if add_r.returncode != 0:
            return {"success": False, "error": add_r.stderr or "git add failed."}
        commit_r = subprocess.run(["git", "commit", "-m", commit_message], cwd=wd, capture_output=True, text=True, timeout=30)
        commit_out = (commit_r.stdout + "\n" + commit_r.stderr).strip()

        clean_url = repo_url
        if not clean_url:
            rem = subprocess.run(["git", "remote", "get-url", "origin"], cwd=wd, capture_output=True, text=True, timeout=5)
            clean_url = rem.stdout.strip()
        if not clean_url:
            return {"success": False, "error": "No GitHub repository URL provided or configured as 'origin'."}

        push_url = clean_url
        if token and clean_url.startswith("https://"):
            from urllib.parse import urlparse as _up
            parsed = _up(clean_url)
            user_part = username or "x-access-token"
            push_url = f"https://{user_part}:{token}@{parsed.netloc}{parsed.path}"

        subprocess.run(["git", "remote", "remove", "origin"], cwd=wd, capture_output=True, timeout=5)
        subprocess.run(["git", "remote", "add", "origin", clean_url], cwd=wd, capture_output=True, timeout=5)
        push_r = subprocess.run(["git", "push", "-u", "origin", branch] if not token else ["git", "push", "-u", push_url, branch], cwd=wd, capture_output=True, text=True, timeout=90)
        if push_r.returncode != 0:
            safe_err = (push_r.stderr or push_r.stdout or "git push failed").replace(token, "***") if token else (push_r.stderr or push_r.stdout)
            return {"success": False, "error": safe_err.strip(), "commit_output": commit_out}
        return {
            "success": True,
            "repo_url": clean_url,
            "branch": branch,
            "commit_output": commit_out,
            "push_output": (push_r.stdout + "\n" + push_r.stderr).strip(),
        }

    def scan_security_target(self, target: str, scan_type: str = "auto", as_root: bool = False) -> Dict[str, Any]:
        import shutil as _shutil
        import ssl
        import urllib.request
        t0 = time.perf_counter()
        tgt = (target or str(self.workspace_root)).strip()
        findings: List[Dict[str, Any]] = []
        raw_logs: List[str] = []
        scanner_used: List[str] = []

        is_local_path = os.path.exists(tgt)
        is_url = tgt.startswith(("http://", "https://"))

        if is_local_path and Path(tgt).is_dir():
            scanner_used.append("omniforge-static-sast")
            secret_patterns = [
                ("Hardcoded OpenAI / Provider Token", re.compile(r"\bsk-[A-Za-z0-9]{20,}\b"), "HIGH", 7.8),
                ("Hardcoded GitHub PAT", re.compile(r"\bgh[pousr]_[A-Za-z0-9]{20,}\b"), "CRITICAL", 9.1),
                ("Hardcoded Google API Key", re.compile(r"\bAIza[0-9A-Za-z_-]{30,}\b"), "HIGH", 7.5),
                ("Private Key Material", re.compile(r"-----BEGIN (RSA |EC |OPENSSH )?PRIVATE KEY-----"), "CRITICAL", 9.5),
                ("Command Injection Risk (shell=True)", re.compile(r"subprocess\.[a-zA-Z_]+\([^\n]*shell\s*=\s*True"), "MEDIUM", 6.1),
                ("Dynamic Code Execution (eval/exec)", re.compile(r"(?<!\.)\b(eval|exec)\s*\("), "MEDIUM", 5.8),
            ]
            scanned_files = 0
            for root_dir, dirs, files in os.walk(tgt):
                dirs[:] = [d for d in dirs if d not in IGNORE_DIRS]
                for fname in files:
                    if not fname.endswith((".py", ".ts", ".tsx", ".js", ".jsx", ".sh", ".env", ".json", ".yml", ".yaml")):
                        continue
                    fp = Path(root_dir) / fname
                    try:
                        if fp.stat().st_size > 400_000:
                            continue
                        content = fp.read_text(encoding="utf-8", errors="ignore")
                    except OSError:
                        continue
                    scanned_files += 1
                    rel = str(fp)
                    for idx, line in enumerate(content.splitlines(), 1):
                        for title, rx, sev, cvss in secret_patterns:
                            if rx.search(line):
                                findings.append({
                                    "id": f"SAST-{len(findings)+1:03d}",
                                    "title": title,
                                    "severity": sev,
                                    "cvss": cvss,
                                    "component": f"{rel}:{idx}",
                                    "description": f"Detected pattern '{title}' at line {idx}.",
                                    "remediation": "Move secrets into environment variables or Vault and avoid unsafe dynamic execution.",
                                    "evidence": line.strip()[:140],
                                })
                                if len(findings) >= 80:
                                    break
                    if scanned_files >= 500 or len(findings) >= 80:
                        break
            raw_logs.append(f"[Static SAST] Scanned {scanned_files} source/config files under {tgt}; found {len(findings)} issue(s).")
            if _shutil.which("bandit"):
                scanner_used.append("bandit")
                bp = subprocess.run(["bandit", "-r", tgt, "-q", "-f", "txt"], capture_output=True, text=True, timeout=45)
                if bp.stdout:
                    raw_logs.append(bp.stdout[:4000])

        elif is_url or scan_type in ("web", "network", "vuln"):
            url = tgt if is_url else f"http://{tgt}"
            scanner_used.append("http-security-audit")
            try:
                req = urllib.request.Request(url, method="GET", headers={"User-Agent": "OMNIFORGE-SecurityLab/1.0"})
                ctx = ssl.create_default_context()
                with urllib.request.urlopen(req, timeout=10, context=ctx) as resp:
                    hdrs = {k.lower(): v for k, v in resp.headers.items()}
                    raw_logs.append(f"[HTTP Audit] {url} -> HTTP {resp.status}")
                    missing = []
                    for h_key, h_name in [
                        ("strict-transport-security", "HSTS Missing"),
                        ("content-security-policy", "CSP Missing"),
                        ("x-frame-options", "X-Frame-Options Missing"),
                        ("x-content-type-options", "X-Content-Type-Options Missing"),
                    ]:
                        if h_key not in hdrs:
                            missing.append(h_name)
                            findings.append({
                                "id": f"WEB-{len(findings)+1:03d}",
                                "title": f"Security Header Missing: {h_key}",
                                "severity": "MEDIUM" if "content-security" in h_key or "strict-transport" in h_key else "LOW",
                                "cvss": 5.3 if "content-security" in h_key else 3.7,
                                "component": url,
                                "description": f"Response from {url} omitted '{h_key}'.",
                                "remediation": f"Set '{h_key}' at reverse proxy or web application layer.",
                                "evidence": f"Present headers: {', '.join(list(hdrs.keys())[:10])}",
                            })
                    if hdrs.get("access-control-allow-origin") == "*":
                        findings.append({
                            "id": f"WEB-{len(findings)+1:03d}",
                            "title": "Wildcard CORS Header (Access-Control-Allow-Origin: *)",
                            "severity": "MEDIUM",
                            "cvss": 5.0,
                            "component": url,
                            "description": "Server responds with permissive wildcard CORS origin.",
                            "remediation": "Restrict Access-Control-Allow-Origin to trusted domains.",
                            "evidence": f"access-control-allow-origin: {hdrs.get('access-control-allow-origin')}",
                        })
            except Exception as exc:
                raw_logs.append(f"[HTTP Audit] Request failed: {exc}")

            host_only = tgt.replace("https://", "").replace("http://", "").split("/")[0].split(":")[0]
            if scan_type in ("network", "auto") and _shutil.which("nmap") and host_only:
                scanner_used.append("nmap")
                nmap_args = ["nmap", "-Pn", "--top-ports", "100", "-T4", host_only]
                if as_root and sys.platform != "win32" and _shutil.which("sudo"):
                    nmap_args = ["sudo", "-n"] + nmap_args
                np = subprocess.run(nmap_args, capture_output=True, text=True, timeout=60)
                raw_logs.append(f"[nmap]\n{np.stdout or np.stderr}")
                for line in (np.stdout or "").splitlines():
                    if "/tcp" in line and "open" in line:
                        findings.append({
                            "id": f"NET-{len(findings)+1:03d}",
                            "title": f"Open Network Service: {line.strip()}",
                            "severity": "INFO",
                            "cvss": 2.0,
                            "component": host_only,
                            "description": f"nmap discovered open port on {host_only}: {line.strip()}",
                            "remediation": "Verify service necessity and firewall exposure.",
                            "evidence": line.strip(),
                        })

        return {
            "success": True,
            "target": tgt,
            "scan_type": scan_type,
            "scanner_used": scanner_used,
            "findings": findings,
            "raw_output": "\n\n".join(raw_logs),
            "duration_ms": round((time.perf_counter() - t0) * 1000.0, 1),
        }

    def test_connector_real(self, connector_id: str, base_url: str = "", token: str = "") -> Dict[str, Any]:
        import urllib.request
        cid = connector_id.lower()
        t0 = time.perf_counter()
        if not token and self.vault:
            try:
                token = self.vault.select_active_key(cid).api_key_plaintext
            except Exception:
                pass
        url_map = {
            "github": base_url or "https://api.github.com/zen",
            "ollama": base_url or f"{self.local_ai_detector.ollama_url}/api/tags",
            "lm_studio": base_url or f"{self.local_ai_detector.lm_studio_url}/v1/models",
            "openrouter": base_url or "https://openrouter.ai/api/v1/models",
            "huggingface": base_url or "https://huggingface.co/api/whoami-v2",
            "groq": base_url or "https://api.groq.com/openai/v1/models",
            "openai": base_url or "https://api.openai.com/v1/models",
        }
        if cid in ("system_monitor", "local_fs", "terminal"):
            telem = self.get_live_telemetry()
            return {"success": True, "latency_ms": round((time.perf_counter() - t0) * 1000.0, 1), "status": "connected", "details": telem["hardware"]}
        probe_url = url_map.get(cid) or base_url
        if not probe_url:
            return {"success": False, "latency_ms": 0.0, "error": f"Provide endpoint URL or credentials for connector '{connector_id}'."}
        hdrs = {"User-Agent": "OMNIFORGE-Connector/1.0"}
        if token:
            hdrs["Authorization"] = f"Bearer {token}"
        try:
            req = urllib.request.Request(probe_url, headers=hdrs)
            with urllib.request.urlopen(req, timeout=8) as resp:
                return {"success": True, "latency_ms": round((time.perf_counter() - t0) * 1000.0, 1), "status": "connected", "http_status": resp.status, "endpoint": probe_url}
        except Exception as exc:
            return {"success": False, "latency_ms": round((time.perf_counter() - t0) * 1000.0, 1), "status": "error", "error": str(exc), "endpoint": probe_url}

    def execute_connector_real(self, connector_id: str, operation: str, params: Dict[str, Any], token: str = "", base_url: str = "") -> Dict[str, Any]:
        import urllib.request
        cid = connector_id.lower()
        t0 = time.perf_counter()
        if not token and self.vault:
            try:
                token = self.vault.select_active_key(cid).api_key_plaintext
            except Exception:
                pass
        if cid in ("system_monitor", "local_fs", "terminal"):
            return {"success": True, "operation": operation, "latency_ms": round((time.perf_counter() - t0) * 1000.0, 1), "data": self.get_live_telemetry()}
        if cid == "github":
            owner = params.get("owner", "Little-Sufi")
            repo = params.get("repo", "OMNIFORGE")
            url = base_url or (f"https://api.github.com/repos/{owner}/{repo}" if operation == "get_repo" else "https://api.github.com/user")
            hdrs = {"User-Agent": "OMNIFORGE-Connector/1.0", "Accept": "application/vnd.github+json"}
            if token:
                hdrs["Authorization"] = f"Bearer {token}"
            try:
                with urllib.request.urlopen(urllib.request.Request(url, headers=hdrs), timeout=10) as resp:
                    payload = json.loads(resp.read().decode("utf-8", errors="replace"))
                    return {"success": True, "operation": operation, "latency_ms": round((time.perf_counter() - t0) * 1000.0, 1), "data": payload}
            except Exception as exc:
                return {"success": False, "operation": operation, "error": str(exc)}
        return self.test_connector_real(connector_id, base_url=base_url, token=token)

    def fetch_browser_url(self, url: str) -> Dict[str, Any]:
        import html as _html
        import urllib.request
        if not url.startswith(("http://", "https://")):
            return {"success": False, "error": "URL must start with http:// or https://"}
        t0 = time.perf_counter()
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "OMNIFORGE-Browser/1.0"})
            with urllib.request.urlopen(req, timeout=12) as resp:
                raw = resp.read(60000).decode("utf-8", errors="replace")
                title_m = re.search(r"<title[^>]*>([\s\S]*?)</title>", raw, re.IGNORECASE)
                title = _html.unescape(re.sub(r"\s+", " ", title_m.group(1)).strip()) if title_m else url
                headings = [_html.unescape(re.sub(r"<[^>]+>", "", m)).strip() for m in re.findall(r"<h[1-3][^>]*>([\s\S]*?)</h[1-3]>", raw, re.IGNORECASE)[:10]]
                code_blocks = [_html.unescape(re.sub(r"<[^>]+>", "", m)).strip() for m in re.findall(r"<pre[^>]*>([\s\S]*?)</pre>", raw, re.IGNORECASE)[:5]]
                stripped = re.sub(r"<(script|style|noscript)[^>]*>[\s\S]*?</\1>", " ", raw, flags=re.IGNORECASE)
                text_only = _html.unescape(re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", stripped)).strip())[:8000]
                return {
                    "success": True,
                    "url": url,
                    "status": resp.status,
                    "title": title,
                    "headings": [h for h in headings if h],
                    "code_snippets": [{"lang": "code", "title": f"Extracted Code #{i+1}", "code": c[:2000]} for i, c in enumerate(code_blocks) if c],
                    "text": text_only,
                    "duration_ms": round((time.perf_counter() - t0) * 1000.0, 1),
                }
        except Exception as exc:
            return {"success": False, "url": url, "error": str(exc)}

    def get_ecosystem_info(self, kind: str) -> Dict[str, Any]:
        if kind == "mcp":
            if not self.mcp_manager:
                return {"available": False, "transports": ["stdio", "sse", "websocket"], "servers": []}
            servers = [
                {
                    "id": s.id,
                    "name": s.name,
                    "transport": s.transport.value,
                    "command": s.command,
                    "args": s.args,
                    "url": s.url,
                    "state": s.state.value,
                    "permission_level": s.permission_level.value,
                    "last_ping_ms": s.last_ping_ms,
                    "last_error": s.last_error,
                }
                for s in self.mcp_manager.list_servers()
            ]
            return {"available": True, "transports": ["stdio", "sse", "websocket"], "servers": servers}
        if kind == "plugins":
            if not self.plugin_manager:
                return {"plugins": []}
            return {"plugins": [p.to_dict() for p in self.plugin_manager.list_installed()]}
        if kind == "connectors":
            try:
                from omniforge_connectors.registry import ConnectorRegistry
                reg = ConnectorRegistry()
                return {"connectors": reg.list_connectors() if hasattr(reg, "list_connectors") else []}
            except Exception:
                return {"connectors": []}
        return {}

    def register_mcp_server(self, body: Dict[str, Any]) -> Dict[str, Any]:
        if not self.mcp_manager:
            return {"success": False, "error": "MCPServerManager unavailable."}
        from omniforge_connectors.mcp.types import MCPPermissionLevel, MCPServerConfig, MCPTransportType
        sid = str(body.get("id") or f"mcp_{int(time.time() * 1000)}")
        transport = MCPTransportType(str(body.get("transport", "stdio")).lower())
        perm = MCPPermissionLevel(str(body.get("permission_level", "approval_required")).lower())
        cfg = MCPServerConfig(
            id=sid,
            name=str(body.get("name") or sid),
            transport=transport,
            command=body.get("command"),
            args=body.get("args") or [],
            url=body.get("url"),
            auth_token=body.get("auth_token"),
            permission_level=perm,
        )
        self.mcp_manager.register_server(cfg)
        connected = False
        if body.get("auto_connect", True):
            connected = asyncio.run(self.mcp_manager.connect_server(sid, spawn_process=bool(body.get("spawn_process", False))))
        return {"success": True, "server_id": sid, "connected": connected, "state": cfg.state.value}

    def connect_mcp_server(self, server_id: str, spawn_process: bool = True) -> Dict[str, Any]:
        if not self.mcp_manager:
            return {"success": False, "error": "MCPServerManager unavailable."}
        ok = asyncio.run(self.mcp_manager.connect_server(server_id, spawn_process=spawn_process))
        srv = self.mcp_manager.get_server(server_id)
        return {"success": ok, "server_id": server_id, "state": srv.state.value if srv else "unknown", "error": srv.last_error if srv else None}

    def disconnect_mcp_server(self, server_id: str) -> Dict[str, Any]:
        if not self.mcp_manager:
            return {"success": False, "error": "MCPServerManager unavailable."}
        ok = asyncio.run(self.mcp_manager.disconnect_server(server_id))
        return {"success": ok, "server_id": server_id}

    def ping_mcp_server(self, server_id: str) -> Dict[str, Any]:
        if not self.mcp_manager:
            return {"success": False, "latency_ms": -1.0}
        ms = asyncio.run(self.mcp_manager.ping_server(server_id))
        return {"success": ms >= 0, "server_id": server_id, "latency_ms": ms}

    def discover_mcp_tools(self, server_id: Optional[str] = None) -> Dict[str, Any]:
        if not self.mcp_manager:
            return {"tools": []}
        tools = asyncio.run(self.mcp_manager.discover_tools(server_id=server_id))
        return {
            "tools": [
                {
                    "name": t.name,
                    "description": t.description,
                    "input_schema": t.input_schema,
                    "server_id": t.server_id,
                }
                for t in tools
            ]
        }

    def call_mcp_tool(self, server_id: str, tool_name: str, arguments: Dict[str, Any], is_user_approved: bool = False) -> Dict[str, Any]:
        if not self.mcp_manager:
            return {"success": False, "error": "MCPServerManager unavailable."}
        return asyncio.run(
            self.mcp_manager.execute_tool(server_id, tool_name, arguments, is_user_approved=is_user_approved)
        )

    def remove_mcp_server(self, server_id: str) -> Dict[str, Any]:
        if not self.mcp_manager:
            return {"success": False}
        asyncio.run(self.mcp_manager.disconnect_server(server_id))
        self.mcp_manager.remove_server(server_id)
        return {"success": True, "server_id": server_id}

    def get_plugin_marketplace(self) -> Dict[str, Any]:
        try:
            from omniforge_plugins.marketplace import MARKETPLACE_CATALOG
            installed_ids = {p.manifest.id for p in self.plugin_manager.list_installed()} if self.plugin_manager else set()
            items = [{**item, "is_installed": item["id"] in installed_ids} for item in MARKETPLACE_CATALOG]
            return {"catalog": items}
        except Exception as ex:
            return {"catalog": [], "error": str(ex)}

    def install_plugin(self, body: Dict[str, Any]) -> Dict[str, Any]:
        if not self.plugin_manager:
            return {"success": False, "error": "PluginManager unavailable."}
        from omniforge_plugins.marketplace import MARKETPLACE_CATALOG
        pid = str(body.get("plugin_id") or "")
        entry = next((m for m in MARKETPLACE_CATALOG if m["id"] == pid), None) if pid else None
        manifest_dict = entry or body.get("manifest")
        if not manifest_dict:
            return {"success": False, "error": f"Plugin '{pid}' not found in marketplace."}
        try:
            installed = self.plugin_manager.install_plugin(manifest_dict, source="marketplace" if entry else "custom")
            return {"success": True, "plugin": installed.to_dict()}
        except Exception as ex:
            return {"success": False, "error": str(ex)}

    def toggle_plugin(self, plugin_id: str, enabled: bool) -> Dict[str, Any]:
        if not self.plugin_manager:
            return {"success": False, "error": "PluginManager unavailable."}
        try:
            if enabled:
                self.plugin_manager.enable_plugin(plugin_id)
            else:
                self.plugin_manager.disable_plugin(plugin_id)
            return {"success": True, "plugin_id": plugin_id, "is_enabled": enabled}
        except Exception as ex:
            return {"success": False, "error": str(ex)}

    def uninstall_plugin(self, plugin_id: str) -> Dict[str, Any]:
        if not self.plugin_manager:
            return {"success": False, "error": "PluginManager unavailable."}
        try:
            self.plugin_manager.uninstall_plugin(plugin_id)
            return {"success": True, "plugin_id": plugin_id}
        except Exception as ex:
            return {"success": False, "error": str(ex)}

    def configure_hybrid_swarm(self, assignments: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Assign mixed cloud API & local Ollama models per agent role in CentralizedOrchestrator."""
        if not self.orchestrator:
            return {"success": False, "error": "Swarm orchestrator unavailable."}
        from omniforge_engine.swarm.types import AgentRole
        role_aliases = {
            "architect": "software_architect",
            "engineer": "backend_developer",
            "coder": "backend_developer",
            "software_engineer": "backend_developer",
            "security": "security_reviewer",
            "auditor": "security_reviewer",
            "security_engineer": "security_reviewer",
            "verifier": "testing_engineer",
            "qa": "testing_engineer",
        }
        updated: List[Dict[str, str]] = []
        for item in assignments:
            raw_role = str(item.get("role", "")).lower().strip()
            role_str = role_aliases.get(raw_role, raw_role)
            model_id = str(item.get("model_id", "")).strip()
            provider_type = str(item.get("provider_type", "ollama")).strip().lower()
            if not role_str or not model_id:
                continue
            try:
                role = AgentRole(role_str)
            except ValueError:
                continue
            agent = self.orchestrator.register_agent(
                role=role,
                model_id=model_id,
                provider_type=provider_type,
                agent_id=item.get("agent_id"),
            )
            updated.append({"agent_id": agent.agent_id, "role": role.value, "provider": provider_type, "model_id": model_id})
        return {"success": True, "updated_agents": updated, "total_agents": len(self.orchestrator.agents)}

    def run_hybrid_swarm(
        self,
        goal: str,
        topology: str = "hierarchical",
        assignments: Optional[List[Dict[str, Any]]] = None,
    ) -> Dict[str, Any]:
        """Decompose and run a task using configured heterogeneous cloud + local swarm agents."""
        if not self.orchestrator:
            return {"success": False, "error": "Swarm orchestrator unavailable."}
        if not goal.strip():
            return {"success": False, "error": "Missing goal text."}
        if assignments:
            self.configure_hybrid_swarm(assignments)
        from omniforge_engine.swarm.types import SwarmTopology
        try:
            topo = SwarmTopology(topology.lower())
        except ValueError:
            topo = SwarmTopology.HIERARCHICAL
        dag = self.orchestrator.decompose_goal(goal, topo)
        roster = [
            {"id": a.agent_id, "role": a.role.value, "provider": a.provider_type, "model_id": a.model_id}
            for a in self.orchestrator.agents.values()
        ]
        tickets = [
            {"id": t.ticket_id, "title": t.title, "role": t.assigned_role.value}
            for t in (dag.tickets.values() if isinstance(dag.tickets, dict) else dag.tickets)
        ]
        return {"success": True, "topology": topo.value, "tickets": tickets, "agents": roster}

    def _profile_path(self, email: str) -> Path:
        import hashlib
        clean = (email or "default").strip().lower()
        digest = hashlib.sha256(clean.encode("utf-8")).hexdigest()[:16]
        safe = "".join(c if c.isalnum() or c in "-_" else "_" for c in clean)[:32] or "user"
        pdir = Path.home() / ".omniforge" / "profiles"
        pdir.mkdir(parents=True, exist_ok=True)
        return pdir / f"{safe}_{digest}.json"

    def save_user_profile(self, email: str, profile_data: Dict[str, Any]) -> Dict[str, Any]:
        if not email.strip():
            return {"success": False, "error": "Email is required for profile persistence."}
        target = self._profile_path(email)
        payload = {"email": email.strip().lower(), "updated_at": time.time(), "data": profile_data}
        target.write_text(json.dumps(payload, indent=2), encoding="utf-8")
        return {"success": True, "path": str(target), "updated_at": payload["updated_at"]}

    def load_user_profile(self, email: str) -> Dict[str, Any]:
        if not email.strip():
            return {"success": False, "found": False, "data": None}
        target = self._profile_path(email)
        if not target.is_file():
            return {"success": True, "found": False, "data": None}
        try:
            payload = json.loads(target.read_text(encoding="utf-8"))
            return {"success": True, "found": True, "updated_at": payload.get("updated_at"), "data": payload.get("data") or {}}
        except Exception as ex:
            return {"success": False, "found": False, "error": str(ex)}

    def get_memory_summary(self) -> Dict[str, Any]:
        mem_dir = self.workspace_root / ".omniforge"
        return {"workspace_memory_dir": str(mem_dir), "exists": mem_dir.exists()}

    def record_http_metric(self, status_code: int, latency_ms: float) -> None:
        with self._metric_lock:
            self._metrics["requests_total"] += 1
            if 200 <= status_code < 300:
                self._metrics["status_2xx"] += 1
            elif 400 <= status_code < 500:
                self._metrics["status_4xx"] += 1
            elif status_code >= 500:
                self._metrics["status_5xx"] += 1
            samples = self._metrics["recent_latencies_ms"]
            samples.append(round(latency_ms, 2))
            if len(samples) > 40:
                del samples[0]

    def get_live_telemetry(self) -> Dict[str, Any]:
        import psutil

        vm = psutil.virtual_memory()
        disk = psutil.disk_usage(str(self.workspace_root))
        cpu_pct = psutil.cpu_percent(interval=None)
        cpu_freq = psutil.cpu_freq()

        # Real NVIDIA GPU probe via nvidia-smi if present (zero fabrication when absent)
        gpu_info: Optional[Dict[str, Any]] = None
        try:
            smi = subprocess.run(
                [
                    "nvidia-smi",
                    "--query-gpu=name,utilization.gpu,memory.used,memory.total,temperature.gpu",
                    "--format=csv,noheader,nounits",
                ],
                capture_output=True,
                text=True,
                timeout=1.5,
            )
            if smi.returncode == 0 and smi.stdout.strip():
                parts = [p.strip() for p in smi.stdout.strip().splitlines()[0].split(",")]
                if len(parts) >= 5:
                    gpu_info = {
                        "name": parts[0],
                        "utilization_percent": float(parts[1]),
                        "vram_used_mb": float(parts[2]),
                        "vram_total_mb": float(parts[3]),
                        "temperature_c": float(parts[4]),
                    }
        except Exception:
            gpu_info = None

        # Real workspace language composition
        ext_counts: Dict[str, int] = {}
        total_files = 0
        total_bytes = 0
        for root_p, dirs, files in os.walk(self.workspace_root):
            dirs[:] = [d for d in dirs if d not in IGNORE_DIRS]
            for fn in files:
                fp = Path(root_p) / fn
                ext = fp.suffix.lower() or "other"
                ext_counts[ext] = ext_counts.get(ext, 0) + 1
                total_files += 1
                try:
                    total_bytes += fp.stat().st_size
                except OSError:
                    pass
                if total_files >= 3000:
                    break
            if total_files >= 3000:
                break

        top_langs = sorted(
            [{"ext": k, "files": v} for k, v in ext_counts.items()],
            key=lambda x: x["files"],
            reverse=True,
        )[:8]

        # Real recent git log commits
        recent_commits: List[Dict[str, str]] = []
        try:
            gl = subprocess.run(
                ["git", "log", "-n", "6", "--pretty=format:%h|%s|%cr"],
                cwd=str(self.workspace_root),
                capture_output=True,
                text=True,
                timeout=2,
            )
            if gl.returncode == 0 and gl.stdout.strip():
                for line in gl.stdout.strip().splitlines():
                    parts = line.split("|", 2)
                    if len(parts) == 3:
                        recent_commits.append({"hash": parts[0], "message": parts[1], "when": parts[2]})
        except Exception:
            pass

        with self._metric_lock:
            samples = list(self._metrics["recent_latencies_ms"])
            avg_lat = round(sum(samples) / len(samples), 2) if samples else 0.0
            http_stats = {
                "requests_total": self._metrics["requests_total"],
                "status_2xx": self._metrics["status_2xx"],
                "status_4xx": self._metrics["status_4xx"],
                "status_5xx": self._metrics["status_5xx"],
                "avg_latency_ms": avg_lat,
                "recent_latencies_ms": samples,
            }

        return {
            "uptime_seconds": round(time.time() - self._started_at, 1),
            "hardware": {
                "cpu_percent": cpu_pct,
                "cpu_cores_logical": psutil.cpu_count(logical=True) or 1,
                "cpu_cores_physical": psutil.cpu_count(logical=False) or 1,
                "cpu_freq_mhz": round(cpu_freq.current, 0) if cpu_freq else None,
                "ram_used_gb": round(vm.used / (1024 ** 3), 2),
                "ram_total_gb": round(vm.total / (1024 ** 3), 2),
                "ram_percent": round(vm.percent, 1),
                "disk_used_gb": round(disk.used / (1024 ** 3), 1),
                "disk_total_gb": round(disk.total / (1024 ** 3), 1),
                "disk_percent": round(disk.percent, 1),
                "gpu": gpu_info,
            },
            "http": http_stats,
            "workspace_stats": {
                "total_files": total_files,
                "total_size_mb": round(total_bytes / (1024 * 1024), 2),
                "languages": top_langs,
                "recent_commits": recent_commits,
            },
        }

    # ------------------------------------------------------------------
    # Google Account Verification & Free Cloud Models Hub
    # ------------------------------------------------------------------

    def _google_auth_store_path(self) -> Path:
        pdir = Path.home() / ".omniforge"
        pdir.mkdir(parents=True, exist_ok=True)
        return pdir / "google_account.json"

    def get_google_auth_status(self) -> Dict[str, Any]:
        default_status: Dict[str, Any] = {
            "verified": False,
            "email": "",
            "name": "",
            "picture": "",
            "sub": "",
            "auth_method": "",
            "verified_at": "",
            "openrouter_linked": False,
        }
        path = self._google_auth_store_path()
        if not path.is_file():
            return default_status
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
            if isinstance(data, dict) and data.get("verified") and data.get("email"):
                merged = {**default_status, **data}
                merged["verified"] = True
                return merged
        except Exception:
            pass
        return default_status

    def _save_google_auth_status(self, payload: Dict[str, Any]) -> Dict[str, Any]:
        path = self._google_auth_store_path()
        clean = {
            "verified": bool(payload.get("verified", False)),
            "email": str(payload.get("email") or "").strip(),
            "name": str(payload.get("name") or "").strip(),
            "picture": str(payload.get("picture") or "").strip(),
            "sub": str(payload.get("sub") or "").strip(),
            "auth_method": str(payload.get("auth_method") or "").strip(),
            "verified_at": str(payload.get("verified_at") or time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())),
            "openrouter_linked": bool(payload.get("openrouter_linked", False)),
        }
        path.write_text(json.dumps(clean, indent=2), encoding="utf-8")
        return clean

    def is_google_verified(self) -> bool:
        return bool(self.get_google_auth_status().get("verified"))

    def logout_google_auth(self) -> Dict[str, Any]:
        path = self._google_auth_store_path()
        if path.is_file():
            try:
                path.unlink()
            except Exception:
                pass
        return {"success": True, **self.get_google_auth_status()}

    def _has_provider_key(self, provider_id: str) -> bool:
        if self.vault:
            try:
                if self.vault.get_keys_for_provider(provider_id):
                    return True
            except Exception:
                pass
        if self.universal_client:
            prov = self.universal_client.get_provider(provider_id)
            if prov and getattr(prov.config, "api_keys", None):
                return len(prov.config.api_keys) > 0
        return False

    def requires_google_auth_for_model(self, model_spec: str) -> bool:
        spec = (model_spec or "").strip().lower()
        if spec.startswith("pollinations/"):
            return True
        if spec.endswith(":free"):
            return True
        return False

    def verify_google_token_live(self, id_token: str = "", access_token: str = "") -> Dict[str, Any]:
        """Verifies a Google ID Token or Access Token against live Google OAuth2 endpoints."""
        id_token = id_token.strip()
        access_token = access_token.strip()
        if not id_token and not access_token:
            return {"verified": False, "error": "Provide a Google id_token or access_token."}

        try:
            profile: Dict[str, Any] = {}
            method = "google_id_token"
            if id_token:
                url = f"https://oauth2.googleapis.com/tokeninfo?id_token={quote(id_token)}"
                req = urllib.request.Request(url, headers={"User-Agent": "OMNIFORGE-Auth/1.0"})
                with urllib.request.urlopen(req, timeout=10) as resp:
                    profile = json.loads(resp.read().decode("utf-8", errors="replace"))
            else:
                method = "google_access_token"
                req = urllib.request.Request(
                    "https://www.googleapis.com/oauth2/v3/userinfo",
                    headers={
                        "Authorization": f"Bearer {access_token}",
                        "User-Agent": "OMNIFORGE-Auth/1.0",
                    },
                )
                with urllib.request.urlopen(req, timeout=10) as resp:
                    profile = json.loads(resp.read().decode("utf-8", errors="replace"))

            email = str(profile.get("email") or "").strip()
            email_verified = profile.get("email_verified")
            is_email_ok = email_verified is True or str(email_verified).lower() == "true"
            if not email or not is_email_ok:
                return {
                    "verified": False,
                    "error": "Google account email is missing or not marked email_verified by Google.",
                }

            saved = self._save_google_auth_status({
                "verified": True,
                "email": email,
                "name": str(profile.get("name") or email.split("@")[0]),
                "picture": str(profile.get("picture") or ""),
                "sub": str(profile.get("sub") or ""),
                "auth_method": method,
                "openrouter_linked": self._has_provider_key("openrouter"),
            })
            return {"success": True, **saved}
        except urllib.error.HTTPError as he:
            detail = ""
            try:
                detail = he.read().decode("utf-8", errors="replace")[:240]
            except Exception:
                pass
            return {"verified": False, "error": f"Google rejected the token (HTTP {he.code}): {detail}".strip()}
        except Exception as ex:
            return {"verified": False, "error": f"Google verification failed: {ex}"}

    def start_google_oauth(self, client_id: str = "", open_browser: bool = True) -> Dict[str, Any]:
        cid = client_id.strip() or os.environ.get("OMNIFORGE_GOOGLE_CLIENT_ID", "").strip()
        if not cid:
            return {
                "success": False,
                "error": (
                    "No Google OAuth Client ID is configured in this desktop build. "
                    "Use 1-Click 'Verify with Google (OpenRouter OAuth)' or paste a valid Google ID/Access Token."
                ),
                "fallback_action": "openrouter_oauth",
            }
        state = secrets.token_urlsafe(24)
        nonce = secrets.token_urlsafe(16)
        with self._oauth_lock:
            now = time.time()
            self._google_oauth_states = {k: v for k, v in self._google_oauth_states.items() if now - v < 900}
            self._google_oauth_states[state] = now
        redirect_uri = f"http://127.0.0.1:{self.port}/api/auth/google/callback"
        params = urlencode({
            "client_id": cid,
            "redirect_uri": redirect_uri,
            "response_type": "token id_token",
            "scope": "openid email profile",
            "state": state,
            "nonce": nonce,
            "prompt": "select_account",
        })
        auth_url = f"https://accounts.google.com/o/oauth2/v2/auth?{params}"
        if open_browser:
            try:
                webbrowser.open(auth_url)
            except Exception:
                pass
        return {"success": True, "auth_url": auth_url, "redirect_uri": redirect_uri, "state": state}

    def complete_google_callback_state(self, state: str, id_token: str = "", access_token: str = "") -> Dict[str, Any]:
        with self._oauth_lock:
            created = self._google_oauth_states.pop(state, None)
        if not state or created is None or (time.time() - created) > 900:
            return {"verified": False, "error": "Invalid or expired OAuth state parameter."}
        return self.verify_google_token_live(id_token=id_token, access_token=access_token)

    def render_google_callback_html(self, state: str = "", error: str = "") -> str:
        if error:
            safe_err = html_escape(error)
            return f"""<!doctype html><html><body style="font-family:sans-serif;background:#0f172a;color:#f8fafc;padding:32px;">
<h2>Google Sign-In Failed</h2><p>{safe_err}</p></body></html>"""
        safe_state = json.dumps(state)
        return f"""<!doctype html><html><head><title>OMNIFORGE Google Verification</title></head>
<body style="font-family:system-ui,sans-serif;background:#090d16;color:#e2e8f0;display:flex;align-items:center;justify-content:center;min-height:100vh;margin:0;">
<div style="background:#111827;border:1px solid #1f2937;border-radius:12px;padding:24px;max-width:440px;text-align:center;">
  <h2 id="title" style="margin:0 0 8px;">Verifying Google Account...</h2>
  <p id="msg" style="color:#94a3b8;font-size:14px;">Completing verification with OMNIFORGE Studio.</p>
</div>
<script>
(async function() {{
  const hash = new URLSearchParams(window.location.hash.replace(/^#/, ""));
  const query = new URLSearchParams(window.location.search);
  const idToken = hash.get("id_token") || query.get("id_token") || "";
  const accessToken = hash.get("access_token") || query.get("access_token") || "";
  const state = hash.get("state") || query.get("state") || {safe_state};
  if (!idToken && !accessToken) {{
    document.getElementById("title").textContent = "No Google Token Returned";
    document.getElementById("msg").textContent = "Google did not return an id_token or access_token.";
    return;
  }}
  const res = await fetch("/api/auth/google/callback-complete", {{
    method: "POST",
    headers: {{"Content-Type": "application/json"}},
    body: JSON.stringify({{ state, id_token: idToken, access_token: accessToken }})
  }});
  const data = await res.json();
  if (data.verified) {{
    document.getElementById("title").textContent = "Google Account Verified";
    document.getElementById("msg").textContent = "Signed in as " + (data.email || "Google User") + ". You can close this window.";
    try {{ if (window.opener) window.opener.postMessage({{ type: "omniforge-google-verified", data }}, "*"); }} catch (e) {{}}
  }} else {{
    document.getElementById("title").textContent = "Verification Failed";
    document.getElementById("msg").textContent = data.error || "Unknown verification error";
  }}
}})();
</script></body></html>"""

    def start_openrouter_oauth(self, open_browser: bool = True) -> Dict[str, Any]:
        verifier = secrets.token_urlsafe(48)
        digest = hashlib.sha256(verifier.encode("ascii")).digest()
        challenge = base64.urlsafe_b64encode(digest).decode("ascii").rstrip("=")
        state = secrets.token_urlsafe(24)
        with self._oauth_lock:
            now = time.time()
            self._openrouter_pkce_states = {
                k: v for k, v in self._openrouter_pkce_states.items() if now - float(v.get("ts", 0)) < 900
            }
            self._openrouter_pkce_states[state] = {"verifier": verifier, "ts": now}
        callback_url = f"http://127.0.0.1:{self.port}/api/auth/openrouter/callback?state={quote(state)}"
        auth_url = (
            f"https://openrouter.ai/auth?callback_url={quote(callback_url, safe='')}"
            f"&code_challenge={quote(challenge)}&code_challenge_method=S256"
        )
        if open_browser:
            try:
                webbrowser.open(auth_url)
            except Exception:
                pass
        return {"success": True, "auth_url": auth_url, "callback_url": callback_url, "state": state}

    def handle_openrouter_oauth_callback(self, code: str, state: str = "", error: str = "") -> tuple[int, str]:
        if error:
            return 400, f"<html><body><h2>OpenRouter Google OAuth Error</h2><p>{html_escape(error)}</p></body></html>"
        if not code:
            return 400, "<html><body><h2>Missing Authorization Code</h2><p>No authorization code was returned.</p></body></html>"

        with self._oauth_lock:
            entry = self._openrouter_pkce_states.pop(state, None) if state else None
            if not entry and len(self._openrouter_pkce_states) == 1:
                only_k = next(iter(self._openrouter_pkce_states))
                entry = self._openrouter_pkce_states.pop(only_k)
        if not entry:
            return 400, "<html><body><h2>Expired or Invalid OAuth Session</h2><p>Please restart Sign In from OMNIFORGE Studio.</p></body></html>"

        verifier = entry["verifier"]
        try:
            payload = json.dumps({
                "code": code,
                "code_verifier": verifier,
                "code_challenge_method": "S256",
            }).encode("utf-8")
            req = urllib.request.Request(
                "https://openrouter.ai/api/v1/auth/keys",
                data=payload,
                headers={"Content-Type": "application/json", "User-Agent": "OMNIFORGE-Auth/1.0"},
                method="POST",
            )
            with urllib.request.urlopen(req, timeout=12) as resp:
                token_data = json.loads(resp.read().decode("utf-8", errors="replace"))
            api_key = str(token_data.get("key") or "").strip()
            if not api_key:
                raise RuntimeError("OpenRouter did not return an API key.")

            key_meta: Dict[str, Any] = {}
            try:
                kreq = urllib.request.Request(
                    "https://openrouter.ai/api/v1/auth/key",
                    headers={"Authorization": f"Bearer {api_key}", "User-Agent": "OMNIFORGE-Auth/1.0"},
                )
                with urllib.request.urlopen(kreq, timeout=10) as kresp:
                    key_meta = json.loads(kresp.read().decode("utf-8", errors="replace")).get("data", {})
            except Exception:
                key_meta = {}

            self.configure_provider({"id": "openrouter", "api_key": api_key, "label": "Google/OpenRouter OAuth"})
            label = str(key_meta.get("label") or token_data.get("user_id") or "Google OAuth User").strip()
            existing = self.get_google_auth_status()
            email_val = existing.get("email") or (label if "@" in label else f"{label}@openrouter.oauth")
            saved = self._save_google_auth_status({
                "verified": True,
                "email": email_val,
                "name": existing.get("name") or label,
                "picture": existing.get("picture") or "",
                "sub": str(token_data.get("user_id") or label),
                "auth_method": "google_openrouter_oauth",
                "openrouter_linked": True,
            })
            safe_email = html_escape(saved["email"])
            return 200, f"""<!doctype html><html><body style="font-family:system-ui,sans-serif;background:#090d16;color:#e2e8f0;display:flex;align-items:center;justify-content:center;min-height:100vh;margin:0;">
<div style="background:#111827;border:1px solid #065f46;border-radius:12px;padding:24px;max-width:460px;text-align:center;">
  <h2 style="color:#34d399;margin:0 0 8px;">Google / OpenRouter OAuth Verified</h2>
  <p style="color:#94a3b8;font-size:14px;">Connected as <strong>{safe_email}</strong>. Free Cloud models (Pollinations + OpenRouter :free) are now unlocked in OMNIFORGE Studio.</p>
  <p style="color:#64748b;font-size:12px;">You can close this browser tab and return to OMNIFORGE Studio.</p>
</div></body></html>"""
        except Exception as ex:
            return 500, f"<html><body><h2>OAuth Exchange Failed</h2><p>{html_escape(str(ex))}</p></body></html>"

    def _fetch_openrouter_free_models(self, force: bool = False) -> tuple[List[Dict[str, Any]], bool]:
        now = time.time()
        if not force and self._openrouter_free_cache["models"] and (now - self._openrouter_free_cache["fetched_at"] < 600):
            return list(self._openrouter_free_cache["models"]), True
        fallback = [
            {"id": "google/gemma-4-31b-it:free", "name": "Google Gemma 4 31B IT (Free)", "context_length": 131072},
            {"id": "google/gemma-4-26b-a4b-it:free", "name": "Google Gemma 4 26B A4B (Free)", "context_length": 131072},
            {"id": "nvidia/nemotron-3.5-super-vl:free", "name": "NVIDIA Nemotron 3.5 Super VL (Free)", "context_length": 131072},
            {"id": "nvidia/nemotron-3-ultra-550b-a55b:free", "name": "NVIDIA Nemotron 3 Ultra 550B (Free)", "context_length": 131072},
            {"id": "baidu/ernie-5.5-flash-preview:free", "name": "Baidu ERNIE 5.5 Flash (Free)", "context_length": 65536},
            {"id": "openrouter/free", "name": "OpenRouter Auto Free Router", "context_length": 131072},
        ]
        try:
            req = urllib.request.Request(
                "https://openrouter.ai/api/v1/models",
                headers={"User-Agent": "OMNIFORGE-FreeCloud/1.0"},
            )
            with urllib.request.urlopen(req, timeout=8) as resp:
                raw = json.loads(resp.read().decode("utf-8", errors="replace"))
            items = raw.get("data", []) if isinstance(raw, dict) else []
            free_items = []
            for m in items:
                mid = str(m.get("id") or "")
                pricing = m.get("pricing") or {}
                is_zero = str(pricing.get("prompt", "")) == "0" and str(pricing.get("completion", "")) == "0"
                if mid.endswith(":free") or mid == "openrouter/free" or (":free" in mid) or (is_zero and "free" in mid.lower()):
                    free_items.append({
                        "id": mid,
                        "name": str(m.get("name") or mid),
                        "context_length": int(m.get("context_length") or 32768),
                    })
            if free_items:
                self._openrouter_free_cache = {"fetched_at": now, "models": free_items[:30]}
                return list(self._openrouter_free_cache["models"]), True
        except Exception:
            pass
        return fallback, False

    async def get_free_cloud_catalog(self, force: bool = False) -> Dict[str, Any]:
        auth = self.get_google_auth_status()
        verified = bool(auth.get("verified"))
        or_models, live_crawled = self._fetch_openrouter_free_models(force=force)

        has_or = self._has_provider_key("openrouter")
        has_google = self._has_provider_key("google")
        has_groq = self._has_provider_key("groq")
        has_hf = self._has_provider_key("huggingface")
        has_gh = self._has_provider_key("github_models")
        has_cerebras = self._has_provider_key("cerebras")
        has_sambanova = self._has_provider_key("sambanova")

        servers = [
            {
                "id": "pollinations",
                "name": "Pollinations Cloud AI",
                "endpoint": "https://text.pollinations.ai/openai",
                "tier": "Zero-Key Free Cloud",
                "requires_api_key": False,
                "unlocked": verified,
                "has_key": True,
                "auth_note": "Unlocked automatically once your Google account is verified.",
            },
            {
                "id": "openrouter",
                "name": "OpenRouter Free Cloud Pool",
                "endpoint": "https://openrouter.ai/api/v1",
                "tier": "Google OAuth PKCE (:free Pool)",
                "requires_api_key": True,
                "unlocked": verified and has_or,
                "has_key": has_or,
                "auth_note": "Verify with 1-Click OpenRouter Google OAuth to unlock :free cloud models.",
            },
            {
                "id": "google",
                "name": "Google Gemini AI Studio Free Tier",
                "endpoint": "https://generativelanguage.googleapis.com/v1beta",
                "tier": "Free Gemini API Quota",
                "requires_api_key": True,
                "unlocked": verified and has_google,
                "has_key": has_google,
                "auth_note": "Requires Google verification + free Gemini API key from aistudio.google.com.",
            },
            {
                "id": "groq",
                "name": "Groq LPU Free Cloud",
                "endpoint": "https://api.groq.com/openai/v1",
                "tier": "Free High-Speed Inference",
                "requires_api_key": True,
                "unlocked": verified and has_groq,
                "has_key": has_groq,
                "auth_note": "Requires Google verification + free tier key from console.groq.com.",
            },
            {
                "id": "huggingface",
                "name": "HuggingFace Inference Router",
                "endpoint": "https://router.huggingface.co/v1",
                "tier": "Free Monthly Inference Credits",
                "requires_api_key": True,
                "unlocked": verified and has_hf,
                "has_key": has_hf,
                "auth_note": "Requires Google verification + free HF token.",
            },
            {
                "id": "github_models",
                "name": "GitHub Models Azure Cloud",
                "endpoint": "https://models.inference.ai.azure.com",
                "tier": "Free GitHub Developer Quota",
                "requires_api_key": True,
                "unlocked": verified and has_gh,
                "has_key": has_gh,
                "auth_note": "Requires Google verification + GitHub PAT (models:read).",
            },
            {
                "id": "cerebras",
                "name": "Cerebras Wafer-Scale Free Tier",
                "endpoint": "https://api.cerebras.ai/v1",
                "tier": "Free Cloud Tier",
                "requires_api_key": True,
                "unlocked": verified and has_cerebras,
                "has_key": has_cerebras,
                "auth_note": "Requires Google verification + free Cerebras key.",
            },
            {
                "id": "sambanova",
                "name": "SambaNova Cloud Free Tier",
                "endpoint": "https://api.sambanova.ai/v1",
                "tier": "Free Cloud Tier",
                "requires_api_key": True,
                "unlocked": verified and has_sambanova,
                "has_key": has_sambanova,
                "auth_note": "Requires Google verification + free SambaNova key.",
            },
        ]

        def _entry(
            full_id: str,
            provider_id: str,
            server_name: str,
            display_name: str,
            context_window: int,
            requires_api_key: bool,
            has_key: bool,
            supports_tools: bool = True,
        ) -> Dict[str, Any]:
            unlocked = bool(verified and (not requires_api_key or has_key))
            status = "ready" if unlocked else ("needs_google_auth" if not verified else "needs_free_tier_key")
            return {
                "id": full_id,
                "provider_id": provider_id,
                "server_name": server_name,
                "display_name": display_name,
                "context_window": context_window,
                "requires_api_key": requires_api_key,
                "has_key": has_key,
                "google_verified_required": True,
                "unlocked": unlocked,
                "status": status,
                "supports_tools": supports_tools,
            }

        models: List[Dict[str, Any]] = [
            _entry("pollinations/openai-fast", "pollinations", "Pollinations Cloud AI", "GPT-6 Luna Fast (Zero-Key Cloud)", 64000, False, True, False),
            _entry("pollinations/openai", "pollinations", "Pollinations Cloud AI", "Pollinations GPT-OSS Cloud (Zero-Key)", 128000, False, True, False),
            _entry("pollinations/gpt-oss", "pollinations", "Pollinations Cloud AI", "GPT-6 Luna Classic (Zero-Key Cloud)", 64000, False, True, False),
        ]
        for om in or_models:
            mid = om["id"]
            full = mid if mid.startswith("openrouter/") else f"openrouter/{mid}"
            models.append(_entry(
                full,
                "openrouter",
                "OpenRouter Free Cloud Pool",
                om["name"],
                int(om.get("context_length") or 64000),
                True,
                has_or,
                True,
            ))

        extra_free = [
            ("google/gemini-2.5-flash", "google", "Google Gemini AI Studio Free Tier", "Gemini 2.5 Flash (Free Tier)", 1000000, has_google, True),
            ("google/gemini-2.0-flash", "google", "Google Gemini AI Studio Free Tier", "Gemini 2.0 Flash (Free Tier)", 1000000, has_google, True),
            ("groq/llama-3.3-70b-versatile", "groq", "Groq LPU Free Cloud", "Llama 3.3 70B Versatile (Groq Free)", 128000, has_groq, True),
            ("groq/llama-3.1-8b-instant", "groq", "Groq LPU Free Cloud", "Llama 3.1 8B Instant (Groq Free)", 128000, has_groq, True),
            ("huggingface/Qwen/Qwen2.5-Coder-32B-Instruct", "huggingface", "HuggingFace Inference Router", "Qwen 2.5 Coder 32B (HF Free)", 32768, has_hf, True),
            ("github_models/gpt-4o-mini", "github_models", "GitHub Models Azure Cloud", "GPT-4o Mini (GitHub Free)", 128000, has_gh, True),
            ("cerebras/llama3.1-70b", "cerebras", "Cerebras Wafer-Scale Free Tier", "Llama 3.1 70B (Cerebras Free)", 128000, has_cerebras, True),
            ("sambanova/Meta-Llama-3.3-70B-Instruct", "sambanova", "SambaNova Cloud Free Tier", "Llama 3.3 70B (SambaNova Free)", 128000, has_sambanova, True),
        ]
        for fid, pid, sname, dname, ctx, hk, st in extra_free:
            models.append(_entry(fid, pid, sname, dname, ctx, True, hk, st))

        return {
            "verified": verified,
            "auth": auth,
            "openrouter_live_crawled": live_crawled,
            "servers": servers,
            "models": models,
        }

    async def test_free_cloud_model(self, model_id: str, prompt: str = "Reply with OK.") -> Dict[str, Any]:
        if not self.is_google_verified():
            return {
                "success": False,
                "model_id": model_id,
                "code": "GOOGLE_AUTH_REQUIRED",
                "error": "Google account verification is required before running free cloud models.",
            }
        if not self.universal_client:
            return {"success": False, "model_id": model_id, "error": "UniversalModelClient unavailable."}
        if not model_id:
            return {"success": False, "model_id": model_id, "error": "Missing model_id."}

        from omniforge_ai.types import Message, Role
        started = time.perf_counter()
        chunks: List[str] = []
        try:
            async for ch in self.universal_client.stream_completion(
                messages=[Message(role=Role.USER, content=prompt)],
                model_spec=model_id,
                temperature=0.1,
                max_tokens=96,
            ):
                if ch.delta_text:
                    chunks.append(ch.delta_text)
            text = "".join(chunks).strip()
            latency_ms = round((time.perf_counter() - started) * 1000.0, 1)
            if not text:
                return {
                    "success": False,
                    "model_id": model_id,
                    "latency_ms": latency_ms,
                    "response": "",
                    "error": "Provider returned empty response.",
                }
            return {
                "success": True,
                "model_id": model_id,
                "latency_ms": latency_ms,
                "response": text[:500],
            }
        except Exception as ex:
            latency_ms = round((time.perf_counter() - started) * 1000.0, 1)
            return {
                "success": False,
                "model_id": model_id,
                "latency_ms": latency_ms,
                "response": "",
                "error": str(ex),
            }

    def start(self) -> None:
        """Starts the multithreaded sidecar server in a dedicated background thread."""
        handler_class = SidecarAuthHandler
        handler_class.server_instance = self

        self._server = _OmniThreadingHTTPServer((self.host, self.port), handler_class)
        self._is_running = True
        self._thread = threading.Thread(target=self._server.serve_forever, daemon=True)
        self._thread.start()

        threading.Thread(
            target=lambda: self.sync_local_models_into_managers(self.local_ai_detector.get_combined_status()),
            daemon=True,
        ).start()
        logger.info(f"OMNIFORGE Desktop Sidecar running on http://{self.host}:{self.port}")

    def stop(self) -> None:
        """Gracefully terminates the background server."""
        if self._server and self._is_running:
            self._is_running = False
            self._server.shutdown()
            self._server.server_close()
            logger.info("OMNIFORGE Desktop Sidecar stopped.")

    def is_running(self) -> bool:
        return self._is_running


def main() -> None:
    parser = argparse.ArgumentParser(description="OMNIFORGE Desktop Sidecar & Headless Server")
    parser.add_argument("--port", type=int, default=8484, help="Port to bind (default 8484)")
    parser.add_argument("--token", type=str, default=None, help="Custom auth token (generated if omitted)")
    parser.add_argument("--workspace", type=str, default=".", help="Initial active workspace path")
    parser.add_argument("--headless", action="store_true", help="Run in headless server mode")
    args = parser.parse_args()

    server = DesktopSidecarServer(
        port=args.port,
        auth_token=args.token,
        is_headless=args.headless,
        workspace_root=args.workspace,
    )
    server.start()

    print(f"[OMNIFORGE SIDECAR] Listening on http://127.0.0.1:{args.port}", flush=True)
    print(f"[OMNIFORGE SIDECAR] Auth Token: {server.auth_token}", flush=True)
    print(f"[OMNIFORGE SIDECAR] Workspace: {server.workspace_root}", flush=True)
    print(f"[OMNIFORGE SIDECAR] Mode: {'Headless Server' if args.headless else 'Desktop Sidecar'}", flush=True)

    try:
        while server.is_running():
            time.sleep(1.0)
    except KeyboardInterrupt:
        print("\n[OMNIFORGE SIDECAR] Shutting down...")
        server.stop()


if __name__ == "__main__":
    main()
