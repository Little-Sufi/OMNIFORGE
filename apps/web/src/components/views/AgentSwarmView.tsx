import React from 'react'
import { Network, Play, Pause, RefreshCw, CheckCircle2, ArrowRight, Layers, Bot, Zap } from 'lucide-react'
import { useApp } from '../../context/AppContext'

export const AgentSwarmView: React.FC = () => {
  const { agents } = useApp()

  return (
    <div className="flex-1 h-full overflow-y-auto p-6 bg-[#090a0d] space-y-6 text-zinc-200">
      <div className="flex items-center justify-between border-b border-[#1f2430] pb-4">
        <div>
          <h1 className="text-xl font-bold text-zinc-100 flex items-center space-x-2">
            <Network className="w-5 h-5 text-cyan-400" />
            <span>Autonomous Swarm Orchestration (DAG)</span>
          </h1>
          <p className="text-xs text-zinc-400 mt-1">
            Visual topology of multi-agent coordination, shared blackboard memory, and dependency tickets.
          </p>
        </div>

        <div className="flex items-center space-x-2">
          <button className="px-3 py-1.5 rounded-lg bg-zinc-800 hover:bg-zinc-700 text-zinc-200 text-xs flex items-center space-x-1.5">
            <Pause className="w-3.5 h-3.5" />
            <span>Pause Swarm</span>
          </button>
          <button className="px-3 py-1.5 rounded-lg bg-cyan-500 hover:bg-cyan-400 text-black font-semibold text-xs flex items-center space-x-1.5 shadow-glow-cyan">
            <Play className="w-3.5 h-3.5" />
            <span>Dispatch New Ticket</span>
          </button>
        </div>
      </div>

      {/* Visual DAG Representation */}
      <div className="p-6 rounded-lg bg-[#0e1015] border border-[#1f2430] space-y-6">
        <div className="flex items-center justify-between text-xs font-mono text-zinc-400">
          <span>ACTIVE SWARM TOPOLOGY: HIERARCHICAL MANAGER-WORKER</span>
          <span className="text-emerald-400">CONSENSUS VERIFIED</span>
        </div>

        {/* Directed Flow Graph Mockup */}
        <div className="flex items-center justify-center space-x-6 py-8">
          <div className="p-3 rounded-lg bg-cyan-950/40 border border-cyan-500/60 shadow-glow-cyan text-center w-48 space-y-1">
            <div className="text-[10px] font-mono text-cyan-400 uppercase">COORDINATOR</div>
            <div className="font-bold text-xs text-zinc-100 font-mono">PlannerAgent</div>
            <div className="text-[10px] text-zinc-400">Goal Decomposition</div>
          </div>

          <ArrowRight className="w-5 h-5 text-zinc-600 animate-pulse" />

          <div className="space-y-4">
            <div className="p-3 rounded-lg bg-emerald-950/40 border border-emerald-500/60 shadow-glow-emerald text-center w-52 space-y-1">
              <div className="text-[10px] font-mono text-emerald-400 uppercase">SYNTHESIS WORKER</div>
              <div className="font-bold text-xs text-zinc-100 font-mono">CodingAgent</div>
              <div className="text-[10px] text-zinc-400">TypeScript & Monaco Layout</div>
            </div>

            <div className="p-3 rounded-lg bg-amber-950/40 border border-amber-500/60 shadow-glow-amber text-center w-52 space-y-1">
              <div className="text-[10px] font-mono text-amber-400 uppercase">EXECUTION WORKER</div>
              <div className="font-bold text-xs text-zinc-100 font-mono">TerminalAgent</div>
              <div className="text-[10px] text-zinc-400">Vite Dev Server Monitor</div>
            </div>
          </div>

          <ArrowRight className="w-5 h-5 text-zinc-600 animate-pulse" />

          <div className="p-3 rounded-lg bg-indigo-950/40 border border-indigo-500/60 shadow-glow-indigo text-center w-48 space-y-1">
            <div className="text-[10px] font-mono text-indigo-400 uppercase">QUALITY ASSURANCE</div>
            <div className="font-bold text-xs text-zinc-100 font-mono">ReviewAgent</div>
            <div className="text-[10px] text-zinc-400">AST Security & Linter</div>
          </div>
        </div>
      </div>

      {/* Shared Blackboard Memory Stream */}
      <div className="p-4 rounded-lg bg-[#0e1015] border border-[#1f2430] space-y-3">
        <h2 className="text-xs font-mono font-semibold text-zinc-300 uppercase tracking-wider flex items-center space-x-2">
          <Layers className="w-4 h-4 text-cyan-400" />
          <span>Shared Blackboard Memory & Inter-Agent Messages</span>
        </h2>

        <div className="space-y-2 text-xs font-mono">
          <div className="p-2 rounded bg-[#13151b] border border-zinc-800 space-y-1">
            <div className="flex items-center justify-between text-zinc-400 text-[11px]">
              <span className="text-cyan-400">[PlannerAgent ➔ CodingAgent]</span>
              <span>11:42 PM</span>
            </div>
            <p className="text-zinc-300">
              Task Ticket #104 dispatched: Synthesize complete OMNIFORGE UI views adhering to 14 navigation targets.
            </p>
          </div>

          <div className="p-2 rounded bg-[#13151b] border border-zinc-800 space-y-1">
            <div className="flex items-center justify-between text-zinc-400 text-[11px]">
              <span className="text-emerald-400">[CodingAgent ➔ ReviewAgent]</span>
              <span>11:43 PM</span>
            </div>
            <p className="text-zinc-300">
              Generated LeftPanel, CenterPanel, RightPanel, and BottomPanel components. Standing by for diff verification.
            </p>
          </div>
        </div>
      </div>
    </div>
  )
}
