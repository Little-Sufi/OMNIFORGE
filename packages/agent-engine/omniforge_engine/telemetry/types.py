"""
Data models and telemetry contracts for the OMNIFORGE System Intelligence Dashboard.
"""

from __future__ import annotations

import time
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional


@dataclass
class HostHardwareMetrics:
    """Real-time host system resource telemetry (CPU, RAM, GPU)."""
    cpu_percent: float = 0.0
    cpu_cores: int = 1
    cpu_freq_mhz: Optional[float] = None
    ram_total_gb: float = 0.0
    ram_used_gb: float = 0.0
    ram_percent: float = 0.0
    gpu_available: bool = False
    gpu_name: Optional[str] = None
    gpu_utilization_percent: Optional[float] = None
    gpu_vram_used_mb: Optional[float] = None
    gpu_vram_total_mb: Optional[float] = None
    gpu_temperature_c: Optional[float] = None
    timestamp: float = field(default_factory=time.time)


@dataclass
class AgentSwarmSnapshot:
    """Dashboard 1: Agent Swarm Monitor."""
    active_agents_count: int = 0
    total_agents_count: int = 12
    agents: List[Dict[str, Any]] = field(default_factory=list)
    active_file_locks: List[str] = field(default_factory=list)
    task_dag_completion_percent: float = 0.0


@dataclass
class ModelControlSnapshot:
    """Dashboard 2: Model Control Center."""
    configured_providers_count: int = 20
    available_models_count: int = 48
    active_provider: str = "google_gemini"
    active_model: str = "gemini-2.0-flash"
    temperature: float = 0.2
    context_window: int = 1048576


@dataclass
class ProviderHealthSnapshot:
    """Dashboard 3: Provider Health Monitor."""
    providers: List[Dict[str, Any]] = field(default_factory=list)
    overall_health: str = "healthy"  # "healthy", "degraded", "offline"


@dataclass
class ApiUsageSnapshot:
    """Dashboard 4: API Usage Dashboard."""
    total_requests: int = 0
    requests_per_minute: float = 0.0
    status_2xx: int = 0
    status_4xx: int = 0
    status_5xx: int = 0
    error_rate_percent: float = 0.0
    average_latency_ms: float = 0.0


@dataclass
class TokenConsumptionSnapshot:
    """Dashboard 5: Token Consumption Dashboard."""
    prompt_tokens: int = 0
    completion_tokens: int = 0
    total_tokens: int = 0
    cached_tokens: int = 0
    tokens_per_minute: float = 0.0


@dataclass
class CostAnalyticsSnapshot:
    """Dashboard 6: Cost Analytics."""
    total_cost_usd: float = 0.0
    cost_by_provider: Dict[str, float] = field(default_factory=dict)
    cost_by_model: Dict[str, float] = field(default_factory=dict)
    local_offline_savings_usd: float = 0.0


@dataclass
class LocalLlmSnapshot:
    """Dashboard 7: Local LLM Monitor."""
    endpoints_detected: List[Dict[str, Any]] = field(default_factory=list)
    offline_mode_enabled: bool = False
    local_inference_active: bool = False
    loaded_model: Optional[str] = None


@dataclass
class TerminalProcessSnapshot:
    """Dashboard 8: Terminal Process Monitor."""
    active_processes_count: int = 0
    processes: List[Dict[str, Any]] = field(default_factory=list)


@dataclass
class WorkflowExecutionSnapshot:
    """Dashboard 9: Workflow Execution Monitor."""
    total_runs: int = 0
    active_runs: int = 0
    success_rate_percent: float = 100.0
    recent_runs: List[Dict[str, Any]] = field(default_factory=list)


@dataclass
class ProjectActivitySnapshot:
    """Dashboard 10: Project Activity Monitor."""
    project_name: str = "OMNIFORGE Workspace"
    files_indexed: int = 0
    uncommitted_changes: int = 0
    git_branch: str = "main"
    last_commit_hash: str = "head"
    recent_events: List[Dict[str, Any]] = field(default_factory=list)


@dataclass
class SystemIntelligenceSnapshot:
    """Aggregated snapshot of all 10 dashboards and real host metrics."""
    timestamp: float = field(default_factory=time.time)
    host: HostHardwareMetrics = field(default_factory=HostHardwareMetrics)
    swarm: AgentSwarmSnapshot = field(default_factory=AgentSwarmSnapshot)
    model_control: ModelControlSnapshot = field(default_factory=ModelControlSnapshot)
    provider_health: ProviderHealthSnapshot = field(default_factory=ProviderHealthSnapshot)
    api_usage: ApiUsageSnapshot = field(default_factory=ApiUsageSnapshot)
    tokens: TokenConsumptionSnapshot = field(default_factory=TokenConsumptionSnapshot)
    cost: CostAnalyticsSnapshot = field(default_factory=CostAnalyticsSnapshot)
    local_llm: LocalLlmSnapshot = field(default_factory=LocalLlmSnapshot)
    terminal_processes: TerminalProcessSnapshot = field(default_factory=TerminalProcessSnapshot)
    workflows: WorkflowExecutionSnapshot = field(default_factory=WorkflowExecutionSnapshot)
    project_activity: ProjectActivitySnapshot = field(default_factory=ProjectActivitySnapshot)
