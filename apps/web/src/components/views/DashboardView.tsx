import React, { useEffect, useState } from 'react'
import {
  Activity,
  Bot,
  Cpu,
  DollarSign,
  FolderGit2,
  GitBranch,
  Globe,
  HardDrive,
  LayoutDashboard,
  Network,
  Play,
  Radio,
  Terminal,
  Zap
} from 'lucide-react'
import { useApp } from '../../context/AppContext'
import { formatTokens } from '../../lib/utils'
import { DesktopBridge } from '../../services/desktopBridge'

export const DashboardView: React.FC = () => {
  const {
    currentProject,
    agents,
    activeModel,
    availableModels,
    providers,
    setActiveNav,
    totalTokensSession,
    totalCostSession,
    sidecarOnline,
    messages
  } = useApp()

  const [activeMonitor, setActiveMonitor] = useState<string>('all')
  const [systemInfo, setSystemInfo] = useState<Record<string, any> | null>(null)
  const [localAiInfo, setLocalAiInfo] = useState<{
    ollamaOnline: boolean
    modelsCount: number
    latencyMs: number
  }>({
    ollamaOnline: false,
    modelsCount: 0,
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

  useEffect(() => {
    const fetchLiveStats = async () => {
      try {
        const [sysRes, aiRes, swarmRes] = await Promise.all([
          DesktopBridge.sidecarFetch('/api/system'),
          DesktopBridge.sidecarFetch('/api/local-ai'),
          DesktopBridge.sidecarFetch('/api/swarm/status')
        ])
        if (sysRes.ok) {
          setSystemInfo(await sysRes.json())
        }
        if (aiRes.ok) {
          const ai = await aiRes.json()
          setLocalAiInfo({
            ollamaOnline: Boolean(ai.ollama?.is_running),
            modelsCount: Number(ai.installed_local_count || 0),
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
        // ignore offline polling cycle
      }
    }

    void fetchLiveStats()
    const timer = setInterval(() => void fetchLiveStats(), 5000)
    return () => clearInterval(timer)
  }, [agents.length])

  const activeAgents = agents.filter(a => a.status === 'executing' || a.status === 'thinking')
  const configuredProviders = providers.filter(
    p => (p.isLocal && localAiInfo.ollamaOnline) || !p.requiresApiKey || p.apiKeys.length > 0
  )

  const monitorsList = [
    { id: 'all', label: 'All Telemetry', icon: <LayoutDashboard className="w-3.5 h-3.5" /> },
    { id: 'swarm', label: 'Swarm', icon: <Network className="w-3.5 h-3.5" /> },
    { id: 'models', label: 'Models', icon: <Cpu className="w-3.5 h-3.5" /> },
    { id: 'providers', label: 'Providers', icon: <Globe className="w-3.5 h-3.5" /> },
    { id: 'tokens', label: 'Tokens & Cost', icon: <Zap className="w-3.5 h-3.5" /> },
    { id: 'project', label: 'Workspace', icon: <FolderGit2 className="w-3.5 h-3.5" /> }
  ]

  return (
    <div className="flex-1 h-full overflow-y-auto p-6 bg-[#0a0b0f] space-y-6 text-zinc-100 font-sans">
      {/* Header */}
      <div className="flex items-center justify-between border-b border-[#1f2430] pb-4">
        <div className="flex items-center space-x-3">
          <div className="p-2 rounded-lg bg-cyan-950/40 border border-cyan-800/50 text-cyan-400">
            <Radio className="w-5 h-5" />
          </div>
          <div>
            <h1 className="text-sm font-bold text-zinc-100 tracking-wide flex items-center space-x-2">
              <span>OMNIFORGE SYSTEM DASHBOARD</span>
              <span
                className={`text-[10px] px-2 py-0.5 rounded-full font-mono border ${
                  sidecarOnline
                    ? 'bg-emerald-500/10 text-emerald-400 border-emerald-500/20'
                    : 'bg-amber-500/10 text-amber-400 border-amber-500/20'
                }`}
              >
                {sidecarOnline ? 'SIDECAR CONNECTED' : 'SIDECAR OFFLINE'}
              </span>
            </h1>
            <p className="text-xs text-zinc-400 mt-0.5">
              Live host runtime, model inventory, provider health, and workspace telemetry
            </p>
          </div>
        </div>

        <button
          onClick={() => setActiveNav('workspace')}
          className="px-4 py-2 rounded-lg bg-cyan-600 hover:bg-cyan-500 text-black font-semibold text-xs flex items-center space-x-2"
        >
          <Play className="w-3.5 h-3.5 fill-black" />
          <span>Open Coding Workspace</span>
        </button>
      </div>

      {/* Host Summary Strip */}
      <div className="grid grid-cols-1 md:grid-cols-4 gap-4 p-4 rounded-xl bg-[#11131a] border border-[#202534]">
        <div className="space-y-1 border-r border-[#202534] pr-4">
          <span className="text-zinc-400 font-mono text-[11px] flex items-center space-x-1">
            <Cpu className="w-3.5 h-3.5 text-cyan-400" />
            <span>HOST OS & ARCH</span>
          </span>
          <div className="font-mono font-bold text-zinc-100 text-xs">
            {systemInfo ? `${systemInfo.os_type} (${systemInfo.architecture})` : 'Detecting host...'}
          </div>
          <span className="text-[10px] text-zinc-500 font-mono">
            {systemInfo?.default_shell || 'Shell'} • {systemInfo?.hostname || 'localhost'}
          </span>
        </div>

        <div className="space-y-1 border-r border-[#202534] pr-4">
          <span className="text-zinc-400 font-mono text-[11px] flex items-center space-x-1">
            <HardDrive className="w-3.5 h-3.5 text-emerald-400" />
            <span>LOCAL OLLAMA ENGINE</span>
          </span>
          <div className={`font-mono font-bold text-xs ${localAiInfo.ollamaOnline ? 'text-emerald-400' : 'text-zinc-400'}`}>
            {localAiInfo.ollamaOnline ? `ONLINE (${localAiInfo.modelsCount} models)` : 'OFFLINE'}
          </div>
          <span className="text-[10px] text-zinc-500 font-mono">
            {localAiInfo.ollamaOnline ? `Ping ${localAiInfo.latencyMs}ms` : 'Start Ollama for local GGUF inference'}
          </span>
        </div>

        <div className="space-y-1 border-r border-[#202534] pr-4">
          <span className="text-zinc-400 font-mono text-[11px] flex items-center space-x-1">
            <Bot className="w-3.5 h-3.5 text-purple-400" />
            <span>ACTIVE MODEL</span>
          </span>
          <div className="font-mono font-bold text-cyan-300 text-xs truncate">{activeModel.name}</div>
          <span className="text-[10px] text-zinc-500 font-mono">
            {activeModel.provider} • {availableModels.length} ready models
          </span>
        </div>

        <div className="space-y-1">
          <span className="text-zinc-400 font-mono text-[11px] flex items-center space-x-1">
            <DollarSign className="w-3.5 h-3.5 text-amber-400" />
            <span>SESSION USAGE</span>
          </span>
          <div className="font-mono font-bold text-zinc-100 text-xs">
            {formatTokens(totalTokensSession)} tokens (${totalCostSession.toFixed(4)})
          </div>
          <span className="text-[10px] text-zinc-500 font-mono">{messages.length} chat messages</span>
        </div>
      </div>

      {/* Category Filter */}
      <div className="flex items-center space-x-2 overflow-x-auto pb-2 border-b border-[#1f2430]">
        {monitorsList.map(m => (
          <button
            key={m.id}
            onClick={() => setActiveMonitor(m.id)}
            className={`px-3 py-1.5 rounded-lg text-xs font-medium whitespace-nowrap flex items-center space-x-1.5 transition-colors ${
              activeMonitor === m.id
                ? 'bg-cyan-500/10 text-cyan-400 border border-cyan-500/30'
                : 'text-zinc-400 hover:text-zinc-200 hover:bg-zinc-800/40 border border-transparent'
            }`}
          >
            {m.icon}
            <span>{m.label}</span>
          </button>
        ))}
      </div>

      {/* Monitors Grid */}
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-5">
        {(activeMonitor === 'all' || activeMonitor === 'swarm') && (
          <div className="p-4 rounded-xl bg-[#11131a] border border-[#202534] space-y-3">
            <div className="flex items-center justify-between border-b border-[#202534] pb-2">
              <div className="flex items-center space-x-2">
                <Network className="w-4 h-4 text-cyan-400" />
                <h3 className="text-xs font-bold text-zinc-200 uppercase">Agent Swarm Status</h3>
              </div>
              <span className="text-[10px] font-mono px-2 py-0.5 rounded bg-emerald-950 text-emerald-400 border border-emerald-800/40">
                {activeAgents.length} Running
              </span>
            </div>
            <div className="grid grid-cols-2 gap-2 text-xs">
              <div className="p-2 rounded bg-zinc-900/60 border border-zinc-800">
                <span className="text-[10px] text-zinc-400">Registered Roles</span>
                <div className="text-base font-bold font-mono">{swarmLiveInfo.totalAgents}</div>
              </div>
              <div className="p-2 rounded bg-zinc-900/60 border border-zinc-800">
                <span className="text-[10px] text-zinc-400">Active File Locks</span>
                <div className="text-base font-bold font-mono text-cyan-400">{swarmLiveInfo.activeLocks}</div>
              </div>
            </div>
            <div className="text-[11px] text-zinc-400 font-mono">Topology: {swarmLiveInfo.topology}</div>
          </div>
        )}

        {(activeMonitor === 'all' || activeMonitor === 'providers') && (
          <div className="p-4 rounded-xl bg-[#11131a] border border-[#202534] space-y-3">
            <div className="flex items-center justify-between border-b border-[#202534] pb-2">
              <div className="flex items-center space-x-2">
                <Globe className="w-4 h-4 text-emerald-400" />
                <h3 className="text-xs font-bold text-zinc-200 uppercase">Ready Providers</h3>
              </div>
              <button
                onClick={() => setActiveNav('models')}
                className="text-[10px] font-mono text-cyan-400 hover:underline"
              >
                Configure
              </button>
            </div>
            <div className="space-y-1.5 text-xs">
              {configuredProviders.slice(0, 6).map(p => (
                <div key={p.id} className="flex items-center justify-between p-1.5 rounded bg-zinc-900/50 border border-zinc-800">
                  <span className="text-zinc-200 font-medium text-[11px]">{p.name}</span>
                  <span className="text-[10px] font-mono text-emerald-400">
                    {!p.requiresApiKey && !p.isLocal ? 'FREE ZERO-KEY' : p.isLocal ? 'LOCAL' : 'KEY READY'}
                  </span>
                </div>
              ))}
            </div>
          </div>
        )}

        {(activeMonitor === 'all' || activeMonitor === 'project') && (
          <div className="p-4 rounded-xl bg-[#11131a] border border-[#202534] space-y-3">
            <div className="flex items-center justify-between border-b border-[#202534] pb-2">
              <div className="flex items-center space-x-2">
                <FolderGit2 className="w-4 h-4 text-amber-400" />
                <h3 className="text-xs font-bold text-zinc-200 uppercase">Active Workspace</h3>
              </div>
              <span className="text-[10px] font-mono text-cyan-400 flex items-center space-x-1">
                <GitBranch className="w-3 h-3" />
                <span>{currentProject.gitBranch}</span>
              </span>
            </div>
            <div className="space-y-1.5 text-xs font-mono">
              <div className="text-zinc-200 font-semibold">{currentProject.name}</div>
              <div className="text-[11px] text-zinc-400 break-all">{currentProject.rootPath}</div>
              <div className="text-[11px] text-zinc-500">
                {currentProject.filesCount} files • {currentProject.uncommittedChanges} uncommitted changes
              </div>
            </div>
            <div className="pt-2 flex space-x-2">
              <button
                onClick={() => setActiveNav('terminal')}
                className="px-2.5 py-1 rounded bg-zinc-800 hover:bg-zinc-700 text-xs flex items-center space-x-1"
              >
                <Terminal className="w-3 h-3 text-cyan-400" />
                <span>Terminal</span>
              </button>
              <button
                onClick={() => setActiveNav('models')}
                className="px-2.5 py-1 rounded bg-zinc-800 hover:bg-zinc-700 text-xs flex items-center space-x-1"
              >
                <Activity className="w-3 h-3 text-emerald-400" />
                <span>Discovery</span>
              </button>
            </div>
          </div>
        )}
      </div>
    </div>
  )
}
