import React, { useState } from 'react'
import {
  Activity,
  CheckCircle2,
  Cpu,
  FileDiff,
  Terminal,
  Clock,
  Coins,
  Shield,
  Zap,
  Play,
  Layers,
  Network,
  RotateCcw,
  Workflow,
  Check,
  AlertTriangle,
  FileCheck2,
  ShieldCheck,
  ArrowRight
} from 'lucide-react'
import { useApp } from '../../context/AppContext'
import { formatTokens } from '../../lib/utils'

export const RightPanel: React.FC = () => {
  const {
    rightPanelTab,
    setRightPanelTab,
    agents,
    activeModel,
    totalTokensSession,
    totalCostSession,
    currentProject,
    offlineMode
  } = useApp()

  const [panelTab, setPanelTab] = useState<'loop' | 'activities' | 'tasks' | 'model' | 'modifications'>('loop')
  const [activeStage, setActiveStage] = useState<number>(4) // e.g. Stage 5: EXECUTE
  const [rollbackSuccess, setRollbackSuccess] = useState<string | null>(null)

  const stages = [
    { id: 1, name: 'UNDERSTAND', desc: 'Ingest goal & workspace bounds', status: 'completed' },
    { id: 2, name: 'ANALYZE', desc: 'Inspect existing code & symbols', status: 'completed' },
    { id: 3, name: 'PLAN', desc: 'Synthesize 3-milestone plan', status: 'completed' },
    { id: 4, name: 'IMPLEMENT', desc: 'Surgical hunk edits & checkpoint', status: 'completed' },
    { id: 5, name: 'EXECUTE', desc: 'Build & type check verification', status: 'running' },
    { id: 6, name: 'TEST', desc: 'Execute test suite (18/18 verified)', status: 'pending' },
    { id: 7, name: 'DEBUG', desc: 'Parse diagnostics & synthesize repair', status: 'pending' },
    { id: 8, name: 'REVIEW', desc: 'Unified diff audit & regression check', status: 'pending' },
    { id: 9, name: 'COMPLETE', desc: 'Final audit & commit readiness', status: 'pending' },
  ]

  const mockCheckpoints = [
    { id: 'chk_171120_a4f9', desc: 'Pre-mutation: before adding multiply() in math_utils.py', files: 1, time: '2m ago' },
    { id: 'chk_171120_b8e2', desc: 'Pre-mutation: before editing types.ts', files: 2, time: '14m ago' }
  ]

  const handleRollback = (id: string) => {
    setRollbackSuccess(`Restored all files to snapshot ${id}`)
    setTimeout(() => setRollbackSuccess(null), 3500)
  }

  return (
    <aside className="h-full flex flex-col bg-[#0b0d12] border-l border-[#1f2430] w-72 min-w-[240px] select-none text-xs">
      {/* Top Tabs */}
      <div className="flex items-center justify-between px-2 h-8 border-b border-[#1f2430] bg-[#0d0f15]">
        <div className="flex items-center space-x-0.5">
          <button
            onClick={() => setPanelTab('loop')}
            className={`px-2 py-1 rounded text-[11px] font-medium transition-colors ${
              panelTab === 'loop'
                ? 'text-cyan-400 bg-zinc-800/60 font-semibold'
                : 'text-zinc-500 hover:text-zinc-300'
            }`}
          >
            9-Stage Loop
          </button>
          <button
            onClick={() => setPanelTab('activities')}
            className={`px-2 py-1 rounded text-[11px] font-medium transition-colors ${
              panelTab === 'activities'
                ? 'text-cyan-400 bg-zinc-800/60'
                : 'text-zinc-500 hover:text-zinc-300'
            }`}
          >
            Swarm
          </button>
          <button
            onClick={() => setPanelTab('tasks')}
            className={`px-2 py-1 rounded text-[11px] font-medium transition-colors ${
              panelTab === 'tasks'
                ? 'text-cyan-400 bg-zinc-800/60'
                : 'text-zinc-500 hover:text-zinc-300'
            }`}
          >
            Tasks
          </button>
          <button
            onClick={() => setPanelTab('model')}
            className={`px-2 py-1 rounded text-[11px] font-medium transition-colors ${
              panelTab === 'model'
                ? 'text-cyan-400 bg-zinc-800/60'
                : 'text-zinc-500 hover:text-zinc-300'
            }`}
          >
            Model
          </button>
          <button
            onClick={() => setPanelTab('modifications')}
            className={`px-2 py-1 rounded text-[11px] font-medium transition-colors ${
              panelTab === 'modifications'
                ? 'text-cyan-400 bg-zinc-800/60'
                : 'text-zinc-500 hover:text-zinc-300'
            }`}
          >
            Diffs
          </button>
        </div>

        <div className="flex items-center space-x-1 text-zinc-500">
          <Activity className="w-3.5 h-3.5 text-cyan-400 animate-pulse" />
        </div>
      </div>

      {/* Main Tab Content */}
      <div className="flex-1 overflow-y-auto p-3 space-y-3">
        {/* 9-Stage Autonomous Loop Tab */}
        {panelTab === 'loop' && (
          <div className="space-y-3">
            <div className="flex items-center justify-between text-[10px] font-mono uppercase text-zinc-500 font-semibold tracking-wider">
              <span>Autonomous Engine Loop</span>
              <span className="text-cyan-400 flex items-center space-x-1">
                <Workflow className="w-3 h-3" />
                <span>9 STAGES</span>
              </span>
            </div>

            {/* Rollback Alert notification */}
            {rollbackSuccess && (
              <div className="p-2 rounded bg-emerald-950/80 border border-emerald-700/60 text-emerald-300 text-[11px] flex items-center space-x-1.5 animate-in fade-in">
                <CheckCircle2 className="w-3.5 h-3.5 text-emerald-400 shrink-0" />
                <span>{rollbackSuccess}</span>
              </div>
            )}

            {/* Stages Stepper */}
            <div className="space-y-1.5">
              {stages.map((st, idx) => {
                const isCurrent = idx === activeStage
                const isDone = st.status === 'completed'
                return (
                  <div
                    key={st.id}
                    onClick={() => setActiveStage(idx)}
                    className={`p-2 rounded border transition-all cursor-pointer ${
                      isCurrent
                        ? 'bg-cyan-950/30 border-cyan-800/70 text-cyan-200 shadow-sm'
                        : isDone
                        ? 'bg-zinc-900/40 border-zinc-800/60 text-zinc-300 hover:border-zinc-700'
                        : 'bg-zinc-900/20 border-zinc-900/40 text-zinc-600'
                    }`}
                  >
                    <div className="flex items-center justify-between">
                      <div className="flex items-center space-x-2">
                        <span className={`w-4 h-4 rounded-full flex items-center justify-center text-[10px] font-mono ${
                          isDone
                            ? 'bg-emerald-950 text-emerald-400 border border-emerald-700/60'
                            : isCurrent
                            ? 'bg-cyan-950 text-cyan-400 border border-cyan-700/60 animate-pulse'
                            : 'bg-zinc-800 text-zinc-500'
                        }`}>
                          {isDone ? '✓' : st.id}
                        </span>
                        <span className="font-mono text-[11px] font-semibold">{st.name}</span>
                      </div>
                      <span className={`text-[9px] font-mono px-1 rounded uppercase ${
                        isDone
                          ? 'text-emerald-400 bg-emerald-950/60'
                          : isCurrent
                          ? 'text-cyan-400 bg-cyan-950 animate-pulse'
                          : 'text-zinc-600'
                      }`}>
                        {st.status}
                      </span>
                    </div>
                    <div className="text-[10px] text-zinc-400 pl-6 pt-0.5 font-sans">
                      {st.desc}
                    </div>
                  </div>
                )
              })}
            </div>

            {/* Checkpoints & Instant Rollback Section */}
            <div className="pt-2 border-t border-zinc-800/80 space-y-2">
              <div className="flex items-center justify-between text-[10px] font-mono uppercase text-zinc-500 font-semibold tracking-wider">
                <span>Checkpoints & Snapshots</span>
                <span className="text-amber-400">{mockCheckpoints.length} ACTIVE</span>
              </div>

              <div className="space-y-1.5">
                {mockCheckpoints.map(chk => (
                  <div
                    key={chk.id}
                    className="p-2 rounded bg-zinc-900/60 border border-zinc-800/80 space-y-1.5"
                  >
                    <div className="flex items-center justify-between text-[10px] font-mono">
                      <span className="text-cyan-300 font-semibold">{chk.id}</span>
                      <span className="text-zinc-500">{chk.time}</span>
                    </div>
                    <p className="text-[10px] text-zinc-400 font-sans leading-tight">
                      {chk.desc}
                    </p>
                    <div className="flex items-center justify-between pt-1">
                      <span className="text-[9px] text-zinc-500 font-mono">{chk.files} file saved</span>
                      <button
                        onClick={() => handleRollback(chk.id)}
                        className="px-2 py-0.5 rounded bg-zinc-800 hover:bg-amber-950/80 hover:text-amber-300 hover:border-amber-700/60 text-zinc-300 text-[10px] flex items-center space-x-1 border border-zinc-700 transition-colors"
                      >
                        <RotateCcw className="w-2.5 h-2.5" />
                        <span>Rollback</span>
                      </button>
                    </div>
                  </div>
                ))}
              </div>
            </div>
          </div>
        )}
        {/* Swarm & Activities Tab */}
        {rightPanelTab === 'activities' && (
          <div className="space-y-3">
            <div className="flex items-center justify-between text-[10px] font-mono uppercase text-zinc-500 font-semibold tracking-wider">
              <span>Active Agent Swarm ({agents.length})</span>
              <span className="text-emerald-400">COORDINATING</span>
            </div>

            <div className="space-y-2">
              {agents.map(agent => (
                <div
                  key={agent.id}
                  className="p-2.5 rounded bg-zinc-900/60 border border-zinc-800/80 space-y-2 hover:border-zinc-700/80 transition-colors"
                >
                  <div className="flex items-center justify-between">
                    <div className="flex items-center space-x-2">
                      <div
                        className="w-2.5 h-2.5 rounded-full"
                        style={{ backgroundColor: agent.avatarColor }}
                      />
                      <span className="font-semibold text-zinc-200 text-xs font-mono">
                        {agent.agentName}
                      </span>
                    </div>
                    <span
                      className={`text-[9px] px-1.5 py-0.2 rounded font-mono uppercase font-bold ${
                        agent.status === 'executing'
                          ? 'bg-emerald-950 text-emerald-400 border border-emerald-800/40'
                          : agent.status === 'thinking'
                          ? 'bg-cyan-950 text-cyan-400 border border-cyan-800/40'
                          : 'bg-zinc-800 text-zinc-400'
                      }`}
                    >
                      {agent.status}
                    </span>
                  </div>

                  <p className="text-zinc-400 text-[11px] leading-tight">
                    {agent.currentTask}
                  </p>

                  {/* Progress Bar */}
                  <div className="space-y-1">
                    <div className="flex items-center justify-between text-[9px] text-zinc-500 font-mono">
                      <span>Progress</span>
                      <span>{agent.progress}%</span>
                    </div>
                    <div className="w-full h-1 bg-zinc-800 rounded overflow-hidden">
                      <div
                        className="h-full rounded transition-all duration-500"
                        style={{
                          width: `${agent.progress}%`,
                          backgroundColor: agent.avatarColor
                        }}
                      />
                    </div>
                  </div>

                  <div className="flex items-center justify-between text-[10px] text-zinc-500 font-mono pt-0.5">
                    <span>{formatTokens(agent.tokensUsed)} tokens</span>
                    <span>Started {agent.startedAt}</span>
                  </div>
                </div>
              ))}
            </div>
          </div>
        )}

        {/* Tasks Tab */}
        {rightPanelTab === 'tasks' && (
          <div className="space-y-3">
            <div className="text-[10px] font-mono uppercase text-zinc-500 font-semibold tracking-wider">
              Autonomous Task Queue
            </div>

            <div className="space-y-2 text-xs">
              <div className="p-2 rounded bg-cyan-950/20 border border-cyan-800/30 space-y-1">
                <div className="flex items-center justify-between text-cyan-300 font-medium">
                  <span>Task #104: Monorepo Frontend UI</span>
                  <span className="text-[9px] px-1 rounded bg-cyan-900 text-cyan-300 font-mono">RUNNING</span>
                </div>
                <p className="text-zinc-400 text-[11px]">
                  Synthesizing complete OMNIFORGE frontend components and Tailwind visual styling.
                </p>
                <div className="text-[10px] text-zinc-500 font-mono">Assigned to: CodingAgent</div>
              </div>

              <div className="p-2 rounded bg-zinc-900/40 border border-zinc-800/60 space-y-1">
                <div className="flex items-center justify-between text-zinc-300 font-medium">
                  <span>Task #105: Security Sandbox Audit</span>
                  <span className="text-[9px] px-1 rounded bg-zinc-800 text-zinc-400 font-mono">QUEUED</span>
                </div>
                <p className="text-zinc-500 text-[11px]">
                  Perform AST path jailing verification across file reader tools.
                </p>
                <div className="text-[10px] text-zinc-500 font-mono">Assigned to: ReviewAgent</div>
              </div>
            </div>
          </div>
        )}

        {/* Model Inspector Tab */}
        {rightPanelTab === 'model' && (
          <div className="space-y-3">
            <div className="text-[10px] font-mono uppercase text-zinc-500 font-semibold tracking-wider">
              Active Model Telemetry
            </div>

            <div className="p-2.5 rounded bg-zinc-900/60 border border-zinc-800 space-y-2 font-mono text-[11px]">
              <div className="flex items-center justify-between">
                <span className="text-zinc-500">Identifier</span>
                <span className="text-zinc-200">{activeModel.id}</span>
              </div>
              <div className="flex items-center justify-between">
                <span className="text-zinc-500">Provider</span>
                <span className="text-cyan-400 capitalize">{activeModel.provider}</span>
              </div>
              <div className="flex items-center justify-between">
                <span className="text-zinc-500">Context Window</span>
                <span className="text-zinc-200">{(activeModel.contextWindow / 1000).toFixed(0)}k tokens</span>
              </div>
              <div className="flex items-center justify-between">
                <span className="text-zinc-500">Function Calling</span>
                <span className="text-emerald-400">{activeModel.supportsTools ? 'SUPPORTED' : 'NO'}</span>
              </div>
              <div className="flex items-center justify-between">
                <span className="text-zinc-500">Average Latency</span>
                <span className="text-zinc-200">{activeModel.latencyMs}ms</span>
              </div>
              <div className="flex items-center justify-between">
                <span className="text-zinc-500">Pricing Tier</span>
                <span className="text-amber-400">
                  {activeModel.isLocal ? 'FREE (LOCAL SILICON)' : `$${activeModel.costPer1k}/1k tokens`}
                </span>
              </div>
            </div>

            <div className="p-2 rounded bg-zinc-900/30 border border-zinc-800 text-[10px] text-zinc-500 space-y-1">
              <div className="font-semibold text-zinc-400">Context Consumption</div>
              <div className="w-full h-1 bg-zinc-800 rounded overflow-hidden">
                <div className="w-1/4 h-full bg-cyan-400" />
              </div>
              <div className="flex justify-between">
                <span>42.1k / {(activeModel.contextWindow / 1000).toFixed(0)}k used</span>
                <span>21%</span>
              </div>
            </div>
          </div>
        )}

        {/* File Modifications Diff Tab */}
        {rightPanelTab === 'modifications' && (
          <div className="space-y-3">
            <div className="text-[10px] font-mono uppercase text-zinc-500 font-semibold tracking-wider flex items-center justify-between">
              <span>File Modifications ({currentProject.uncommittedChanges})</span>
              <span className="text-amber-400">UNCOMMITTED</span>
            </div>

            <div className="space-y-2 text-xs">
              <div className="p-2 rounded bg-zinc-900/60 border border-zinc-800 space-y-1 font-mono text-[11px]">
                <div className="flex items-center justify-between text-zinc-200">
                  <span className="truncate">apps/web/src/App.tsx</span>
                  <span className="text-emerald-400 text-[10px]">+142</span>
                </div>
                <div className="text-[10px] text-zinc-500">Modified by CodingAgent</div>
              </div>

              <div className="p-2 rounded bg-zinc-900/60 border border-zinc-800 space-y-1 font-mono text-[11px]">
                <div className="flex items-center justify-between text-zinc-200">
                  <span className="truncate">apps/web/package.json</span>
                  <span className="text-emerald-400 text-[10px]">+24</span>
                </div>
                <div className="text-[10px] text-zinc-500">Dependencies added</div>
              </div>
            </div>
          </div>
        )}
      </div>

      {/* Bottom Summary Bar */}
      <div className="p-2 border-t border-[#1f2430] bg-[#0d0f15]/80 text-[10px] text-zinc-500 font-mono flex items-center justify-between">
        <span>Session: {formatTokens(totalTokensSession)} toks</span>
        <span className="text-zinc-400">${totalCostSession.toFixed(3)}</span>
      </div>
    </aside>
  )
}
