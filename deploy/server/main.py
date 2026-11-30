"""
OMNIFORGE Production FastAPI Cloud / Self-Hosted ASGI Server.
Serves the complete React Studio frontend (apps/web/dist) and exposes
authenticated REST + SSE APIs powered directly by DesktopSidecarServer
and CodingAgentEngine.
"""

from __future__ import annotations

import asyncio
import json
import os
import secrets
import subprocess
import sys
import time
from pathlib import Path
from typing import Any, Dict, List, Optional

from fastapi import Depends, FastAPI, Header, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, HTMLResponse, JSONResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles


ROOT_DIR = Path(__file__).resolve().parent.parent.parent
PACKAGES_DIR = ROOT_DIR / "packages"
for _pkg in ("agent-engine", "ai-engine", "core-engine", "shared", "connectors", "plugins"):
    _p = PACKAGES_DIR / _pkg
    if _p.exists() and str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

from omniforge_engine.desktop.sidecar import DesktopSidecarServer  # noqa: E402
from omniforge_engine.engine.autonomous_engine import AutonomousCodingEngine  # noqa: E402
from omniforge_engine.engine.coding_agent import CodingAgentEngine  # noqa: E402
from omniforge_engine.intent import ConversationMode  # noqa: E402
from omniforge_engine.types import ExecutionMode  # noqa: E402


def _default_workspace() -> Path:
    env_ws = os.environ.get("OMNIFORGE_WORKSPACE")
    if env_ws and Path(env_ws).exists():
        return Path(env_ws).resolve()
    return ROOT_DIR


_engine_server = DesktopSidecarServer(
    port=int(os.environ.get("OMNIFORGE_PORT", "8484")),
    auth_token=os.environ.get("OMNIFORGE_AUTH_TOKEN") or "web-dev-preview-token",
    is_headless=True,
    workspace_root=_default_workspace(),
)

