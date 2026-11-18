import React from 'react'
import { X, Check, AlertCircle, Cpu, Zap, Shield, Sparkles } from 'lucide-react'
import { DiscoveredModelEntity } from '../../types'

interface ModelCompareModalProps {
  models: DiscoveredModelEntity[]
  isOpen: boolean
  onClose: () => void
  onRemoveModel: (modelId: string) => void
}

export const ModelCompareModal: React.FC<ModelCompareModalProps> = ({
  models,
  isOpen,
  onClose,
  onRemoveModel
}) => {
  if (!isOpen || models.length === 0) return null

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/80 backdrop-blur-sm p-4 animate-in fade-in duration-200">
      <div className="w-full max-w-5xl bg-[#0e1015] border border-[#1f2430] rounded-xl shadow-2xl overflow-hidden flex flex-col max-h-[92vh]">
        {/* Header */}
        <div className="flex items-center justify-between px-6 py-4 border-b border-[#1f2430] bg-zinc-950/70">
          <div>
            <h2 className="text-base font-bold text-zinc-100 flex items-center space-x-2">
              <Cpu className="w-5 h-5 text-cyan-400" />
              <span>Model Comparison Matrix</span>
              <span className="text-xs px-2 py-0.5 rounded bg-zinc-800 text-zinc-300 font-mono">
                {models.length} Models Selected
              </span>
            </h2>
            <p className="text-xs text-zinc-400 mt-0.5">
              Side-by-side technical evaluation across context windows, latency, access requirements, and licensing.
            </p>
          </div>
          <button
            onClick={onClose}
            className="p-1.5 rounded-lg text-zinc-400 hover:text-zinc-200 hover:bg-zinc-800 transition-colors"
          >
            <X className="w-5 h-5" />
          </button>
        </div>

        {/* Comparison Table */}
        <div className="flex-1 overflow-auto p-6">
          <div className="min-w-[650px] border border-[#1f2430] rounded-xl overflow-hidden bg-[#090a0d]">
            <table className="w-full border-collapse text-left text-xs">
              {/* Header Row */}
              <thead>
                <tr className="bg-zinc-950 border-b border-[#1f2430]">
                  <th className="p-4 w-44 font-semibold text-zinc-400 uppercase tracking-wider text-[11px]">
                    Specification
                  </th>
                  {models.map(m => (
                    <th key={m.id} className="p-4 border-l border-[#1f2430] relative min-w-[200px]">
                      <button
                        onClick={() => onRemoveModel(m.id)}
                        className="absolute top-2 right-2 p-1 rounded hover:bg-zinc-800 text-zinc-500 hover:text-zinc-200"
                        title="Remove from comparison"
                      >
                        <X className="w-3.5 h-3.5" />
                      </button>
                      <span className="text-xs font-bold text-zinc-100 block pr-6">{m.name}</span>
                      <span className="text-[10px] text-cyan-400 font-mono block mt-0.5">
                        {m.providerName}
                      </span>
                    </th>
                  ))}
                </tr>
              </thead>

              <tbody className="divide-y divide-[#1f2430] text-zinc-300 font-mono text-[11px]">
                {/* Access Classification */}
                <tr className="hover:bg-zinc-900/30">
                  <td className="p-3.5 font-sans font-medium text-zinc-400 bg-zinc-950/40">
                    Access Classification
                  </td>
                  {models.map(m => (
                    <td key={m.id} className="p-3.5 border-l border-[#1f2430]">
                      <span className="px-2 py-0.5 rounded bg-cyan-950/60 text-cyan-300 border border-cyan-800/60 font-sans text-[10px] block w-fit">
                        {m.accessClassification}
                      </span>
                    </td>
                  ))}
                </tr>

                {/* Token Pricing */}
                <tr className="hover:bg-zinc-900/30">
                  <td className="p-3.5 font-sans font-medium text-zinc-400 bg-zinc-950/40">
                    Pricing per 1M Tokens
                  </td>
                  {models.map(m => (
                    <td key={m.id} className="p-3.5 border-l border-[#1f2430]">
                      {m.inputCostPerM === 0 && m.outputCostPerM === 0 ? (
                        <span className="text-emerald-400 font-bold">$0.00 (Free)</span>
                      ) : (
                        <span className="text-amber-400">
                          ${m.inputCostPerM.toFixed(2)} in / ${m.outputCostPerM.toFixed(2)} out
                        </span>
                      )}
                    </td>
                  ))}
                </tr>

                {/* Context Window */}
                <tr className="hover:bg-zinc-900/30">
                  <td className="p-3.5 font-sans font-medium text-zinc-400 bg-zinc-950/40">
                    Context Window
                  </td>
                  {models.map(m => (
                    <td key={m.id} className="p-3.5 border-l border-[#1f2430] font-bold text-zinc-200">
                      {m.contextWindow.toLocaleString()} tokens
                    </td>
                  ))}
                </tr>

                {/* Max Output Tokens */}
                <tr className="hover:bg-zinc-900/30">
                  <td className="p-3.5 font-sans font-medium text-zinc-400 bg-zinc-950/40">
                    Max Output Tokens
                  </td>
                  {models.map(m => (
                    <td key={m.id} className="p-3.5 border-l border-[#1f2430]">
                      {m.maxOutputTokens.toLocaleString()} tokens
                    </td>
                  ))}
                </tr>

                {/* Tool Calling */}
                <tr className="hover:bg-zinc-900/30">
                  <td className="p-3.5 font-sans font-medium text-zinc-400 bg-zinc-950/40">
                    Tool / Function Calling
                  </td>
                  {models.map(m => (
                    <td key={m.id} className="p-3.5 border-l border-[#1f2430]">
                      {m.supportsTools ? (
                        <span className="text-emerald-400 flex items-center space-x-1 font-sans">
                          <Check className="w-4 h-4" />
                          <span>Supported</span>
                        </span>
                      ) : (
                        <span className="text-zinc-500 font-sans">No</span>
                      )}
                    </td>
                  ))}
                </tr>

                {/* Vision / Multimodal */}
                <tr className="hover:bg-zinc-900/30">
                  <td className="p-3.5 font-sans font-medium text-zinc-400 bg-zinc-950/40">
                    Vision & Multimodal
                  </td>
                  {models.map(m => (
                    <td key={m.id} className="p-3.5 border-l border-[#1f2430]">
                      {m.supportsVision ? (
                        <span className="text-cyan-400 flex items-center space-x-1 font-sans">
                          <Check className="w-4 h-4" />
                          <span>Supported</span>
                        </span>
                      ) : (
                        <span className="text-zinc-500 font-sans">Text Only</span>
                      )}
                    </td>
                  ))}
                </tr>

                {/* Advanced Reasoning */}
                <tr className="hover:bg-zinc-900/30">
                  <td className="p-3.5 font-sans font-medium text-zinc-400 bg-zinc-950/40">
                    Chain-of-Thought Reasoning
                  </td>
                  {models.map(m => (
                    <td key={m.id} className="p-3.5 border-l border-[#1f2430]">
                      {m.supportsReasoning ? (
                        <span className="text-purple-400 flex items-center space-x-1 font-sans">
                          <Check className="w-4 h-4" />
                          <span>Active CoT</span>
                        </span>
                      ) : (
                        <span className="text-zinc-500 font-sans">Standard</span>
                      )}
                    </td>
                  ))}
                </tr>

                {/* License */}
                <tr className="hover:bg-zinc-900/30">
                  <td className="p-3.5 font-sans font-medium text-zinc-400 bg-zinc-950/40">
                    Licence Type
                  </td>
                  {models.map(m => (
                    <td key={m.id} className="p-3.5 border-l border-[#1f2430] font-sans text-xs">
                      {m.licenseInfo.licenseName}
                    </td>
                  ))}
                </tr>

                {/* Commercial Use */}
                <tr className="hover:bg-zinc-900/30">
                  <td className="p-3.5 font-sans font-medium text-zinc-400 bg-zinc-950/40">
                    Commercial Use
                  </td>
                  {models.map(m => (
                    <td key={m.id} className="p-3.5 border-l border-[#1f2430] font-sans">
                      {m.licenseInfo.commercialUseAllowed ? (
                        <span className="text-emerald-400">Permitted</span>
                      ) : (
                        <span className="text-amber-400">Non-Commercial / Research</span>
                      )}
                    </td>
                  ))}
                </tr>

                {/* Health & Latency */}
                <tr className="hover:bg-zinc-900/30">
                  <td className="p-3.5 font-sans font-medium text-zinc-400 bg-zinc-950/40">
                    Health & Latency
                  </td>
                  {models.map(m => (
                    <td key={m.id} className="p-3.5 border-l border-[#1f2430]">
                      <div className="flex items-center space-x-1.5 font-sans">
                        <span className={`w-2 h-2 rounded-full ${
                          m.isActive ? 'bg-cyan-400 animate-pulse' :
                          m.availabilityStatus === 'VERIFIED' ? 'bg-emerald-400' :
                          m.availabilityStatus === 'LOADED' ? 'bg-purple-400' :
                          m.availabilityStatus === 'AVAILABLE' ? 'bg-blue-400' :
                          m.availabilityStatus === 'RATE_LIMITED' ? 'bg-amber-400' :
                          m.availabilityStatus === 'UNAVAILABLE' || m.availabilityStatus === 'AUTHENTICATION_FAILED' ? 'bg-rose-400' :
                          'bg-zinc-600'
                        }`} />
                        <span className="capitalize text-zinc-200 font-mono text-[11px]">
                          {m.isActive ? 'ACTIVE' : m.availabilityStatus || m.healthStatus}
                        </span>
                        {m.latencyMs > 0 && (
                          <span className="text-zinc-400 font-mono text-[10px]">({m.latencyMs}ms)</span>
                        )}
                      </div>
                    </td>
                  ))}
                </tr>
              </tbody>
            </table>
          </div>
        </div>

        {/* Footer */}
        <div className="px-6 py-3 border-t border-[#1f2430] bg-zinc-950/80 flex items-center justify-end">
          <button
            onClick={onClose}
            className="px-4 py-1.5 rounded-lg bg-zinc-800 hover:bg-zinc-700 text-zinc-200 text-xs transition-colors"
          >
            Close Matrix
          </button>
        </div>
      </div>
    </div>
  )
}
