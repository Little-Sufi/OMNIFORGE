import React, { useCallback, useEffect, useState } from 'react'
import {
  Activity,
  Bot,
  CheckCircle2,
  Clock,
  Copy,
  Layers,
  Lock,
  Network,
  Play,
  RefreshCw,
  ShieldCheck,
  Sparkles,
  Terminal,
  XCircle
} from 'lucide-react'
import { useApp } from '../../context/AppContext'
import { DesktopBridge } from '../../services/desktopBridge'

interface SwarmStatusAgent {
  id: string
  role: string
  status: string
  current_task: string
  tools: string[]
  tokens_used: number
  tasks_completed: number
}

interface SwarmWorkerResult {
  role: string
  title: string
  status: string
  output: string
  duration_ms: number
  tokens: number
}

interface SwarmRunResponse {
  success: boolean
  goal: string
  topology: string
  model: string
  duration_ms: number
  workers: SwarmWorkerResult[]
  synthesis: string
}

export const AgentSwarmView: React.FC = () => {
  const { activeModel, currentProject } = useApp()

  const [topology, setTopology] = useState<'parallel' | 'hierarchical' | 'competitive'>('parallel')
  const [goal, setGoal] = useState(
    'Inspect the active workspace files, identify security risks or bugs, and summarize exact architectural findings.'
  )
  const [isRunning, setIsRunning] = useState(false)
  const [swarmStatus, setSwarmStatus] = useState<{
    topology: string
    total_agents: number
    agents: SwarmStatusAgent[]
    active_locks: Array<{ file_path: string; agent_id: string; mode: string }>
  }>({
    topology: 'parallel',
    total_agents: 0,
    agents: [],
    active_locks: []
  })
  const [runResult, setRunResult] = useState<SwarmRunResponse | null>(null)
  const [runError, setRunError] = useState<string | null>(null)
  const [copied, setCopied] = useState(false)

  const refreshStatus = useCallback(async () => {
    try {
      const res = await DesktopBridge.sidecarFetch('/api/swarm/status')
      if (res.ok) {
        const data = await res.json()
        setSwarmStatus({
          topology: data.topology || 'parallel',
          total_agents: Number(data.total_agents || 0),
          agents: Array.isArray(data.agents) ? data.agents : [],
          active_locks: Array.isArray(data.active_locks) ? data.active_locks : []
        })
      }
    } catch {
      // ignore if offline
    }
  }, [])

  useEffect(() => {
    void refreshStatus()
  }, [refreshStatus])

  const handleLaunchSwarm = async (e?: React.FormEvent) => {
    if (e) e.preventDefault()
    if (!goal.trim() || isRunning) return
    setIsRunning(true)
    setRunError(null)
    try {
      const modelSpec = activeModel.id.includes('/')
        ? activeModel.id
        : activeModel.isLocal
          ? `ollama/${activeModel.name}`
          : activeModel.name
      const res = await DesktopBridge.sidecarFetch('/api/swarm/run', {
        method: 'POST',
        body: JSON.stringify({ goal: goal.trim(), topology, model: modelSpec })
      })
      const data = await res.json()
      if (!res.ok) {
        throw new Error(data.error || data.detail || `HTTP ${res.status}`)
      }
      setRunResult(data)
      await refreshStatus()
    } catch (err: any) {
      setRunError(err?.message || 'Swarm execution failed.')
    } finally {
      setIsRunning(false)
    }
  }

  const copySynthesis = () => {
    if (!runResult?.synthesis) return
    void navigator.clipboard.writeText(runResult.synthesis)
    setCopied(true)
    setTimeout(() => setCopied(false), 2000)
  }

  const QUICK_MISSIONS = [
    'Analyze every file in the current folder, explain their exact code purpose, and detect any hidden risks.',
    'Perform a security & permission audit across manifests, scripts, and configs without guessing.',
    'Review codebase structure, suggest top 3 refactors, and list exact files to improve.'
  ]

  return (
    <div className="flex-1 overflow-y-auto p-6 bg-canvas space-y-6">
      <div className="max-w-7xl mx-auto space-y-6">
        {/* Header */}
        <div className="rounded-2xl border border-border-default bg-surface/80 p-5 shadow-panel flex flex-col lg:flex-row lg:items-center justify-between gap-4">
          <div className="flex items-center gap-3.5">
            <div className="w-11 h-11 rounded-xl bg-accent-indigo/15 border border-accent-indigo/30 flex items-center justify-center">
              <Network className="w-5 h-5 text-accent-indigo" />
            </div>
            <div>
              <h1 className="text-lg font-bold text-text-primary flex items-center gap-2">
                Multi-Agent Swarm Orchestrator
                <span className="text-[11px] font-mono px-2 py-0.5 rounded bg-accent-cyan/15 text-accent-cyan border border-accent-cyan/30">
                  {activeModel.name}
                </span>
              </h1>
              <p className="text-xs text-text-secondary mt-0.5">
                Workspace: <span className="font-mono text-text-primary">{currentProject.rootPath}</span> • Concurrent specialist workers grounded strictly on real files read from disk.
              </p>
            </div>
          </div>

          <button
            onClick={() => void refreshStatus()}
            className="px-3 py-1.5 rounded-lg bg-elevated hover:bg-hover border border-border-default text-xs text-text-primary flex items-center gap-1.5 self-start lg:self-auto"
          >
            <RefreshCw className="w-3.5 h-3.5 text-accent-cyan" />
            Sync Status ({swarmStatus.total_agents} Orchestrator Roles)
          </button>
        </div>

        {/* Mission Launcher */}
        <form onSubmit={handleLaunchSwarm} className="rounded-xl border border-border-default bg-surface/80 p-5 space-y-4">
          <div className="flex flex-col md:flex-row md:items-center justify-between gap-3">
            <span className="text-xs font-semibold uppercase tracking-wider text-text-muted flex items-center gap-1.5">
              <Sparkles className="w-3.5 h-3.5 text-accent-cyan" />
              Dispatch Parallel Specialist Swarm (Architect + Security Auditor + Implementation QA)
            </span>

            <div className="flex items-center gap-1.5 bg-elevated p-1 rounded-lg border border-border-subtle">
              {(['parallel', 'hierarchical', 'competitive'] as const).map(t => (
                <button
                  key={t}
                  type="button"
                  onClick={() => setTopology(t)}
                  className={`px-2.5 py-1 rounded text-[11px] font-mono capitalize transition-colors ${
                    topology === t
                      ? 'bg-accent-cyan/20 text-accent-cyan border border-accent-cyan/40'
                      : 'text-text-secondary hover:text-text-primary'
                  }`}
                >
                  {t}
                </button>
              ))}
            </div>
          </div>

          <textarea
            value={goal}
            onChange={e => setGoal(e.target.value)}
            rows={3}
            placeholder="Describe the engineering, analysis, or security objective for the multi-agent swarm..."
            className="w-full rounded-xl bg-elevated border border-border-default focus:border-accent-cyan/60 focus:outline-none p-3 text-xs text-text-primary font-sans resize-none"
          />

          <div className="flex flex-wrap items-center justify-between gap-3">
            <div className="flex flex-wrap gap-1.5">
              {QUICK_MISSIONS.map((preset, idx) => (
                <button
                  key={idx}
                  type="button"
                  onClick={() => setGoal(preset)}
                  className="text-[11px] px-2.5 py-1 rounded-lg bg-elevated hover:bg-hover border border-border-subtle text-text-secondary hover:text-text-primary transition-colors"
                >
                  Preset {idx + 1}
                </button>
              ))}
            </div>

            <button
              type="submit"
              disabled={isRunning || !goal.trim()}
              className="px-4 py-2 rounded-lg bg-accent-cyan/20 hover:bg-accent-cyan/30 border border-accent-cyan/40 text-accent-cyan text-xs font-semibold flex items-center gap-2 transition-all disabled:opacity-50 shadow-glow-cyan"
            >
              {isRunning ? (
                <>
                  <RefreshCw className="w-3.5 h-3.5 animate-spin" />
                  Executing 3 Parallel Workers...
                </>
              ) : (
                <>
                  <Play className="w-3.5 h-3.5" />
                  Launch Real Swarm
                </>
              )}
            </button>
          </div>
        </form>

        {runError && (
          <div className="rounded-xl border border-rose-500/40 bg-rose-950/30 p-4 text-xs text-rose-200 flex items-center gap-2">
            <XCircle className="w-4 h-4 text-rose-400 shrink-0" />
            <span>{runError}</span>
          </div>
        )}

        {/* Real Swarm Output */}
        {runResult && (
          <div className="space-y-4 animate-view-enter">
            <div className="flex flex-wrap items-center justify-between gap-3 px-1">
              <div className="flex items-center gap-3 text-xs">
                <span className="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full bg-accent-emerald/15 text-accent-emerald border border-accent-emerald/30 font-medium">
                  <CheckCircle2 className="w-3.5 h-3.5" />
                  Completed ({runResult.duration_ms} ms)
                </span>
                <span className="font-mono text-text-secondary">
                  Topology: <strong className="text-text-primary">{runResult.topology}</strong>
                </span>
                <span className="font-mono text-text-secondary">
                  Model: <strong className="text-accent-cyan">{runResult.model}</strong>
                </span>
              </div>
              <button
                onClick={copySynthesis}
                className="px-3 py-1 rounded-lg bg-elevated hover:bg-hover border border-border-default text-xs text-text-primary flex items-center gap-1.5"
              >
                <Copy className="w-3.5 h-3.5 text-accent-cyan" />
                {copied ? 'Copied Markdown' : 'Copy Full Synthesis'}
              </button>
            </div>

            <div className="grid grid-cols-1 lg:grid-cols-3 gap-4">
              {runResult.workers.map(worker => (
                <div
                  key={worker.role}
                  className="rounded-xl border border-border-default bg-surface/80 p-4 flex flex-col space-y-3 card-interactive"
                >
                  <div className="flex items-center justify-between border-b border-border-subtle pb-2.5">
                    <div className="flex items-center gap-2">
                      <Bot className="w-4 h-4 text-accent-cyan" />
                      <span className="text-xs font-semibold text-text-primary">{worker.title}</span>
                    </div>
                    <span
                      className={`text-[10px] font-mono px-2 py-0.5 rounded ${
                        worker.status === 'completed'
                          ? 'bg-accent-emerald/15 text-accent-emerald'
                          : 'bg-rose-500/20 text-rose-300'
                      }`}
                    >
                      {worker.status}
                    </span>
                  </div>
                  <div className="flex items-center justify-between text-[10px] font-mono text-text-muted">
                    <span className="flex items-center gap-1">
                      <Clock className="w-3 h-3" /> {worker.duration_ms} ms
                    </span>
                    <span>{worker.tokens} tokens</span>
                  </div>
                  <pre className="text-xs text-text-secondary whitespace-pre-wrap font-sans leading-relaxed max-h-80 overflow-y-auto pr-1">
                    {worker.output}
                  </pre>
                </div>
              ))}
            </div>
          </div>
        )}

        {/* Registered Orchestrator Engine State */}
        <div className="rounded-xl border border-border-default bg-surface/80 p-5 space-y-4">
          <div className="flex items-center justify-between">
            <span className="text-xs font-semibold text-text-primary flex items-center gap-2">
              <Layers className="w-4 h-4 text-accent-indigo" />
              Active Backend Orchestrator Pool ({swarmStatus.agents.length})
            </span>
            <span className="text-[11px] font-mono text-text-muted flex items-center gap-1.5">
              <Lock className="w-3 h-3 text-accent-amber" />
              {swarmStatus.active_locks.length} active file locks
            </span>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-3">
            {swarmStatus.agents.map(a => (
              <div
                key={a.id}
                className="p-3 rounded-lg bg-elevated/55 border border-border-subtle space-y-1.5"
              >
                <div className="flex items-center justify-between">
                  <span className="text-xs font-semibold text-text-primary capitalize">
                    {a.role.replace(/_/g, ' ')}
                  </span>
                  <span className="text-[10px] font-mono px-1.5 py-0.5 rounded bg-surface text-accent-cyan">
                    {a.status}
                  </span>
                </div>
                <div className="text-[11px] text-text-muted truncate">{a.current_task}</div>
                <div className="flex items-center justify-between text-[10px] font-mono text-text-muted pt-1">
                  <span>Tools: {a.tools.length}</span>
                  <span>Done: {a.tasks_completed}</span>
                </div>
              </div>
            ))}
          </div>
        </div>
      </div>
    </div>
  )
}
