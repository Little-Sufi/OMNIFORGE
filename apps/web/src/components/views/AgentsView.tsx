import React, { useEffect, useState } from 'react'
import { Bot, CheckCircle2, Cpu, Play, RefreshCw, Send, ShieldCheck, Terminal, Wrench } from 'lucide-react'
import { useApp } from '../../context/AppContext'
import { DesktopBridge } from '../../services/desktopBridge'

interface LiveOrchestratorAgent {
  id: string
  role: string
  status: string
  current_task: string
  tools: string[]
  tokens_used: number
  tasks_completed: number
}

export const AgentsView: React.FC = () => {
  const { agents, activeModel, sendMessage, setActiveNav } = useApp()
  const [liveAgents, setLiveAgents] = useState<LiveOrchestratorAgent[]>([])
  const [topology, setTopology] = useState<string>('hierarchical')
  const [loading, setLoading] = useState(false)
  const [taskGoal, setTaskGoal] = useState('')
  const [dispatching, setDispatching] = useState<string | null>(null)
  const [lastResult, setLastResult] = useState<string | null>(null)

  const refreshAgents = async () => {
    setLoading(true)
    try {
      const res = await DesktopBridge.sidecarFetch('/api/swarm/status')
      if (res.ok) {
        const data = await res.json()
        setTopology(data.topology || 'hierarchical')
        if (Array.isArray(data.agents)) {
          setLiveAgents(data.agents)
        }
      }
    } catch {
      // ignore if sidecar disconnected
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    void refreshAgents()
  }, [])

  const handleDispatchToChat = async (agentName: string, prompt: string) => {
    setActiveNav('workspace')
    await sendMessage(`[Role: ${agentName}] ${prompt}`)
  }

  const handleRunLiveRole = async (roleLabel: string) => {
    const goal = taskGoal.trim() || `Perform a grounded repository inspection of the current workspace as ${roleLabel}.`
    setDispatching(roleLabel)
    setLastResult(null)
    try {
      const res = await DesktopBridge.sidecarFetch('/api/swarm/run', {
        method: 'POST',
        body: JSON.stringify({ goal: `[Focus: ${roleLabel}] ${goal}`, topology: 'hierarchical', model: activeModel.id })
      })
      const data = await res.json()
      setLastResult(data.synthesis || data.error || 'Agent cycle complete.')
      await refreshAgents()
    } catch (err: any) {
      setLastResult(err?.message || 'Execution failed.')
    } finally {
      setDispatching(null)
    }
  }

  const roleCatalog = [
    {
      name: 'CodingAgent',
      role: 'Cline-Style Workspace Engineer',
      description: 'Performs multi-file edits, grounded inspections, builds, and AST/patch refactors in unrestricted or supervised mode.',
      tools: ['list_files', 'read_file', 'write_file', 'replace_in_file', 'search_files', 'run_command'],
      promptHint: 'Inspect this workspace directory structure and key files without guessing.'
    },
    {
      name: 'PlannerAgent',
      role: 'Architecture & Task Decomposer',
      description: 'Decomposes multi-step engineering goals into dependency-ordered plans mapped directly to real files.',
      tools: ['list_files', 'read_file', 'search_files'],
      promptHint: 'Analyze the architecture of this workspace and propose a concrete improvement plan.'
    },
    {
      name: 'DebugAgent',
      role: 'Test & Build Verifier',
      description: 'Runs compilers, test suites, git diff inspection, and regression diagnostics over real workspace errors.',
      tools: ['run_command', 'read_file', 'git_status'],
      promptHint: 'Run project verification commands and summarize any failing checks or warnings.'
    },
    {
      name: 'SecurityAgent',
      role: 'CyberSec & VPN Ops Auditor',
      description: 'Executes SAST secret scanning, TLS/HTTP header audits, unprivileged port scans, and VPN interface probing.',
      tools: ['security_scan', 'vpn_status', 'network_scan'],
      promptHint: 'Run a security & secret hygiene audit on this workspace.'
    }
  ]

  return (
    <div className="flex-1 h-full overflow-y-auto p-6 bg-[#090a0d] space-y-6 text-zinc-200">
      <div className="flex flex-wrap items-center justify-between gap-3 border-b border-[#1f2430] pb-4">
        <div>
          <h1 className="text-xl font-bold text-zinc-100 flex items-center space-x-2">
            <Bot className="w-5 h-5 text-cyan-400" />
            <span>Agent Archetypes & Live Roster</span>
            <span className="text-[10px] px-2 py-0.5 rounded bg-cyan-950 text-cyan-300 border border-cyan-800 font-mono uppercase">
              {topology}
            </span>
          </h1>
          <p className="text-xs text-zinc-400 mt-1">
            Bound directly to active model <span className="text-cyan-300 font-mono">{activeModel.id}</span> and live CentralizedOrchestrator runtime.
          </p>
        </div>

        <button
          onClick={() => void refreshAgents()}
          disabled={loading}
          className="px-3 py-1.5 rounded-lg bg-zinc-900 hover:bg-zinc-800 border border-zinc-700 text-zinc-200 text-xs font-mono flex items-center space-x-1.5"
        >
          <RefreshCw className={`w-3.5 h-3.5 ${loading ? 'animate-spin text-cyan-400' : ''}`} />
          <span>Sync Orchestrator</span>
        </button>
      </div>

      {/* Live Quick Dispatch */}
      <div className="p-4 rounded-xl bg-[#0e1015] border border-[#1f2430] space-y-3">
        <div className="text-xs font-mono text-zinc-400">CUSTOM AGENT GOAL (DISPATCHED TO ACTIVE MODEL: {activeModel.name})</div>
        <div className="flex flex-col sm:flex-row gap-2">
          <input
            type="text"
            value={taskGoal}
            onChange={e => setTaskGoal(e.target.value)}
            placeholder="e.g., Inspect current workspace files, check dependencies, and report verified architecture..."
            className="flex-1 px-3 py-2 rounded-lg bg-zinc-900 border border-zinc-800 text-xs text-zinc-200 outline-none focus:border-cyan-500 font-mono"
          />
          <button
            onClick={() => void handleRunLiveRole('Orchestrator')}
            disabled={dispatching !== null}
            className="px-4 py-2 rounded-lg bg-cyan-500 hover:bg-cyan-400 text-black font-semibold text-xs flex items-center justify-center space-x-1.5 disabled:opacity-50"
          >
            <Play className="w-3.5 h-3.5" />
            <span>{dispatching ? `Running ${dispatching}...` : 'Execute Orchestrator'}</span>
          </button>
        </div>
        {lastResult && (
          <pre className="p-3 rounded-lg bg-black/50 border border-zinc-800 text-[11px] font-mono text-zinc-300 whitespace-pre-wrap max-h-60 overflow-y-auto">
            {lastResult}
          </pre>
        )}
      </div>

      {/* Role Cards */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
        {roleCatalog.map(agent => {
          const uiAgent = agents.find(a => a.agentName === agent.name)
          return (
            <div key={agent.name} className="p-4 rounded-xl bg-[#0e1015] border border-[#1f2430] hover:border-zinc-700 space-y-3">
              <div className="flex items-center justify-between">
                <div className="flex items-center space-x-2">
                  <Cpu className="w-4 h-4 text-cyan-400" />
                  <span className="font-bold text-sm text-zinc-100 font-mono">{agent.name}</span>
                  <span className="text-[10px] text-zinc-400 font-mono">· {agent.role}</span>
                </div>
                <span className="text-[10px] px-2 py-0.5 rounded bg-emerald-950 text-emerald-300 border border-emerald-800 font-mono uppercase">
                  {uiAgent?.status || 'ready'}
                </span>
              </div>

              <p className="text-xs text-zinc-400 leading-relaxed">{agent.description}</p>

              <div className="flex flex-wrap gap-1.5">
                {agent.tools.map(t => (
                  <span key={t} className="px-2 py-0.5 rounded bg-zinc-900 border border-zinc-800 text-[10px] font-mono text-cyan-300 flex items-center space-x-1">
                    <Wrench className="w-2.5 h-2.5" />
                    <span>{t}</span>
                  </span>
                ))}
              </div>

              <div className="pt-2 border-t border-zinc-800/80 flex items-center justify-between gap-2">
                <span className="text-[10px] font-mono text-zinc-500 truncate">
                  Active Model: {activeModel.id}
                </span>
                <div className="flex items-center space-x-2 shrink-0">
                  <button
                    onClick={() => void handleRunLiveRole(agent.name)}
                    disabled={dispatching !== null}
                    className="px-2.5 py-1 rounded bg-zinc-800 hover:bg-zinc-700 text-zinc-200 text-[11px] font-mono flex items-center space-x-1"
                  >
                    <Play className="w-3 h-3 text-emerald-400" />
                    <span>Run Role</span>
                  </button>
                  <button
                    onClick={() => void handleDispatchToChat(agent.name, taskGoal.trim() || agent.promptHint)}
                    className="px-2.5 py-1 rounded bg-cyan-950 hover:bg-cyan-900 border border-cyan-700/60 text-cyan-300 text-[11px] font-mono flex items-center space-x-1"
                  >
                    <Send className="w-3 h-3" />
                    <span>Open in Chat</span>
                  </button>
                </div>
              </div>
            </div>
          )
        })}
      </div>

      {/* Live Backend Orchestrator Workers */}
      {liveAgents.length > 0 && (
        <div className="space-y-2">
          <div className="text-xs font-mono text-zinc-400 flex items-center space-x-2">
            <Terminal className="w-3.5 h-3.5 text-emerald-400" />
            <span>LIVE ORCHESTRATOR WORKER POOL ({liveAgents.length})</span>
          </div>
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-3">
            {liveAgents.map(la => (
              <div key={la.id} className="p-3 rounded-lg bg-[#0e1015] border border-[#1f2430] text-xs space-y-1.5 font-mono">
                <div className="flex items-center justify-between">
                  <span className="text-zinc-100 font-semibold">{la.id}</span>
                  <span className="text-[10px] px-1.5 py-0.5 rounded bg-zinc-900 border border-zinc-700 text-cyan-300 uppercase">
                    {la.status}
                  </span>
                </div>
                <div className="text-[11px] text-zinc-400">{la.role}</div>
                <div className="text-[10px] text-zinc-500 truncate">{la.current_task}</div>
                <div className="flex items-center justify-between text-[10px] text-emerald-400 pt-1 border-t border-zinc-800/80">
                  <span className="flex items-center space-x-1">
                    <ShieldCheck className="w-3 h-3" />
                    <span>Tasks: {la.tasks_completed}</span>
                  </span>
                  <span className="flex items-center space-x-1">
                    <CheckCircle2 className="w-3 h-3" />
                    <span>{la.tokens_used} tok</span>
                  </span>
                </div>
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  )
}
