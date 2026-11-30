import React, { useEffect, useState } from 'react'
import { Activity, BarChart3, Cpu, HardDrive, Key, RefreshCw } from 'lucide-react'
import { useApp } from '../../context/AppContext'
import { DesktopBridge } from '../../services/desktopBridge'
import { formatTokens } from '../../lib/utils'

export const AnalyticsView: React.FC = () => {
  const { totalTokensSession, totalCostSession, messages, activeModel, availableModels } = useApp()
  const [liveStats, setLiveStats] = useState<any>(null)
  const [loading, setLoading] = useState(false)

  const toolInvocationsCount = messages.reduce((acc, m) => acc + (m.tools?.length || 0), 0)

  const refreshAnalytics = async () => {
    setLoading(true)
    try {
      const res = await DesktopBridge.sidecarFetch('/api/analytics')
      if (res.ok) {
        setLiveStats(await res.json())
      }
    } catch {
      // ignore if disconnected
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    void refreshAnalytics()
  }, [])

  const hw = liveStats?.telemetry?.hardware
  const httpStats = liveStats?.telemetry?.http

  return (
    <div className="flex-1 h-full overflow-y-auto p-6 bg-[#090a0d] space-y-6 text-zinc-200">
      <div className="flex items-center justify-between border-b border-[#1f2430] pb-4">
        <div>
          <h1 className="text-xl font-bold text-zinc-100 flex items-center space-x-2">
            <BarChart3 className="w-5 h-5 text-cyan-400" />
            <span>Session Token, Cost & System Analytics</span>
          </h1>
          <p className="text-xs text-zinc-400 mt-1">
            Real session usage, Vault keys, swarm tokens, and live hardware/HTTP telemetry from sidecar/FastAPI.
          </p>
        </div>

        <button
          onClick={() => void refreshAnalytics()}
          disabled={loading}
          className="px-3 py-1.5 rounded-lg bg-zinc-900 hover:bg-zinc-800 border border-zinc-700 text-xs font-mono flex items-center space-x-1.5"
        >
          <RefreshCw className={`w-3.5 h-3.5 ${loading ? 'animate-spin text-cyan-400' : ''}`} />
          <span>Refresh Telemetry</span>
        </button>
      </div>

      {/* Session KPIs */}
      <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
        <div className="p-4 rounded-xl bg-[#0e1015] border border-[#1f2430] space-y-1 font-mono">
          <span className="text-zinc-500 text-xs">SESSION TOKENS</span>
          <div className="text-2xl font-bold text-zinc-100">{formatTokens(totalTokensSession)}</div>
          <span className="text-[11px] text-zinc-400">{messages.length} conversation turns</span>
        </div>

        <div className="p-4 rounded-xl bg-[#0e1015] border border-[#1f2430] space-y-1 font-mono">
          <span className="text-zinc-500 text-xs">ESTIMATED SPEND</span>
          <div className="text-2xl font-bold text-amber-400">${totalCostSession.toFixed(4)}</div>
          <span className="text-[11px] text-emerald-400">
            {activeModel.isLocal || activeModel.costPer1k === 0 ? 'Free model active' : `${activeModel.provider} metered`}
          </span>
        </div>

        <div className="p-4 rounded-xl bg-[#0e1015] border border-[#1f2430] space-y-1 font-mono">
          <span className="text-zinc-500 text-xs">PROVIDERS READY</span>
          <div className="text-2xl font-bold text-cyan-400">{liveStats?.providers_ready ?? availableModels.length}</div>
          <span className="text-[11px] text-zinc-400 flex items-center space-x-1">
            <Key className="w-3 h-3 text-amber-400" />
            <span>{liveStats?.vault_keys ?? 0} keys in Vault</span>
          </span>
        </div>

        <div className="p-4 rounded-xl bg-[#0e1015] border border-[#1f2430] space-y-1 font-mono">
          <span className="text-zinc-500 text-xs">TOOL & SWARM OPS</span>
          <div className="text-2xl font-bold text-emerald-400">{toolInvocationsCount + (liveStats?.swarm_tasks_completed ?? 0)}</div>
          <span className="text-[11px] text-zinc-400">{liveStats?.memory_entries ?? 0} memory entries persisted</span>
        </div>
      </div>

      {/* Live Host & HTTP Metrics */}
      {hw && (
        <div className="grid grid-cols-1 md:grid-cols-3 gap-4 font-mono text-xs">
          <div className="p-4 rounded-xl bg-[#0e1015] border border-[#1f2430] space-y-2">
            <div className="flex items-center space-x-2 text-zinc-300 font-semibold">
              <Cpu className="w-4 h-4 text-cyan-400" />
              <span>COMPUTE & RAM</span>
            </div>
            <div>CPU Load: <span className="text-cyan-300">{hw.cpu_percent}%</span> ({hw.cpu_cores_logical} threads)</div>
            <div>RAM Usage: <span className="text-emerald-300">{hw.ram_used_gb} / {hw.ram_total_gb} GB</span> ({hw.ram_percent}%)</div>
            {hw.gpu && <div>GPU: <span className="text-purple-300">{typeof hw.gpu === 'string' ? hw.gpu : JSON.stringify(hw.gpu)}</span></div>}
          </div>

          <div className="p-4 rounded-xl bg-[#0e1015] border border-[#1f2430] space-y-2">
            <div className="flex items-center space-x-2 text-zinc-300 font-semibold">
              <HardDrive className="w-4 h-4 text-emerald-400" />
              <span>STORAGE & WORKSPACE</span>
            </div>
            <div>Disk Used: <span className="text-amber-300">{hw.disk_used_gb} / {hw.disk_total_gb} GB</span> ({hw.disk_percent}%)</div>
            <div>Workspace Files: <span className="text-cyan-300">{liveStats?.telemetry?.workspace_stats?.total_files ?? 0}</span></div>
            <div>Workspace Size: <span className="text-zinc-300">{liveStats?.telemetry?.workspace_stats?.total_size_mb ?? 0} MB</span></div>
          </div>

          <div className="p-4 rounded-xl bg-[#0e1015] border border-[#1f2430] space-y-2">
            <div className="flex items-center space-x-2 text-zinc-300 font-semibold">
              <Activity className="w-4 h-4 text-purple-400" />
              <span>SIDECAR HTTP ENGINE</span>
            </div>
            <div>Requests Served: <span className="text-zinc-100">{httpStats?.requests_total ?? 0}</span></div>
            <div>Avg Latency: <span className="text-emerald-300">{httpStats?.avg_latency_ms ?? 0} ms</span></div>
            <div>Uptime: <span className="text-cyan-300">{liveStats?.telemetry?.uptime_seconds ?? 0} s</span></div>
          </div>
        </div>
      )}
    </div>
  )
}
