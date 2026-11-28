import React from 'react'
import { BarChart3 } from 'lucide-react'
import { useApp } from '../../context/AppContext'
import { formatTokens } from '../../lib/utils'

export const AnalyticsView: React.FC = () => {
  const { totalTokensSession, totalCostSession, messages, activeModel, availableModels } = useApp()

  const toolInvocationsCount = messages.reduce((acc, m) => acc + (m.tools?.length || 0), 0)

  return (
    <div className="flex-1 h-full overflow-y-auto p-6 bg-[#090a0d] space-y-6 text-zinc-200">
      <div className="flex items-center justify-between border-b border-[#1f2430] pb-4">
        <div>
          <h1 className="text-xl font-bold text-zinc-100 flex items-center space-x-2">
            <BarChart3 className="w-5 h-5 text-cyan-400" />
            <span>Session Token & Execution Analytics</span>
          </h1>
          <p className="text-xs text-zinc-400 mt-1">
            Actual session tokens, API spend, tool executions, and active model availability.
          </p>
        </div>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
        <div className="p-4 rounded-lg bg-[#0e1015] border border-[#1f2430] space-y-1 font-mono">
          <span className="text-zinc-500 text-xs">SESSION TOKENS</span>
          <div className="text-2xl font-bold text-zinc-100">{formatTokens(totalTokensSession)}</div>
          <span className="text-[11px] text-zinc-400">{messages.length} conversation turns</span>
        </div>

        <div className="p-4 rounded-lg bg-[#0e1015] border border-[#1f2430] space-y-1 font-mono">
          <span className="text-zinc-500 text-xs">ESTIMATED SPEND</span>
          <div className="text-2xl font-bold text-amber-400">${totalCostSession.toFixed(4)}</div>
          <span className="text-[11px] text-emerald-400">
            {activeModel.isLocal || activeModel.costPer1k === 0 ? 'Free model active' : `${activeModel.provider} metered`}
          </span>
        </div>

        <div className="p-4 rounded-lg bg-[#0e1015] border border-[#1f2430] space-y-1 font-mono">
          <span className="text-zinc-500 text-xs">MODEL LATENCY</span>
          <div className="text-2xl font-bold text-zinc-100">
            {activeModel.latencyMs > 0 ? `${activeModel.latencyMs} ms` : '-'}
          </div>
          <span className="text-[11px] text-zinc-400">{activeModel.name}</span>
        </div>

        <div className="p-4 rounded-lg bg-[#0e1015] border border-[#1f2430] space-y-1 font-mono">
          <span className="text-zinc-500 text-xs">TOOL CALLS EXECUTED</span>
          <div className="text-2xl font-bold text-cyan-400">{toolInvocationsCount}</div>
          <span className="text-[11px] text-zinc-400">{availableModels.length} ready models</span>
        </div>
      </div>
    </div>
  )
}
