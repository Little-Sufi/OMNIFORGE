import React, { useState } from 'react'
import {
  Activity,
  CheckCircle2,
  RotateCcw,
  Workflow
} from 'lucide-react'
import { useApp } from '../../context/AppContext'
import { formatTokens } from '../../lib/utils'

type RightTab = 'loop' | 'activities' | 'tasks' | 'model' | 'modifications'

export const RightPanel: React.FC = () => {
  const {
    agents,
    activeModel,
    totalTokensSession,
    totalCostSession,
    currentProject,
    executionStages,
    sessionCheckpoints,
    rollbackCheckpoint,
    messages,
    gitStatus
  } = useApp()

  const [activeTab, setActiveTab] = useState<RightTab>('loop')
  const [rollbackNotice, setRollbackNotice] = useState<string | null>(null)

  const handleRollback = async (id: string) => {
    const res = await rollbackCheckpoint(id)
    setRollbackNotice(res.message)
    setTimeout(() => setRollbackNotice(null), 3500)
  }

  const allTools = messages.flatMap(m => m.tools || [])
  const changedFiles = gitStatus
    .split('\n')
    .map(l => l.trim())
    .filter(Boolean)

  return (
    <aside className="h-full flex flex-col bg-[#0b0d12] border-l border-[#1f2430] w-72 min-w-[240px] select-none text-xs">
      {/* Top Tabs */}
      <div className="flex items-center justify-between px-2 h-8 border-b border-[#1f2430] bg-[#0d0f15]">
        <div className="flex items-center space-x-0.5">
          {(
            [
              { id: 'loop', label: 'Loop' },
              { id: 'activities', label: 'Agents' },
              { id: 'tasks', label: 'Tools' },
              { id: 'model', label: 'Model' },
              { id: 'modifications', label: 'Git' }
            ] as { id: RightTab; label: string }[]
          ).map(tab => (
            <button
              key={tab.id}
              onClick={() => setActiveTab(tab.id)}
              className={`px-2 py-1 rounded text-[11px] font-medium transition-colors ${
                activeTab === tab.id ? 'text-cyan-400 bg-zinc-800/60 font-semibold' : 'text-zinc-500 hover:text-zinc-300'
              }`}
            >
              {tab.label}
            </button>
          ))}
        </div>

        <Activity className="w-3.5 h-3.5 text-cyan-400" />
      </div>

      {/* Main Tab Content */}
      <div className="flex-1 overflow-y-auto p-3 space-y-3">
        {activeTab === 'loop' && (
          <div className="space-y-3">
            <div className="flex items-center justify-between text-[10px] font-mono uppercase text-zinc-500 font-semibold tracking-wider">
              <span>Agent Execution Loop</span>
              <span className="text-cyan-400 flex items-center space-x-1">
                <Workflow className="w-3 h-3" />
                <span>{executionStages.length} STAGES</span>
              </span>
            </div>

            {rollbackNotice && (
              <div className="p-2 rounded bg-emerald-950/80 border border-emerald-700/60 text-emerald-300 text-[11px] flex items-center space-x-1.5">
                <CheckCircle2 className="w-3.5 h-3.5 text-emerald-400 shrink-0" />
                <span>{rollbackNotice}</span>
              </div>
            )}

            <div className="space-y-1.5">
              {executionStages.map(st => {
                const isDone = st.status === 'completed'
                const isCurrent = st.status === 'running'
                const isFailed = st.status === 'failed'
                return (
                  <div
                    key={st.id}
                    className={`p-2 rounded border transition-all ${
                      isCurrent
                        ? 'bg-cyan-950/30 border-cyan-800/70 text-cyan-200'
                        : isFailed
                          ? 'bg-red-950/30 border-red-800/60 text-red-200'
                          : isDone
                            ? 'bg-zinc-900/40 border-zinc-800/60 text-zinc-300'
                            : 'bg-zinc-900/20 border-zinc-900/40 text-zinc-600'
                    }`}
                  >
                    <div className="flex items-center justify-between">
                      <div className="flex items-center space-x-2">
                        <span
                          className={`w-4 h-4 rounded-full flex items-center justify-center text-[10px] font-mono ${
                            isDone
                              ? 'bg-emerald-950 text-emerald-400 border border-emerald-700/60'
                              : isCurrent
                                ? 'bg-cyan-950 text-cyan-400 border border-cyan-700/60 animate-pulse'
                                : 'bg-zinc-800 text-zinc-500'
                          }`}
                        >
                          {isDone ? '✓' : st.id}
                        </span>
                        <span className="font-mono text-[11px] font-semibold">{st.name}</span>
                      </div>
                      <span className="text-[9px] font-mono uppercase">{st.status}</span>
                    </div>
                    <div className="text-[10px] text-zinc-400 pl-6 pt-0.5 font-sans">{st.desc}</div>
                  </div>
                )
              })}
            </div>

            <div className="pt-2 border-t border-zinc-800/80 space-y-2">
              <div className="flex items-center justify-between text-[10px] font-mono uppercase text-zinc-500 font-semibold tracking-wider">
                <span>Checkpoints</span>
                <span className="text-amber-400">{sessionCheckpoints.length}</span>
              </div>

              {sessionCheckpoints.length === 0 ? (
                <div className="p-2 rounded bg-zinc-900/40 border border-zinc-800/60 text-[10px] text-zinc-500">
                  No snapshots created in this session yet.
                </div>
              ) : (
                <div className="space-y-1.5">
                  {sessionCheckpoints.slice(0, 8).map(chk => (
                    <div key={chk.id} className="p-2 rounded bg-zinc-900/60 border border-zinc-800/80 space-y-1">
                      <div className="flex items-center justify-between text-[10px] font-mono">
                        <span className="text-cyan-300 truncate max-w-[140px]">{chk.id}</span>
                        <span className="text-zinc-500">{chk.timestamp}</span>
                      </div>
                      <p className="text-[10px] text-zinc-400 font-mono truncate">{chk.path}</p>
                      <button
                        onClick={() => void handleRollback(chk.id)}
                        className="px-2 py-0.5 rounded bg-zinc-800 hover:bg-amber-950/80 hover:text-amber-300 text-zinc-300 text-[10px] flex items-center space-x-1 border border-zinc-700"
                      >
                        <RotateCcw className="w-2.5 h-2.5" />
                        <span>Rollback</span>
                      </button>
                    </div>
                  ))}
                </div>
              )}
            </div>
          </div>
        )}

        {activeTab === 'activities' && (
          <div className="space-y-3">
            <div className="flex items-center justify-between text-[10px] font-mono uppercase text-zinc-500 font-semibold tracking-wider">
              <span>Agent Workers ({agents.length})</span>
            </div>

            <div className="space-y-2">
              {agents.map(agent => (
                <div key={agent.id} className="p-2.5 rounded bg-zinc-900/60 border border-zinc-800/80 space-y-1.5">
                  <div className="flex items-center justify-between">
                    <div className="flex items-center space-x-2">
                      <div className="w-2.5 h-2.5 rounded-full" style={{ backgroundColor: agent.avatarColor }} />
                      <span className="font-semibold text-zinc-200 text-xs font-mono">{agent.agentName}</span>
                    </div>
                    <span className="text-[9px] px-1.5 py-0.2 rounded font-mono uppercase bg-zinc-800 text-zinc-300">
                      {agent.status}
                    </span>
                  </div>
                  <p className="text-zinc-400 text-[11px] leading-tight">{agent.currentTask}</p>
                  <div className="w-full h-1 bg-zinc-800 rounded overflow-hidden">
                    <div
                      className="h-full rounded transition-all"
                      style={{ width: `${agent.progress}%`, backgroundColor: agent.avatarColor }}
                    />
                  </div>
                </div>
              ))}
            </div>
          </div>
        )}

        {activeTab === 'tasks' && (
          <div className="space-y-3">
            <div className="text-[10px] font-mono uppercase text-zinc-500 font-semibold tracking-wider">
              Executed Tool Calls ({allTools.length})
            </div>

            {allTools.length === 0 ? (
              <div className="p-2.5 rounded bg-zinc-900/40 border border-zinc-800/60 text-zinc-500 text-[11px]">
                No tool invocations in this session yet.
              </div>
            ) : (
              <div className="space-y-2">
                {allTools.slice(-15).reverse().map(tool => (
                  <div key={tool.id} className="p-2 rounded bg-zinc-900/60 border border-zinc-800/80 space-y-1 font-mono text-[10px]">
                    <div className="flex items-center justify-between text-cyan-300">
                      <span className="font-semibold">{tool.name}</span>
                      <span className={tool.status === 'completed' ? 'text-emerald-400' : 'text-amber-400'}>
                        {tool.status.toUpperCase()}
                      </span>
                    </div>
                    <div className="text-zinc-400 truncate">{JSON.stringify(tool.arguments)}</div>
                  </div>
                ))}
              </div>
            )}
          </div>
        )}

        {activeTab === 'model' && (
          <div className="space-y-3">
            <div className="text-[10px] font-mono uppercase text-zinc-500 font-semibold tracking-wider">
              Active Model Telemetry
            </div>

            <div className="p-2.5 rounded bg-zinc-900/60 border border-zinc-800 space-y-2 font-mono text-[11px]">
              <div className="flex items-center justify-between">
                <span className="text-zinc-500">Identifier</span>
                <span className="text-zinc-200 truncate max-w-[140px]">{activeModel.id}</span>
              </div>
              <div className="flex items-center justify-between">
                <span className="text-zinc-500">Provider</span>
                <span className="text-cyan-400">{activeModel.provider}</span>
              </div>
              <div className="flex items-center justify-between">
                <span className="text-zinc-500">Context</span>
                <span className="text-zinc-200">{(activeModel.contextWindow / 1000).toFixed(0)}k</span>
              </div>
              <div className="flex items-center justify-between">
                <span className="text-zinc-500">Function Calls</span>
                <span className="text-emerald-400">{activeModel.supportsTools ? 'ENABLED' : 'XML FALLBACK'}</span>
              </div>
              <div className="flex items-center justify-between">
                <span className="text-zinc-500">Pricing</span>
                <span className="text-emerald-400">
                  {activeModel.isLocal || activeModel.costPer1k === 0 ? 'FREE' : `$${activeModel.costPer1k}/1k`}
                </span>
              </div>
            </div>
          </div>
        )}

        {activeTab === 'modifications' && (
          <div className="space-y-3">
            <div className="text-[10px] font-mono uppercase text-zinc-500 font-semibold tracking-wider flex items-center justify-between">
              <span>Changed Files ({changedFiles.length})</span>
              <span className="text-amber-400">{currentProject.gitBranch}</span>
            </div>

            {changedFiles.length === 0 ? (
              <div className="p-2.5 rounded bg-zinc-900/40 border border-zinc-800/60 text-zinc-500 text-[11px]">
                Working tree clean.
              </div>
            ) : (
              <div className="space-y-1.5 font-mono text-[10px]">
                {changedFiles.slice(0, 30).map((line, i) => (
                  <div key={i} className="p-1.5 rounded bg-zinc-900/60 border border-zinc-800 text-zinc-300 truncate">
                    {line}
                  </div>
                ))}
              </div>
            )}
          </div>
        )}
      </div>

      {/* Bottom Summary Bar */}
      <div className="p-2 border-t border-[#1f2430] bg-[#0d0f15]/80 text-[10px] text-zinc-500 font-mono flex items-center justify-between">
        <span>Session: {formatTokens(totalTokensSession)} toks</span>
        <span className="text-zinc-400">${totalCostSession.toFixed(4)}</span>
      </div>
    </aside>
  )
}
