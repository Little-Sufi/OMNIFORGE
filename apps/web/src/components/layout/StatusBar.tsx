import React from 'react'
import {
  GitBranch,
  AlertTriangle,
  CheckCircle2,
  Sparkles,
  Coins,
  Radio,
  PanelLeft,
  PanelBottom,
  PanelRight,
  Database,
  HardDrive
} from 'lucide-react'
import { useApp } from '../../context/AppContext'
import { formatTokens } from '../../lib/utils'

export const StatusBar: React.FC = () => {
  const {
    currentProject,
    activeModel,
    agents,
    totalTokensSession,
    totalCostSession,
    leftPanelOpen,
    setLeftPanelOpen,
    rightPanelOpen,
    setRightPanelOpen,
    bottomPanelOpen,
    setBottomPanelOpen,
    offlineMode
  } = useApp()

  const activeAgents = agents.filter(a => a.status === 'executing' || a.status === 'thinking')

  return (
    <footer className="h-6 bg-[#08090c] border-t border-[#1a1e28] flex items-center justify-between px-2 text-[11px] select-none text-zinc-400 z-30">
      {/* Left: Git & Problems */}
      <div className="flex items-center space-x-3">
        {/* Git Branch */}
        <div className="flex items-center space-x-1.5 hover:text-zinc-200 cursor-pointer transition-colors">
          <GitBranch className="w-3 h-3 text-cyan-400" />
          <span className="font-mono text-zinc-300">{currentProject.gitBranch}*</span>
          <span className="text-[10px] text-zinc-500 font-mono">({currentProject.uncommittedChanges} staged)</span>
        </div>

        {/* Problems Counter */}
        <div className="flex items-center space-x-1 text-zinc-400 hover:text-zinc-200 cursor-pointer">
          <CheckCircle2 className="w-3 h-3 text-emerald-400" />
          <span className="font-mono">0 errors</span>
          <span className="text-zinc-600">•</span>
          <span className="font-mono text-zinc-500">0 warnings</span>
        </div>
      </div>

      {/* Center: Live Agent Status */}
      <div className="flex items-center space-x-2">
        {activeAgents.length > 0 ? (
          <div className="flex items-center space-x-1.5 px-2 py-0.2 rounded bg-cyan-950/40 border border-cyan-800/40 text-cyan-300">
            <Radio className="w-2.5 h-2.5 text-cyan-400 animate-pulse" />
            <span className="font-medium text-[10px] font-mono">
              SWARM ACTIVE: {activeAgents[0].agentName} ({activeAgents[0].currentTask})
            </span>
          </div>
        ) : (
          <div className="flex items-center space-x-1.5 text-zinc-500 text-[10px]">
            <span className="w-1.5 h-1.5 rounded-full bg-zinc-600" />
            <span>Swarm Standby</span>
          </div>
        )}
      </div>

      {/* Right: Model, Token Metrics & Layout Toggles */}
      <div className="flex items-center space-x-3">
        {/* Offline Air-Gapped Mode Status */}
        {offlineMode && (
          <div
            title="Offline Engineering Mode Active: Cloud AI APIs are blocked"
            className="flex items-center space-x-1 px-1.5 py-0.2 rounded bg-emerald-950 border border-emerald-800 text-emerald-400 font-mono text-[9px] shadow-glow-emerald"
          >
            <HardDrive className="w-2.5 h-2.5 text-emerald-400 animate-pulse" />
            <span className="font-semibold">OFFLINE AIR-GAPPED</span>
          </div>
        )}

        {/* Active Model */}
        <div className="flex items-center space-x-1 font-mono text-zinc-300">
          <Sparkles className="w-2.5 h-2.5 text-cyan-400" />
          <span>{activeModel.name}</span>
        </div>

        {/* Token Count & Cost */}
        <div className="flex items-center space-x-1 font-mono text-zinc-400">
          <Coins className="w-2.5 h-2.5 text-amber-400" />
          <span>{formatTokens(totalTokensSession)} tokens</span>
          <span className="text-zinc-600">(${totalCostSession.toFixed(3)})</span>
        </div>

        {/* SQLite State */}
        <div className="flex items-center space-x-1 text-zinc-500" title="SQLite 3 WAL Mode Active">
          <Database className="w-2.5 h-2.5 text-emerald-400" />
          <span className="font-mono text-[10px]">WAL</span>
        </div>

        {/* Panel Toggles */}
        <div className="flex items-center space-x-1 pl-1 border-l border-zinc-800">
          <button
            onClick={() => setLeftPanelOpen(!leftPanelOpen)}
            title="Toggle Left Panel (Ctrl+B)"
            className={`p-0.5 rounded transition-colors ${leftPanelOpen ? 'text-cyan-400 bg-zinc-800/60' : 'text-zinc-500 hover:text-zinc-300'}`}
          >
            <PanelLeft className="w-3 h-3" />
          </button>
          <button
            onClick={() => setBottomPanelOpen(!bottomPanelOpen)}
            title="Toggle Bottom Terminal (Ctrl+`)"
            className={`p-0.5 rounded transition-colors ${bottomPanelOpen ? 'text-cyan-400 bg-zinc-800/60' : 'text-zinc-500 hover:text-zinc-300'}`}
          >
            <PanelBottom className="w-3 h-3" />
          </button>
          <button
            onClick={() => setRightPanelOpen(!rightPanelOpen)}
            title="Toggle Right Agent Inspector"
            className={`p-0.5 rounded transition-colors ${rightPanelOpen ? 'text-cyan-400 bg-zinc-800/60' : 'text-zinc-500 hover:text-zinc-300'}`}
          >
            <PanelRight className="w-3 h-3" />
          </button>
        </div>
      </div>
    </footer>
  )
}
