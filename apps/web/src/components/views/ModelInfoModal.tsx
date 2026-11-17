import React from 'react'
import {
  X,
  Shield,
  FileText,
  Lock,
  Database,
  Building,
  Cpu,
  Layers,
  CheckCircle,
  AlertTriangle,
  ExternalLink,
  Sparkles,
  Zap
} from 'lucide-react'
import { DiscoveredModelEntity } from '../../types'

interface ModelInfoModalProps {
  model: DiscoveredModelEntity | null
  isOpen: boolean
  onClose: () => void
  onAssignAgent?: (modelId: string, role: string) => void
  onToggleFavorite?: (modelId: string) => void
}

export const ModelInfoModal: React.FC<ModelInfoModalProps> = ({
  model,
  isOpen,
  onClose,
  onAssignAgent,
  onToggleFavorite
}) => {
  if (!isOpen || !model) return null

  const isFree = model.inputCostPerM === 0 && model.outputCostPerM === 0

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/75 backdrop-blur-sm p-4 animate-in fade-in duration-200">
      <div className="w-full max-w-3xl bg-[#0e1015] border border-[#1f2430] rounded-xl shadow-2xl overflow-hidden flex flex-col max-h-[90vh]">
        {/* Header */}
        <div className="flex items-center justify-between px-6 py-4 border-b border-[#1f2430] bg-zinc-950/60">
          <div className="flex items-center space-x-3">
            <div className="w-10 h-10 rounded-lg bg-cyan-950/50 border border-cyan-800/80 flex items-center justify-center">
              <Cpu className="w-5 h-5 text-cyan-400" />
            </div>
            <div>
              <div className="flex items-center space-x-2">
                <h2 className="text-base font-bold text-zinc-100">{model.name}</h2>
                <span className="text-[10px] px-2 py-0.5 rounded bg-zinc-800 text-zinc-300 font-mono">
                  {model.providerName}
                </span>
                {model.isFavorite && (
                  <span className="text-[10px] px-2 py-0.5 rounded bg-amber-950 text-amber-300 border border-amber-800">
                    ★ Favorite
                  </span>
                )}
              </div>
              <p className="text-xs text-zinc-400 font-mono mt-0.5">{model.id}</p>
            </div>
          </div>
          <button
            onClick={onClose}
            className="p-1.5 rounded-lg text-zinc-400 hover:text-zinc-200 hover:bg-zinc-800 transition-colors"
          >
            <X className="w-5 h-5" />
          </button>
        </div>

        {/* Content Body */}
        <div className="flex-1 overflow-y-auto p-6 space-y-6 text-xs text-zinc-300">
          {/* Access Classification Banner */}
          <div className="p-3.5 rounded-lg bg-zinc-900/90 border border-zinc-800 flex items-start space-x-3">
            <Shield className="w-5 h-5 text-cyan-400 shrink-0 mt-0.5" />
            <div className="flex-1">
              <div className="flex items-center space-x-2">
                <span className="font-semibold text-cyan-300">{model.accessClassification}</span>
                {isFree ? (
                  <span className="text-[10px] px-1.5 py-0.2 rounded bg-emerald-950 text-emerald-400 border border-emerald-800 font-mono">
                    100% FREE
                  </span>
                ) : (
                  <span className="text-[10px] px-1.5 py-0.2 rounded bg-amber-950 text-amber-400 border border-amber-800 font-mono">
                    COMMERCIAL
                  </span>
                )}
              </div>
              <p className="text-zinc-400 mt-1 leading-relaxed">
                {model.accessRequirementsDescription}
              </p>
            </div>
          </div>

          {/* Model Description */}
          <div>
            <h3 className="text-xs font-semibold text-zinc-200 uppercase tracking-wider mb-2 flex items-center space-x-1.5">
              <FileText className="w-3.5 h-3.5 text-zinc-400" />
              <span>Description & Architecture</span>
            </h3>
            <p className="text-zinc-300 leading-relaxed bg-[#090a0d] p-3 rounded-lg border border-[#1f2430]">
              {model.description || 'No extended architecture summary provided.'}
            </p>
          </div>

          {/* Categories Grid */}
          <div>
            <h3 className="text-xs font-semibold text-zinc-200 uppercase tracking-wider mb-2 flex items-center space-x-1.5">
              <Layers className="w-3.5 h-3.5 text-zinc-400" />
              <span>Assigned Categories ({model.categories.length})</span>
            </h3>
            <div className="flex flex-wrap gap-1.5">
              {model.categories.map((cat, idx) => (
                <span
                  key={idx}
                  className="px-2.5 py-1 rounded-md bg-zinc-800/80 border border-zinc-700 text-zinc-200 text-[11px] font-medium"
                >
                  {cat}
                </span>
              ))}
            </div>
          </div>

          {/* Technical Specifications */}
          <div>
            <h3 className="text-xs font-semibold text-zinc-200 uppercase tracking-wider mb-2 flex items-center space-x-1.5">
              <Zap className="w-3.5 h-3.5 text-amber-400" />
              <span>Technical Specifications</span>
            </h3>
            <div className="grid grid-cols-2 sm:grid-cols-4 gap-2.5">
              <div className="bg-[#090a0d] p-2.5 rounded-lg border border-[#1f2430]">
                <span className="text-[10px] text-zinc-500 block uppercase">Context Window</span>
                <span className="text-sm font-bold text-zinc-200 font-mono">
                  {model.contextWindow.toLocaleString()} tokens
                </span>
              </div>
              <div className="bg-[#090a0d] p-2.5 rounded-lg border border-[#1f2430]">
                <span className="text-[10px] text-zinc-500 block uppercase">Max Output Tokens</span>
                <span className="text-sm font-bold text-zinc-200 font-mono">
                  {model.maxOutputTokens.toLocaleString()} tokens
                </span>
              </div>
              <div className="bg-[#090a0d] p-2.5 rounded-lg border border-[#1f2430]">
                <span className="text-[10px] text-zinc-500 block uppercase">Token Cost</span>
                <span className="text-sm font-bold text-emerald-400 font-mono">
                  {isFree ? '$0.00 / 1M' : `$${model.inputCostPerM.toFixed(2)} in / $${model.outputCostPerM.toFixed(2)} out`}
                </span>
              </div>
              <div className="bg-[#090a0d] p-2.5 rounded-lg border border-[#1f2430]">
                <span className="text-[10px] text-zinc-500 block uppercase">Parameter Size</span>
                <span className="text-sm font-bold text-zinc-200 font-mono">
                  {model.parameterSize || 'Cloud Scaled'}
                </span>
              </div>
            </div>
          </div>

          {/* Capabilities Matrix */}
          <div>
            <h3 className="text-xs font-semibold text-zinc-200 uppercase tracking-wider mb-2">
              Supported Capabilities
            </h3>
            <div className="grid grid-cols-2 sm:grid-cols-4 gap-2 text-xs">
              <div className={`p-2 rounded border flex items-center space-x-2 ${
                model.supportsTools ? 'bg-emerald-950/20 border-emerald-800/50 text-emerald-300' : 'bg-zinc-900 border-zinc-800 text-zinc-500'
              }`}>
                <CheckCircle className="w-3.5 h-3.5 shrink-0" />
                <span>Tool / Function Calling</span>
              </div>
              <div className={`p-2 rounded border flex items-center space-x-2 ${
                model.supportsVision ? 'bg-cyan-950/20 border-cyan-800/50 text-cyan-300' : 'bg-zinc-900 border-zinc-800 text-zinc-500'
              }`}>
                <CheckCircle className="w-3.5 h-3.5 shrink-0" />
                <span>Vision / Multimodal</span>
              </div>
              <div className={`p-2 rounded border flex items-center space-x-2 ${
                model.supportsReasoning ? 'bg-purple-950/20 border-purple-800/50 text-purple-300' : 'bg-zinc-900 border-zinc-800 text-zinc-500'
              }`}>
                <CheckCircle className="w-3.5 h-3.5 shrink-0" />
                <span>Advanced Reasoning (CoT)</span>
              </div>
              <div className={`p-2 rounded border flex items-center space-x-2 ${
                model.supportsJsonSchema ? 'bg-blue-950/20 border-blue-800/50 text-blue-300' : 'bg-zinc-900 border-zinc-800 text-zinc-500'
              }`}>
                <CheckCircle className="w-3.5 h-3.5 shrink-0" />
                <span>Strict JSON Schema</span>
              </div>
            </div>
          </div>

          {/* Privacy, Licensing & Governance (Section 8) */}
          <div className="border-t border-[#1f2430] pt-4">
            <h3 className="text-xs font-semibold text-zinc-200 uppercase tracking-wider mb-3 flex items-center space-x-1.5">
              <Lock className="w-3.5 h-3.5 text-indigo-400" />
              <span>Privacy, Licensing & Enterprise Governance</span>
            </h3>

            <div className="bg-[#090a0d] rounded-lg border border-[#1f2430] divide-y divide-[#1f2430]">
              <div className="p-3 flex items-start justify-between">
                <div>
                  <span className="text-[11px] text-zinc-400 block font-medium">Model Licence</span>
                  <span className="text-zinc-200 font-semibold mt-0.5 block">
                    {model.licenseInfo.licenseName}
                  </span>
                </div>
                {model.licenseInfo.licenseUrl && (
                  <a
                    href={model.licenseInfo.licenseUrl}
                    target="_blank"
                    rel="noopener noreferrer"
                    className="text-xs text-cyan-400 hover:text-cyan-300 flex items-center space-x-1"
                  >
                    <span>View License</span>
                    <ExternalLink className="w-3 h-3" />
                  </a>
                )}
              </div>

              <div className="p-3 grid grid-cols-1 sm:grid-cols-2 gap-4">
                <div>
                  <span className="text-[11px] text-zinc-400 block font-medium">Commercial Use Permission</span>
                  <div className="flex items-center space-x-1.5 mt-1">
                    {model.licenseInfo.commercialUseAllowed ? (
                      <>
                        <CheckCircle className="w-4 h-4 text-emerald-400" />
                        <span className="text-emerald-300">Permitted under licence terms</span>
                      </>
                    ) : (
                      <>
                        <AlertTriangle className="w-4 h-4 text-amber-400" />
                        <span className="text-amber-300">Research & non-commercial only</span>
                      </>
                    )}
                  </div>
                </div>

                <div>
                  <span className="text-[11px] text-zinc-400 block font-medium">Model Origin</span>
                  <span className="text-zinc-200 mt-1 block font-mono">
                    {model.licenseInfo.modelOrigin}
                  </span>
                </div>
              </div>

              <div className="p-3">
                <span className="text-[11px] text-zinc-400 block font-medium">Data Retention Policy</span>
                <p className="text-zinc-300 text-xs mt-1 leading-relaxed">
                  {model.licenseInfo.dataRetentionPolicy || 'Ephemeral execution. No persistent storage declared by provider.'}
                </p>
              </div>

              <div className="p-3">
                <span className="text-[11px] text-zinc-400 block font-medium">Training Data Policy</span>
                <p className="text-zinc-300 text-xs mt-1 leading-relaxed">
                  {model.licenseInfo.trainingDataPolicy || 'Provider states user inputs and API outputs are not used for foundation model training.'}
                </p>
              </div>

              <div className="p-3 flex items-center justify-between">
                <div>
                  <span className="text-[11px] text-zinc-400 block font-medium">Required Authentication</span>
                  <span className="text-zinc-200 mt-0.5 block font-mono text-[11px]">
                    {model.licenseInfo.requiredAuthentication}
                  </span>
                </div>
                <div className="text-right">
                  <span className="text-[11px] text-zinc-400 block font-medium">Hosting Provider</span>
                  <span className="text-zinc-200 mt-0.5 block font-mono text-[11px]">
                    {model.licenseInfo.hostingProvider}
                  </span>
                </div>
              </div>
            </div>
          </div>
        </div>

        {/* Footer Actions */}
        <div className="px-6 py-3 border-t border-[#1f2430] bg-zinc-950/80 flex items-center justify-between">
          <div className="flex items-center space-x-2">
            {onToggleFavorite && (
              <button
                onClick={() => onToggleFavorite(model.id)}
                className={`px-3 py-1.5 rounded-lg text-xs font-medium border transition-colors ${
                  model.isFavorite
                    ? 'bg-amber-950/40 border-amber-800 text-amber-300 hover:bg-amber-900/60'
                    : 'bg-zinc-900 border-zinc-700 text-zinc-300 hover:bg-zinc-800'
                }`}
              >
                {model.isFavorite ? '★ Favorited' : '☆ Add to Favorites'}
              </button>
            )}
          </div>

          <div className="flex items-center space-x-2">
            <button
              onClick={onClose}
              className="px-4 py-1.5 rounded-lg bg-zinc-800 hover:bg-zinc-700 text-zinc-200 text-xs transition-colors"
            >
              Close
            </button>
          </div>
        </div>
      </div>
    </div>
  )
}
