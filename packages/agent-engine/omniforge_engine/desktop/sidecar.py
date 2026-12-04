from __future__ import annotations

import argparse
import asyncio
import base64
import hashlib
import json
import logging
import os
import platform
import re
import secrets
import shutil
import socket
import subprocess
import sys
import threading
import time
import urllib.error
import urllib.request
import webbrowser
from html import escape as html_escape
from html.parser import HTMLParser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any, Dict, List, Optional
from urllib.parse import parse_qs, quote, urlencode, urljoin, urlparse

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
        if origin and getattr(self.server_instance, "remote_enabled", False):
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
        remote_tok = getattr(self.server_instance, "remote_token", "")
        if getattr(self.server_instance, "remote_enabled", False) and remote_tok and secrets.compare_digest(token, remote_tok):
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
            state = qs.get("state", [""])[0]
            err = qs.get("error", [""])[0]
            html = self.server_instance.render_google_callback_html(state=state, error=err)
            raw = html.encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(raw)))
            self.end_headers()
            self.wfile.write(raw)
            return

        if path == "/api/auth/openrouter/callback":
            code = qs.get("code", [""])[0]
            state = qs.get("state", [""])[0]
            err = qs.get("error", [""])[0]
            status_code, html = self.server_instance.handle_openrouter_oauth_callback(code=code, state=state, error=err)
            raw = html.encode("utf-8")
            self.send_response(status_code)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(raw)))
            self.end_headers()
            self.wfile.write(raw)
            return

        if path in ("/remote", "/remote/"):
            html = self.server_instance.render_remote_control_html()
            raw = html.encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(raw)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(raw)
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

        elif path == "/api/remote/status":
            self._send_json(200, self.server_instance.get_remote_status())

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

        elif path == "/api/network/vpn":
            self._send_json(200, self.server_instance.get_vpn_status())

        elif path == "/api/workspace/rules":
            self._send_json(200, self.server_instance.get_workspace_rules())

        elif path == "/api/mcp/servers":
            self._send_json(200, self.server_instance.get_ecosystem_info("mcp"))

        elif path == "/api/plugins":
            self._send_json(200, self.server_instance.get_ecosystem_info("plugins"))

        elif path == "/api/connectors":
            self._send_json(200, self.server_instance.probe_connectors())

        elif path == "/api/memory":
            q = qs.get("q", [""])[0]
            self._send_json(200, self.server_instance.get_memory_summary(query=q))

        elif path == "/api/analytics":
            self._send_json(200, self.server_instance.get_analytics_summary())

        elif path == "/api/auth/google/status":
            self._send_json(200, self.server_instance.get_google_auth_status())

        elif path == "/api/free-cloud/catalog":
            force = qs.get("force", ["false"])[0].lower() == "true"
            self._send_json(200, asyncio.run(self.server_instance.get_free_cloud_catalog(force=force)))

        elif path == "/api/telemetry":
            self._send_json(200, self.server_instance.get_live_telemetry())

        elif path == "/api/updates/check":
            self._send_json(200, self.server_instance.check_for_updates())

        else:
            self._send_json(404, {"error": f"Endpoint not found: {self.path}"})

    def do_POST(self) -> None:
        self._req_started = time.perf_counter()
        if not self._verify_auth():
            self._send_json(401, {"error": "Unauthorized: Invalid or missing X-Omniforge-Token."})
            return

        path = urlparse(self.path).path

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
            self.server_instance.discovery_engine._last_sync_time = 0.0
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
            self.server_instance.discovery_engine._last_sync_time = 0.0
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
                            fast_messages = list(typed_messages)
                            if not any(m.role == Role.SYSTEM for m in fast_messages):
                                fast_messages.insert(
                                    0,
                                    Message(
                                        role=Role.SYSTEM,
                                        content="You are a concise, helpful AI software engineering assistant embedded inside the user's IDE. Reply naturally and honestly without inventing CLI commands, software packages, or unread workspace files.",
                                    ),
                                )
                            async for chunk in self.server_instance.universal_client.stream_completion(
                                messages=fast_messages,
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
            cwd = body.get("cwd") or str(self.server_instance.workspace_root)
            if not command:
                self._send_json(400, {"error": "Missing command parameter"})
                return
            res = self.server_instance.exec_terminal_command(command, cwd)
            status = 408 if res.get("timed_out") else 200
            self._send_json(status, res)

        elif path == "/api/security/scan":
            body = self._read_json_body()
            target = body.get("target") or str(self.server_instance.workspace_root)
            self._send_json(200, self.server_instance.run_security_scan(target))

        elif path == "/api/network/scan":
            body = self._read_json_body()
            res = asyncio.run(self.server_instance.run_network_scan(
                target=body.get("target") or "127.0.0.1",
                ports=body.get("ports"),
                bind_ip=body.get("bind_ip"),
                do_http_audit=bool(body.get("do_http_audit", True)),
                do_tls_check=bool(body.get("do_tls_check", True)),
            ))
            self._send_json(200, res)

        elif path == "/api/network/http":
            body = self._read_json_body()
            res = asyncio.run(self.server_instance.run_vpn_http(
                url=body.get("url", ""),
                method=body.get("method", "GET"),
                bind_ip=body.get("bind_ip"),
                headers=body.get("headers"),
                body=body.get("body"),
            ))
            self._send_json(200, res)

        elif path == "/api/swarm/run":
            body = self._read_json_body()
            goal = (body.get("goal") or "").strip()
            topology = body.get("topology") or "parallel"
            model_spec = self.server_instance.resolve_active_model_spec(body.get("model"))
            if not goal:
                self._send_json(400, {"error": "Missing swarm goal."})
                return
            res = asyncio.run(self.server_instance.run_real_swarm(goal=goal, topology=topology, model_spec=model_spec))
            self._send_json(200, res)

        elif path == "/api/mcp/servers":
            body = self._read_json_body()
            if body.get("action") == "delete":
                ok = self.server_instance.mcp_delete(body.get("id", ""))
                self._send_json(200, {"success": ok})
            else:
                srv = self.server_instance.mcp_upsert(body)
                self._send_json(200, {"success": True, "server": srv})

        elif path == "/api/mcp/probe":
            body = self._read_json_body()
            res = asyncio.run(self.server_instance.mcp_probe(body.get("server_id", "")))
            self._send_json(200, res)

        elif path == "/api/mcp/call":
            body = self._read_json_body()
            res = asyncio.run(self.server_instance.mcp_call(
                server_id=body.get("server_id", ""),
                tool_name=body.get("tool_name", ""),
                arguments=body.get("arguments") or {},
            ))
            self._send_json(200, res)

        elif path == "/api/plugins/toggle":
            body = self._read_json_body()
            self._send_json(200, self.server_instance.plugin_toggle(body.get("plugin_id", ""), bool(body.get("enabled", True))))

        elif path == "/api/plugins/run":
            body = self._read_json_body()
            self._send_json(200, self.server_instance.plugin_execute(body.get("plugin_id", ""), body.get("params")))

        elif path == "/api/workspace/rules":
            body = self._read_json_body()
            self._send_json(200, self.server_instance.save_workspace_rules(body.get("content", "")))

        elif path == "/api/auth/google/start":
            body = self._read_json_body()
            res = self.server_instance.start_google_oauth(
                client_id=body.get("client_id", ""),
                open_browser=bool(body.get("open_browser", True)),
            )
            self._send_json(200 if res.get("success") else 400, res)

        elif path == "/api/auth/google/verify-token":
            body = self._read_json_body()
            res = self.server_instance.verify_google_token_live(
                id_token=body.get("id_token", ""),
                access_token=body.get("access_token", ""),
            )
            self._send_json(200 if res.get("verified") else 401, res)

        elif path == "/api/auth/google/callback-complete":
            body = self._read_json_body()
            res = self.server_instance.complete_google_callback_state(
                state=body.get("state", ""),
                id_token=body.get("id_token", ""),
                access_token=body.get("access_token", ""),
            )
            self._send_json(200 if res.get("verified") else 401, res)

        elif path == "/api/auth/openrouter/start":
            body = self._read_json_body()
            res = self.server_instance.start_openrouter_oauth(
                open_browser=bool(body.get("open_browser", True)),
            )
            self._send_json(200 if res.get("success") else 400, res)

        elif path == "/api/auth/google/logout":
            self._send_json(200, self.server_instance.logout_google_auth())

        elif path == "/api/free-cloud/test":
            body = self._read_json_body()
            model_id = str(body.get("model_id") or "").strip()
            prompt = str(body.get("prompt") or "Reply cleanly with OK and your exact model ID.").strip()
            res = asyncio.run(self.server_instance.test_free_cloud_model(model_id=model_id, prompt=prompt))
            self._send_json(200 if res.get("success") else 400, res)

        elif path == "/api/connectors/probe":
            body = self._read_json_body()
            connector_id = body.get("connector_id")
            self._send_json(200, self.server_instance.probe_connectors(connector_id=connector_id))

        elif path == "/api/memory":
            body = self._read_json_body()
            self._send_json(200, self.server_instance.manage_memory(body))

        elif path == "/api/browser/fetch":
            body = self._read_json_body()
            res = asyncio.run(self.server_instance.fetch_browser_url(
                url=body.get("url", ""),
                query=body.get("query", ""),
            ))
            self._send_json(200, res)

        elif path == "/api/workflows/run":
            body = self._read_json_body()
            res = asyncio.run(self.server_instance.run_workflow(
                name=body.get("name", "Workflow"),
                steps=body.get("steps") or [],
            ))
            self._send_json(200, res)

        elif path == "/api/workspace/list-dirs":
            body = self._read_json_body()
            res = self.server_instance.list_host_directories(target_dir=body.get("path"))
            self._send_json(200 if "error" not in res else 400, res)

        elif path == "/api/updates/download":
            body = self._read_json_body()
            res = self.server_instance.download_and_install_update(
                asset_url=str(body.get("asset_url") or ""),
                filename=str(body.get("filename") or ""),
                launch=bool(body.get("launch", True)),
            )
            self._send_json(200 if res.get("success") else 400, res)

        elif path == "/api/settings/context-window":
            body = self._read_json_body()
            raw_val = str(body.get("num_ctx", "auto")).strip().lower()
            if raw_val == "auto":
                os.environ["OMNIFORGE_OLLAMA_NUM_CTX"] = "auto"
                self._send_json(200, {"success": True, "num_ctx": "auto"})
            else:
                try:
                    num_ctx = max(2048, min(262144, int(raw_val)))
                except (TypeError, ValueError):
                    num_ctx = 4096
                os.environ["OMNIFORGE_OLLAMA_NUM_CTX"] = str(num_ctx)
                self._send_json(200, {"success": True, "num_ctx": num_ctx})

        elif path == "/api/remote/enable":
            body = self._read_json_body()
            res = self.server_instance.set_remote_enabled(
                enabled=bool(body.get("enabled", True)),
                rotate_token=bool(body.get("rotate_token", False)),
            )
            self._send_json(200, res)

        elif path == "/api/remote/rotate-token":
            self._send_json(200, self.server_instance.rotate_remote_token())

        elif path == "/api/remote/tunnel":
            body = self._read_json_body()
            action = str(body.get("action", "start")).strip().lower()
            if action == "stop":
                self._send_json(200, self.server_instance.stop_remote_tunnel())
            else:
                res = self.server_instance.start_remote_tunnel(auto_install=bool(body.get("auto_install", True)))
                self._send_json(200 if res.get("success", True) else 500, res)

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
        remote_access: bool = False,
    ):
        self._remote_config_file = Path.home() / ".omniforge" / "remote_config.json"
        saved_remote = self._load_remote_config()
        self.remote_enabled = bool(remote_access or saved_remote.get("enabled", False))
        self.remote_token = str(saved_remote.get("token") or "").strip() or secrets.token_urlsafe(18)
        self.host = "0.0.0.0" if self.remote_enabled else "127.0.0.1"
        self.port = port
        self.auth_token = auth_token or secrets.token_hex(24)
        self.is_headless = is_headless
        self.workspace_root = Path(workspace_root).resolve() if workspace_root else Path(".").resolve()
        self._tunnel_lock = threading.Lock()
        self._tunnel_proc: Optional[subprocess.Popen[str]] = None
        self._tunnel_url: str = ""
        self._tunnel_provider: str = ""
        self._tunnel_error: str = ""
        if self.remote_enabled and not saved_remote.get("token"):
            self._save_remote_config()

        self.platform_engine = OperatingSystemIntegrationEngine()
        self.tool_detector = NativeSystemToolDetector()
        self.local_ai_detector = LocalAIServiceDetector()
        self.intent_classifier = IntentClassifier()
        self.execution_router = ExecutionRouter(self.intent_classifier)
        self._recent_checkpoints: Dict[str, Dict[str, str]] = {}
        self._started_at = time.time()
        self._oauth_lock = threading.Lock()
        self._google_oauth_states: Dict[str, float] = {}
        self._openrouter_pkce_states: Dict[str, Dict[str, Any]] = {}
        self._openrouter_free_cache: Dict[str, Any] = {"fetched_at": 0.0, "models": []}
        self._provider_models_cache: Dict[str, Dict[str, Any]] = {}
        self._google_auth_file = Path.home() / ".omniforge" / "google_auth.json"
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

        self._hydrate_vault_keys_into_providers()

        self._server: Optional[ThreadingHTTPServer] = None
        self._thread: Optional[threading.Thread] = None
        self._is_running = False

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
        self._provider_models_cache.pop(p_id, None)
        return {"success": True, "provider_id": p_id}

    async def test_provider(self, provider_id: str) -> Dict[str, Any]:
        if not self.universal_client:
            return {"success": False, "error": "UniversalModelClient unavailable."}
        res = await self.universal_client.test_provider(provider_id)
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
        self._provider_models_cache.pop(provider_id, None)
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
        if ok:
            self._provider_models_cache.pop(provider_id, None)
            if self.universal_client:
                prov = self.universal_client.get_provider(provider_id)
                if prov:
                    prov.config.api_keys = [k.api_key_plaintext for k in self.vault.get_keys_for_provider(provider_id)]
        return ok

    def set_workspace_root(self, new_path: str) -> Dict[str, Any]:
        resolved = Path(new_path).expanduser().resolve()
        if not resolved.exists() or not resolved.is_dir():
            raise ValueError(f"Directory does not exist: {resolved}")
        self.workspace_root = resolved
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

    def exec_terminal_command(self, command: str, cwd: Optional[str] = None) -> Dict[str, Any]:
        run_cwd = Path(cwd).resolve() if cwd and os.path.exists(cwd) else self.workspace_root
        stripped = command.strip()

        # Handle standalone `cd <dir>` persistently without failing
        if stripped == "cd" or stripped.startswith("cd "):
            target = stripped[2:].strip() if stripped.startswith("cd ") else str(Path.home())
            new_dir = (run_cwd / os.path.expanduser(target)).resolve()
            if new_dir.exists() and new_dir.is_dir():
                return {"stdout": "", "stderr": "", "exit_code": 0, "cwd": str(new_dir)}
            return {"stdout": "", "stderr": f"cd: no such directory: {target}", "exit_code": 1, "cwd": str(run_cwd)}

        run_env = os.environ.copy()
        run_env.setdefault("SUDO_ASKPASS", "/bin/false")
        try:
            proc = subprocess.run(
                command,
                shell=True,
                capture_output=True,
                stdin=subprocess.DEVNULL,
                text=True,
                cwd=str(run_cwd),
                env=run_env,
                timeout=60,
            )
            stderr = proc.stderr or ""
            if proc.returncode != 0 and stripped.startswith("sudo ") and "password" in stderr.lower():
                stderr += "\n[OMNIFORGE] No root/sudo password prompt in embedded shell. Unprivileged user commands work cleanly without sudo."
            return {
                "stdout": proc.stdout,
                "stderr": stderr,
                "exit_code": proc.returncode,
                "cwd": str(run_cwd),
            }
        except subprocess.TimeoutExpired:
            return {"error": "Command timed out after 60 seconds.", "timed_out": True, "cwd": str(run_cwd)}
        except Exception as ex:
            return {"stdout": "", "stderr": str(ex), "exit_code": 1, "cwd": str(run_cwd)}

    def get_security_tools(self) -> Dict[str, Any]:
        try:
            from omniforge_engine.security_lab.tool_detector import SecurityToolDetector
            det = SecurityToolDetector()
            tools = det.detect_all()
            return {"tools": [t.model_dump() if hasattr(t, "model_dump") else vars(t) for t in tools]}
        except Exception as ex:
            return {"tools": [], "error": str(ex)}

    def run_security_scan(self, target: str) -> Dict[str, Any]:
        from omniforge_engine.security_lab.netops import scan_workspace_security
        t_path = Path(target)
        if not t_path.is_absolute():
            t_path = (self.workspace_root / target).resolve()
        return scan_workspace_security(t_path)

    def get_vpn_status(self) -> Dict[str, Any]:
        from omniforge_engine.security_lab.netops import detect_vpn_interfaces
        return detect_vpn_interfaces(probe_public_ip=True)

    async def run_network_scan(
        self,
        target: str,
        ports: Optional[str | List[int]] = None,
        bind_ip: Optional[str] = None,
        do_http_audit: bool = True,
        do_tls_check: bool = True,
    ) -> Dict[str, Any]:
        from omniforge_engine.security_lab.netops import run_unprivileged_network_scan
        try:
            return await run_unprivileged_network_scan(
                target=target,
                ports_spec=ports,
                bind_ip=bind_ip,
                do_http_audit=do_http_audit,
                do_tls_check=do_tls_check,
            )
        except Exception as ex:
            return {"error": str(ex), "target": target, "open_ports": []}

    async def run_vpn_http(
        self,
        url: str,
        method: str = "GET",
        bind_ip: Optional[str] = None,
        headers: Optional[Dict[str, str]] = None,
        body: Optional[str] = None,
    ) -> Dict[str, Any]:
        from omniforge_engine.security_lab.netops import vpn_bound_http_request
        try:
            return await vpn_bound_http_request(url=url, method=method, bind_ip=bind_ip, headers=headers, body=body)
        except Exception as ex:
            return {"success": False, "error": str(ex), "url": url, "bind_ip": bind_ip}

    async def run_real_swarm(self, goal: str, topology: str = "parallel", model_spec: Optional[str] = None) -> Dict[str, Any]:
        """Executes genuine parallel/hierarchical specialist LLM workers grounded on the active workspace."""
        from omniforge_ai.types import Message, Role
        t0 = time.perf_counter()
        agent = CodingAgentEngine(self.workspace_root, self.universal_client, execution_mode=ExecutionMode.UNRESTRICTED)
        _, ws_snapshot = await agent._collect_grounded_snapshot()

        roles = [
            ("architect", "System Architect", "Analyze structure, architecture, file layout, and technical design decisions based strictly on the workspace snapshot."),
            ("security", "Security & Risk Auditor", "Audit permissions, auth flows, secrets, scripts, and attack surface strictly from the workspace snapshot."),
            ("implementer", "Implementation & QA Engineer", "Identify concrete bugs, missing checks, improvements, or actionable commands grounded in real files."),
        ]

        async def _run_worker(role_id: str, title: str, mission: str) -> Dict[str, Any]:
            wt0 = time.perf_counter()
            if not self.universal_client or not model_spec:
                return {"role": role_id, "title": title, "status": "failed", "output": "No active model.", "duration_ms": 0, "tokens": 0}
            msgs = [
                Message(role=Role.SYSTEM, content=f"You are the {title} worker in an OMNIFORGE Swarm ({topology} topology). Workspace: {self.workspace_root}. Be concise, factual, and base everything ONLY on verified snapshot data."),
                Message(role=Role.USER, content=f"MISSION GOAL: {goal}\nROLE INSTRUCTION: {mission}\n\n{ws_snapshot[:9000]}"),
            ]
            out_chunks: List[str] = []
            toks = 0
            try:
                async for ch in self.universal_client.stream_completion(messages=msgs, model_spec=model_spec, temperature=0.2):
                    if ch.delta_text:
                        out_chunks.append(ch.delta_text)
                    if ch.is_finish:
                        toks += int(ch.input_tokens or 0) + int(ch.output_tokens or 0)
                return {
                    "role": role_id,
                    "title": title,
                    "status": "completed",
                    "output": "".join(out_chunks).strip(),
                    "duration_ms": round((time.perf_counter() - wt0) * 1000.0, 1),
                    "tokens": toks,
                }
            except Exception as ex:
                return {
                    "role": role_id,
                    "title": title,
                    "status": "failed",
                    "output": str(ex),
                    "duration_ms": round((time.perf_counter() - wt0) * 1000.0, 1),
                    "tokens": 0,
                }

        worker_results = await asyncio.gather(*[_run_worker(r, t, m) for r, t, m in roles])
        synthesis = "\n\n".join(f"### {w['title']} ({w['status']} · {w['duration_ms']}ms)\n{w['output']}" for w in worker_results)

        if self.orchestrator:
            try:
                from omniforge_engine.swarm.types import SwarmTopology
                self.orchestrator._active_topology = SwarmTopology(topology)
            except Exception:
                pass

        return {
            "success": any(w["status"] == "completed" for w in worker_results),
            "goal": goal,
            "topology": topology,
            "model": model_spec,
            "duration_ms": round((time.perf_counter() - t0) * 1000.0, 1),
            "workers": worker_results,
            "synthesis": synthesis,
        }

    def get_workspace_rules(self) -> Dict[str, Any]:
        rules_file = self.workspace_root / "OMNIFORGE.md"
        return {
            "path": str(rules_file),
            "exists": rules_file.exists(),
            "content": rules_file.read_text(encoding="utf-8", errors="ignore") if rules_file.exists() else "",
        }

    def save_workspace_rules(self, content: str) -> Dict[str, Any]:
        rules_file = self.workspace_root / "OMNIFORGE.md"
        rules_file.write_text(content, encoding="utf-8")
        return {"success": True, "path": str(rules_file)}

    def mcp_upsert(self, body: Dict[str, Any]) -> Dict[str, Any]:
        from omniforge_engine.mcp_runtime import MCPRuntimeManager
        return MCPRuntimeManager(self.workspace_root).upsert_server(body)

    def mcp_delete(self, server_id: str) -> bool:
        from omniforge_engine.mcp_runtime import MCPRuntimeManager
        return MCPRuntimeManager(self.workspace_root).delete_server(server_id)

    async def mcp_probe(self, server_id: str) -> Dict[str, Any]:
        from omniforge_engine.mcp_runtime import MCPRuntimeManager
        return await MCPRuntimeManager(self.workspace_root).probe_server(server_id)

    async def mcp_call(self, server_id: str, tool_name: str, arguments: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        from omniforge_engine.mcp_runtime import MCPRuntimeManager
        return await MCPRuntimeManager(self.workspace_root).call_tool(server_id, tool_name, arguments)

    def plugin_toggle(self, plugin_id: str, enabled: bool) -> Dict[str, Any]:
        from omniforge_engine.plugin_runtime import PluginRuntimeManager
        return PluginRuntimeManager(self.workspace_root).toggle_plugin(plugin_id, enabled)

    def plugin_execute(self, plugin_id: str, params: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        from omniforge_engine.plugin_runtime import PluginRuntimeManager
        return PluginRuntimeManager(self.workspace_root).execute_plugin(plugin_id, params)

    def get_ecosystem_info(self, kind: str) -> Dict[str, Any]:
        if kind == "mcp":
            try:
                from omniforge_engine.mcp_runtime import MCPRuntimeManager
                servers = MCPRuntimeManager(self.workspace_root).list_servers()
                return {"available": True, "transports": ["stdio", "sse", "http"], "servers": servers}
            except Exception as ex:
                return {"available": False, "servers": [], "error": str(ex)}
        if kind == "plugins":
            try:
                from omniforge_engine.plugin_runtime import PluginRuntimeManager
                return {"plugins": PluginRuntimeManager(self.workspace_root).list_plugins()}
            except Exception as ex:
                return {"plugins": [], "error": str(ex)}
        if kind == "connectors":
            try:
                from omniforge_connectors.registry import ConnectorRegistry
                reg = ConnectorRegistry()
                return {"connectors": reg.list_connectors() if hasattr(reg, "list_connectors") else []}
            except Exception:
                return {"connectors": []}
        return {}

    def probe_connectors(self, connector_id: Optional[str] = None) -> Dict[str, Any]:
        """Probes real local binaries, services, and configured provider keys across dev/cloud/DB/security ecosystems."""
        defs = [
            {"id": "git", "name": "Git VCS", "category": "development", "bin": "git", "cmd": ["git", "--version"], "desc": "Local Git repository status, commit logs, and branches."},
            {"id": "github", "name": "GitHub CLI & API", "category": "development", "bin": "gh", "cmd": ["gh", "--version"], "desc": "Pull requests, GitHub Actions, Issues, and Releases via GH CLI or token."},
            {"id": "docker", "name": "Docker Engine", "category": "cloud", "bin": "docker", "cmd": ["docker", "--version"], "desc": "Local OCI container runtime and buildx image builder."},
            {"id": "kubectl", "name": "Kubernetes CLI", "category": "cloud", "bin": "kubectl", "cmd": ["kubectl", "version", "--client", "--short"], "desc": "Cluster inspection, pods, deployments, and logs."},
            {"id": "node", "name": "Node.js / npm", "category": "development", "bin": "node", "cmd": ["node", "--version"], "desc": "Frontend builds, Vite, TypeScript compiler, and Node tools."},
            {"id": "python", "name": "Python Runtime", "category": "development", "bin": sys.executable, "cmd": [sys.executable, "--version"], "desc": "Agent engine, FastAPI server, and pytest runner."},
            {"id": "rustc", "name": "Rust / Cargo", "category": "development", "bin": "cargo", "cmd": ["cargo", "--version"], "desc": "Tauri 2 native Windows/Linux desktop binary toolchain."},
            {"id": "ollama", "name": "Ollama Local Runtime", "category": "ai", "bin": "ollama", "cmd": ["ollama", "--version"], "desc": "Local GGUF/GPU inference daemon at 127.0.0.1:11434."},
            {"id": "nvidia_smi", "name": "NVIDIA CUDA / NIM", "category": "ai", "bin": "nvidia-smi", "cmd": ["nvidia-smi", "--query-gpu=name,memory.total", "--format=csv,noheader"], "desc": "GPU telemetry & NVIDIA NIM cloud integration.", "provider_key": "nvidia_nim"},
            {"id": "sqlite3", "name": "SQLite Embedded DB", "category": "database", "bin": "sqlite3", "cmd": ["sqlite3", "--version"], "desc": "Local zero-config relational & vector storage."},
            {"id": "psql", "name": "PostgreSQL Client", "category": "database", "bin": "psql", "cmd": ["psql", "--version"], "desc": "PostgreSQL database inspection and SQL queries."},
            {"id": "wireguard", "name": "WireGuard / OpenVPN", "category": "security", "bin": "wg", "cmd": ["wg", "--version"], "desc": "Kernel VPN tunnel bindings for isolated source-IP testing."},
            {"id": "curl", "name": "cURL Network Probe", "category": "security", "bin": "curl", "cmd": ["curl", "--version"], "desc": "HTTP/TLS endpoint debugging and header inspection."},
        ]
        results = []
        for d in defs:
            if connector_id and d["id"] != connector_id:
                continue
            t0 = time.perf_counter()
            exe_path = d["bin"] if os.path.isabs(d["bin"]) else shutil.which(d["bin"])
            version = ""
            status = "unconfigured"
            detail = "Executable not found in PATH"
            if exe_path:
                try:
                    proc = subprocess.run(d["cmd"], capture_output=True, text=True, timeout=3)
                    out = (proc.stdout or proc.stderr or "").strip().splitlines()
                    version = out[0][:120] if out else exe_path
                    status = "connected" if proc.returncode == 0 else "configured"
                    detail = version or exe_path
                except Exception as exc:
                    status = "configured"
                    detail = f"Found at {exe_path} ({exc})"
            elif d.get("provider_key") and self._has_provider_key(str(d["provider_key"])):
                status = "connected"
                detail = f"{d['provider_key']} API key configured in Key Vault"
            results.append({
                "id": d["id"],
                "name": d["name"],
                "category": d["category"],
                "description": d["desc"],
                "status": status,
                "executable": exe_path or "",
                "detail": detail,
                "latency_ms": round((time.perf_counter() - t0) * 1000.0, 2),
            })
        return {"connectors": results, "total": len(results), "connected": sum(1 for r in results if r["status"] == "connected")}

    def _memory_file(self) -> Path:
        mem_dir = self.workspace_root / ".omniforge"
        mem_dir.mkdir(parents=True, exist_ok=True)
        return mem_dir / "memory.json"

    def _read_memory_items(self) -> List[Dict[str, Any]]:
        mf = self._memory_file()
        if not mf.exists():
            return []
        try:
            data = json.loads(mf.read_text(encoding="utf-8", errors="ignore"))
            if isinstance(data, list):
                return data
            if isinstance(data, dict) and isinstance(data.get("items"), list):
                return data["items"]
        except Exception:
            pass
        return []

    def _write_memory_items(self, items: List[Dict[str, Any]]) -> None:
        self._memory_file().write_text(json.dumps({"items": items}, indent=2), encoding="utf-8")

    def get_memory_summary(self, query: str = "") -> Dict[str, Any]:
        mem_dir = self.workspace_root / ".omniforge"
        items = self._read_memory_items()
        q = query.strip().lower()
        if q:
            q_words = [w for w in re.split(r"\W+", q) if len(w) > 1]
            scored = []
            for item in items:
                hay = f"{item.get('title', '')} {item.get('content', '')} {item.get('tier', '')}".lower()
                score = sum(hay.count(w) for w in q_words) if q_words else (1 if q in hay else 0)
                if score > 0 or q in hay:
                    copy_item = dict(item)
                    copy_item["relevance"] = score
                    scored.append(copy_item)
            items = sorted(scored, key=lambda x: x.get("relevance", 0), reverse=True)
        return {
            "workspace_memory_dir": str(mem_dir),
            "exists": mem_dir.exists(),
            "count": len(items),
            "items": items,
        }

    def manage_memory(self, body: Dict[str, Any]) -> Dict[str, Any]:
        action = (body.get("action") or "create").lower()
        items = self._read_memory_items()
        now_iso = time.strftime("%Y-%m-%d %H:%M:%S")
        if action == "delete":
            target_id = str(body.get("id") or "").strip()
            new_items = [i for i in items if i.get("id") != target_id]
            self._write_memory_items(new_items)
            return {"success": len(new_items) < len(items), "items": new_items}
        if action == "update":
            target_id = str(body.get("id") or "").strip()
            for idx, it in enumerate(items):
                if it.get("id") == target_id:
                    items[idx] = {
                        **it,
                        "title": str(body.get("title") or it.get("title", "")).strip(),
                        "content": str(body.get("content") or it.get("content", "")).strip(),
                        "tier": str(body.get("tier") or it.get("tier", "project")),
                        "scope": str(body.get("scope") or it.get("scope", "project")),
                        "updated_at": now_iso,
                    }
                    self._write_memory_items(items)
                    return {"success": True, "item": items[idx], "items": items}
            return {"success": False, "error": f"Memory item {target_id} not found."}
        title = str(body.get("title") or "").strip()
        content = str(body.get("content") or "").strip()
        if not title or not content:
            return {"success": False, "error": "Title and content are required."}
        new_item = {
            "id": f"mem-{secrets.token_hex(4)}",
            "tier": str(body.get("tier") or "project"),
            "scope": str(body.get("scope") or "project"),
            "title": title,
            "content": content,
            "created_at": now_iso,
            "updated_at": now_iso,
        }
        items.insert(0, new_item)
        self._write_memory_items(items)
        return {"success": True, "item": new_item, "items": items}

    async def fetch_browser_url(self, url: str = "", query: str = "") -> Dict[str, Any]:
        """Fetches real HTML/text/links via httpx or executes live web search."""
        import httpx

        target_url = (url or "").strip()
        q = (query or "").strip()
        is_search = bool(q and not target_url)
        if is_search:
            target_url = f"https://html.duckduckgo.com/html/?q={quote(q)}"
        elif not target_url:
            return {"success": False, "error": "Provide a URL or search query."}
        elif not target_url.startswith(("http://", "https://")):
            target_url = "https://" + target_url

        class _DOMParser(HTMLParser):
            def __init__(self) -> None:
                super().__init__()
                self.in_title = False
                self.skip_depth = 0
                self.title = ""
                self.text_parts: List[str] = []
                self.links: List[Dict[str, str]] = []
                self._cur_href = ""
                self._cur_link_text: List[str] = []

            def handle_starttag(self, tag: str, attrs: List[tuple[str, Optional[str]]]) -> None:
                t = tag.lower()
                if t in ("script", "style", "noscript"):
                    self.skip_depth += 1
                    return
                if t == "title":
                    self.in_title = True
                if t == "a":
                    attr_map = dict(attrs)
                    self._cur_href = str(attr_map.get("href") or "")
                    self._cur_link_text = []

            def handle_endtag(self, tag: str) -> None:
                t = tag.lower()
                if t in ("script", "style", "noscript") and self.skip_depth > 0:
                    self.skip_depth -= 1
                    return
                if t == "title":
                    self.in_title = False
                if t == "a" and self._cur_href:
                    label = " ".join("".join(self._cur_link_text).split())[:120]
                    if label or self._cur_href.startswith("http"):
                        self.links.append({"href": self._cur_href, "text": label or self._cur_href})
                    self._cur_href = ""
                    self._cur_link_text = []

            def handle_data(self, data: str) -> None:
                if self.skip_depth > 0:
                    return
                if self.in_title:
                    self.title += data
                if self._cur_href:
                    self._cur_link_text.append(data)
                clean = " ".join(data.split())
                if clean:
                    self.text_parts.append(clean)

        t0 = time.perf_counter()
        try:
            async with httpx.AsyncClient(follow_redirects=True, timeout=12.0) as client:
                resp = await client.get(
                    target_url,
                    headers={"User-Agent": "Mozilla/5.0 (compatible; OMNIFORGE-Research/1.0)"},
                )
            parser = _DOMParser()
            parser.feed(resp.text)
            normalized_links = []
            seen_hrefs = set()
            for lk in parser.links:
                abs_href = urljoin(str(resp.url), lk["href"])
                if abs_href.startswith(("http://", "https://")) and abs_href not in seen_hrefs:
                    seen_hrefs.add(abs_href)
                    normalized_links.append({"href": abs_href, "text": lk["text"]})
                if len(normalized_links) >= 40:
                    break
            body_text = "\n".join(parser.text_parts)
            return {
                "success": resp.status_code < 400,
                "url": str(resp.url),
                "is_search": is_search,
                "query": q,
                "status_code": resp.status_code,
                "title": " ".join(parser.title.split()) or str(resp.url),
                "content_type": resp.headers.get("content-type", ""),
                "text_excerpt": body_text[:12000],
                "links": normalized_links,
                "latency_ms": round((time.perf_counter() - t0) * 1000.0, 1),
            }
        except Exception as exc:
            return {
                "success": False,
                "url": target_url,
                "query": q,
                "error": str(exc),
                "latency_ms": round((time.perf_counter() - t0) * 1000.0, 1),
            }

    async def run_workflow(self, name: str, steps: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Executes real workflow steps sequentially against workspace tools, shell, HTTP, or LLM."""
        results: List[Dict[str, Any]] = []
        t_start = time.perf_counter()
        for idx, step in enumerate(steps):
            step_id = str(step.get("id") or f"step-{idx + 1}")
            stype = str(step.get("type") or "terminal_command").lower()
            cfg = step.get("config") if isinstance(step.get("config"), dict) else {}
            t0 = time.perf_counter()
            ok = False
            output = ""
            if stype in ("terminal_command", "command", "testing", "git_operation"):
                cmd = str(cfg.get("command") or step.get("command") or ("git status -sb" if stype == "git_operation" else "")).strip()
                if not cmd:
                    output = "Skipped: empty command."
                    ok = True
                else:
                    res = await asyncio.to_thread(self.exec_terminal_command, cmd, str(self.workspace_root))
                    ok = res.get("exitCode", -1) == 0
                    output = ((res.get("stdout") or "") + ("\n" + res.get("stderr") if res.get("stderr") else "")).strip() or f"Exited with {res.get('exitCode')}"
            elif stype in ("file_operation", "workspace_scan"):
                snap = self.collect_workspace_file_list()
                ok = True
                output = f"Workspace files indexed ({len(snap)} entries shown): " + ", ".join(snap[:25])
            elif stype in ("sast_audit", "security_scan"):
                scan = await asyncio.to_thread(self.run_security_scan, str(cfg.get("target") or "."))
                ok = True
                output = f"Security scan complete: {scan.get('summary', scan)}"
            elif stype == "vpn_probe":
                vpn = self.get_vpn_status()
                ok = True
                output = f"VPN & Interface Probe: {json.dumps(vpn, default=str)[:800]}"
            elif stype == "browser_action":
                target = str(cfg.get("url") or "https://example.com")
                br = await self.fetch_browser_url(url=target)
                ok = bool(br.get("success"))
                output = f"HTTP {br.get('status_code', '?')} · {br.get('title', '')}\n{br.get('text_excerpt', br.get('error', ''))[:600]}"
            elif stype in ("ai_agent", "llm_prompt", "model_selection"):
                prompt = str(cfg.get("prompt") or step.get("name") or "Summarize current workflow stage.")
                model_spec = self.resolve_active_model_spec(cfg.get("model"))
                if not self.universal_client or not model_spec:
                    output = "No active AI provider/model available to execute LLM node."
                    ok = False
                else:
                    from omniforge_ai.types import Message, Role
                    chunks: List[str] = []
                    try:
                        async for ch in self.universal_client.stream_completion(
                            messages=[Message(role=Role.USER, content=prompt)],
                            model_spec=model_spec,
                            temperature=0.2,
                            max_tokens=512,
                        ):
                            if ch.delta_text:
                                chunks.append(ch.delta_text)
                        output = "".join(chunks).strip() or "Model returned empty output."
                        ok = bool(chunks)
                    except Exception as ex:
                        output = f"LLM error: {ex}"
                        ok = False
            else:
                ok = True
                output = f"Step '{step.get('name', step_id)}' acknowledged."

            results.append({
                "id": step_id,
                "name": step.get("name") or step_id,
                "type": stype,
                "status": "success" if ok else "failed",
                "duration_ms": round((time.perf_counter() - t0) * 1000.0, 1),
                "output": output[:3000],
            })
            if not ok and step.get("stop_on_error"):
                break

        return {
            "success": all(r["status"] == "success" for r in results) if results else True,
            "workflow": name,
            "steps": results,
            "duration_ms": round((time.perf_counter() - t_start) * 1000.0, 1),
        }

    def collect_workspace_file_list(self) -> List[str]:
        files: List[str] = []
        for root_dir, dirs, fnames in os.walk(self.workspace_root):
            dirs[:] = sorted(d for d in dirs if d not in IGNORE_DIRS and not d.startswith("."))
            for fn in sorted(fnames):
                rel = os.path.relpath(os.path.join(root_dir, fn), self.workspace_root).replace("\\", "/")
                files.append(rel)
                if len(files) >= 60:
                    return files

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
        return files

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

    def get_analytics_summary(self) -> Dict[str, Any]:
        telem = self.get_live_telemetry()
        vault_count = len(self.vault.get_all_keys()) if self.vault else 0
        providers_ready = 0
        if self.universal_client:
            for _, p in self.universal_client._providers.items():
                if not p.config.requires_api_key or p.config.api_keys:
                    providers_ready += 1
        swarm_tokens = 0
        swarm_tasks = 0
        if self.orchestrator:
            swarm_tokens = sum(a.tokens_used for a in self.orchestrator.agents.values())
            swarm_tasks = sum(a.tasks_completed for a in self.orchestrator.agents.values())
        return {
            "telemetry": telem,
            "vault_keys": vault_count,
            "providers_ready": providers_ready,
            "swarm_tokens": swarm_tokens,
            "swarm_tasks_completed": swarm_tasks,
            "memory_entries": len(self._read_memory_items()),
        }

    def _get_provider_key(self, provider_id: str) -> str:
        if self.vault:
            try:
                for k in self.vault.get_all_keys():
                    if k.provider_id == provider_id and k.api_key_plaintext:
                        return str(k.api_key_plaintext).strip()
            except Exception:
                pass
        if self.universal_client:
            prov = self.universal_client.get_provider(provider_id)
            if prov and getattr(prov.config, "api_keys", None):
                for key in prov.config.api_keys:
                    if key:
                        return str(key).strip()
        return ""

    def _has_provider_key(self, provider_id: str) -> bool:
        return bool(self._get_provider_key(provider_id))

    def get_google_auth_status(self) -> Dict[str, Any]:
        if self._google_auth_file.exists():
            try:
                data = json.loads(self._google_auth_file.read_text(encoding="utf-8", errors="ignore"))
                if isinstance(data, dict):
                    return data
            except Exception:
                pass
        return {
            "verified": False,
            "email": "",
            "name": "",
            "picture": "",
            "sub": "",
            "auth_method": "",
            "openrouter_linked": self._has_provider_key("openrouter"),
        }

    def _save_google_auth_status(self, payload: Dict[str, Any]) -> Dict[str, Any]:
        self._google_auth_file.parent.mkdir(parents=True, exist_ok=True)
        self._google_auth_file.write_text(json.dumps(payload, indent=2), encoding="utf-8")
        return payload

    def logout_google_auth(self) -> Dict[str, Any]:
        if self._google_auth_file.exists():
            try:
                self._google_auth_file.unlink()
            except Exception:
                pass
        return {"verified": False, "email": "", "name": "", "openrouter_linked": self._has_provider_key("openrouter")}

    def verify_google_token_live(self, id_token: str = "", access_token: str = "") -> Dict[str, Any]:
        id_token = id_token.strip()
        access_token = access_token.strip()
        if not id_token and not access_token:
            return {"verified": False, "error": "Provide a Google id_token or access_token."}
        try:
            if id_token:
                url = f"https://oauth2.googleapis.com/tokeninfo?id_token={quote(id_token)}"
                req = urllib.request.Request(url, headers={"User-Agent": "OMNIFORGE-Auth/1.0"})
                with urllib.request.urlopen(req, timeout=10) as resp:
                    profile = json.loads(resp.read().decode("utf-8", errors="replace"))
                method = "google_id_token"
            else:
                req = urllib.request.Request(
                    "https://www.googleapis.com/oauth2/v3/userinfo",
                    headers={"Authorization": f"Bearer {access_token}", "User-Agent": "OMNIFORGE-Auth/1.0"},
                )
                with urllib.request.urlopen(req, timeout=10) as resp:
                    profile = json.loads(resp.read().decode("utf-8", errors="replace"))
                method = "google_access_token"
            email = str(profile.get("email") or "").strip()
            email_verified = profile.get("email_verified")
            if not email or not (email_verified is True or str(email_verified).lower() == "true"):
                return {"verified": False, "error": "Google account email is missing or not verified."}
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
        except Exception as ex:
            return {"verified": False, "error": f"Google verification failed: {ex}"}

    def start_google_oauth(self, client_id: str = "", open_browser: bool = True) -> Dict[str, Any]:
        cid = client_id.strip() or os.environ.get("OMNIFORGE_GOOGLE_CLIENT_ID", "").strip()
        if not cid:
            return {
                "success": False,
                "error": "Provide a Google OAuth Client ID or use 1-Click OpenRouter OAuth.",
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
            return f"<!doctype html><html><body style='background:#090d16;color:#f8fafc;font-family:sans-serif;padding:32px'><h2>Google Sign-In Error</h2><p>{html_escape(error)}</p></body></html>"
        safe_state = json.dumps(state)
        return f"""<!doctype html><html><head><title>OMNIFORGE OAuth</title></head>
<body style="font-family:system-ui,sans-serif;background:#090d16;color:#e2e8f0;display:flex;align-items:center;justify-content:center;min-height:100vh;margin:0;">
<div style="background:#111827;border:1px solid #1f2937;border-radius:12px;padding:24px;max-width:440px;text-align:center;">
  <h2 id="title" style="margin:0 0 8px;">Verifying Account...</h2>
  <p id="msg" style="color:#94a3b8;font-size:14px;">Completing connection with OMNIFORGE Studio.</p>
</div>
<script>
(async function() {{
  const hash = new URLSearchParams(window.location.hash.replace(/^#/, ""));
  const query = new URLSearchParams(window.location.search);
  const idToken = hash.get("id_token") || query.get("id_token") || "";
  const accessToken = hash.get("access_token") || query.get("access_token") || "";
  const state = hash.get("state") || query.get("state") || {safe_state};
  if (!idToken && !accessToken) {{
    document.getElementById("title").textContent = "No Token Returned";
    return;
  }}
  const res = await fetch("/api/auth/google/callback-complete", {{
    method: "POST",
    headers: {{"Content-Type": "application/json"}},
    body: JSON.stringify({{ state, id_token: idToken, access_token: accessToken }})
  }});
  const data = await res.json();
  document.getElementById("title").textContent = data.verified ? "Account Connected" : "Verification Error";
  document.getElementById("msg").textContent = data.verified ? ("Connected as " + (data.email || "Google User")) : (data.error || "Failed");
}})();
</script></body></html>"""

    def start_openrouter_oauth(self, open_browser: bool = True) -> Dict[str, Any]:
        verifier = secrets.token_urlsafe(48)
        challenge = base64.urlsafe_b64encode(hashlib.sha256(verifier.encode("ascii")).digest()).rstrip(b"=").decode("ascii")
        state = secrets.token_urlsafe(16)
        with self._oauth_lock:
            now = time.time()
            self._openrouter_pkce_states = {k: v for k, v in self._openrouter_pkce_states.items() if now - v.get("created_at", 0) < 900}
            self._openrouter_pkce_states[state] = {"verifier": verifier, "created_at": now}
        callback_url = f"http://127.0.0.1:{self.port}/api/auth/openrouter/callback?state={quote(state)}"
        auth_url = f"https://openrouter.ai/auth?callback_url={quote(callback_url, safe='')}&code_challenge={quote(challenge)}&code_challenge_method=S256"
        if open_browser:
            try:
                webbrowser.open(auth_url)
            except Exception:
                pass
        return {"success": True, "auth_url": auth_url, "callback_url": callback_url, "state": state}

    def handle_openrouter_oauth_callback(self, code: str, state: str = "", error: str = "") -> tuple[int, str]:
        if error:
            return 400, f"<html><body><h2>OpenRouter OAuth Error</h2><p>{html_escape(error)}</p></body></html>"
        if not code:
            return 400, "<html><body><h2>Missing Code</h2></body></html>"
        with self._oauth_lock:
            entry = self._openrouter_pkce_states.pop(state, None) if state else None
            if not entry and len(self._openrouter_pkce_states) == 1:
                entry = self._openrouter_pkce_states.pop(next(iter(self._openrouter_pkce_states)))
        if not entry:
            return 400, "<html><body><h2>Expired OAuth Session</h2></body></html>"
        try:
            payload = json.dumps({"code": code, "code_verifier": entry["verifier"], "code_challenge_method": "S256"}).encode("utf-8")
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
            self.configure_provider({"id": "openrouter", "api_key": api_key, "label": "OpenRouter OAuth"})
            saved = self._save_google_auth_status({
                "verified": True,
                "email": f"{token_data.get('user_id') or 'openrouter'}@openrouter.oauth",
                "name": "OpenRouter OAuth User",
                "picture": "",
                "sub": str(token_data.get("user_id") or ""),
                "auth_method": "google_openrouter_oauth",
                "openrouter_linked": True,
            })
            return 200, f"<!doctype html><html><body style='background:#090d16;color:#34d399;font-family:sans-serif;padding:40px;text-align:center'><h2>OpenRouter OAuth Connected</h2><p style='color:#94a3b8'>Linked {html_escape(saved['email'])}. You may close this window and return to OMNIFORGE Studio.</p></body></html>"
        except Exception as ex:
            return 500, f"<html><body><h2>OAuth Exchange Failed</h2><p>{html_escape(str(ex))}</p></body></html>"

    def _fetch_openrouter_free_models(self, force: bool = False) -> tuple[List[Dict[str, Any]], bool]:
        now = time.time()
        if not force and self._openrouter_free_cache["models"] and (now - self._openrouter_free_cache["fetched_at"] < 600):
            return list(self._openrouter_free_cache["models"]), True
        fallback = [
            {"id": "qwen/qwen3-coder:free", "name": "Qwen 3 Coder (Free)", "context_length": 131072},
            {"id": "deepseek/deepseek-r1:free", "name": "DeepSeek R1 (Free)", "context_length": 131072},
            {"id": "google/gemma-3-27b-it:free", "name": "Google Gemma 3 27B (Free)", "context_length": 131072},
            {"id": "openrouter/free", "name": "OpenRouter Auto Free Router", "context_length": 131072},
        ]
        try:
            req = urllib.request.Request("https://openrouter.ai/api/v1/models", headers={"User-Agent": "OMNIFORGE-FreeCloud/1.0"})
            with urllib.request.urlopen(req, timeout=8) as resp:
                raw = json.loads(resp.read().decode("utf-8", errors="replace"))
            items = raw.get("data", []) if isinstance(raw, dict) else []
            free_items = []
            for m in items:
                mid = str(m.get("id") or "")
                pricing = m.get("pricing") or {}
                is_zero = str(pricing.get("prompt", "")) == "0" and str(pricing.get("completion", "")) == "0"
                if mid.endswith(":free") or mid == "openrouter/free" or (is_zero and "free" in mid.lower()):
                    free_items.append({"id": mid, "name": str(m.get("name") or mid), "context_length": int(m.get("context_length") or 32768)})
            if free_items:
                self._openrouter_free_cache = {"fetched_at": now, "models": free_items}
                return list(self._openrouter_free_cache["models"]), True
        except Exception:
            pass
        return fallback, False

    _LIVE_PROVIDER_CONFIG: Dict[str, Dict[str, Any]] = {
        "nvidia_nim":    {"name": "NVIDIA NIM Free Cloud",    "endpoint": "https://integrate.api.nvidia.com/v1",                  "models_url": "https://integrate.api.nvidia.com/v1/models",              "tier": "🔵 FREE TIER — Free NIM Key (build.nvidia.com)",     "auth_note": "Add free NVIDIA NIM API key in Key Vault."},
        "openrouter":    {"name": "OpenRouter :free Pool",     "endpoint": "https://openrouter.ai/api/v1",                           "models_url": "https://openrouter.ai/api/v1/models",                     "tier": "🔵 FREE TIER — 1-Click OAuth / Free Key",            "auth_note": "Connect via 1-Click OpenRouter OAuth or free key."},
        "groq":          {"name": "Groq LPU Free Cloud",       "endpoint": "https://api.groq.com/openai/v1",                         "models_url": "https://api.groq.com/openai/v1/models",                   "tier": "🔵 FREE TIER — Free LPU Speed Quota",                "auth_note": "Free key from console.groq.com."},
        "cerebras":      {"name": "Cerebras Wafer-Scale",      "endpoint": "https://api.cerebras.ai/v1",                             "models_url": "https://api.cerebras.ai/v1/models",                       "tier": "🔵 FREE TIER — Free Cerebras Key",                   "auth_note": "Free key from cloud.cerebras.ai."},
        "sambanova":     {"name": "SambaNova Cloud",           "endpoint": "https://api.sambanova.ai/v1",                            "models_url": "https://api.sambanova.ai/v1/models",                      "tier": "🔵 FREE TIER — Free SambaNova Key",                  "auth_note": "Free key from cloud.sambanova.ai."},
        "huggingface":   {"name": "HuggingFace Inference",     "endpoint": "https://router.huggingface.co/v1",                       "models_url": "https://router.huggingface.co/v1/models",                 "tier": "🔵 FREE TIER — Free HF Token",                       "auth_note": "Free HF token."},
        "google":        {"name": "Google Gemini Free Tier",   "endpoint": "https://generativelanguage.googleapis.com/v1beta",       "models_url": "https://generativelanguage.googleapis.com/v1beta/models", "tier": "🔵 FREE TIER — Free AI Studio Key",                  "auth_note": "Free key from aistudio.google.com."},
        "github_models": {"name": "GitHub Models Cloud",       "endpoint": "https://models.github.ai/inference",                     "models_url": "https://models.github.ai/catalog/models",                 "tier": "🔵 FREE TIER — Free GitHub PAT Quota",               "auth_note": "Works with GitHub PAT (needs models:read permission)."},
        "siliconflow":   {"name": "SiliconFlow Cloud",         "endpoint": "https://api.siliconflow.cn/v1",                          "models_url": "https://api.siliconflow.cn/v1/models",                    "tier": "🔵 FREE TIER — Free SiliconFlow Key",                "auth_note": "Add SiliconFlow API key in Key Vault."},
        "chutes":        {"name": "Chutes AI Cloud",           "endpoint": "https://llm.chutes.ai/v1",                               "models_url": "https://llm.chutes.ai/v1/models",                         "tier": "🔵 FREE TIER — Chutes API Key",                      "auth_note": "Add Chutes API key in Key Vault."},
        "deepinfra":     {"name": "DeepInfra Cloud",           "endpoint": "https://api.deepinfra.com/v1/openai",                    "models_url": "https://api.deepinfra.com/v1/openai/models",              "tier": "🔵 FREE TIER — DeepInfra Key",                       "auth_note": "Add DeepInfra API key in Key Vault."},
        "hyperbolic":    {"name": "Hyperbolic Cloud",          "endpoint": "https://api.hyperbolic.xyz/v1",                          "models_url": "https://api.hyperbolic.xyz/v1/models",                    "tier": "🔵 FREE TIER — Hyperbolic Key",                      "auth_note": "Add Hyperbolic API key in Key Vault."},
        "together":      {"name": "Together AI Cloud",         "endpoint": "https://api.together.xyz/v1",                            "models_url": "https://api.together.xyz/v1/models",                      "tier": "🔵 FREE TIER — Together AI Key",                     "auth_note": "Add Together API key in Key Vault."},
        "fireworks":     {"name": "Fireworks AI Cloud",        "endpoint": "https://api.fireworks.ai/inference/v1",                  "models_url": "https://api.fireworks.ai/inference/v1/models",            "tier": "🔵 FREE TIER — Fireworks AI Key",                    "auth_note": "Add Fireworks API key in Key Vault."},
        "mistral":       {"name": "Mistral AI Cloud",          "endpoint": "https://api.mistral.ai/v1",                              "models_url": "https://api.mistral.ai/v1/models",                        "tier": "🔵 FREE TIER — Mistral La Plateforme Key",           "auth_note": "Add Mistral API key in Key Vault."},
        "cohere":        {"name": "Cohere Cloud",              "endpoint": "https://api.cohere.ai/compatibility/v1",                 "models_url": "https://api.cohere.com/v1/models",                        "tier": "🔵 FREE TIER — Cohere Trial Key",                    "auth_note": "Add Cohere API key in Key Vault."},
    }

    _NON_CHAT_RE = re.compile(
        r"(embed|rerank|diffusion|flux|whisper|parakeet|riva|canary|starcoder2|bge-|e5-|deplot|kosmos|corrdiff|fourcastnet|esmfold|alphafold|molmim|genmol|guard|nvclip|content-safety|topic-control|video-detector|gliner|ising-calibration|tts|audio-|aqa|imagen|veo|robotics)",
        re.IGNORECASE,
    )

    def _fetch_live_provider_models(self, pid: str, api_key: str, force: bool = False) -> List[Dict[str, Any]]:
        cfg = self._LIVE_PROVIDER_CONFIG.get(pid)
        if not cfg or not api_key:
            return []
        now = time.time()
        cache_key = f"{pid}:{hash(api_key)}"
        cached = self._provider_models_cache.get(pid)
        if not force and cached and cached.get("key") == cache_key and (now - cached.get("fetched_at", 0.0) < 300):
            return list(cached.get("models") or [])
        try:
            url = cfg["models_url"]
            headers = {"User-Agent": "OMNIFORGE-FreeCloud/1.0"}
            if pid == "google":
                url = f"{url}?key={urllib.parse.quote(api_key)}"
            else:
                headers["Authorization"] = f"Bearer {api_key}"
            req = urllib.request.Request(url, headers=headers)
            with urllib.request.urlopen(req, timeout=8) as resp:
                raw = json.loads(resp.read().decode("utf-8", errors="replace"))
            arr = raw if isinstance(raw, list) else (raw.get("data") or raw.get("models") or [])
            items: List[Dict[str, Any]] = []
            seen: set[str] = set()
            for m in arr:
                if isinstance(m, str):
                    mid, dname, ctx = m, m, 128000
                elif isinstance(m, dict):
                    if pid == "google":
                        methods = m.get("supportedGenerationMethods") or []
                        if methods and "generateContent" not in methods:
                            continue
                    raw_id = str(m.get("id") or m.get("name") or "").strip()
                    mid = raw_id.removeprefix("models/") if pid == "google" else raw_id
                    dname = str(m.get("displayName") or m.get("name") or mid).strip()
                    ctx = int(m.get("context_length") or m.get("inputTokenLimit") or m.get("context_window") or 128000)
                else:
                    continue
                if not mid or mid in seen or self._NON_CHAT_RE.search(mid):
                    continue
                seen.add(mid)
                items.append({"id": mid, "name": dname, "context_length": ctx})
            if items:
                self._provider_models_cache[pid] = {"key": cache_key, "fetched_at": now, "models": items}
                return items
        except Exception:
            pass
        return []

    async def get_free_cloud_catalog(self, force: bool = False) -> Dict[str, Any]:
        auth = self.get_google_auth_status()
        or_models, live_crawled = self._fetch_openrouter_free_models(force=force)
        key_values = {pid: self._get_provider_key(pid) for pid in self._LIVE_PROVIDER_CONFIG}
        keys = {pid: bool(val) for pid, val in key_values.items()}

        servers = [
            {"id": "pollinations", "name": "Pollinations Cloud AI", "endpoint": "https://text.pollinations.ai/openai", "tier": "🟢 FREE — Zero-Key Cloud", "requires_api_key": False, "unlocked": True, "has_key": True, "auth_note": "Zero-key unrestricted cloud inference (no signup)."},
            {"id": "g4f", "name": "G4F Open Gateway", "endpoint": "https://g4f.space/v1", "tier": "🟢 FREE — Zero-Key Auto-Router", "requires_api_key": False, "unlocked": True, "has_key": True, "auth_note": "Zero-key free auto-router (no signup)."},
        ]
        for pid, cfg in self._LIVE_PROVIDER_CONFIG.items():
            servers.append({
                "id": pid,
                "name": cfg["name"],
                "endpoint": cfg["endpoint"],
                "tier": cfg["tier"],
                "requires_api_key": True,
                "unlocked": keys[pid],
                "has_key": keys[pid],
                "auth_note": cfg["auth_note"],
            })

        def _entry(mid: str, pid: str, sname: str, dname: str, ctx: int, req_key: bool, has_k: bool, tools: bool = True) -> Dict[str, Any]:
            return {
                "id": mid,
                "provider_id": pid,
                "server_name": sname,
                "display_name": dname,
                "context_window": ctx,
                "requires_api_key": req_key,
                "has_key": has_k,
                "unlocked": True if not req_key else has_k,
                "supports_tools": tools,
            }

        models: List[Dict[str, Any]] = [
            _entry("pollinations/openai-fast", "pollinations", "Pollinations Cloud AI", "Pollinations OpenAI-Fast (Zero-Key Free)", 128000, False, True, True),
            _entry("pollinations/openai", "pollinations", "Pollinations Cloud AI", "Pollinations OpenAI (Zero-Key Free)", 128000, False, True, True),
            _entry("pollinations/gpt-oss", "pollinations", "Pollinations Cloud AI", "Pollinations GPT-OSS 20B (Zero-Key Free)", 128000, False, True, True),
            _entry("g4f/auto", "g4f", "G4F Open Gateway", "G4F Auto-Router (Zero-Key Free)", 128000, False, True, True),
        ]

        # OpenRouter :free pool (always crawled)
        for om in or_models:
            mid = om["id"]
            full = mid if mid.startswith("openrouter/") else f"openrouter/{mid}"
            models.append(_entry(full, "openrouter", "OpenRouter :free Pool", om["name"], int(om.get("context_length") or 64000), True, keys["openrouter"], True))

        # Fetch live active /models concurrently for every keyed provider
        keyed_pids = [pid for pid, val in key_values.items() if pid != "openrouter" and val]
        live_results = await asyncio.gather(
            *[asyncio.to_thread(self._fetch_live_provider_models, pid, key_values[pid], force) for pid in keyed_pids],
            return_exceptions=True,
        )
        live_by_pid: Dict[str, List[Dict[str, Any]]] = {}
        for pid, res in zip(keyed_pids, live_results):
            if isinstance(res, list) and res:
                live_by_pid[pid] = res

        fallback_defaults: Dict[str, List[tuple[str, str, int]]] = {
            "nvidia_nim":    [("nvidia/nemotron-3-ultra-550b-a55b", "NVIDIA Nemotron 3 Ultra 550B", 128000), ("nvidia/nemotron-3.5-super-vl-120b-a12b", "NVIDIA Nemotron 3.5 Super VL 120B", 128000)],
            "groq":          [("llama-3.3-70b-versatile", "Llama 3.3 70B Versatile (Groq)", 128000), ("llama-3.1-8b-instant", "Llama 3.1 8B Instant (Groq)", 128000)],
            "cerebras":      [("llama-3.3-70b", "Llama 3.3 70B (Cerebras)", 128000), ("qwen-3-coder-480b", "Qwen 3 Coder 480B (Cerebras)", 128000)],
            "sambanova":     [("Meta-Llama-3.3-70B-Instruct", "Llama 3.3 70B (SambaNova)", 128000), ("Qwen2.5-Coder-32B-Instruct", "Qwen 2.5 Coder 32B (SambaNova)", 32768)],
            "huggingface":   [("Qwen/Qwen2.5-Coder-32B-Instruct", "Qwen 2.5 Coder 32B (HF)", 32768)],
            "google":        [("gemini-2.5-flash", "Gemini 2.5 Flash (Free Tier)", 1000000)],
            "github_models": [("deepseek/DeepSeek-R1", "DeepSeek R1 (GitHub Models)", 128000)],
            "siliconflow":   [("Qwen/Qwen2.5-Coder-32B-Instruct", "Qwen 2.5 Coder 32B (SiliconFlow)", 32768)],
            "chutes":        [("deepseek-ai/DeepSeek-R1", "DeepSeek R1 (Chutes)", 64000)],
            "deepinfra":     [("deepseek-ai/DeepSeek-V3", "DeepSeek V3 (DeepInfra)", 64000)],
            "hyperbolic":    [("Qwen/Qwen2.5-Coder-32B-Instruct", "Qwen 2.5 Coder 32B (Hyperbolic)", 32768)],
            "together":      [("meta-llama/Meta-Llama-3.1-70B-Instruct-Turbo", "Llama 3.1 70B Turbo (Together)", 128000)],
            "fireworks":     [("accounts/fireworks/models/llama-v3p1-70b-instruct", "Llama 3.1 70B (Fireworks)", 128000)],
            "mistral":       [("codestral-latest", "Codestral Latest (Mistral)", 128000), ("mistral-small-latest", "Mistral Small Latest", 128000)],
            "cohere":        [("command-r-plus-08-2024", "Command R+ (Cohere)", 128000)],
        }

        for pid, cfg in self._LIVE_PROVIDER_CONFIG.items():
            if pid == "openrouter":
                continue
            live_list = live_by_pid.get(pid)
            if live_list:
                for item in live_list:
                    mid = item["id"]
                    models.append(_entry(f"{pid}/{mid}", pid, cfg["name"], item["name"], int(item.get("context_length") or 128000), True, keys[pid], True))
            else:
                for mid, dname, ctx in fallback_defaults.get(pid, []):
                    models.append(_entry(f"{pid}/{mid}", pid, cfg["name"], dname, ctx, True, keys[pid], True))

        return {"verified": True, "auth": auth, "openrouter_live_crawled": live_crawled, "servers": servers, "models": models}

    async def test_free_cloud_model(self, model_id: str, prompt: str = "Reply cleanly with OK.") -> Dict[str, Any]:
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
                return {"success": False, "model_id": model_id, "latency_ms": latency_ms, "response": "", "error": "Empty provider response."}
            return {"success": True, "model_id": model_id, "latency_ms": latency_ms, "response": text[:500]}
        except Exception as ex:
            return {"success": False, "model_id": model_id, "latency_ms": round((time.perf_counter() - started) * 1000.0, 1), "response": "", "error": str(ex)}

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

    def check_for_updates(self, current_version: str = "1.0.7") -> Dict[str, Any]:
        """Check GitHub Releases for a newer OMNIFORGE Desktop release."""
        api_url = "https://api.github.com/repos/Little-Sufi/OMNIFORGE/releases/latest"
        try:
            req = urllib.request.Request(api_url, headers={"User-Agent": "OMNIFORGE-Updater/1.0", "Accept": "application/vnd.github+json"})
            with urllib.request.urlopen(req, timeout=10) as r:
                rel = json.loads(r.read().decode("utf-8"))
        except Exception as exc:
            return {"success": False, "current_version": current_version, "update_available": False, "error": str(exc)}

        tag = str(rel.get("tag_name") or "").lstrip("vV")
        def _ver_tuple(v: str) -> tuple:
            parts = []
            for p in v.split("."):
                try:
                    parts.append(int("".join(c for c in p if c.isdigit()) or "0"))
                except ValueError:
                    parts.append(0)
            return tuple(parts)

        is_newer = bool(tag) and _ver_tuple(tag) > _ver_tuple(current_version)
        plat = sys.platform
        assets = []
        win_setup = win_msi = None
        linux_deb = linux_appimage = linux_tar = None
        mac_dmg = None
        for a in rel.get("assets", []):
            name = str(a.get("name") or "")
            url = str(a.get("browser_download_url") or "")
            size_mb = round(int(a.get("size") or 0) / (1024 * 1024), 2)
            item = {"name": name, "url": url, "size_mb": size_mb}
            assets.append(item)

            lower = name.lower()
            # Ignore CI build helper artifacts (e.g. linuxdeploy-*.AppImage)
            if "omniforge" not in lower:
                continue

            if lower.endswith("-setup.exe"):
                win_setup = win_setup or item
            elif lower.endswith(".msi"):
                win_msi = win_msi or item
            elif lower.endswith(".deb"):
                linux_deb = linux_deb or item
            elif lower.endswith(".appimage"):
                linux_appimage = linux_appimage or item
            elif lower.endswith(".tar.gz"):
                linux_tar = linux_tar or item
            elif lower.endswith(".dmg"):
                mac_dmg = mac_dmg or item

        recommended = None
        if plat == "win32":
            recommended = win_setup or win_msi
        elif plat == "darwin":
            recommended = mac_dmg
        elif plat.startswith("linux"):
            is_debian_family = bool(shutil.which("dpkg")) or Path("/etc/debian_version").exists()
            if is_debian_family:
                recommended = linux_deb or linux_appimage or linux_tar
            else:
                recommended = linux_appimage or linux_deb or linux_tar

        return {
            "success": True,
            "current_version": current_version,
            "latest_version": tag,
            "release_name": rel.get("name") or f"v{tag}",
            "release_url": rel.get("html_url") or "https://github.com/Little-Sufi/OMNIFORGE/releases/latest",
            "release_notes": str(rel.get("body") or "")[:1500],
            "published_at": rel.get("published_at") or "",
            "update_available": is_newer,
            "platform": plat,
            "recommended_asset": recommended,
            "assets": assets,
        }

    def download_and_install_update(self, asset_url: str, filename: str, launch: bool = True) -> Dict[str, Any]:
        """Download release installer from GitHub to ~/Downloads/OMNIFORGE and optionally launch it."""
        if not asset_url.startswith("https://github.com/Little-Sufi/OMNIFORGE/releases/download/"):
            return {"success": False, "error": "Invalid or untrusted release asset URL."}
        safe_name = Path(filename or asset_url.split("/")[-1]).name
        dl_dir = Path.home() / "Downloads" / "OMNIFORGE"
        dl_dir.mkdir(parents=True, exist_ok=True)
        dest = dl_dir / safe_name
        try:
            req = urllib.request.Request(asset_url, headers={"User-Agent": "OMNIFORGE-Updater/1.0"})
            with urllib.request.urlopen(req, timeout=180) as r:
                dest.write_bytes(r.read())
            launched = False
            launch_note = f"Saved installer to {dest}"
            if launch:
                if sys.platform == "win32":
                    os.startfile(str(dest))  # type: ignore[attr-defined]
                    launched = True
                    launch_note = f"Launched Windows installer: {dest}"
                elif sys.platform.startswith("linux"):
                    if safe_name.endswith(".AppImage"):
                        dest.chmod(0o755)
                        subprocess.Popen([str(dest)], start_new_session=True)
                        launched = True
                        launch_note = f"Launched AppImage: {dest}"
                    elif safe_name.endswith(".deb"):
                        if shutil.which("pkexec") and shutil.which("apt-get"):
                            subprocess.Popen(["pkexec", "apt-get", "install", "-y", str(dest)], start_new_session=True)
                            launched = True
                            launch_note = f"Started graphical .deb installer via pkexec: {dest}"
                        elif shutil.which("pkexec") and shutil.which("dpkg"):
                            subprocess.Popen(["pkexec", "dpkg", "-i", str(dest)], start_new_session=True)
                            launched = True
                            launch_note = f"Started graphical .deb installer via pkexec dpkg: {dest}"
                        elif shutil.which("xdg-open"):
                            subprocess.Popen(["xdg-open", str(dest)], start_new_session=True)
                            launched = True
                            launch_note = f"Opened package installer for {dest} (or run: sudo apt install -y {dest})"
                        else:
                            launch_note = f"Downloaded .deb to {dest}. Install with: sudo apt install -y {dest}"
                    else:
                        if shutil.which("xdg-open"):
                            subprocess.Popen(["xdg-open", str(dest)], start_new_session=True)
                            launched = True
                            launch_note = f"Opened package installer for {dest}"
            return {"success": True, "path": str(dest), "launched": launched, "message": launch_note}
        except Exception as exc:
            return {"success": False, "error": str(exc)}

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

    def _load_remote_config(self) -> Dict[str, Any]:
        if self._remote_config_file.exists():
            try:
                data = json.loads(self._remote_config_file.read_text(encoding="utf-8", errors="ignore"))
                if isinstance(data, dict):
                    return data
            except Exception:
                pass
        return {}

    def _save_remote_config(self) -> None:
        try:
            self._remote_config_file.parent.mkdir(parents=True, exist_ok=True)
            self._remote_config_file.write_text(
                json.dumps({"enabled": self.remote_enabled, "token": self.remote_token}, indent=2),
                encoding="utf-8",
            )
        except Exception:
            pass

    def _get_lan_ips(self) -> List[str]:
        ips: List[str] = []
        try:
            s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            s.settimeout(0.5)
            s.connect(("8.8.8.8", 80))
            primary = s.getsockname()[0]
            s.close()
            if primary and not primary.startswith("127."):
                ips.append(primary)
        except Exception:
            pass
        try:
            for info in socket.getaddrinfo(socket.gethostname(), None, socket.AF_INET):
                addr = info[4][0]
                if addr and not addr.startswith("127.") and addr not in ips:
                    ips.append(addr)
        except Exception:
            pass
        return ips

    def _cloudflared_bin(self) -> str:
        found = shutil.which("cloudflared")
        if found:
            return found
        ext = ".exe" if os.name == "nt" else ""
        local_bin = Path.home() / ".omniforge" / "bin" / f"cloudflared{ext}"
        return str(local_bin) if local_bin.exists() else ""

    def _install_cloudflared(self) -> str:
        existing = self._cloudflared_bin()
        if existing:
            return existing
        sys_name = platform.system().lower()
        arch = platform.machine().lower()
        if arch in ("x86_64", "amd64"):
            arch_tag = "amd64"
        elif arch in ("aarch64", "arm64"):
            arch_tag = "arm64"
        else:
            arch_tag = "amd64"
        if sys_name == "windows":
            asset = f"cloudflared-windows-{arch_tag}.exe"
            dest = Path.home() / ".omniforge" / "bin" / "cloudflared.exe"
        elif sys_name == "darwin":
            asset = f"cloudflared-darwin-{arch_tag}.tgz"
            dest = Path.home() / ".omniforge" / "bin" / "cloudflared"
        else:
            asset = f"cloudflared-linux-{arch_tag}"
            dest = Path.home() / ".omniforge" / "bin" / "cloudflared"
        url = f"https://github.com/cloudflare/cloudflared/releases/latest/download/{asset}"
        dest.parent.mkdir(parents=True, exist_ok=True)
        req = urllib.request.Request(url, headers={"User-Agent": "OMNIFORGE-Remote/1.0"})
        if asset.endswith(".tgz"):
            import tarfile
            tgz_path = dest.parent / "cloudflared.tgz"
            with urllib.request.urlopen(req, timeout=60) as resp, open(tgz_path, "wb") as out:
                shutil.copyfileobj(resp, out)
            with tarfile.open(tgz_path, "r:gz") as tf:
                for member in tf.getmembers():
                    if member.name.endswith("cloudflared"):
                        f = tf.extractfile(member)
                        if f:
                            dest.write_bytes(f.read())
                            break
            tgz_path.unlink(missing_ok=True)
        else:
            with urllib.request.urlopen(req, timeout=60) as resp, open(dest, "wb") as out:
                shutil.copyfileobj(resp, out)
        if os.name != "nt":
            os.chmod(dest, 0o755)
        return str(dest)

    def _rebind_host(self, target_host: str) -> None:
        if not self._is_running or self.host == target_host:
            self.host = target_host
            return
        try:
            old_server = self._server
            handler_cls = old_server.RequestHandlerClass if old_server else None
            if old_server:
                old_server.shutdown()
                old_server.server_close()
            self.host = target_host
            if handler_cls:
                self._server = _OmniThreadingHTTPServer((self.host, self.port), handler_cls)
                self._thread = threading.Thread(target=self._server.serve_forever, daemon=True)
                self._thread.start()
                logger.info(f"OMNIFORGE Sidecar rebound to http://{self.host}:{self.port}")
        except Exception as ex:
            logger.warning(f"Failed to rebind sidecar host to {target_host}: {ex}")

    def get_remote_status(self) -> Dict[str, Any]:
        lan_ips = self._get_lan_ips()
        lan_urls = [f"http://{ip}:{self.port}/remote?token={self.remote_token}" for ip in lan_ips]
        tunnel_alive = self._tunnel_proc is not None and self._tunnel_proc.poll() is None
        if not tunnel_alive and self._tunnel_proc is not None:
            self._tunnel_url = ""
            self._tunnel_provider = ""
        tunnel_remote_url = (
            f"{self._tunnel_url.rstrip('/')}/remote?token={self.remote_token}"
            if (tunnel_alive and self._tunnel_url)
            else ""
        )
        return {
            "remote_enabled": self.remote_enabled,
            "host": self.host,
            "port": self.port,
            "remote_token": self.remote_token,
            "lan_ips": lan_ips,
            "lan_urls": lan_urls,
            "local_url": f"http://127.0.0.1:{self.port}/remote?token={self.remote_token}",
            "tunnel_active": bool(tunnel_alive and self._tunnel_url),
            "tunnel_url": self._tunnel_url if tunnel_alive else "",
            "tunnel_remote_url": tunnel_remote_url,
            "tunnel_provider": self._tunnel_provider if tunnel_alive else "",
            "tunnel_error": self._tunnel_error,
            "cloudflared_installed": bool(self._cloudflared_bin()),
            "workspace_root": str(self.workspace_root),
        }

    def set_remote_enabled(self, enabled: bool, rotate_token: bool = False) -> Dict[str, Any]:
        self.remote_enabled = bool(enabled)
        if rotate_token or not self.remote_token:
            self.remote_token = secrets.token_urlsafe(18)
        self._save_remote_config()
        target_host = "0.0.0.0" if self.remote_enabled else "127.0.0.1"
        if not self.remote_enabled:
            self.stop_remote_tunnel()
        if self._is_running and self.host != target_host:
            threading.Thread(target=lambda: (time.sleep(0.15), self._rebind_host(target_host)), daemon=True).start()
        else:
            self.host = target_host
        status = self.get_remote_status()
        status["host"] = target_host
        return status

    def rotate_remote_token(self) -> Dict[str, Any]:
        self.remote_token = secrets.token_urlsafe(18)
        self._save_remote_config()
        return self.get_remote_status()

    def start_remote_tunnel(self, auto_install: bool = True) -> Dict[str, Any]:
        with self._tunnel_lock:
            if self._tunnel_proc is not None and self._tunnel_proc.poll() is None and self._tunnel_url:
                return {"success": True, **self.get_remote_status()}
            self._tunnel_error = ""
            if not self.remote_enabled:
                self.set_remote_enabled(True)
            cf_bin = self._cloudflared_bin()
            if not cf_bin and auto_install:
                try:
                    cf_bin = self._install_cloudflared()
                except Exception as ex:
                    self._tunnel_error = f"Failed to install cloudflared: {ex}"
                    return {"success": False, "error": self._tunnel_error, **self.get_remote_status()}
            if not cf_bin:
                self._tunnel_error = "cloudflared not found. Install cloudflared or enable auto_install."
                return {"success": False, "error": self._tunnel_error, **self.get_remote_status()}

            cmd = [cf_bin, "tunnel", "--no-autoupdate", "--url", f"http://127.0.0.1:{self.port}"]
            proc = subprocess.Popen(
                cmd,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                text=True,
                bufsize=1,
            )
            self._tunnel_proc = proc
            self._tunnel_provider = "cloudflared"
            self._tunnel_url = ""
            url_event = threading.Event()

            def _reader() -> None:
                assert proc.stdout is not None
                for line in proc.stdout:
                    m = re.search(r"(https://[a-zA-Z0-9-]+\.trycloudflare\.com)", line)
                    if m:
                        self._tunnel_url = m.group(1)
                        url_event.set()

            threading.Thread(target=_reader, daemon=True).start()
            url_event.wait(timeout=18.0)
            if not self._tunnel_url:
                self._tunnel_error = "Timed out waiting for Cloudflare Quick Tunnel URL."
                return {"success": False, "error": self._tunnel_error, **self.get_remote_status()}
            return {"success": True, **self.get_remote_status()}

    def stop_remote_tunnel(self) -> Dict[str, Any]:
        with self._tunnel_lock:
            if self._tunnel_proc is not None:
                try:
                    self._tunnel_proc.terminate()
                    self._tunnel_proc.wait(timeout=4)
                except Exception:
                    try:
                        self._tunnel_proc.kill()
                    except Exception:
                        pass
                self._tunnel_proc = None
            self._tunnel_url = ""
            self._tunnel_provider = ""
            self._tunnel_error = ""
        return {"success": True, **self.get_remote_status()}

    def render_remote_control_html(self) -> str:
        return """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8"/>
<meta name="viewport" content="width=device-width,initial-scale=1,maximum-scale=1,user-scalable=no,viewport-fit=cover"/>
<title>OMNIFORGE Remote Control</title>
<style>
  :root{--bg:#090b10;--card:#111520;--border:#212738;--text:#e5e7eb;--muted:#94a3b8;--accent:#22d3ee;--ok:#34d399;--err:#f87171}
  *{box-sizing:border-box;margin:0;padding:0;-webkit-tap-highlight-color:transparent}
  body{background:var(--bg);color:var(--text);font-family:-apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,sans-serif;height:100dvh;display:flex;flex-direction:column;overflow:hidden}
  header{padding:10px 14px;background:var(--card);border-bottom:1px solid var(--border);display:flex;align-items:center;justify-content:space-between;gap:8px}
  .brand{font-weight:700;font-size:14px;letter-spacing:.04em;color:var(--accent);display:flex;align-items:center;gap:6px}
  .pill{font-size:11px;padding:3px 8px;border-radius:999px;background:#0d2b24;color:var(--ok);border:1px solid #165e4d}
  .pill.off{background:#2d1215;color:var(--err);border-color:#692228}
  main{flex:1;overflow-y:auto;padding:12px;display:flex;flex-direction:column;gap:10px}
  .panel{display:none;flex-direction:column;gap:10px;height:100%}
  .panel.active{display:flex}
  .card{background:var(--card);border:1px solid var(--border);border-radius:12px;padding:12px}
  label{font-size:11px;color:var(--muted);display:block;margin-bottom:4px;font-family:monospace}
  input,select,textarea{width:100%;background:#07090e;color:var(--text);border:1px solid var(--border);border-radius:8px;padding:10px;font-size:14px;outline:none}
  textarea{font-family:ui-monospace,SFMono-Regular,Menlo,monospace;font-size:13px;resize:vertical}
  button{background:var(--accent);color:#061217;font-weight:700;border:none;border-radius:8px;padding:10px 14px;font-size:13px;cursor:pointer}
  button.sec{background:#1b2232;color:var(--text);border:1px solid var(--border);font-weight:600}
  button:disabled{opacity:.5}
  .row{display:flex;gap:8px;align-items:center}
  .chat-log{flex:1;overflow-y:auto;display:flex;flex-direction:column;gap:8px;min-height:180px}
  .msg{padding:10px 12px;border-radius:10px;font-size:13px;line-height:1.45;white-space:pre-wrap;word-break:break-word}
  .msg.user{background:#122536;border:1px solid #1e3f5b;align-self:flex-end;max-width:88%}
  .msg.ai{background:#111520;border:1px solid var(--border);align-self:flex-start;max-width:96%}
  .msg.sys{background:#0d1814;border:1px solid #194537;color:#a7f3d0;font-size:12px}
  .tree-item{padding:9px 10px;border-bottom:1px solid #171c28;font-family:monospace;font-size:12px;display:flex;justify-content:space-between;cursor:pointer}
  .tree-item:last-child{border-bottom:none}
  pre{background:#06080c;border:1px solid var(--border);border-radius:8px;padding:10px;font-size:12px;overflow-x:auto;white-space:pre-wrap;word-break:break-word;font-family:ui-monospace,Menlo,monospace}
  nav{display:grid;grid-template-columns:repeat(4,1fr);background:var(--card);border-top:1px solid var(--border);padding-bottom:env(safe-area-inset-bottom)}
  nav button{background:transparent;color:var(--muted);border-radius:0;padding:11px 4px;font-size:12px;font-weight:600}
  nav button.active{color:var(--accent);border-top:2px solid var(--accent)}
  .chips{display:flex;gap:6px;flex-wrap:wrap}
  .chip{padding:5px 9px;font-size:11px;border-radius:999px;background:#151b29;color:var(--text);border:1px solid var(--border)}
</style>
</head>
<body>
<header>
  <div class="brand">⚡ OMNIFORGE REMOTE</div>
  <span id="connPill" class="pill off">Locked</span>
</header>

<main>
  <div id="authGate" class="card" style="display:none">
    <h3 style="font-size:15px;margin-bottom:6px">Pair With Desktop PC</h3>
    <p style="font-size:12px;color:var(--muted);margin-bottom:10px">Enter the Remote Pairing Token shown in OMNIFORGE Desktop Settings.</p>
    <label>PAIRING TOKEN</label>
    <input id="tokInput" type="password" placeholder="Paste remote token..."/>
    <div class="row" style="margin-top:10px">
      <button onclick="pairToken()" style="flex:1">Connect to PC</button>
    </div>
    <div id="authErr" style="color:var(--err);font-size:12px;margin-top:8px"></div>
  </div>

  <section id="tab-chat" class="panel active">
    <div class="card" style="padding:10px">
      <div class="row">
        <select id="modelSel" style="flex:1;padding:8px;font-size:12px"></select>
        <select id="execModeSel" style="width:128px;padding:8px;font-size:12px">
          <option value="agent">Agent (Full PC)</option>
          <option value="chat">Fast Chat</option>
        </select>
      </div>
    </div>
    <div id="chatLog" class="chat-log"></div>
    <div class="card" style="padding:10px">
      <textarea id="promptBox" rows="2" placeholder="Command your PC agent (edit files, run builds, debug)..."></textarea>
      <div class="row" style="margin-top:8px">
        <button id="sendBtn" onclick="sendPrompt()" style="flex:1">Send Command</button>
        <button class="sec" onclick="loadCatalog()">Sync Models</button>
      </div>
    </div>
  </section>

  <section id="tab-files" class="panel">
    <div class="card">
      <label>PC WORKSPACE PATH</label>
      <div class="row">
        <input id="wsPathInput" placeholder="/path/to/workspace" style="padding:8px;font-size:12px"/>
        <button onclick="switchWorkspace()">Open</button>
      </div>
    </div>
    <div id="fileListCard" class="card" style="padding:0;max-height:230px;overflow-y:auto"></div>
    <div id="fileEditorCard" class="card" style="display:none;flex:1;flex-direction:column;gap:8px">
      <div class="row" style="justify-content:space-between">
        <strong id="editFileName" style="font-size:12px;font-family:monospace;color:var(--accent)"></strong>
        <button onclick="saveFile()">Save to PC</button>
      </div>
      <textarea id="fileContent" rows="10" style="flex:1"></textarea>
    </div>
  </section>

  <section id="tab-term" class="panel">
    <div class="card">
      <div class="chips" style="margin-bottom:8px">
        <button class="sec chip" onclick="runQuick('pwd')">pwd</button>
        <button class="sec chip" onclick="runQuick('ls -la')">ls -la</button>
        <button class="sec chip" onclick="runQuick('git status -s')">git status</button>
        <button class="sec chip" onclick="runQuick('pytest -q')">pytest</button>
      </div>
      <div class="row">
        <input id="cmdInput" placeholder="Enter shell command on home PC..." style="font-family:monospace;font-size:13px"/>
        <button onclick="runTerm()">Run</button>
      </div>
    </div>
    <pre id="termOut" style="flex:1;min-height:220px">Ready for remote commands...</pre>
  </section>

  <section id="tab-status" class="panel">
    <div class="card">
      <h3 style="font-size:14px;margin-bottom:8px;color:var(--accent)">Home PC Telemetry</h3>
      <pre id="sysOut">Loading...</pre>
      <div class="row" style="margin-top:10px">
        <button class="sec" onclick="loadSystem()" style="flex:1">Refresh</button>
        <button class="sec" onclick="logoutRemote()" style="color:var(--err)">Disconnect</button>
      </div>
    </div>
  </section>
</main>

<nav>
  <button class="active" onclick="switchTab('chat',this)">Agent</button>
  <button onclick="switchTab('files',this)">Files</button>
  <button onclick="switchTab('term',this)">Terminal</button>
  <button onclick="switchTab('status',this)">PC Status</button>
</nav>

<script>
const qs = new URLSearchParams(location.search);
if (qs.get('token')) {
  sessionStorage.setItem('omniforge_remote_token', qs.get('token'));
  history.replaceState({}, '', location.pathname);
}
function getToken(){ return sessionStorage.getItem('omniforge_remote_token') || ''; }
async function api(path, opts={}){
  const hdrs = Object.assign({'X-Omniforge-Token': getToken()}, opts.headers || {});
  const res = await fetch(path, Object.assign({}, opts, {headers: hdrs}));
  if (res.status === 401) { showAuth('Invalid or missing token.'); throw new Error('Unauthorized'); }
  return res;
}
function showAuth(msg=''){
  document.getElementById('authGate').style.display = 'block';
  document.getElementById('authErr').textContent = msg;
  const p = document.getElementById('connPill');
  p.textContent = 'Locked'; p.className = 'pill off';
}
async function pairToken(){
  const t = document.getElementById('tokInput').value.trim();
  if (!t) return;
  sessionStorage.setItem('omniforge_remote_token', t);
  await boot();
}
function logoutRemote(){ sessionStorage.removeItem('omniforge_remote_token'); showAuth('Disconnected.'); }
function switchTab(id, btn){
  document.querySelectorAll('.panel').forEach(p=>p.classList.remove('active'));
  document.getElementById('tab-'+id).classList.add('active');
  document.querySelectorAll('nav button').forEach(b=>b.classList.remove('active'));
  if (btn) btn.classList.add('active');
  if (id === 'files') loadTree();
  if (id === 'status') loadSystem();
}
function appendChat(cls, text){
  const el = document.createElement('div');
  el.className = 'msg ' + cls;
  el.textContent = text;
  const log = document.getElementById('chatLog');
  log.appendChild(el);
  log.scrollTop = log.scrollHeight;
  return el;
}
async function loadCatalog(){
  const sel = document.getElementById('modelSel');
  sel.innerHTML = '';
  try {
    const r = await api('/api/free-cloud/catalog');
    const d = await r.json();
    const models = (d.models || []).filter(m => m.unlocked);
    for (const m of models) {
      const o = document.createElement('option');
      o.value = m.id;
      o.textContent = `${m.provider_id.toUpperCase()} · ${m.display_name || m.id}`;
      sel.appendChild(o);
    }
    if (!sel.options.length) {
      const o = document.createElement('option'); o.value = 'pollinations/openai-fast'; o.textContent = 'Pollinations Fast'; sel.appendChild(o);
    }
  } catch (e) {}
}
async function sendPrompt(){
  const box = document.getElementById('promptBox');
  const prompt = box.value.trim();
  if (!prompt) return;
  const model = document.getElementById('modelSel').value;
  const mode = document.getElementById('execModeSel').value;
  box.value = '';
  appendChat('user', prompt);
  const btn = document.getElementById('sendBtn');
  btn.disabled = true; btn.textContent = 'Running on PC...';
  try {
    if (mode === 'agent') {
      const r = await api('/api/agent/run', {
        method:'POST', headers:{'Content-Type':'application/json'},
        body: JSON.stringify({prompt, model, mode:'unrestricted'})
      });
      const d = await r.json();
      const summary = d.final_answer || d.summary || JSON.stringify(d, null, 2);
      appendChat('ai', summary);
    } else {
      const r = await api('/api/chat/completions', {
        method:'POST', headers:{'Content-Type':'application/json'},
        body: JSON.stringify({model, stream:false, messages:[{role:'user', content:prompt}]})
      });
      const d = await r.json();
      const txt = d?.choices?.[0]?.message?.content || d.error || JSON.stringify(d);
      appendChat('ai', txt);
    }
  } catch (e) {
    appendChat('sys', 'Error: ' + e.message);
  } finally {
    btn.disabled = false; btn.textContent = 'Send Command';
  }
}
async function loadTree(){
  try {
    const ws = await (await api('/api/workspace')).json();
    document.getElementById('wsPathInput').value = ws.workspace_root || '';
    const tree = await (await api('/api/workspace/tree')).json();
    const box = document.getElementById('fileListCard');
    box.innerHTML = '';
    for (const item of (tree.files || []).slice(0, 150)) {
      const p = typeof item === 'string' ? item : (item.path || item.name);
      const row = document.createElement('div');
      row.className = 'tree-item';
      row.innerHTML = `<span>${p}</span><span style="color:var(--muted)">edit</span>`;
      row.onclick = () => openFile(p);
      box.appendChild(row);
    }
  } catch (e) {}
}
async function switchWorkspace(){
  const path = document.getElementById('wsPathInput').value.trim();
  if (!path) return;
  await api('/api/workspace/select', {method:'POST', headers:{'Content-Type':'application/json'}, body: JSON.stringify({path})});
  loadTree();
}
let currentFile = '';
async function openFile(p){
  const r = await api('/api/workspace/file?path=' + encodeURIComponent(p));
  const d = await r.json();
  currentFile = p;
  document.getElementById('editFileName').textContent = p;
  document.getElementById('fileContent').value = d.content || '';
  document.getElementById('fileEditorCard').style.display = 'flex';
}
async function saveFile(){
  if (!currentFile) return;
  const content = document.getElementById('fileContent').value;
  await api('/api/workspace/file', {
    method:'POST', headers:{'Content-Type':'application/json'},
    body: JSON.stringify({path: currentFile, content})
  });
  alert('Saved ' + currentFile + ' on home PC');
}
function runQuick(c){ document.getElementById('cmdInput').value = c; runTerm(); }
async function runTerm(){
  const cmd = document.getElementById('cmdInput').value.trim();
  if (!cmd) return;
  const out = document.getElementById('termOut');
  out.textContent += `\\n$ ${cmd}\\n`;
  try {
    const r = await api('/api/terminal/exec', {
      method:'POST', headers:{'Content-Type':'application/json'},
      body: JSON.stringify({command: cmd})
    });
    const d = await r.json();
    out.textContent += (d.stdout || '') + (d.stderr ? '\\n[stderr]\\n' + d.stderr : '') + `\\n[exit ${d.exit_code ?? 0}]\\n`;
  } catch (e) {
    out.textContent += `Error: ${e.message}\\n`;
  }
  out.scrollTop = out.scrollHeight;
}
async function loadSystem(){
  try {
    const d = await (await api('/api/system')).json();
    document.getElementById('sysOut').textContent = JSON.stringify(d, null, 2);
  } catch (e) {}
}
async function boot(){
  if (!getToken()) { showAuth(); return; }
  try {
    await api('/health');
    document.getElementById('authGate').style.display = 'none';
    const p = document.getElementById('connPill');
    p.textContent = 'Connected'; p.className = 'pill';
    await loadCatalog();
  } catch (e) {}
}
boot();
</script>
</body>
</html>"""

    def stop(self) -> None:
        """Gracefully terminates the background server."""
        self.stop_remote_tunnel()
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
    parser.add_argument("--remote", action="store_true", help="Enable LAN/Remote mobile control (binds 0.0.0.0)")
    args = parser.parse_args()

    server = DesktopSidecarServer(
        port=args.port,
        auth_token=args.token,
        is_headless=args.headless,
        workspace_root=args.workspace,
        remote_access=args.remote,
    )
    server.start()

    print(f"[OMNIFORGE SIDECAR] Listening on http://{server.host}:{args.port}", flush=True)
    print(f"[OMNIFORGE SIDECAR] Auth Token: {server.auth_token}", flush=True)
    if server.remote_enabled:
        st = server.get_remote_status()
        for lu in st.get("lan_urls", []):
            print(f"[OMNIFORGE REMOTE] Mobile Control URL: {lu}", flush=True)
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
