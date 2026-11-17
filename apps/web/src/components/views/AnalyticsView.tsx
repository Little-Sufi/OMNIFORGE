import React from 'react'
import { BarChart3, Coins, Zap, Clock, TrendingUp } from 'lucide-react'
import { useApp } from '../../context/AppContext'
import { formatTokens } from '../../lib/utils'

export const AnalyticsView: React.FC = () => {
  const { totalTokensSession, totalCostSession } = useApp()

  return (
    <div className="flex-1 h-full overflow-y-auto p-6 bg-[#090a0d] space-y-6 text-zinc-200">
      <div className="flex items-center justify-between border-b border-[#1f2430] pb-4">
        <div>
          <h1 className="text-xl font-bold text-zinc-100 flex items-center space-x-2">
            <BarChart3 className="w-5 h-5 text-cyan-400" />
            <span>Telemetry & Token Analytics</span>
          </h1>
          <p className="text-xs text-zinc-400 mt-1">
            Real-time tracking of token expenditures, inference latency, and agent swarm resource allocations.
          </p>
        </div>
      </div>

      <div className="grid grid-cols-4 gap-4">
        <div className="p-4 rounded-lg bg-[#0e1015] border border-[#1f2430] space-y-1 font-mono">
          <span className="text-zinc-500 text-xs">TOTAL TOKENS</span>
          <div className="text-2xl font-bold text-zinc-100">{formatTokens(totalTokensSession)}</div>
          <span className="text-[11px] text-zinc-400">Session total</span>
        </div>

        <div className="p-4 rounded-lg bg-[#0e1015] border border-[#1f2430] space-y-1 font-mono">
          <span className="text-zinc-500 text-xs">ESTIMATED COST</span>
          <div className="text-2xl font-bold text-amber-400">${totalCostSession.toFixed(3)}</div>
          <span className="text-[11px] text-emerald-400">Ollama saved: $1.42</span>
        </div>

        <div className="p-4 rounded-lg bg-[#0e1015] border border-[#1f2430] space-y-1 font-mono">
          <span className="text-zinc-500 text-xs">AVG LATENCY</span>
          <div className="text-2xl font-bold text-zinc-100">142 ms</div>
          <span className="text-[11px] text-zinc-400">Token-to-first-byte</span>
        </div>

        <div className="p-4 rounded-lg bg-[#0e1015] border border-[#1f2430] space-y-1 font-mono">
          <span className="text-zinc-500 text-xs">AUTONOMOUS STEPS</span>
          <div className="text-2xl font-bold text-cyan-400">18</div>
          <span className="text-[11px] text-emerald-400">100% success rate</span>
        </div>
      </div>
    </div>
  )
}
