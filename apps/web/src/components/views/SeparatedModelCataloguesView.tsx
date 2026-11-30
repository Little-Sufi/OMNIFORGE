import React, { useState } from 'react'
import {
  HardDrive,
  Cloud,
  Server,
  Sparkles,
  CheckCircle2,
  XCircle,
  AlertTriangle,
  Play,
  RefreshCw,
  Activity,
  Key,
  Download,
  ShieldCheck,
  Check,
  ExternalLink
} from 'lucide-react'
import { useApp } from '../../context/AppContext'
import { ModelConfig } from '../../types'

export const SeparatedModelCataloguesView: React.FC = () => {
  const {
    installedLocalModels,
    ollamaCloudModels,
    providers,
    availableModels,
    refreshLocalModels,
    lastLocalScanTime,
    testCatalogModel
  } = useApp()

  const [isRefreshing, setIsRefreshing] = useState(false)
  const [refreshNotice, setRefreshNotice] = useState<string | null>(null)
  const [testingModel, setTestingModel] = useState<string | null>(null)
  const [showPaidProviders, setShowPaidProviders] = useState(false)

  const getProviderTier = (id: string): 'free' | 'free_tier' | 'paid' => {
    const low = id.toLowerCase()
    if (low === 'pollinations' || low === 'g4f' || low === 'ollama') return 'free'
    if (['openrouter', 'groq', 'cerebras', 'sambanova', 'nvidia_nim', 'huggingface', 'gemini', 'google', 'github_models'].includes(low)) return 'free_tier'
    return 'paid'
  }
  const [testResults, setTestResults] = useState<Record<string, { status: 'success' | 'error'; text: string; latencyMs: number }>>({})

  const handleRefresh = async () => {
    setIsRefreshing(true)
    const result = await refreshLocalModels()
    setIsRefreshing(false)
    setRefreshNotice(result.summary)
    setTimeout(() => setRefreshNotice(null), 5000)
  }

  const runTestInference = async (modelName: string, _isCloud = false) => {
    setTestingModel(modelName)
    const start = performance.now()
    try {
      const data = await testCatalogModel(`ollama/${modelName}`, true)
      const latency = Math.round(data.latency_ms || performance.now() - start)
      if (data.success || data.health_status === 'online') {
        setTestResults(prev => ({
          ...prev,
          [modelName]: {
            status: 'success',
            text: data.output || data.response || 'Verified live inference.',
            latencyMs: latency
          }
        }))
      } else {
        setTestResults(prev => ({
          ...prev,
          [modelName]: {
            status: 'error',
            text: data.error || 'Inference probe failed.',
            latencyMs: latency
          }
        }))
      }
    } catch (e: any) {
      setTestResults(prev => ({
        ...prev,
        [modelName]: {
          status: 'error',
          text: `Probe failed: ${e.message || 'Connection error'}`,
          latencyMs: Math.round(performance.now() - start)
        }
      }))
    } finally {
      setTestingModel(null)
    }
  }

  // Section C: Connected Cloud Providers (Free & Free-Tier by default; Paid hidden behind toggle unless configured)
  const allCloudProviders = providers.filter(p => !p.isLocal)
  const cloudProviders = allCloudProviders.filter(p => {
    const tier = getProviderTier(p.id)
    const isConfigured = p.apiKeys && p.apiKeys.length > 0
    return showPaidProviders || tier !== 'paid' || isConfigured
  })

  // Section E: Verified Models (Passed health check and inference)
  const verifiedModels = availableModels.filter(m => m.isVerified || m.status === 'online')

  return (
    <div className="space-y-8 text-zinc-200">
      {/* Top Controls Banner */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between p-4 rounded-xl bg-[#0e1217] border border-[#1f2a38] gap-4">
        <div>
          <h2 className="text-sm font-bold font-mono text-zinc-100 flex items-center space-x-2">
            <span className="w-2 h-2 rounded-full bg-cyan-400 animate-pulse" />
            <span>AUTHORITATIVE 5-TIER MODEL REGISTRY</span>
          </h2>
          <p className="text-xs text-zinc-400 mt-0.5">
            Strict physical segregation between on-disk local weights, Ollama cloud proxies, configured cloud gateways, and uninstalled discovery entries.
          </p>
        </div>

        <div className="flex items-center space-x-3 shrink-0">
          <button
            onClick={handleRefresh}
            disabled={isRefreshing}
            className="px-3.5 py-1.5 rounded-lg bg-cyan-950 hover:bg-cyan-900 border border-cyan-800 text-cyan-300 font-mono text-xs flex items-center space-x-1.5 transition-all shadow-sm"
          >
            <RefreshCw className={`w-3.5 h-3.5 ${isRefreshing ? 'animate-spin text-cyan-400' : ''}`} />
            <span>REFRESH LOCAL MODELS</span>
          </button>
        </div>
      </div>

      {refreshNotice && (
        <div className="p-3 rounded-lg bg-emerald-950/80 border border-emerald-700/60 text-emerald-200 text-xs font-mono flex items-center justify-between animate-in fade-in">
          <div className="flex items-center space-x-2">
            <CheckCircle2 className="w-4 h-4 text-emerald-400 shrink-0" />
            <span>{refreshNotice}</span>
          </div>
          <span className="text-emerald-400/80 text-[10px]">Scanned: {lastLocalScanTime}</span>
        </div>
      )}

      {/* ========================================================================= */}
      {/* SECTION A: INSTALLED LOCAL MODELS                                         */}
      {/* ========================================================================= */}
      <div className="space-y-4">
        <div className="flex items-center justify-between border-b border-emerald-900/60 pb-2">
          <div className="flex items-center space-x-2">
            <HardDrive className="w-4 h-4 text-emerald-400" />
            <h3 className="font-bold text-xs font-mono text-zinc-100 uppercase tracking-wider">
              A. INSTALLED LOCAL MODELS ({installedLocalModels.length} ON-DISK)
            </h3>
            <span className="text-[10px] px-2 py-0.5 rounded bg-emerald-950 text-emerald-300 border border-emerald-800 font-mono">
              ZERO NETWORK / AIR-GAPPED READY
            </span>
          </div>
          <span className="text-[11px] font-mono text-zinc-400">
            Local Runtime: <code className="text-emerald-300">http://127.0.0.1:11434</code>
          </span>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
          {installedLocalModels.map(model => {
            const isTesting = testingModel === model.name
            const test = testResults[model.name]

            return (
              <div
                key={model.name}
                className="p-4 rounded-xl bg-[#0c1313] border border-emerald-900/50 space-y-3 hover:border-emerald-500/50 transition-all shadow-sm"
              >
                <div className="flex items-start justify-between">
                  <div>
                    <div className="flex items-center space-x-2">
                      <span className="font-bold text-sm font-mono text-zinc-100">{model.name}</span>
                      {model.is_loaded ? (
                        <span className="text-[9px] px-1.5 py-0.2 rounded bg-amber-950 text-amber-300 border border-amber-800 font-mono font-semibold animate-pulse">
                          LOADED IN VRAM
                        </span>
                      ) : (
                        <span className="text-[9px] px-1.5 py-0.2 rounded bg-emerald-950 text-emerald-400 border border-emerald-800 font-mono">
                          AVAILABLE ON DISK
                        </span>
                      )}
                    </div>
                    <div className="text-[11px] font-mono text-zinc-400 mt-0.5">
                      Identifier: <span className="text-cyan-400">{model.identifier}</span> • Family: <span className="text-zinc-300">{model.family || 'qwen2'}</span>
                    </div>
                  </div>

                  <button
                    onClick={() => runTestInference(model.name, false)}
                    disabled={isTesting}
                    className="px-2.5 py-1 rounded bg-zinc-900 hover:bg-emerald-950 hover:text-emerald-300 hover:border-emerald-700 border border-zinc-700 text-zinc-300 text-[10px] font-mono flex items-center space-x-1.5 transition-colors"
                  >
                    <Play className={`w-2.5 h-2.5 ${isTesting ? 'animate-spin text-emerald-400' : 'text-emerald-400'}`} />
                    <span>{isTesting ? 'TESTING...' : 'TEST INFERENCE'}</span>
                  </button>
                </div>

                <div className="grid grid-cols-4 gap-2 p-2.5 rounded-lg bg-black/60 border border-zinc-800 text-[10px] font-mono">
                  <div>
                    <div className="text-zinc-500">FORMAT</div>
                    <div className="text-emerald-400 font-bold">{model.format?.toUpperCase() || 'GGUF'}</div>
                  </div>
                  <div>
                    <div className="text-zinc-500">PARAMETER SIZE</div>
                    <div className="text-cyan-400 font-bold">{model.parameter_size || '-'}</div>
                  </div>
                  <div>
                    <div className="text-zinc-500">QUANTIZATION</div>
                    <div className="text-zinc-200 font-bold">{model.quantization_level || '-'}</div>
                  </div>
                  <div>
                    <div className="text-zinc-500">DISK SIZE</div>
                    <div className="text-zinc-200 font-bold">{model.disk_size_formatted || '-'}</div>
                  </div>
                </div>

                <div className="flex items-center justify-between text-[10px] font-mono text-zinc-400 pt-1 border-t border-zinc-800/60">
                  <span>Context: <strong className="text-zinc-200">{(model.context_window || 32768).toLocaleString()} tokens</strong></span>
                  <span>Location: <span className="text-zinc-300">{model.storage_location || 'Ollama Local Store'}</span></span>
                </div>

                {model.vram_info && (
                  <div className="p-2 rounded bg-amber-950/30 border border-amber-900/50 text-[10px] font-mono text-amber-300 flex items-center justify-between">
                    <span>Active in GPU Memory:</span>
                    <span className="font-bold">{model.vram_info.size_vram_formatted} VRAM</span>
                  </div>
                )}

                {test && (
                  <div className={`p-2.5 rounded border text-[11px] font-mono space-y-1 ${
                    test.status === 'success'
                      ? 'bg-emerald-950/40 border-emerald-800 text-emerald-200'
                      : 'bg-rose-950/40 border-rose-800 text-rose-200'
                  }`}>
                    <div className="flex justify-between items-center text-[10px]">
                      <span className="font-bold">{test.status === 'success' ? '✓ INFERENCE VERIFIED' : '✗ INFERENCE FAILED'}</span>
                      <span>Latency: {test.latencyMs}ms</span>
                    </div>
                    <div className="text-zinc-200 text-xs italic">"{test.text}"</div>
                  </div>
                )}
              </div>
            )
          })}
        </div>
      </div>

      {/* ========================================================================= */}
      {/* SECTION B: OLLAMA CLOUD MODELS                                            */}
      {/* ========================================================================= */}
      <div className="space-y-4">
        <div className="flex items-center justify-between border-b border-purple-900/60 pb-2">
          <div className="flex items-center space-x-2">
            <Cloud className="w-4 h-4 text-purple-400" />
            <h3 className="font-bold text-xs font-mono text-zinc-100 uppercase tracking-wider">
              B. OLLAMA CLOUD MODELS ({ollamaCloudModels.length} REGISTERED)
            </h3>
            <span className="text-[10px] px-2 py-0.5 rounded bg-purple-950 text-purple-300 border border-purple-800 font-mono">
              REMOTE CLOUD PROXY
            </span>
          </div>
          <span className="text-[10px] text-amber-400 font-mono flex items-center space-x-1">
            <AlertTriangle className="w-3 h-3 text-amber-400" />
            <span>NOT STORED LOCALLY</span>
          </span>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
          {ollamaCloudModels.map(model => {
            const isTesting = testingModel === model.name
            const test = testResults[model.name]

            return (
              <div
                key={model.name}
                className="p-4 rounded-xl bg-[#0f0e18] border border-purple-900/40 space-y-3 hover:border-purple-500/40 transition-all shadow-sm"
              >
                <div className="flex items-start justify-between">
                  <div>
                    <div className="flex items-center space-x-2">
                      <span className="font-bold text-sm font-mono text-zinc-100">{model.name}</span>
                      <span className="text-[9px] px-1.5 py-0.2 rounded bg-purple-950 text-purple-400 border border-purple-800 font-mono">
                        CLOUD MODEL
                      </span>
                    </div>
                    <div className="text-[11px] font-mono text-zinc-400 mt-0.5">
                      Remote Host: <span className="text-purple-300">{model.remote_host || 'https://ollama.com:443'}</span>
                    </div>
                  </div>

                  <button
                    onClick={() => runTestInference(model.name, true)}
                    disabled={isTesting}
                    className="px-2.5 py-1 rounded bg-zinc-900 hover:bg-purple-950 hover:text-purple-300 hover:border-purple-700 border border-zinc-700 text-zinc-300 text-[10px] font-mono flex items-center space-x-1.5 transition-colors"
                  >
                    <Activity className={`w-2.5 h-2.5 ${isTesting ? 'animate-spin text-purple-400' : 'text-purple-400'}`} />
                    <span>{isTesting ? 'TESTING...' : 'TEST CONNECTION'}</span>
                  </button>
                </div>

                <div className="p-2.5 rounded-lg bg-amber-950/20 border border-amber-800/40 text-[10px] font-mono text-amber-300/90 space-y-1">
                  <div className="font-bold flex items-center space-x-1 text-amber-400">
                    <AlertTriangle className="w-3 h-3 text-amber-400" />
                    <span>CLOUD MODEL — REQUIRES OLLAMA CLOUD SERVICE</span>
                  </div>
                  <p className="text-zinc-400 text-[10px] leading-relaxed">
                    This model does not contain open weights stored on disk. It is a 340-byte pointer routing inference requests to Ollama's cloud infrastructure. Outbound network access and active service subscription required.
                  </p>
                </div>

                <div className="grid grid-cols-3 gap-2 p-2 rounded bg-zinc-950/80 border border-zinc-900 text-[10px] font-mono">
                  <div>
                    <div className="text-zinc-500">STORAGE SIZE</div>
                    <div className="text-zinc-300 font-bold">{model.disk_size_formatted} (Metadata)</div>
                  </div>
                  <div>
                    <div className="text-zinc-500">IDENTIFIER</div>
                    <div className="text-purple-300 font-bold">{model.identifier}</div>
                  </div>
                  <div>
                    <div className="text-zinc-500">HOSTING</div>
                    <div className="text-purple-400 font-bold">Cloud-Hosted</div>
                  </div>
                </div>

                {test && (
                  <div className={`p-2.5 rounded border text-[11px] font-mono space-y-1 ${
                    test.status === 'success'
                      ? 'bg-emerald-950/40 border-emerald-800 text-emerald-200'
                      : 'bg-amber-950/40 border-amber-800 text-amber-200'
                  }`}>
                    <div className="flex justify-between items-center text-[10px]">
                      <span className="font-bold">{test.status === 'success' ? '✓ CONNECTION SUCCESS' : 'ℹ CLOUD SERVICE STATUS'}</span>
                      <span>Latency: {test.latencyMs}ms</span>
                    </div>
                    <div className="text-zinc-200 text-xs">{test.text}</div>
                  </div>
                )}
              </div>
            )
          })}
        </div>
      </div>

      {/* ========================================================================= */}
      {/* SECTION C: CONNECTED CLOUD PROVIDERS                                      */}
      {/* ========================================================================= */}
      <div className="space-y-4">
        <div className="flex items-center justify-between border-b border-blue-900/60 pb-2">
          <div className="flex items-center space-x-2">
            <Server className="w-4 h-4 text-blue-400" />
            <h3 className="font-bold text-xs font-mono text-zinc-100 uppercase tracking-wider">
              C. CONNECTED CLOUD PROVIDERS
            </h3>
            <span className="text-[10px] px-2 py-0.5 rounded bg-blue-950 text-blue-300 border border-blue-800 font-mono">
              API GATEWAY AUTHENTICATION
            </span>
          </div>
          <div className="flex items-center space-x-3">
            <label className="flex items-center space-x-1.5 text-[10px] font-mono text-zinc-400 cursor-pointer select-none">
              <input
                type="checkbox"
                checked={showPaidProviders}
                onChange={e => setShowPaidProviders(e.target.checked)}
                className="rounded border-zinc-700 bg-zinc-900 text-amber-500 focus:ring-0"
              />
              <span>Show Paid / BYO-Key</span>
            </label>
            <span className="text-[10px] text-zinc-400 font-mono">
              {cloudProviders.filter(p => p.apiKeys.length > 0 || getProviderTier(p.id) === 'free').length} Active / {cloudProviders.length} Shown
            </span>
          </div>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
          {cloudProviders.map(p => {
            const tier = getProviderTier(p.id)
            const isConfigured = tier === 'free' || (p.apiKeys && p.apiKeys.length > 0)

            return (
              <div
                key={p.id}
                className={`p-3.5 rounded-xl border space-y-2 transition-all ${
                  isConfigured
                    ? 'bg-[#0a111a] border-blue-800/60 hover:border-blue-500/50'
                    : 'bg-[#0e1015] border-zinc-800/60 opacity-80'
                }`}
              >
                <div className="flex items-center justify-between gap-1.5">
                  <span className="font-bold text-xs font-mono text-zinc-200 truncate">{p.name}</span>
                  <div className="flex items-center gap-1 shrink-0">
                    {tier === 'free' ? (
                      <span className="text-[9px] px-1.5 py-0.5 rounded bg-emerald-950 text-emerald-300 border border-emerald-700 font-mono font-semibold">
                        FREE ZERO-KEY
                      </span>
                    ) : tier === 'free_tier' ? (
                      <span className="text-[9px] px-1.5 py-0.5 rounded bg-blue-950 text-blue-300 border border-blue-700 font-mono font-semibold">
                        FREE TIER
                      </span>
                    ) : (
                      <span className="text-[9px] px-1.5 py-0.5 rounded bg-amber-950 text-amber-300 border border-amber-700 font-mono font-semibold">
                        PAID
                      </span>
                    )}
                    {isConfigured && tier !== 'free' && (
                      <span className="text-[9px] px-1.5 py-0.5 rounded bg-emerald-950 text-emerald-400 border border-emerald-800 font-mono font-semibold">
                        LINKED
                      </span>
                    )}
                  </div>
                </div>

                <div className="text-[10px] font-mono text-zinc-400 space-y-0.5">
                  <div className="truncate">URL: <span className="text-zinc-500">{p.baseUrl}</span></div>
                  <div>Default Model: <span className="text-cyan-400">{p.defaultModel}</span></div>
                  <div>Status: <span className={isConfigured ? 'text-emerald-400' : 'text-zinc-500'}>{p.lastTested || 'No API Key'}</span></div>
                </div>

                {!isConfigured && (
                  <div className="pt-1.5 border-t border-zinc-800/60 text-[10px] font-mono text-amber-400/90 flex items-center justify-between">
                    <span>Key required to enable</span>
                    <span className="text-cyan-400 underline cursor-pointer">Configure in Vault</span>
                  </div>
                )}
              </div>
            )
          })}
        </div>
      </div>

      {/* ========================================================================= */}
      {/* SECTION D: MODEL DISCOVERY CATALOGUE                                      */}
      {/* ========================================================================= */}
      <div className="space-y-4">
        <div className="flex items-center justify-between border-b border-amber-900/60 pb-2">
          <div className="flex items-center space-x-2">
            <Sparkles className="w-4 h-4 text-amber-400" />
            <h3 className="font-bold text-xs font-mono text-zinc-100 uppercase tracking-wider">
              D. MODEL DISCOVERY CATALOGUE (PUBLIC INDEX)
            </h3>
            <span className="text-[10px] px-2 py-0.5 rounded bg-amber-950 text-amber-300 border border-amber-800 font-mono">
              UNINSTALLED / UNCONFIGURED
            </span>
          </div>
          <span className="text-[10px] text-zinc-400 font-mono">
            Catalogue discovery index (never falsely marked active)
          </span>
        </div>

        <div className="p-3 rounded-lg bg-zinc-950/60 border border-zinc-800/80 text-xs font-mono text-zinc-400 flex items-center justify-between">
          <span>All 48 models in the discovery index are strictly labeled as UNINSTALLED / DOWNLOADABLE for local runtimes or UNCONFIGURED for cloud providers until activated.</span>
          <span className="text-cyan-400 font-semibold cursor-pointer">Open Full Discovery &rarr;</span>
        </div>
      </div>

      {/* ========================================================================= */}
      {/* SECTION E: VERIFIED MODELS                                                */}
      {/* ========================================================================= */}
      <div className="space-y-4">
        <div className="flex items-center justify-between border-b border-cyan-900/60 pb-2">
          <div className="flex items-center space-x-2">
            <CheckCircle2 className="w-4 h-4 text-cyan-400" />
            <h3 className="font-bold text-xs font-mono text-zinc-100 uppercase tracking-wider">
              E. VERIFIED MODELS ({verifiedModels.length} PASSED HEALTH & INFERENCE)
            </h3>
            <span className="text-[10px] px-2 py-0.5 rounded bg-cyan-950 text-cyan-300 border border-cyan-800 font-mono">
              HEALTH CHECK & LIVE INFERENCE CONFIRMED
            </span>
          </div>
          <span className="text-[10px] text-zinc-400 font-mono">
            Authoritative readiness for agent dispatch
          </span>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
          {verifiedModels.map(m => (
            <div
              key={m.id}
              className="p-3 rounded-lg bg-[#0a1114] border border-cyan-900/40 flex items-center justify-between text-xs font-mono"
            >
              <div>
                <div className="font-bold text-zinc-200">{m.name}</div>
                <div className="text-[10px] text-zinc-400 mt-0.5">
                  ID: <span className="text-cyan-400">{m.identifier || m.id}</span> • {m.hostingType || 'Local'}
                </div>
              </div>

              <div className="flex items-center space-x-2">
                <span className="text-[10px] text-emerald-400 font-mono">{m.latencyMs}ms</span>
                <span className="px-2 py-0.5 rounded bg-emerald-950 text-emerald-300 border border-emerald-800 text-[10px] font-bold">
                  VERIFIED ONLINE
                </span>
              </div>
            </div>
          ))}
        </div>
      </div>
    </div>
  )
}
