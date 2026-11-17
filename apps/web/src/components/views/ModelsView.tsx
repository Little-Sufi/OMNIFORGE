import React from 'react'
import { Cpu, Plus, Sparkles, Key, CheckCircle2, Circle, RefreshCw, Zap } from 'lucide-react'
import { useApp } from '../../context/AppContext'

export const ModelsView: React.FC = () => {
  const { availableModels, activeModel, setActiveModel } = useApp()

  return (
    <div className="flex-1 h-full overflow-y-auto p-6 bg-[#090a0d] space-y-6 text-zinc-200">
      <div className="flex items-center justify-between border-b border-[#1f2430] pb-4">
        <div>
          <h1 className="text-xl font-bold text-zinc-100 flex items-center space-x-2">
            <Cpu className="w-5 h-5 text-cyan-400" />
            <span>AI Model Registry & Adapters</span>
          </h1>
          <p className="text-xs text-zinc-400 mt-1">
            Provider-independent adapter interface supporting Ollama, LM Studio, OpenAI, Anthropic, and Google.
          </p>
        </div>

        <div className="flex items-center space-x-2">
          <button className="px-3 py-1.5 rounded-lg bg-zinc-800 hover:bg-zinc-700 text-zinc-200 text-xs flex items-center space-x-1.5">
            <RefreshCw className="w-3.5 h-3.5" />
            <span>Detect Local Daemons</span>
          </button>
          <button className="px-3 py-1.5 rounded-lg bg-cyan-500 hover:bg-cyan-400 text-black font-semibold text-xs flex items-center space-x-1.5 shadow-glow-cyan">
            <Key className="w-3.5 h-3.5" />
            <span>Add API Key</span>
          </button>
        </div>
      </div>

      <div className="grid grid-cols-2 gap-4">
        {availableModels.map(model => {
          const isSelected = activeModel.id === model.id
          return (
            <div
              key={model.id}
              onClick={() => setActiveModel(model)}
              className={`p-4 rounded-lg border cursor-pointer transition-all ${
                isSelected
                  ? 'bg-[#12151d] border-cyan-500/50 shadow-glow-cyan'
                  : 'bg-[#0e1015] border-[#1f2430] hover:border-zinc-700'
              }`}
            >
              <div className="flex items-center justify-between">
                <div className="flex items-center space-x-2">
                  <Sparkles className={`w-4 h-4 ${isSelected ? 'text-cyan-400' : 'text-zinc-500'}`} />
                  <span className="font-bold text-sm text-zinc-100">{model.name}</span>
                </div>
                {model.isLocal ? (
                  <span className="text-[10px] px-2 py-0.5 rounded bg-emerald-950 text-emerald-400 border border-emerald-800 font-mono">
                    LOCAL SILICON (OFFLINE)
                  </span>
                ) : (
                  <span className="text-[10px] px-2 py-0.5 rounded bg-zinc-800 text-zinc-300 font-mono">
                    CLOUD API
                  </span>
                )}
              </div>

              <div className="mt-3 grid grid-cols-3 gap-2 text-[11px] font-mono text-zinc-400 bg-black/40 p-2.5 rounded border border-zinc-800/60">
                <div>
                  <span className="text-zinc-500 block">PROVIDER</span>
                  <span className="text-zinc-200 capitalize">{model.provider}</span>
                </div>
                <div>
                  <span className="text-zinc-500 block">CONTEXT</span>
                  <span className="text-zinc-200">{(model.contextWindow / 1000).toFixed(0)}k tokens</span>
                </div>
                <div>
                  <span className="text-zinc-500 block">COST</span>
                  <span className="text-amber-400">{model.isLocal ? 'FREE' : `$${model.costPer1k}/1k`}</span>
                </div>
              </div>

              <div className="mt-3 flex items-center justify-between text-xs">
                <div className="flex items-center space-x-1.5 text-emerald-400 font-mono text-[11px]">
                  <Circle className="w-2 h-2 fill-emerald-400 text-emerald-400" />
                  <span>Ready ({model.latencyMs}ms)</span>
                </div>
                {isSelected ? (
                  <span className="text-cyan-400 font-semibold text-xs flex items-center space-x-1">
                    <CheckCircle2 className="w-3.5 h-3.5" />
                    <span>Default Model</span>
                  </span>
                ) : (
                  <button className="text-zinc-400 hover:text-zinc-200 text-xs">
                    Set as Default
                  </button>
                )}
              </div>
            </div>
          )
        })}
      </div>
    </div>
  )
}
