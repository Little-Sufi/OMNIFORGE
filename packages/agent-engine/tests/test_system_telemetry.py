"""
Unit tests for the OMNIFORGE System Intelligence Dashboard subsystem.
Tests real hardware metric collection, 10-dashboard snapshots, and telemetry streaming.
"""

import pytest
from omniforge_engine.telemetry import (
    HardwareMetricsCollector,
    SystemIntelligenceCollector,
    TelemetryBroadcaster,
)


def test_real_hardware_metrics_collection():
    metrics = HardwareMetricsCollector.collect_host_metrics()

    assert metrics.cpu_percent >= 0.0
    assert metrics.cpu_cores >= 1
    assert metrics.ram_total_gb > 0.0
    assert metrics.ram_used_gb > 0.0
    assert 0.0 <= metrics.ram_percent <= 100.0
    assert metrics.timestamp > 0.0

    # If NVIDIA GPU is present, verify parsed fields
    if metrics.gpu_available:
        assert metrics.gpu_name is not None
        assert metrics.gpu_utilization_percent is not None
        assert metrics.gpu_vram_total_mb is not None
        assert metrics.gpu_vram_total_mb > 0


def test_ten_dashboards_snapshot():
    collector = SystemIntelligenceCollector()

    # Record some real API and process activity
    collector.record_api_call(
        provider="google_gemini",
        model="gemini-2.0-flash",
        status_code=200,
        prompt_tokens=1500,
        completion_tokens=420,
        cost_usd=0.0012,
        latency_ms=115.0,
    )
    collector.record_process(pid=9482, command="npm run preview --port 3000", status="running")

    snapshot = collector.get_snapshot()

    # Verify Host metrics
    assert snapshot.host.cpu_cores >= 1

    # 1. Agent Swarm Monitor
    assert snapshot.swarm.total_agents_count == 12
    assert snapshot.swarm.active_agents_count >= 0

    # 2. Model Control Center
    assert snapshot.model_control.configured_providers_count == 20
    assert snapshot.model_control.active_provider == "google_gemini"

    # 3. Provider Health Monitor
    assert len(snapshot.provider_health.providers) >= 4
    assert snapshot.provider_health.overall_health == "healthy"

    # 4. API Usage Dashboard
    assert snapshot.api_usage.total_requests >= 1
    assert snapshot.api_usage.status_2xx >= 1

    # 5. Token Consumption Dashboard
    assert snapshot.tokens.prompt_tokens >= 1500
    assert snapshot.tokens.completion_tokens >= 420
    assert snapshot.tokens.total_tokens >= 1920

    # 6. Cost Analytics
    assert snapshot.cost.total_cost_usd > 0.0
    assert "google_gemini" in snapshot.cost.cost_by_provider

    # 7. Local LLM Monitor
    assert len(snapshot.local_llm.endpoints_detected) >= 2

    # 8. Terminal Process Monitor
    assert snapshot.terminal_processes.active_processes_count >= 1
    assert any(p["pid"] == 9482 for p in snapshot.terminal_processes.processes)

    # 9. Workflow Execution Monitor
    assert snapshot.workflows.total_runs >= 0
    assert snapshot.workflows.success_rate_percent == 100.0

    # 10. Project Activity Monitor
    assert snapshot.project_activity.project_name != ""
    assert snapshot.project_activity.git_branch == "main"


@pytest.mark.asyncio
async def test_telemetry_broadcaster_streaming():
    collector = SystemIntelligenceCollector()
    broadcaster = TelemetryBroadcaster(collector)

    # Subscribe queue
    q = broadcaster.subscribe()
    assert q is not None

    # Broadcast frame
    frame = await broadcaster.broadcast_frame()
    assert "host" in frame
    assert "swarm" in frame
    assert "api_usage" in frame
    assert "tokens" in frame

    # Read from subscriber queue
    received = await q.get()
    assert received["timestamp"] == frame["timestamp"]

    broadcaster.unsubscribe(q)
