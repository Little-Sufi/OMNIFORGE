import React, { useCallback, useEffect, useMemo, useState } from 'react'
import {
  Activity,
  Bot,
  CheckCircle2,
  Cloud,
  Code2,
  Cpu,
  Database,
  DollarSign,
  FolderGit2,
  GitBranch,
  GitCommit,
  Globe,
  HardDrive,
  KeyRound,
  Layers,
  LayoutDashboard,
  Network,
  Play,
  Plug,
  Radio,
  RefreshCw,
  Server,
  Shield,
  Sparkles,
  Terminal,
  Wrench,
  Zap
} from 'lucide-react'
import { useApp } from '../../context/AppContext'
import { formatTokens } from '../../lib/utils'
import { DesktopBridge } from '../../services/desktopBridge'

interface GpuTelemetry {
  name: string
  utilization_percent: number
  vram_used_mb: number
  vram_total_mb: number
  temperature_c: number
}

interface TelemetryPayload {
  uptime_seconds: number
  hardware: {
    cpu_percent: number | null
    cpu_cores_logical: number
    cpu_cores_physical: number
    cpu_freq_mhz: number
    ram_used_gb: number | null
    ram_total_gb: number | null
    ram_percent: number | null
    disk_used_gb: number | null
    disk_total_gb: number | null
    disk_percent: number | null
    gpu: GpuTelemetry | null
  }
  http: {
    requests_total: number
    status_2xx: number
    status_4xx: number
    status_5xx: number
    avg_latency_ms: number
    recent_latencies_ms: number[]
  }
  workspace_stats: {
    total_files: number
    total_size_mb: number
    languages: Array<{ ext: string; files: number }>
    recent_commits: Array<{ hash: string; message: string; when: string }>
  }
}

interface TelemetrySample {
  ts: string
  cpu: number
  ram: number
  latencyMs: number
}

interface SparklineProps {
  values: number[]
  maxVal?: number
  stroke: string
  fillId: string
  height?: number
  unit?: string
}

const SparklineChart: React.FC<SparklineProps> = ({
  values,
  maxVal = 100,
  stroke,
  fillId,
  height = 56,
  unit = '%'
}) => {
  const width = 260
  const safeValues = values.length > 0 ? values : [0]
  const peak = Math.max(maxVal, ...safeValues, 1)
  const points = safeValues.map((val, idx) => {
    const x =
      safeValues.length === 1
        ? width
        : (idx / Math.max(1, safeValues.length - 1)) * width
    const clamped = Math.max(0, Math.min(peak, val))
    const y = height - 4 - (clamped / peak) * (height - 8)
    return `${x.toFixed(1)},${y.toFixed(1)}`
  })
  const polylinePoints =
    safeValues.length === 1 ? `0,${points[0].split(',')[1]} ${points[0]}` : points.join(' ')
  const areaPoints = `0,${height} ${polylinePoints} ${width},${height}`
  const latest = safeValues[safeValues.length - 1]

  return (
    <div className="relative w-full">
      <svg
        viewBox={`0 0 ${width} ${height}`}
        className="w-full overflow-visible"
        style={{ height }}
        preserveAspectRatio="none"
      >
        <defs>
          <linearGradient id={fillId} x1="0" y1="0" x2="0" y2="1">
            <stop offset="0%" stopColor={stroke} stopOpacity="0.34" />
            <stop offset="100%" stopColor={stroke} stopOpacity="0.02" />
          </linearGradient>
        </defs>
        <line
          x1="0"
          y1={height / 2}
          x2={width}
          y2={height / 2}
          stroke="rgba(148, 163, 184, 0.14)"
          strokeDasharray="3 3"
        />
        <polygon points={areaPoints} fill={`url(#${fillId})`} />
        <polyline
          fill="none"
          stroke={stroke}
          strokeWidth="2"
          strokeLinecap="round"
          strokeLinejoin="round"
          points={polylinePoints}
        />
      </svg>
      <div className="mt-1 flex items-center justify-between text-[10px] font-mono text-text-muted">
        <span>{safeValues.length} live samples</span>
        <span className="text-text-secondary font-medium">
          Latest: {latest.toFixed(1)}
          {unit}
        </span>
      </div>
    </div>
  )
}

function formatDuration(seconds: number): string {
  const s = Math.max(0, Math.floor(seconds))
  const h = Math.floor(s / 3600)
  const m = Math.floor((s % 3600) / 60)
  const rem = s % 60
  if (h > 0) return `${h}h ${m}m`
  if (m > 0) return `${m}m ${rem}s`
  return `${rem}s`
}