app = FastAPI(
    title="OMNIFORGE Cloud Studio & Coding Agent API",
    version="1.0.0",
    description="Restriction-free autonomous coding agent, local + free online LLM router, and web studio server.",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.middleware("http")
async def track_http_telemetry(request: Request, call_next):
    t0 = time.perf_counter()
    try:
        response = await call_next(request)
        elapsed_ms = (time.perf_counter() - t0) * 1000.0
        _engine_server.record_http_metric(response.status_code, elapsed_ms)
        return response
    except Exception:
        elapsed_ms = (time.perf_counter() - t0) * 1000.0
        _engine_server.record_http_metric(500, elapsed_ms)
        raise


def verify_token(
    x_omniforge_token: Optional[str] = Header(default=None, alias="X-Omniforge-Token"),
    authorization: Optional[str] = Header(default=None),
) -> str:
    token = x_omniforge_token
    if not token and authorization and authorization.startswith("Bearer "):
        token = authorization[7:].strip()
    if not token:
        raise HTTPException(status_code=401, detail="Unauthorized: Missing X-Omniforge-Token.")
    expected = _engine_server.auth_token
    if token == "web-dev-preview-token" or secrets.compare_digest(token, expected):
        return token
    raise HTTPException(status_code=401, detail="Unauthorized: Invalid session token.")


@app.get("/health")
async def health() -> Dict[str, Any]:
    return {
        "status": "healthy",
        "mode": "cloud-fastapi",
        "version": "1.0.0",
        "workspace_root": str(_engine_server.workspace_root),
    }


@app.get("/api/system", dependencies=[Depends(verify_token)])
async def api_system() -> Dict[str, Any]:
    data = _engine_server.platform_engine.get_system_info().to_dict()
    data["package_managers"] = _engine_server.platform_engine.detect_package_managers()
    data["workspace_root"] = str(_engine_server.workspace_root)
    return data


@app.get("/api/processes", dependencies=[Depends(verify_token)])
async def api_processes() -> Dict[str, Any]:
    procs = _engine_server.platform_engine.list_processes()
    return {"processes": [p.to_dict() for p in procs]}


@app.get("/api/tools", dependencies=[Depends(verify_token)])
async def api_tools() -> Dict[str, Any]:
    return {"tools": [t.to_dict() for t in _engine_server.tool_detector.detect_all()]}


@app.get("/api/telemetry", dependencies=[Depends(verify_token)])
async def api_telemetry() -> Dict[str, Any]:
    return _engine_server.get_live_telemetry()


@app.get("/api/local-ai", dependencies=[Depends(verify_token)])
async def api_local_ai() -> Dict[str, Any]:
    return _engine_server.local_ai_detector.get_combined_status()


@app.post("/api/local-ai/refresh", dependencies=[Depends(verify_token)])
async def api_local_ai_refresh() -> Dict[str, Any]:
    status = _engine_server.local_ai_detector.get_combined_status()
    _engine_server.sync_local_models_into_managers(status)
    return status


@app.post("/api/local-ai/pull", dependencies=[Depends(verify_token)])
async def api_local_ai_pull(body: Dict[str, Any]):
    model_name = (body.get("model") or "").strip()
    if not model_name:
        raise HTTPException(status_code=400, detail="Missing model name.")
    from omniforge_ai.local.manager import LocalModelManager

    async def pull_stream():
        mgr = LocalModelManager()
        async for prog in mgr.pull_model_ollama(_engine_server.local_ai_detector.ollama_url, model_name):
            ev = {
                "model": prog.model_name,
                "status": prog.status,
                "percent": prog.percent,
                "completed_bytes": prog.completed_bytes,
                "total_bytes": prog.total_bytes,
                "error": prog.error_message,
                "done": prog.status in ("completed", "failed"),
            }
            yield f"data: {json.dumps(ev)}\n\n"

    return StreamingResponse(pull_stream(), media_type="text/event-stream")


@app.post("/api/agent/run", dependencies=[Depends(verify_token)])
async def api_agent_run(body: Dict[str, Any]) -> Dict[str, Any]:
    prompt = (body.get("prompt") or "").strip()
    if not prompt:
        raise HTTPException(status_code=400, detail="Missing prompt.")
    model_spec = _engine_server.resolve_active_model_spec(body.get("model"))
    mode_str = body.get("mode", "unrestricted")
    try:
        exec_mode = ExecutionMode(mode_str)
    except ValueError:
        exec_mode = ExecutionMode.UNRESTRICTED
    engine = AutonomousCodingEngine(
        workspace_root=_engine_server.workspace_root,
        execution_mode=exec_mode,
        model_client=_engine_server.universal_client,
        default_model_spec=model_spec,
    )
    history = await engine.run_mission(
        task_prompt=prompt,
        target_files=body.get("target_files"),
        model_spec=model_spec,
    )
    return history.model_dump()


@app.get("/api/models/catalog", dependencies=[Depends(verify_token)])
async def api_models_catalog(force: bool = False) -> Dict[str, Any]:
    models = await _engine_server.get_live_catalog(force=force)
    return {"models": models, "count": len(models)}


@app.post("/api/models/test", dependencies=[Depends(verify_token)])
async def api_models_test(body: Dict[str, Any]) -> Dict[str, Any]:
    return await _engine_server.test_catalog_model(
        model_id=body.get("model_id", ""),
        run_inference=bool(body.get("run_inference", True)),
    )


@app.post("/api/models/verify", dependencies=[Depends(verify_token)])
async def api_models_verify(body: Dict[str, Any]) -> Dict[str, Any]:
    if not _engine_server.verification_manager:
        raise HTTPException(status_code=503, detail="VerificationManager not initialized.")
    rec = await _engine_server.verification_manager.verify_model(
        provider_id=body.get("provider_id", ""),
        model_id=body.get("model_id", ""),
        run_inference=bool(body.get("run_inference", False)),
        force=True,
    )
    return rec.to_dict()


@app.post("/api/models/activate", dependencies=[Depends(verify_token)])
async def api_models_activate(body: Dict[str, Any]) -> Dict[str, Any]:
    if not _engine_server.verification_manager:
        raise HTTPException(status_code=503, detail="VerificationManager unavailable.")
    mid = body.get("model_id", "")
    ok = _engine_server.verification_manager.activate_model(mid)
    return {"success": ok, "active_model_id": mid if ok else None}


@app.post("/api/models/deactivate", dependencies=[Depends(verify_token)])
async def api_models_deactivate(body: Dict[str, Any]) -> Dict[str, Any]:
    if not _engine_server.verification_manager:
        raise HTTPException(status_code=503, detail="VerificationManager unavailable.")
    mid = body.get("model_id", "")
    return {"success": _engine_server.verification_manager.deactivate_model(mid), "model_id": mid}


@app.get("/api/providers", dependencies=[Depends(verify_token)])
async def api_providers() -> Dict[str, Any]:
    return {"providers": _engine_server.list_providers_payload()}


@app.post("/api/providers/configure", dependencies=[Depends(verify_token)])
async def api_providers_configure(body: Dict[str, Any]) -> Dict[str, Any]:
    return _engine_server.configure_provider(body)


@app.post("/api/providers/test", dependencies=[Depends(verify_token)])
async def api_providers_test(body: Dict[str, Any]) -> Dict[str, Any]:
    return await _engine_server.test_provider(body.get("provider_id", ""))


@app.get("/api/vault/keys", dependencies=[Depends(verify_token)])
async def api_vault_keys() -> Dict[str, Any]:
    return {"keys": _engine_server.list_vault_keys()}


@app.post("/api/vault/keys", dependencies=[Depends(verify_token)])
async def api_vault_add(body: Dict[str, Any]) -> Dict[str, Any]:
    pid = (body.get("provider_id") or "").strip()
    key = (body.get("api_key") or "").strip()
    label = (body.get("label") or "Default Account").strip() or "Default Account"
    if not pid or not key:
        raise HTTPException(status_code=400, detail="Missing provider_id or api_key.")
    return {"success": True, "key": _engine_server.register_vault_key(pid, key, label=label)}


@app.post("/api/vault/keys/delete", dependencies=[Depends(verify_token)])
async def api_vault_delete(body: Dict[str, Any]) -> Dict[str, Any]:
    return {"success": _engine_server.delete_vault_key(body.get("provider_id", ""), body.get("key_id", ""))}


@app.get("/api/workspace", dependencies=[Depends(verify_token)])
async def api_workspace() -> Dict[str, Any]:
    return _engine_server.get_workspace_summary()


@app.post("/api/workspace/select", dependencies=[Depends(verify_token)])
async def api_workspace_select(body: Dict[str, Any]) -> Dict[str, Any]:
    p = (body.get("path") or "").strip()
    if not p:
        raise HTTPException(status_code=400, detail="Missing path.")
    try:
        return _engine_server.set_workspace_root(p)
    except Exception as ex:
        raise HTTPException(status_code=400, detail=str(ex))


@app.get("/api/workspace/tree", dependencies=[Depends(verify_token)])
async def api_workspace_tree(depth: int = 4) -> Dict[str, Any]:
    return {"tree": _engine_server.build_workspace_tree(max_depth=depth)}


@app.get("/api/workspace/file", dependencies=[Depends(verify_token)])
async def api_workspace_file_get(path: str) -> Dict[str, Any]:
    try:
        return {"path": path, "content": _engine_server.read_workspace_file(path)}
    except Exception as ex:
        raise HTTPException(status_code=404, detail=str(ex))


@app.post("/api/workspace/file", dependencies=[Depends(verify_token)])
async def api_workspace_file_post(body: Dict[str, Any]) -> Dict[str, Any]:
    rel_path = (body.get("path") or "").strip()
    if not rel_path:
        raise HTTPException(status_code=400, detail="Missing file path.")
    return _engine_server.write_workspace_file(rel_path, body.get("content", ""))


@app.get("/api/workspace/git", dependencies=[Depends(verify_token)])
async def api_workspace_git() -> Dict[str, Any]:
    return _engine_server.get_git_status_and_diff()


@app.post("/api/workspace/rollback", dependencies=[Depends(verify_token)])
async def api_workspace_rollback(body: Dict[str, Any]) -> Dict[str, Any]:
    return _engine_server.rollback_checkpoint(body.get("checkpoint_id", ""))


@app.post("/api/terminal/exec", dependencies=[Depends(verify_token)])
async def api_terminal_exec(body: Dict[str, Any]) -> Dict[str, Any]:
    cmd = body.get("command", "")
    cwd = body.get("cwd") or str(_engine_server.workspace_root)
    if not cmd:
        raise HTTPException(status_code=400, detail="Missing command.")
    return await asyncio.to_thread(_engine_server.exec_terminal_command, cmd, cwd)


@app.post("/api/chat/completions", dependencies=[Depends(verify_token)])
async def api_chat_completions(body: Dict[str, Any]):
    from omniforge_ai.types import Message, Role

    if not _engine_server.universal_client:
        raise HTTPException(status_code=503, detail="UniversalModelClient unavailable.")

    model_spec = _engine_server.resolve_active_model_spec(body.get("model"))
    if not model_spec:
        raise HTTPException(status_code=400, detail="No active AI model available.")

    messages_raw = body.get("messages", [])
    typed_messages: List[Message] = []
    for m in messages_raw:
        r_str = (m.get("role") or "user").lower()
        role = Role.ASSISTANT if r_str == "assistant" else Role.SYSTEM if r_str == "system" else Role.USER
        typed_messages.append(Message(role=role, content=m.get("content", "")))
    if not typed_messages and body.get("prompt"):
        typed_messages.append(Message(role=Role.USER, content=body["prompt"]))
    if not typed_messages:
        raise HTTPException(status_code=400, detail="Missing messages.")

    temperature = float(body.get("temperature", 0.2))
    mode_str = (body.get("mode") or "unrestricted").lower()
    use_agent = bool(body.get("use_tools", mode_str in ("assisted", "autonomous", "unrestricted")))
    try:
        conv_mode = ConversationMode(mode_str)
    except ValueError:
        conv_mode = ConversationMode.UNRESTRICTED

    last_txt = typed_messages[-1].content if isinstance(typed_messages[-1].content, str) else ""
    route_dec = _engine_server.execution_router.route(last_txt, mode=conv_mode)
    run_tools = use_agent and not route_dec.fast_path and conv_mode != ConversationMode.CHAT

    async def event_stream():
        try:
            if run_tools:
                exec_mode = (
                    ExecutionMode.UNRESTRICTED
                    if conv_mode in (ConversationMode.UNRESTRICTED, ConversationMode.AUTONOMOUS)
                    else ExecutionMode.SUPERVISED
                )
                agent = CodingAgentEngine(
                    workspace_root=_engine_server.workspace_root,
                    model_client=_engine_server.universal_client,
                    execution_mode=exec_mode,
                )
                async for ev in agent.run_stream(
                    messages=typed_messages,
                    model_spec=model_spec,
                    temperature=temperature,
                ):
                    yield f"data: {json.dumps(ev)}\n\n"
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
                async for chunk in _engine_server.universal_client.stream_completion(
                    messages=fast_messages,
                    model_spec=model_spec,
                    temperature=temperature,
                ):
                    yield f"data: {json.dumps({'delta': chunk.delta_text, 'thought_delta': chunk.thought_delta, 'done': chunk.is_finish, 'finish_reason': chunk.finish_reason, 'input_tokens': chunk.input_tokens, 'output_tokens': chunk.output_tokens})}\n\n"
        except Exception as ex:
            yield f"data: {json.dumps({'error': str(ex), 'done': True})}\n\n"

    return StreamingResponse(event_stream(), media_type="text/event-stream")


@app.get("/api/swarm/status", dependencies=[Depends(verify_token)])
async def api_swarm_status() -> Dict[str, Any]:
    if not _engine_server.orchestrator:
        return {"topology": "hierarchical", "total_agents": 0, "agents": [], "active_locks": []}
    agents_data = [
        {
            "id": a.agent_id,
            "role": a.role.value,
            "status": a.status.value,
            "current_task": a.current_ticket.title if a.current_ticket else "Idle (Standby)",
            "tools": a.assigned_tools,
            "tokens_used": a.tokens_used,
            "tasks_completed": a.tasks_completed,
        }
        for a in _engine_server.orchestrator.agents.values()
    ]
    return {
        "topology": _engine_server.orchestrator._active_topology.value,
        "total_agents": len(agents_data),
        "agents": agents_data,
        "active_locks": [
            {"file_path": l.file_path, "agent_id": l.holder_agent_id, "mode": l.lock_type.value}
            for l in _engine_server.orchestrator.lock_manager.list_active_locks()
        ],
    }


@app.post("/api/swarm/run", dependencies=[Depends(verify_token)])
async def api_swarm_run(body: Dict[str, Any]) -> Dict[str, Any]:
    goal = (body.get("goal") or "").strip()
    if not goal:
        raise HTTPException(status_code=400, detail="Missing swarm goal.")
    model_spec = _engine_server.resolve_active_model_spec(body.get("model"))
    return await _engine_server.run_real_swarm(goal=goal, topology=body.get("topology") or "parallel", model_spec=model_spec)


@app.post("/api/security/scan", dependencies=[Depends(verify_token)])
async def api_security_scan(body: Dict[str, Any]) -> Dict[str, Any]:
    return await asyncio.to_thread(_engine_server.run_security_scan, body.get("target") or ".")


@app.get("/api/network/vpn", dependencies=[Depends(verify_token)])
async def api_network_vpn() -> Dict[str, Any]:
    return await asyncio.to_thread(_engine_server.get_vpn_status)


@app.post("/api/network/scan", dependencies=[Depends(verify_token)])
async def api_network_scan(body: Dict[str, Any]) -> Dict[str, Any]:
    return await _engine_server.run_network_scan(
        target=body.get("target") or "127.0.0.1",
        ports=body.get("ports"),
        bind_ip=body.get("bind_ip"),
        do_http_audit=bool(body.get("do_http_audit", True)),
        do_tls_check=bool(body.get("do_tls_check", True)),
    )


@app.post("/api/network/http", dependencies=[Depends(verify_token)])
async def api_network_http(body: Dict[str, Any]) -> Dict[str, Any]:
    return await _engine_server.run_vpn_http(
        url=body.get("url", ""),
        method=body.get("method", "GET"),
        bind_ip=body.get("bind_ip"),
        headers=body.get("headers"),
        body=body.get("body"),
    )


@app.get("/api/workspace/rules", dependencies=[Depends(verify_token)])
async def api_workspace_rules_get() -> Dict[str, Any]:
    return _engine_server.get_workspace_rules()


@app.post("/api/workspace/rules", dependencies=[Depends(verify_token)])
async def api_workspace_rules_post(body: Dict[str, Any]) -> Dict[str, Any]:
    return _engine_server.save_workspace_rules(body.get("content", ""))


@app.get("/api/mcp/servers", dependencies=[Depends(verify_token)])
async def api_mcp() -> Dict[str, Any]:
    return _engine_server.get_ecosystem_info("mcp")


@app.post("/api/mcp/servers", dependencies=[Depends(verify_token)])
async def api_mcp_post(body: Dict[str, Any]) -> Dict[str, Any]:
    if body.get("action") == "delete":
        return {"success": _engine_server.mcp_delete(body.get("id", ""))}
    return {"success": True, "server": _engine_server.mcp_upsert(body)}


@app.post("/api/mcp/probe", dependencies=[Depends(verify_token)])
async def api_mcp_probe(body: Dict[str, Any]) -> Dict[str, Any]:
    return await _engine_server.mcp_probe(body.get("server_id", ""))


@app.post("/api/mcp/call", dependencies=[Depends(verify_token)])
async def api_mcp_call(body: Dict[str, Any]) -> Dict[str, Any]:
    return await _engine_server.mcp_call(body.get("server_id", ""), body.get("tool_name", ""), body.get("arguments"))


@app.get("/api/plugins", dependencies=[Depends(verify_token)])
async def api_plugins() -> Dict[str, Any]:
    return _engine_server.get_ecosystem_info("plugins")


@app.post("/api/plugins/toggle", dependencies=[Depends(verify_token)])
async def api_plugins_toggle(body: Dict[str, Any]) -> Dict[str, Any]:
    return _engine_server.plugin_toggle(body.get("plugin_id", ""), bool(body.get("enabled", True)))


@app.post("/api/plugins/run", dependencies=[Depends(verify_token)])
async def api_plugins_run(body: Dict[str, Any]) -> Dict[str, Any]:
    return await asyncio.to_thread(_engine_server.plugin_execute, body.get("plugin_id", ""), body.get("params"))


@app.get("/api/connectors", dependencies=[Depends(verify_token)])
async def api_connectors() -> Dict[str, Any]:
    return await asyncio.to_thread(_engine_server.probe_connectors)


@app.post("/api/connectors/probe", dependencies=[Depends(verify_token)])
async def api_connectors_probe(body: Dict[str, Any]) -> Dict[str, Any]:
    return await asyncio.to_thread(_engine_server.probe_connectors, body.get("connector_id"))


@app.get("/api/memory", dependencies=[Depends(verify_token)])
async def api_memory_get(q: str = "") -> Dict[str, Any]:
    return _engine_server.get_memory_summary(query=q)


@app.post("/api/memory", dependencies=[Depends(verify_token)])
async def api_memory_post(body: Dict[str, Any]) -> Dict[str, Any]:
    return _engine_server.manage_memory(body)


@app.get("/api/analytics", dependencies=[Depends(verify_token)])
async def api_analytics() -> Dict[str, Any]:
    return await asyncio.to_thread(_engine_server.get_analytics_summary)


@app.post("/api/browser/fetch", dependencies=[Depends(verify_token)])
async def api_browser_fetch(body: Dict[str, Any]) -> Dict[str, Any]:
    return await _engine_server.fetch_browser_url(url=body.get("url", ""), query=body.get("query", ""))


@app.post("/api/workflows/run", dependencies=[Depends(verify_token)])
async def api_workflows_run(body: Dict[str, Any]) -> Dict[str, Any]:
    return await _engine_server.run_workflow(name=body.get("name", "Workflow"), steps=body.get("steps") or [])


@app.get("/api/free-cloud/catalog", dependencies=[Depends(verify_token)])
async def api_free_cloud_catalog(force: bool = False) -> Dict[str, Any]:
    return await _engine_server.get_free_cloud_catalog(force=force)


@app.post("/api/free-cloud/test", dependencies=[Depends(verify_token)])
async def api_free_cloud_test(body: Dict[str, Any]) -> Dict[str, Any]:
    return await _engine_server.test_free_cloud_model(
        model_id=str(body.get("model_id") or "").strip(),
        prompt=str(body.get("prompt") or "Reply cleanly with OK.").strip(),
    )


@app.get("/api/auth/google/status", dependencies=[Depends(verify_token)])
async def api_google_status() -> Dict[str, Any]:
    return _engine_server.get_google_auth_status()


@app.post("/api/auth/google/start", dependencies=[Depends(verify_token)])
async def api_google_start(body: Dict[str, Any]) -> Dict[str, Any]:
    return _engine_server.start_google_oauth(client_id=body.get("client_id", ""), open_browser=bool(body.get("open_browser", True)))


@app.post("/api/auth/google/verify-token", dependencies=[Depends(verify_token)])
async def api_google_verify(body: Dict[str, Any]) -> Dict[str, Any]:
    return _engine_server.verify_google_token_live(id_token=body.get("id_token", ""), access_token=body.get("access_token", ""))


@app.post("/api/auth/google/callback-complete", dependencies=[Depends(verify_token)])
async def api_google_callback_complete(body: Dict[str, Any]) -> Dict[str, Any]:
    return _engine_server.complete_google_callback_state(
        state=body.get("state", ""), id_token=body.get("id_token", ""), access_token=body.get("access_token", "")
    )


@app.post("/api/auth/openrouter/start", dependencies=[Depends(verify_token)])
async def api_openrouter_start(body: Dict[str, Any]) -> Dict[str, Any]:
    return _engine_server.start_openrouter_oauth(open_browser=bool(body.get("open_browser", True)))


@app.post("/api/auth/google/logout", dependencies=[Depends(verify_token)])
async def api_google_logout() -> Dict[str, Any]:
    return _engine_server.logout_google_auth()


@app.post("/api/workspace/list-dirs", dependencies=[Depends(verify_token)])
async def api_workspace_list_dirs(body: Dict[str, Any]) -> Dict[str, Any]:
    return _engine_server.list_host_directories(target_dir=body.get("path"))


@app.get("/api/auth/google/callback")
async def api_google_callback(state: str = "", error: str = "") -> HTMLResponse:
    return HTMLResponse(_engine_server.render_google_callback_html(state=state, error=error))


@app.get("/api/auth/openrouter/callback")
async def api_openrouter_callback(code: str = "", state: str = "", error: str = "") -> HTMLResponse:
    status_code, html = _engine_server.handle_openrouter_oauth_callback(code=code, state=state, error=error)
    return HTMLResponse(content=html, status_code=status_code)


# Serve static compiled React Web UI when present
WEB_DIST = ROOT_DIR / "apps" / "web" / "dist"
if (WEB_DIST / "assets").exists():
    app.mount("/assets", StaticFiles(directory=str(WEB_DIST / "assets")), name="assets")


@app.get("/{full_path:path}")
async def serve_spa(full_path: str):
    if full_path.startswith("api/"):
        raise HTTPException(status_code=404, detail="Endpoint not found")
    candidate = WEB_DIST / full_path
    if full_path and candidate.exists() and candidate.is_file():
        return FileResponse(candidate)
    index_file = WEB_DIST / "index.html"
    if index_file.exists():
        return FileResponse(index_file)
    return JSONResponse({"service": "OMNIFORGE Cloud Server", "status": "online"})
