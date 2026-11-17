import React from 'react'
import {
  LayoutDashboard,
  Cpu,
  Zap,
  Network,
  Server,
  FolderGit2,
  Play,
  CheckCircle2,
  Clock,
  ArrowUpRight,
  ShieldCheck,
  Bot
} from 'lucide-react'
import { useApp } from '../../context/AppContext'
import { formatTokens } from '../../lib/utils'

export const DashboardView: React.FC = () => {
  const { currentProject, agents, activeModel, mcpServers, plugins, setActiveNav, totalTokensSession } = useApp()

  const activeAgents = agents.filter(a => a.status === 'executing' || a.status === 'thinking')

  return (
    <div className="flex-1 h-full overflow-y-auto p-6 bg-[#090a0d] space-y-6 text-zinc-200">
      {/* Welcome Banner */}
      <div className="flex items-center justify-between border-b border-[#1f2430] pb-4">
        <div>
          <h1 className="text-xl font-bold text-zinc-100 flex items-center space-x-2">
            <span>OMNIFORGE Engineering Studio</span>
            <span className="text-[10px] px-2 py-0.5 rounded bg-cyan-950 text-cyan-400 border border-cyan-800 font-mono">
              SYSTEM ONLINE
            </span>
          </h1>
          <p className="text-xs text-zinc-400 mt-1">
            Autonomous multi-agent orchestration ecosystem running locally on Windows.
          </p>
        </div>

        <button
          onClick={() => setActiveNav('workspace')}
          className="px-4 py-2 rounded-lg bg-cyan-500 hover:bg-cyan-400 text-black font-semibold text-xs flex items-center space-x-2 shadow-glow-cyan transition-all"
        >
          <Play className="w-3.5 h-3.5 fill-black" />
          <span>Launch AI Workspace</span>
        </button>
      </div>

      {/* Primary Metric Tiles */}
      <div className="grid grid-cols-4 gap-4">
        <div className="p-4 rounded-lg bg-[#0e1015] border border-[#1f2430] space-y-2">
          <div className="flex items-center justify-between text-zinc-400 text-xs font-mono">
            <span>ACTIVE SWARM</span>
            <Network className="w-4 h-4 text-cyan-400" />
          </div>
          <div className="text-2xl font-bold font-mono text-zinc-100">
            {activeAgents.length} / {agents.length}
          </div>
          <div className="text-[11px] text-emerald-400 font-mono flex items-center space-x-1">
            <CheckCircle2 className="w-3 h-3" />
            <span>Coordinating tasks</span>
          </div>
        </div>

        <div className="p-4 rounded-lg bg-[#0e1015] border border-[#1f2430] space-y-2">
          <div className="flex items-center justify-between text-zinc-400 text-xs font-mono">
            <span>DEFAULT MODEL</span>
            <Cpu className="w-4 h-4 text-emerald-400" />
          </div>
          <div className="text-lg font-bold font-mono text-zinc-100 truncate">
            {activeModel.name}
          </div>
          <div className="text-[11px] text-zinc-400 font-mono">
            {activeModel.isLocal ? 'Offline silicon' : 'Cloud tier'} • {activeModel.latencyMs}ms ping
          </div>
        </div>

        <div className="p-4 rounded-lg bg-[#0e1015] border border-[#1f2430] space-y-2">
          <div className="flex items-center justify-between text-zinc-400 text-xs font-mono">
            <span>CONNECTED MCP SERVERS</span>
            <Server className="w-4 h-4 text-indigo-400" />
          </div>
          <div className="text-2xl font-bold font-mono text-zinc-100">
            {mcpServers.filter(s => s.status === 'connected').length}
          </div>
          <div className="text-[11px] text-zinc-400 font-mono">
            {mcpServers.reduce((acc, s) => acc + s.toolsCount, 0)} external tools available
          </div>
        </div>

        <div className="p-4 rounded-lg bg-[#0e1015] border border-[#1f2430] space-y-2">
          <div className="flex items-center justify-between text-zinc-400 text-xs font-mono">
            <span>SESSION TOKENS</span>
            <Zap className="w-4 h-4 text-amber-400" />
          </div>
          <div className="text-2xl font-bold font-mono text-zinc-100">
            {formatTokens(totalTokensSession)}
          </div>
          <div className="text-[11px] text-zinc-400 font-mono">
            Active workspace quota: Normal
          </div>
        </div>
      </div>

      {/* Middle Row: Active Swarm Telemetry & Project Status */}
      <div className="grid grid-cols-3 gap-6">
        {/* Active Agents List */}
        <div className="col-span-2 p-4 rounded-lg bg-[#0e1015] border border-[#1f2430] space-y-3">
          <div className="flex items-center justify-between border-b border-zinc-800/80 pb-2">
            <h2 className="text-xs font-mono font-semibold text-zinc-300 uppercase tracking-wider flex items-center space-x-2">
              <Bot className="w-4 h-4 text-cyan-400" />
              <span>Active Agent Roster</span>
            </h2>
            <button
              onClick={() => setActiveNav('swarms')}
              className="text-[11px] text-cyan-400 hover:text-cyan-300 flex items-center space-x-1"
            >
              <span>View Swarm DAG</span>
              <ArrowUpRight className="w-3 h-3" />
            </button>
          </div>

          <div className="space-y-2">
            {agents.map(agent => (
              <div
                key={agent.id}
                className="p-3 rounded bg-[#13151b] border border-[#1f2430] flex items-center justify-between text-xs"
              >
                <div className="space-y-1">
                  <div className="flex items-center space-x-2">
                    <span className="font-semibold text-zinc-200 font-mono">{agent.agentName}</span>
                    <span className="text-[10px] text-zinc-500">• {agent.agentRole}</span>
                  </div>
                  <p className="text-[11px] text-zinc-400 font-mono">{agent.currentTask}</p>
                </div>

                <div className="text-right space-y-1">
                  <span
                    className={`text-[9px] px-2 py-0.5 rounded font-mono uppercase font-bold ${
                      agent.status === 'executing'
                        ? 'bg-emerald-950 text-emerald-400 border border-emerald-800/40'
                        : agent.status === 'thinking'
                        ? 'bg-cyan-950 text-cyan-400 border border-cyan-800/40'
                        : 'bg-zinc-800 text-zinc-400'
                    }`}
                  >
                    {agent.status}
                  </span>
                  <div className="text-[10px] text-zinc-500 font-mono">{agent.progress}% complete</div>
                </div>
              </div>
            ))}
          </div>
        </div>

        {/* Workspace Quick Launch */}
        <div className="p-4 rounded-lg bg-[#0e1015] border border-[#1f2430] space-y-4">
          <div className="border-b border-zinc-800/80 pb-2">
            <h2 className="text-xs font-mono font-semibold text-zinc-300 uppercase tracking-wider flex items-center space-x-2">
              <FolderGit2 className="w-4 h-4 text-cyan-400" />
              <span>Active Workspace</span>
            </h2>
          </div>

          <div className="space-y-2 text-xs">
            <div className="text-sm font-semibold text-zinc-200">{currentProject.name}</div>
            <div className="text-[11px] text-zinc-400 font-mono truncate">{currentProject.rootPath}</div>
            <div className="text-[11px] text-zinc-400 font-mono">Branch: {currentProject.gitBranch}</div>
          </div>

          <div className="pt-2 border-t border-zinc-800/80 space-y-2">
            <div className="text-[10px] font-mono text-zinc-500 uppercase tracking-wider">Quick Actions</div>
            <button
              onClick={() => setActiveNav('workspace')}
              className="w-full text-left p-2 rounded bg-zinc-900 hover:bg-zinc-800 border border-zinc-800 text-xs text-zinc-300 transition-colors"
            >
              Resume Autonomous Engineering
            </button>
            <button
              onClick={() => setActiveNav('models')}
              className="w-full text-left p-2 rounded bg-zinc-900 hover:bg-zinc-800 border border-zinc-800 text-xs text-zinc-300 transition-colors"
            >
              Configure Ollama / LM Studio Models
            </button>
            <button
              onClick={() => setActiveNav('mcp')}
              className="w-full text-left p-2 rounded bg-zinc-900 hover:bg-zinc-800 border border-zinc-800 text-xs text-zinc-300 transition-colors"
            >
              Inspect MCP Server Tools
            </button>
          </div>
        </div>
      </div>
    </div>
  )
}
