import React, { useCallback, useEffect, useState } from 'react'
import {
  CheckCircle2,
  Play,
  Power,
  Puzzle,
  RefreshCw,
  ShieldCheck
} from 'lucide-react'
import { useApp } from '../../context/AppContext'
import { DesktopBridge } from '../../services/desktopBridge'

interface PluginBackendRecord {
  id: string
  name: string
  version: string
  author: string
  category: string
  description: string
  is_enabled: boolean
  is_official: boolean
  capabilities: string[]
}

export const PluginsView: React.FC = () => {
  const { refreshEcosystem, currentProject } = useApp()
  const [plugins, setPlugins] = useState<PluginBackendRecord[]>([])
  const [runningId, setRunningId] = useState<string | null>(null)
  const [lastOutput, setLastOutput] = useState<{ pluginId: string; durationMs: number; output: any } | null>(null)

  const loadPlugins = useCallback(async () => {
    const res = await DesktopBridge.sidecarFetch('/api/plugins')
    if (res.ok) {
      const data = await res.json()
      setPlugins(Array.isArray(data.plugins) ? data.plugins : [])
    }
  }, [])

  useEffect(() => {
    void loadPlugins()
  }, [loadPlugins])

  const handleToggle = async (pluginId: string, nextEnabled: boolean) => {
    await DesktopBridge.sidecarFetch('/api/plugins/toggle', {
      method: 'POST',
      body: JSON.stringify({ plugin_id: pluginId, enabled: nextEnabled })
    })
    await Promise.all([loadPlugins(), refreshEcosystem()])
  }

  const handleRun = async (pluginId: string) => {
    setRunningId(pluginId)
    try {
      const res = await DesktopBridge.sidecarFetch('/api/plugins/run', {
        method: 'POST',
        body: JSON.stringify({ plugin_id: pluginId })
      })
      const data = await res.json()
      setLastOutput({
        pluginId,
        durationMs: Number(data.duration_ms || 0),
        output: data.output ?? data
      })
    } finally {
      setRunningId(null)
    }
  }

  return (
    <div className="flex-1 overflow-y-auto p-6 bg-canvas space-y-6">
      <div className="max-w-7xl mx-auto space-y-6">
        <div className="rounded-2xl border border-border-default bg-surface/80 p-5 shadow-panel flex flex-col lg:flex-row lg:items-center justify-between gap-4">
          <div className="flex items-center gap-3.5">
            <div className="w-11 h-11 rounded-xl bg-accent-emerald/15 border border-accent-emerald/30 flex items-center justify-center">
              <Puzzle className="w-5 h-5 text-accent-emerald" />
            </div>
            <div>
              <h1 className="text-lg font-bold text-text-primary">Executable Plugins & Skills Runtime</h1>
              <p className="text-xs text-text-secondary mt-0.5">
                Real Python plugins executing directly on <span className="font-mono text-accent-cyan">{currentProject.rootPath}</span> (state saved in <code className="text-accent-cyan">~/.omniforge/plugins.json</code>).
              </p>
            </div>
          </div>

          <button
            onClick={() => void loadPlugins()}
            className="px-3 py-1.5 rounded-lg bg-elevated hover:bg-hover border border-border-default text-xs text-text-primary flex items-center gap-1.5 self-start lg:self-auto"
          >
            <RefreshCw className="w-3.5 h-3.5 text-accent-cyan" />
            Reload Plugins ({plugins.length})
          </button>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
          {plugins.map(pl => (
            <div
              key={pl.id}
              className={`rounded-xl border p-4 flex flex-col justify-between space-y-4 card-interactive ${
                pl.is_enabled ? 'bg-surface/85 border-border-default' : 'bg-surface/40 border-border-subtle opacity-75'
              }`}
            >
              <div className="space-y-2">
                <div className="flex items-start justify-between gap-2">
                  <div>
                    <div className="text-xs font-bold text-text-primary flex items-center gap-1.5">
                      {pl.name}
                      {pl.is_official && <ShieldCheck className="w-3.5 h-3.5 text-accent-cyan shrink-0" />}
                    </div>
                    <div className="text-[10px] font-mono text-text-muted mt-0.5">
                      v{pl.version} • {pl.category}
                    </div>
                  </div>
                  <button
                    onClick={() => void handleToggle(pl.id, !pl.is_enabled)}
                    className={`px-2 py-1 rounded text-[10px] font-mono flex items-center gap-1 border ${
                      pl.is_enabled
                        ? 'bg-accent-emerald/15 border-accent-emerald/30 text-accent-emerald'
                        : 'bg-elevated border-border-subtle text-text-muted'
                    }`}
                  >
                    <Power className="w-3 h-3" />
                    {pl.is_enabled ? 'Enabled' : 'Disabled'}
                  </button>
                </div>

                <p className="text-xs text-text-secondary leading-relaxed">{pl.description}</p>

                <div className="flex flex-wrap gap-1 pt-1">
                  {pl.capabilities.map(cap => (
                    <span
                      key={cap}
                      className="text-[10px] font-mono px-1.5 py-0.5 rounded bg-elevated border border-border-subtle text-text-muted"
                    >
                      {cap}
                    </span>
                  ))}
                </div>
              </div>

              <button
                onClick={() => void handleRun(pl.id)}
                disabled={!pl.is_enabled || runningId === pl.id}
                className="w-full py-2 rounded-lg bg-accent-cyan/15 hover:bg-accent-cyan/25 border border-accent-cyan/30 text-accent-cyan text-xs font-semibold flex items-center justify-center gap-1.5 transition-colors disabled:opacity-40"
              >
                <Play className="w-3.5 h-3.5" />
                {runningId === pl.id ? 'Executing...' : 'Execute on Active Workspace'}
              </button>
            </div>
          ))}
        </div>

        {lastOutput && (
          <div className="rounded-xl border border-border-default bg-surface/80 p-5 space-y-3 animate-view-enter">
            <div className="flex items-center justify-between text-xs">
              <span className="font-semibold text-text-primary flex items-center gap-2">
                <CheckCircle2 className="w-4 h-4 text-accent-emerald" />
                Plugin Output: <code className="text-accent-cyan">{lastOutput.pluginId}</code>
              </span>
              <span className="font-mono text-text-muted">{lastOutput.durationMs} ms</span>
            </div>
            <pre className="rounded-lg bg-[#090a0d] border border-border-subtle p-4 text-xs font-mono text-text-secondary overflow-x-auto max-h-96">
              {JSON.stringify(lastOutput.output, null, 2)}
            </pre>
          </div>
        )}
      </div>
    </div>
  )
}