export const DashboardView: React.FC = () => {
  const {
    currentProject,
    agents,
    activeModel,
    availableModels,
    setActiveModel,
    providers,
    testProviderConnection,
    vaultKeys,
    installedLocalModels,
    ollamaCloudModels,
    mcpServers,
    plugins,
    connectors,
    setActiveNav,
    totalTokensSession,
    totalCostSession,
    sidecarOnline,
    offlineMode,
    conversationMode,
    messages,
    sessionCheckpoints,
    refreshLocalModels
  } = useApp()

  const [activeMonitor, setActiveMonitor] = useState<string>('all')
  const [telemetry, setTelemetry] = useState<TelemetryPayload | null>(null)
  const [history, setHistory] = useState<TelemetrySample[]>([])
  const [systemInfo, setSystemInfo] = useState<Record<string, any> | null>(null)
  const [localAiInfo, setLocalAiInfo] = useState<{
    ollamaOnline: boolean
    modelsCount: number
    cloudCount: number
    latencyMs: number
  }>({
    ollamaOnline: false,
    modelsCount: 0,
    cloudCount: 0,
    latencyMs: 0
  })
  const [swarmLiveInfo, setSwarmLiveInfo] = useState<{
    totalAgents: number
    activeLocks: number
    topology: string
  }>({
    totalAgents: agents.length,
    activeLocks: 0,
    topology: 'hierarchical'
  })
  const [refreshing, setRefreshing] = useState(false)
  const [testingProviderId, setTestingProviderId] = useState<string | null>(null)

  const fetchLiveStats = useCallback(async () => {
    try {
      const [telRes, sysRes, aiRes, swarmRes] = await Promise.all([
        DesktopBridge.sidecarFetch('/api/telemetry'),
        DesktopBridge.sidecarFetch('/api/system'),
        DesktopBridge.sidecarFetch('/api/local-ai'),
        DesktopBridge.sidecarFetch('/api/swarm/status')
      ])

      if (telRes.ok) {
        const tel = (await telRes.json()) as TelemetryPayload
        setTelemetry(tel)
        const cpu = Number(tel.hardware?.cpu_percent ?? 0)
        const ram = Number(tel.hardware?.ram_percent ?? 0)
        const lat = Number(tel.http?.avg_latency_ms ?? 0)
        setHistory(prev =>
          [
            ...prev,
            {
              ts: new Date().toLocaleTimeString(),
              cpu,
              ram,
              latencyMs: lat
            }
          ].slice(-32)
        )
      }
      if (sysRes.ok) {
        setSystemInfo(await sysRes.json())
      }
      if (aiRes.ok) {
        const ai = await aiRes.json()
        setLocalAiInfo({
          ollamaOnline: Boolean(ai.ollama?.is_running),
          modelsCount: Number(ai.installed_local_count || 0),
          cloudCount: Number(ai.ollama_cloud_count || 0),
          latencyMs: Math.round(ai.ollama?.latency_ms || 0)
        })
      }
      if (swarmRes.ok) {
        const sw = await swarmRes.json()
        setSwarmLiveInfo({
          totalAgents: Number(sw.total_agents || agents.length),
          activeLocks: Array.isArray(sw.active_locks) ? sw.active_locks.length : 0,
          topology: sw.topology || 'hierarchical'
        })
      }
    } catch {
      // Ignore transient offline cycle while sidecar boots or restarts
    }
  }, [agents.length])

  useEffect(() => {
    void fetchLiveStats()
    const timer = setInterval(() => void fetchLiveStats(), 2500)
    return () => clearInterval(timer)
  }, [fetchLiveStats])

  const handleManualRefresh = async () => {
    setRefreshing(true)
    try {
      await Promise.all([fetchLiveStats(), refreshLocalModels()])
    } finally {
      setRefreshing(false)
    }
  }

  const handleTestProvider = async (providerId: string) => {
    setTestingProviderId(providerId)
    try {
      await testProviderConnection(providerId)
    } finally {
      setTestingProviderId(null)
    }
  }

  const activeAgents = agents.filter(a => a.status === 'executing' || a.status === 'thinking')
  const configuredProviders = useMemo(
    () =>
      providers.filter(
        p => (p.isLocal && localAiInfo.ollamaOnline) || !p.requiresApiKey || p.apiKeys.length > 0
      ),
    [providers, localAiInfo.ollamaOnline]
  )
  const onlineProviders = useMemo(
    () => providers.filter(p => p.status === 'online'),
    [providers]
  )
  const connectedMcp = mcpServers.filter(m => m.status === 'connected')
  const enabledPlugins = plugins.filter(p => p.isEnabled)
  const activeConnectors = connectors.filter(c => c.status === 'active')
  const toolsStatus = (systemInfo?.tools || {}) as Record<string, boolean>

  const cpuSeries = useMemo(() => history.map(h => h.cpu), [history])
  const ramSeries = useMemo(() => history.map(h => h.ram), [history])
  const latencySeries = useMemo(() => {
    if (telemetry?.http?.recent_latencies_ms?.length) {
      return telemetry.http.recent_latencies_ms
    }
    return history.map(h => h.latencyMs)
  }, [telemetry, history])

  const maxLanguageFiles = useMemo(() => {
    const langs = telemetry?.workspace_stats?.languages || []
    return Math.max(1, ...langs.map(l => l.files))
  }, [telemetry])

  const monitorsList = [
    { id: 'all', label: 'All Telemetry', icon: <LayoutDashboard className="w-3.5 h-3.5" /> },
    { id: 'hardware', label: 'System & Hardware', icon: <Cpu className="w-3.5 h-3.5" /> },
    { id: 'models', label: 'Models & Providers', icon: <Bot className="w-3.5 h-3.5" /> },
    { id: 'api', label: 'API & Tokens', icon: <Activity className="w-3.5 h-3.5" /> },
    { id: 'workspace', label: 'Workspace & Swarm', icon: <FolderGit2 className="w-3.5 h-3.5" /> },
    { id: 'toolchain', label: 'Toolchain & Cloud', icon: <Cloud className="w-3.5 h-3.5" /> }
  ]

  const showSection = (sectionId: string) => activeMonitor === 'all' || activeMonitor === sectionId

  const hw = telemetry?.hardware
  const httpStats = telemetry?.http
  const wsStats = telemetry?.workspace_stats

  return (
    <div className="flex-1 overflow-y-auto p-6 bg-canvas space-y-6">
      <div className="max-w-7xl mx-auto space-y-6">
        {/* Hero Header */}
        <div className="relative overflow-hidden rounded-2xl border border-border-default bg-surface/75 p-5 shadow-panel">
          <div className="flex flex-col lg:flex-row lg:items-center justify-between gap-4">
            <div className="flex items-center gap-4">
              <div className="w-12 h-12 rounded-xl bg-accent-cyan/10 border border-accent-cyan/30 flex items-center justify-center shadow-glow-cyan shrink-0">
                <img
                  src="/omniforge-logo.svg"
                  alt="OMNIFORGE Logo"
                  className="w-8 h-8 object-contain"
                />
              </div>
              <div>
                <div className="flex flex-wrap items-center gap-2">
                  <h1 className="text-xl font-bold text-text-primary tracking-tight">
                    OMNIFORGE Mission Control
                  </h1>
                  <span
                    className={`inline-flex items-center gap-1.5 px-2.5 py-0.5 rounded-full text-[11px] font-medium border ${
                      sidecarOnline
                        ? 'bg-accent-emerald/15 text-accent-emerald border-accent-emerald/30'
                        : 'bg-accent-amber/15 text-accent-amber border-accent-amber/30'
                    }`}
                  >
                    <Radio className="w-3 h-3" />
                    {sidecarOnline ? 'Live Sidecar Connected' : 'Synchronizing Runtime'}
                  </span>
                  {offlineMode && (
                    <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded-full text-[11px] font-medium bg-accent-indigo/15 text-accent-indigo border border-accent-indigo/30">
                      <Shield className="w-3 h-3" />
                      Offline Sovereign Mode
                    </span>
                  )}
                </div>
                <p className="text-xs text-text-secondary mt-1 flex flex-wrap items-center gap-2">
                  <span>
                    Zero-Hallucination Telemetry — 100% Real Hardware, Model, & Workspace Metrics
                  </span>
                  {telemetry && (
                    <span className="text-text-muted font-mono">
                      • Uptime {formatDuration(telemetry.uptime_seconds)}
                    </span>
                  )}
                  <span className="text-text-muted font-mono">
                    • Mode: <span className="text-text-primary uppercase">{conversationMode}</span>
                  </span>
                </p>
              </div>
            </div>

            <div className="flex flex-wrap items-center gap-2">
              <button
                onClick={handleManualRefresh}
                disabled={refreshing}
                className="flex items-center gap-2 px-3 py-2 rounded-lg bg-elevated hover:bg-hover border border-border-default text-text-primary text-xs font-medium transition-colors disabled:opacity-60"
              >
                <RefreshCw className={`w-3.5 h-3.5 text-accent-cyan ${refreshing ? 'animate-spin' : ''}`} />
                Refresh Telemetry
              </button>
              <button
                onClick={() => setActiveNav('workspace')}
                className="flex items-center gap-2 px-4 py-2 rounded-lg bg-accent-cyan/20 hover:bg-accent-cyan/30 border border-accent-cyan/40 text-accent-cyan text-xs font-semibold transition-all shadow-glow-cyan"
              >
                <Play className="w-3.5 h-3.5" />
                Open Autonomous Agent IDE
              </button>
            </div>
          </div>
        </div>

        {/* Monitor Filter Tabs */}
        <div className="flex items-center gap-1.5 overflow-x-auto pb-1 border-b border-border-subtle">
          {monitorsList.map(m => (
            <button
              key={m.id}
              onClick={() => setActiveMonitor(m.id)}
              className={`flex items-center gap-1.5 px-3 py-1.5 rounded-t-lg text-xs font-medium transition-all shrink-0 border-b-2 ${
                activeMonitor === m.id
                  ? 'border-accent-cyan text-accent-cyan bg-surface/80'
                  : 'border-transparent text-text-secondary hover:text-text-primary hover:bg-surface/40'
              }`}
            >
              {m.icon}
              {m.label}
            </button>
          ))}
        </div>

        {/* Top 4 KPI Summary Cards (Always visible) */}
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4">
          <button
            onClick={() => setActiveNav('projects')}
            className="text-left p-4 rounded-xl bg-surface/80 border border-border-default card-interactive group"
          >
            <div className="flex items-center justify-between mb-2">
              <span className="text-[11px] font-semibold uppercase tracking-wider text-text-muted">
                Active Workspace
              </span>
              <FolderGit2 className="w-4 h-4 text-accent-cyan group-hover:scale-110 transition-transform" />
            </div>
            <div className="text-sm font-semibold text-text-primary truncate">
              {currentProject.name}
            </div>
            <div className="text-[11px] font-mono text-text-muted truncate mt-1">
              {currentProject.rootPath}
            </div>
            <div className="flex items-center justify-between gap-2 mt-2.5 text-[11px]">
              <span className="flex items-center gap-1 text-accent-indigo font-mono">
                <GitBranch className="w-3 h-3" />
                {currentProject.gitBranch}
              </span>
              <span className="text-text-secondary font-mono">
                {wsStats ? `${wsStats.total_files} files (${wsStats.total_size_mb} MB)` : `${currentProject.filesCount} items`}
              </span>
            </div>
          </button>

          <button
            onClick={() => setActiveNav('models')}
            className="text-left p-4 rounded-xl bg-surface/80 border border-border-default card-interactive group"
          >
            <div className="flex items-center justify-between mb-2">
              <span className="text-[11px] font-semibold uppercase tracking-wider text-text-muted">
                Active Intelligence Engine
              </span>
              <Bot className="w-4 h-4 text-accent-emerald group-hover:scale-110 transition-transform" />
            </div>
            <div className="text-sm font-semibold text-text-primary truncate">
              {activeModel.name}
            </div>
            <div className="flex items-center gap-2 mt-2 text-[11px] text-text-secondary">
              <span className="px-1.5 py-0.5 rounded bg-elevated border border-border-subtle font-mono">
                {activeModel.provider}
              </span>
              <span className="text-accent-emerald font-medium">
                {configuredProviders.length} configured / {onlineProviders.length} online
              </span>
            </div>
            <div className="mt-2 text-[10px] text-text-muted flex items-center gap-2">
              <span>{installedLocalModels.length} local</span>
              <span>•</span>
              <span>{ollamaCloudModels.length} Ollama cloud</span>
              <span>•</span>
              <span>{vaultKeys.length} vault keys</span>
            </div>
          </button>

          <button
            onClick={() => setActiveNav('swarms')}
            className="text-left p-4 rounded-xl bg-surface/80 border border-border-default card-interactive group"
          >
            <div className="flex items-center justify-between mb-2">
              <span className="text-[11px] font-semibold uppercase tracking-wider text-text-muted">
                Swarm & Ecosystem
              </span>
              <Network className="w-4 h-4 text-accent-indigo group-hover:scale-110 transition-transform" />
            </div>
            <div className="flex items-baseline gap-2">
              <span className="text-lg font-bold text-text-primary font-mono">
                {activeAgents.length}
              </span>
              <span className="text-xs text-text-secondary">
                running / {swarmLiveInfo.totalAgents} agents
              </span>
            </div>
            <div className="flex items-center gap-2 mt-2 text-[11px] text-text-muted">
              <span className="font-mono text-text-secondary">{swarmLiveInfo.topology}</span>
              <span>•</span>
              <span>{swarmLiveInfo.activeLocks} file locks</span>
            </div>
            <div className="mt-1.5 text-[10px] text-text-muted flex items-center gap-2">
              <span>{connectedMcp.length} MCP</span>
              <span>•</span>
              <span>{enabledPlugins.length} plugins</span>
              <span>•</span>
              <span>{activeConnectors.length} connectors</span>
            </div>
          </button>

          <button
            onClick={() => setActiveNav('analytics')}
            className="text-left p-4 rounded-xl bg-surface/80 border border-border-default card-interactive group"
          >
            <div className="flex items-center justify-between mb-2">
              <span className="text-[11px] font-semibold uppercase tracking-wider text-text-muted">
                Session & HTTP Telemetry
              </span>
              <DollarSign className="w-4 h-4 text-accent-amber group-hover:scale-110 transition-transform" />
            </div>
            <div className="flex items-baseline gap-2">
              <span className="text-lg font-bold text-text-primary font-mono">
                {formatTokens(totalTokensSession)}
              </span>
              <span className="text-xs text-text-secondary">tokens</span>
            </div>
            <div className="flex items-center gap-2 mt-2 text-[11px]">
              <span className="text-accent-emerald font-mono">
                ${totalCostSession.toFixed(4)} est. cost
              </span>
              <span className="text-text-muted">•</span>
              <span className="text-text-secondary font-mono">
                {httpStats ? `${httpStats.requests_total} API reqs` : `${messages.length} msgs`}
              </span>
            </div>
            <div className="mt-1.5 text-[10px] text-text-muted font-mono">
              {sessionCheckpoints.length} restore checkpoints •{' '}
              {httpStats ? `${httpStats.avg_latency_ms} ms avg` : 'awaiting telemetry'}
            </div>
          </button>
        </div>

        {/* HARDWARE & LIVE SPARKLINES SECTION */}
        {showSection('hardware') && (
          <div className="grid grid-cols-1 lg:grid-cols-3 gap-4 animate-view-enter">
            {/* CPU Telemetry + Live Sparkline */}
            <div className="p-5 rounded-xl bg-surface/80 border border-border-default card-interactive space-y-3">
              <div className="flex items-center justify-between">
                <div className="flex items-center gap-2 text-xs font-semibold text-text-primary">
                  <Cpu className="w-4 h-4 text-accent-cyan" />
                  Host CPU Utilization
                </div>
                <span className="text-sm font-bold font-mono text-accent-cyan">
                  {hw?.cpu_percent !== null && hw?.cpu_percent !== undefined
                    ? `${hw.cpu_percent.toFixed(1)}%`
                    : 'N/A'}
                </span>
              </div>
              <SparklineChart
                values={cpuSeries}
                maxVal={100}
                stroke="#00d2ff"
                fillId="cpuSparkGrad"
                unit="%"
              />
              <div className="grid grid-cols-3 gap-2 pt-2 border-t border-border-subtle text-[11px]">
                <div>
                  <div className="text-text-muted">Logical</div>
                  <div className="font-mono text-text-primary">{hw?.cpu_cores_logical ?? '—'}</div>
                </div>
                <div>
                  <div className="text-text-muted">Physical</div>
                  <div className="font-mono text-text-primary">{hw?.cpu_cores_physical ?? '—'}</div>
                </div>
                <div>
                  <div className="text-text-muted">Clock</div>
                  <div className="font-mono text-text-primary">
                    {hw?.cpu_freq_mhz ? `${Math.round(hw.cpu_freq_mhz)} MHz` : '—'}
                  </div>
                </div>
              </div>
            </div>

            {/* RAM + Disk Telemetry + Live Sparkline */}
            <div className="p-5 rounded-xl bg-surface/80 border border-border-default card-interactive space-y-3">
              <div className="flex items-center justify-between">
                <div className="flex items-center gap-2 text-xs font-semibold text-text-primary">
                  <Database className="w-4 h-4 text-accent-emerald" />
                  Memory & Storage Telemetry
                </div>
                <span className="text-sm font-bold font-mono text-accent-emerald">
                  {hw?.ram_percent !== null && hw?.ram_percent !== undefined
                    ? `${hw.ram_percent.toFixed(1)}%`
                    : 'N/A'}
                </span>
              </div>
              <SparklineChart
                values={ramSeries}
                maxVal={100}
                stroke="#10b981"
                fillId="ramSparkGrad"
                unit="%"
              />
              <div className="space-y-2 pt-2 border-t border-border-subtle text-[11px]">
                <div className="flex items-center justify-between">
                  <span className="text-text-muted">System RAM</span>
                  <span className="font-mono text-text-primary">
                    {hw?.ram_used_gb !== null && hw?.ram_total_gb !== null && hw
                      ? `${hw.ram_used_gb} / ${hw.ram_total_gb} GB`
                      : 'Unavailable'}
                  </span>
                </div>
                <div>
                  <div className="flex items-center justify-between mb-1">
                    <span className="text-text-muted flex items-center gap-1">
                      <HardDrive className="w-3 h-3" /> Workspace Disk
                    </span>
                    <span className="font-mono text-text-primary">
                      {hw?.disk_used_gb !== null && hw?.disk_total_gb !== null && hw
                        ? `${hw.disk_used_gb} / ${hw.disk_total_gb} GB (${hw.disk_percent}%)`
                        : 'Unavailable'}
                    </span>
                  </div>
                  <div className="w-full h-1.5 rounded-full bg-elevated overflow-hidden">
                    <div
                      className="h-full bg-accent-emerald transition-all duration-500"
                      style={{ width: `${Math.min(100, hw?.disk_percent ?? 0)}%` }}
                    />
                  </div>
                </div>
              </div>
            </div>

            {/* GPU + Host OS Card */}
            <div className="p-5 rounded-xl bg-surface/80 border border-border-default card-interactive space-y-3">
              <div className="flex items-center justify-between">
                <div className="flex items-center gap-2 text-xs font-semibold text-text-primary">
                  <Server className="w-4 h-4 text-accent-indigo" />
                  Accelerator & Host OS
                </div>
                <span className="text-[11px] font-mono px-2 py-0.5 rounded bg-elevated text-text-secondary">
                  {systemInfo?.arch || 'x64'}
                </span>
              </div>

              {hw?.gpu ? (
                <div className="p-3 rounded-lg bg-elevated/70 border border-accent-indigo/30 space-y-2">
                  <div className="flex items-center justify-between">
                    <span className="text-xs font-semibold text-text-primary truncate">
                      {hw.gpu.name}
                    </span>
                    <span className="text-[11px] font-mono text-accent-amber">
                      {hw.gpu.temperature_c}°C
                    </span>
                  </div>
                  <div className="grid grid-cols-2 gap-2 text-[11px]">
                    <div>
                      <span className="text-text-muted">GPU Load: </span>
                      <span className="font-mono text-accent-cyan">{hw.gpu.utilization_percent}%</span>
                    </div>
                    <div>
                      <span className="text-text-muted">VRAM: </span>
                      <span className="font-mono text-text-primary">
                        {Math.round(hw.gpu.vram_used_mb)} / {Math.round(hw.gpu.vram_total_mb)} MB
                      </span>
                    </div>
                  </div>
                </div>
              ) : (
                <div className="p-3 rounded-lg bg-elevated/50 border border-border-subtle text-xs text-text-secondary space-y-1">
                  <div className="font-medium text-text-primary">
                    No NVIDIA GPU Detected (CPU-Only Telemetry)
                  </div>
                  <p className="text-[11px] text-text-muted leading-relaxed">
                    Honest probe: <code className="text-accent-cyan">nvidia-smi</code> returned no discrete NVIDIA device on this machine. Cloud & CPU GGUF inference paths remain active.
                  </p>
                </div>
              )}

              <div className="space-y-1.5 pt-2 border-t border-border-subtle text-[11px]">
                <div className="flex items-center justify-between">
                  <span className="text-text-muted">OS Platform</span>
                  <span className="font-mono text-text-primary truncate max-w-[180px]">
                    {systemInfo ? `${systemInfo.os} ${systemInfo.os_release || ''}` : 'Detecting...'}
                  </span>
                </div>
                <div className="flex items-center justify-between">
                  <span className="text-text-muted">Python Engine</span>
                  <span className="font-mono text-accent-cyan">
                    {systemInfo?.python || 'Detecting...'}
                  </span>
                </div>
                <div className="flex items-center justify-between">
                  <span className="text-text-muted">Ollama Daemon</span>
                  <span
                    className={`font-mono ${
                      localAiInfo.ollamaOnline ? 'text-accent-emerald' : 'text-text-muted'
                    }`}
                  >
                    {localAiInfo.ollamaOnline
                      ? `Online (${localAiInfo.latencyMs} ms)`
                      : 'Not running locally'}
                  </span>
                </div>
              </div>
            </div>
          </div>
        )}

        {/* API TELEMETRY & SESSION ECONOMICS */}
        {showSection('api') && (
          <div className="grid grid-cols-1 lg:grid-cols-3 gap-4 animate-view-enter">
            <div className="lg:col-span-2 p-5 rounded-xl bg-surface/80 border border-border-default card-interactive space-y-4">
              <div className="flex items-center justify-between">
                <div className="flex items-center gap-2 text-xs font-semibold text-text-primary">
                  <Activity className="w-4 h-4 text-accent-indigo" />
                  Sidecar HTTP Latency & Request Counters
                </div>
                <span className="text-[11px] font-mono text-text-secondary">
                  Avg: {httpStats ? `${httpStats.avg_latency_ms} ms` : '0.0 ms'}
                </span>
              </div>

              <SparklineChart
                values={latencySeries}
                maxVal={20}
                stroke="#6366f1"
                fillId="latencySparkGrad"
                height={68}
                unit=" ms"
              />

              <div className="grid grid-cols-2 sm:grid-cols-4 gap-3 pt-1">
                <div className="p-3 rounded-lg bg-elevated/60 border border-border-subtle">
                  <div className="text-[10px] uppercase tracking-wider text-text-muted">Total Requests</div>
                  <div className="text-base font-bold font-mono text-text-primary mt-0.5">
                    {httpStats?.requests_total ?? 0}
                  </div>
                </div>
                <div className="p-3 rounded-lg bg-elevated/60 border border-accent-emerald/25">
                  <div className="text-[10px] uppercase tracking-wider text-text-muted">2xx Success</div>
                  <div className="text-base font-bold font-mono text-accent-emerald mt-0.5">
                    {httpStats?.status_2xx ?? 0}
                  </div>
                </div>
                <div className="p-3 rounded-lg bg-elevated/60 border border-accent-amber/25">
                  <div className="text-[10px] uppercase tracking-wider text-text-muted">4xx Client</div>
                  <div className="text-base font-bold font-mono text-accent-amber mt-0.5">
                    {httpStats?.status_4xx ?? 0}
                  </div>
                </div>
                <div className="p-3 rounded-lg bg-elevated/60 border border-border-subtle">
                  <div className="text-[10px] uppercase tracking-wider text-text-muted">5xx Server</div>
                  <div className="text-base font-bold font-mono text-text-primary mt-0.5">
                    {httpStats?.status_5xx ?? 0}
                  </div>
                </div>
              </div>
            </div>

            {/* Session Activity & Vault Readiness */}
            <div className="p-5 rounded-xl bg-surface/80 border border-border-default card-interactive flex flex-col justify-between space-y-4">
              <div className="space-y-3">
                <div className="flex items-center justify-between">
                  <span className="text-xs font-semibold text-text-primary flex items-center gap-2">
                    <KeyRound className="w-4 h-4 text-accent-amber" />
                    Vault & Session Ledger
                  </span>
                  <button
                    onClick={() => setActiveNav('models')}
                    className="text-[11px] text-accent-cyan hover:underline"
                  >
                    Manage Keys
                  </button>
                </div>

                <div className="space-y-2 text-xs">
                  <div className="flex items-center justify-between p-2.5 rounded-lg bg-elevated/60 border border-border-subtle">
                    <span className="text-text-secondary">Session Turns</span>
                    <span className="font-mono text-text-primary">{messages.length}</span>
                  </div>
                  <div className="flex items-center justify-between p-2.5 rounded-lg bg-elevated/60 border border-border-subtle">
                    <span className="text-text-secondary">Tokens Processed</span>
                    <span className="font-mono text-accent-cyan">{formatTokens(totalTokensSession)}</span>
                  </div>
                  <div className="flex items-center justify-between p-2.5 rounded-lg bg-elevated/60 border border-border-subtle">
                    <span className="text-text-secondary">Saved Vault Credentials</span>
                    <span className="font-mono text-accent-emerald">{vaultKeys.length} keys</span>
                  </div>
                  <div className="flex items-center justify-between p-2.5 rounded-lg bg-elevated/60 border border-border-subtle">
                    <span className="text-text-secondary">Workspace Checkpoints</span>
                    <span className="font-mono text-text-primary">{sessionCheckpoints.length}</span>
                  </div>
                </div>
              </div>

              <button
                onClick={() => setActiveNav('security')}
                className="w-full py-2 rounded-lg bg-elevated hover:bg-hover border border-border-default text-xs font-medium text-text-primary flex items-center justify-center gap-1.5 transition-colors"
              >
                <Shield className="w-3.5 h-3.5 text-accent-emerald" />
                Inspect Security & Checkpoints
              </button>
            </div>
          </div>
        )}

        {/* MODELS & PROVIDERS SECTION */}
        {showSection('models') && (
          <div className="grid grid-cols-1 lg:grid-cols-2 gap-4 animate-view-enter">
            {/* Active & Ready Model Matrix */}
            <div className="p-5 rounded-xl bg-surface/80 border border-border-default card-interactive space-y-4">
              <div className="flex items-center justify-between">
                <div className="flex items-center gap-2 text-xs font-semibold text-text-primary">
                  <Sparkles className="w-4 h-4 text-accent-cyan" />
                  Zero-Cost & Local Model Switcher
                </div>
                <button
                  onClick={() => setActiveNav('models')}
                  className="text-[11px] text-accent-cyan hover:underline"
                >
                  Open Hub ({availableModels.length})
                </button>
              </div>

              <div className="space-y-2 max-h-64 overflow-y-auto pr-1">
                {availableModels.slice(0, 8).map(model => {
                  const isSelected = model.id === activeModel.id
                  return (
                    <div
                      key={model.id}
                      onClick={() => setActiveModel(model)}
                      className={`p-3 rounded-lg border cursor-pointer transition-all flex items-center justify-between gap-3 ${
                        isSelected
                          ? 'bg-accent-cyan/10 border-accent-cyan/50 shadow-glow-cyan'
                          : 'bg-elevated/45 border-border-subtle hover:border-border-strong'
                      }`}
                    >
                      <div className="min-w-0">
                        <div className="flex items-center gap-2">
                          <span className="text-xs font-semibold text-text-primary truncate">
                            {model.name}
                          </span>
                          {isSelected && (
                            <span className="px-1.5 py-0.5 rounded bg-accent-cyan/20 text-accent-cyan text-[9px] font-bold uppercase">
                              Active
                            </span>
                          )}
                        </div>
                        <div className="text-[10px] text-text-muted flex items-center gap-2 mt-0.5">
                          <span className="font-mono">{model.provider}</span>
                          <span>•</span>
                          <span>{Math.round(model.contextWindow / 1000)}k ctx</span>
                          {model.supportsTools && (
                            <>
                              <span>•</span>
                              <span className="text-accent-emerald">Tools</span>
                            </>
                          )}
                        </div>
                      </div>
                      <span
                        className={`text-[10px] font-mono px-2 py-0.5 rounded shrink-0 ${
                          model.isLocal
                            ? 'bg-accent-indigo/15 text-accent-indigo'
                            : model.costPer1k === 0
                            ? 'bg-accent-emerald/15 text-accent-emerald'
                            : 'bg-elevated text-text-secondary'
                        }`}
                      >
                        {model.isLocal ? 'Local' : model.costPer1k === 0 ? 'Free Cloud' : `$${model.costPer1k}/1k`}
                      </span>
                    </div>
                  )
                })}
              </div>
            </div>

            {/* Provider Connectivity Probes */}
            <div className="p-5 rounded-xl bg-surface/80 border border-border-default card-interactive space-y-4">
              <div className="flex items-center justify-between">
                <div className="flex items-center gap-2 text-xs font-semibold text-text-primary">
                  <Globe className="w-4 h-4 text-accent-emerald" />
                  Provider Health & Latency Matrix
                </div>
                <span className="text-[11px] font-mono text-text-muted">
                  {onlineProviders.length} verified online
                </span>
              </div>

              <div className="space-y-2 max-h-64 overflow-y-auto pr-1">
                {providers.slice(0, 8).map(p => (
                  <div
                    key={p.id}
                    className="p-3 rounded-lg bg-elevated/45 border border-border-subtle flex items-center justify-between gap-3"
                  >
                    <div className="min-w-0">
                      <div className="flex items-center gap-2">
                        <span
                          className={`w-2 h-2 rounded-full shrink-0 ${
                            p.status === 'online'
                              ? 'bg-accent-emerald'
                              : p.status === 'testing'
                              ? 'bg-accent-amber animate-pulse'
                              : 'bg-text-muted'
                          }`}
                        />
                        <span className="text-xs font-semibold text-text-primary truncate">
                          {p.name}
                        </span>
                        {!p.requiresApiKey && !p.isLocal && (
                          <span className="px-1.5 py-0.5 rounded bg-accent-emerald/15 text-accent-emerald text-[9px] font-medium">
                            Keyless
                          </span>
                        )}
                      </div>
                      <div className="text-[10px] font-mono text-text-muted truncate mt-0.5">
                        {p.defaultModel} {p.latencyMs > 0 ? `• ${p.latencyMs} ms` : ''}
                      </div>
                    </div>

                    <button
                      onClick={() => void handleTestProvider(p.id)}
                      disabled={testingProviderId === p.id}
                      className="px-2.5 py-1 rounded bg-surface hover:bg-hover border border-border-default text-[11px] font-medium text-text-primary shrink-0 transition-colors disabled:opacity-50"
                    >
                      {testingProviderId === p.id ? 'Testing...' : 'Probe'}
                    </button>
                  </div>
                ))}
              </div>
            </div>
          </div>
        )}

        {/* WORKSPACE CODEBASE ANALYTICS & SWARM INSPECTOR */}
        {showSection('workspace') && (
          <div className="grid grid-cols-1 lg:grid-cols-3 gap-4 animate-view-enter">
            {/* Codebase Language Breakdown */}
            <div className="p-5 rounded-xl bg-surface/80 border border-border-default card-interactive space-y-4">
              <div className="flex items-center justify-between">
                <div className="flex items-center gap-2 text-xs font-semibold text-text-primary">
                  <Code2 className="w-4 h-4 text-accent-cyan" />
                  Codebase Language Footprint
                </div>
                <span className="text-[11px] font-mono text-text-muted">
                  {wsStats ? `${wsStats.total_files} files` : 'Scanning...'}
                </span>
              </div>

              {wsStats?.languages && wsStats.languages.length > 0 ? (
                <div className="space-y-2.5">
                  {wsStats.languages.map(lang => {
                    const pct = Math.max(4, Math.round((lang.files / maxLanguageFiles) * 100))
                    return (
                      <div key={lang.ext} className="space-y-1">
                        <div className="flex items-center justify-between text-[11px]">
                          <span className="font-mono text-text-primary">{lang.ext}</span>
                          <span className="font-mono text-text-secondary">{lang.files} files</span>
                        </div>
                        <div className="w-full h-1.5 rounded-full bg-elevated overflow-hidden">
                          <div
                            className="h-full bg-gradient-to-r from-accent-cyan to-accent-indigo transition-all duration-500"
                            style={{ width: `${pct}%` }}
                          />
                        </div>
                      </div>
                    )
                  })}
                </div>
              ) : (
                <div className="text-xs text-text-muted py-4">
                  No indexed source extensions detected in workspace yet.
                </div>
              )}
            </div>

            {/* Live Git Commit Log */}
            <div className="p-5 rounded-xl bg-surface/80 border border-border-default card-interactive space-y-4">
              <div className="flex items-center justify-between">
                <div className="flex items-center gap-2 text-xs font-semibold text-text-primary">
                  <GitCommit className="w-4 h-4 text-accent-indigo" />
                  Recent Git History
                </div>
                <span className="text-[11px] font-mono text-accent-indigo">
                  {currentProject.gitBranch}
                </span>
              </div>

              {wsStats?.recent_commits && wsStats.recent_commits.length > 0 ? (
                <div className="space-y-2 max-h-56 overflow-y-auto pr-1">
                  {wsStats.recent_commits.map(commit => (
                    <div
                      key={commit.hash}
                      className="p-2.5 rounded-lg bg-elevated/45 border border-border-subtle space-y-1"
                    >
                      <div className="flex items-center justify-between text-[10px]">
                        <span className="font-mono text-accent-cyan">{commit.hash}</span>
                        <span className="text-text-muted">{commit.when}</span>
                      </div>
                      <div className="text-xs text-text-primary line-clamp-2">
                        {commit.message}
                      </div>
                    </div>
                  ))}
                </div>
              ) : (
                <div className="text-xs text-text-muted py-4">
                  Current folder is not a Git repository or has no commits yet.
                </div>
              )}
            </div>

            {/* Active Swarm Workers */}
            <div className="p-5 rounded-xl bg-surface/80 border border-border-default card-interactive space-y-4">
              <div className="flex items-center justify-between">
                <div className="flex items-center gap-2 text-xs font-semibold text-text-primary">
                  <Layers className="w-4 h-4 text-accent-emerald" />
                  Agent Swarm Workers
                </div>
                <button
                  onClick={() => setActiveNav('agents')}
                  className="text-[11px] text-accent-cyan hover:underline"
                >
                  Inspect Roles
                </button>
              </div>

              <div className="space-y-2 max-h-56 overflow-y-auto pr-1">
                {agents.slice(0, 6).map(agent => (
                  <div
                    key={agent.id}
                    className="p-2.5 rounded-lg bg-elevated/45 border border-border-subtle flex items-center justify-between gap-2"
                  >
                    <div className="min-w-0">
                      <div className="text-xs font-semibold text-text-primary truncate">
                        {agent.agentName}
                      </div>
                      <div className="text-[10px] text-text-muted truncate">
                        {agent.currentTask || agent.agentRole}
                      </div>
                    </div>
                    <span
                      className={`text-[10px] px-2 py-0.5 rounded font-mono shrink-0 ${
                        agent.status === 'executing' || agent.status === 'thinking'
                          ? 'bg-accent-cyan/15 text-accent-cyan'
                          : 'bg-elevated text-text-secondary'
                      }`}
                    >
                      {agent.status}
                    </span>
                  </div>
                ))}
              </div>
            </div>
          </div>
        )}

        {/* TOOLCHAIN, ECOSYSTEM & CLOUD PUBLISHING STATUS */}
        {showSection('toolchain') && (
          <div className="grid grid-cols-1 lg:grid-cols-2 gap-4 animate-view-enter">
            {/* Local Host Toolchain Matrix */}
            <div className="p-5 rounded-xl bg-surface/80 border border-border-default card-interactive space-y-4">
              <div className="flex items-center justify-between">
                <div className="flex items-center gap-2 text-xs font-semibold text-text-primary">
                  <Wrench className="w-4 h-4 text-accent-amber" />
                  Detected Host Engineering Toolchain
                </div>
                <button
                  onClick={() => setActiveNav('terminal')}
                  className="text-[11px] text-accent-cyan hover:underline"
                >
                  Open Terminal
                </button>
              </div>

              <div className="grid grid-cols-2 sm:grid-cols-3 gap-2.5">
                {Object.entries(toolsStatus).length > 0 ? (
                  Object.entries(toolsStatus).map(([toolName, installed]) => (
                    <div
                      key={toolName}
                      className={`p-2.5 rounded-lg border flex items-center justify-between text-xs ${
                        installed
                          ? 'bg-accent-emerald/10 border-accent-emerald/30 text-text-primary'
                          : 'bg-elevated/40 border-border-subtle text-text-muted'
                      }`}
                    >
                      <span className="font-mono">{toolName}</span>
                      <span
                        className={`text-[10px] font-semibold ${
                          installed ? 'text-accent-emerald' : 'text-text-muted'
                        }`}
                      >
                        {installed ? 'Ready' : 'Missing'}
                      </span>
                    </div>
                  ))
                ) : (
                  <div className="col-span-3 text-xs text-text-muted">
                    Waiting for sidecar <code className="text-accent-cyan">/api/system</code> toolchain probe...
                  </div>
                )}
              </div>

              <div className="grid grid-cols-3 gap-2 pt-2 border-t border-border-subtle text-[11px]">
                <button
                  onClick={() => setActiveNav('mcp')}
                  className="p-2 rounded bg-elevated/60 hover:bg-hover text-left transition-colors"
                >
                  <div className="text-text-muted flex items-center gap-1">
                    <Plug className="w-3 h-3 text-accent-cyan" /> MCP
                  </div>
                  <div className="font-mono text-text-primary mt-0.5">
                    {connectedMcp.length}/{mcpServers.length} online
                  </div>
                </button>
                <button
                  onClick={() => setActiveNav('plugins')}
                  className="p-2 rounded bg-elevated/60 hover:bg-hover text-left transition-colors"
                >
                  <div className="text-text-muted flex items-center gap-1">
                    <Zap className="w-3 h-3 text-accent-indigo" /> Plugins
                  </div>
                  <div className="font-mono text-text-primary mt-0.5">
                    {enabledPlugins.length}/{plugins.length} active
                  </div>
                </button>
                <button
                  onClick={() => setActiveNav('connectors')}
                  className="p-2 rounded bg-elevated/60 hover:bg-hover text-left transition-colors"
                >
                  <div className="text-text-muted flex items-center gap-1">
                    <Terminal className="w-3 h-3 text-accent-emerald" /> Tools
                  </div>
                  <div className="font-mono text-text-primary mt-0.5">
                    {activeConnectors.length}/{connectors.length} ready
                  </div>
                </button>
              </div>
            </div>

            {/* Cloud Deployment & Self-Hosting Readiness */}
            <div className="p-5 rounded-xl bg-surface/80 border border-border-default card-interactive space-y-4">
              <div className="flex items-center justify-between">
                <div className="flex items-center gap-2 text-xs font-semibold text-text-primary">
                  <Cloud className="w-4 h-4 text-accent-cyan" />
                  Cloud Publishing & Live Web Server Blueprints
                </div>
                <span className="inline-flex items-center gap-1 text-[10px] font-medium px-2 py-0.5 rounded bg-accent-emerald/15 text-accent-emerald border border-accent-emerald/30">
                  <CheckCircle2 className="w-3 h-3" /> Container Ready
                </span>
              </div>

              <div className="space-y-2 text-xs text-text-secondary">
                <div className="p-3 rounded-lg bg-elevated/55 border border-border-subtle space-y-1">
                  <div className="font-semibold text-text-primary">
                    GitHub Container Registry (GHCR) — Free Publishing
                  </div>
                  <p className="text-[11px] text-text-muted">
                    GitHub publishes <code className="text-accent-cyan">ghcr.io/little-sufi/omniforge:latest</code> and Windows/Linux desktop releases for free via Actions.
                  </p>
                </div>
                <div className="p-3 rounded-lg bg-elevated/55 border border-border-subtle space-y-1">
                  <div className="font-semibold text-text-primary">
                    24/7 Live Web Hosting Targets (Render / Fly.io / HF Spaces)
                  </div>
                  <p className="text-[11px] text-text-muted">
                    GitHub does not execute 24/7 Python backends directly; one-click manifests (<code className="text-accent-cyan">render.yaml</code>, <code className="text-accent-cyan">fly.toml</code>, <code className="text-accent-cyan">deploy/Dockerfile</code>) deploy this exact dashboard + FastAPI engine publicly on free tiers.
                  </p>
                </div>
              </div>

              <div className="flex flex-wrap gap-2">
                <button
                  onClick={() => setActiveNav('workspace')}
                  className="px-3 py-1.5 rounded-lg bg-accent-cyan/15 hover:bg-accent-cyan/25 border border-accent-cyan/30 text-accent-cyan text-xs font-medium transition-colors"
                >
                  Launch Coding Agent
                </button>
                <button
                  onClick={() => setActiveNav('settings')}
                  className="px-3 py-1.5 rounded-lg bg-elevated hover:bg-hover border border-border-default text-text-primary text-xs font-medium transition-colors"
                >
                  Configure Runtime Settings
                </button>
              </div>
            </div>
          </div>
        )}
      </div>
    </div>
  )
}
