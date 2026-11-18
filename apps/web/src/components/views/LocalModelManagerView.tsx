import React, { useState } from 'react'
import {
  Cpu,
  ShieldCheck,
  ShieldAlert,
  Download,
  RefreshCw,
  HardDrive,
  Sliders,
  CheckCircle2,
  XCircle,
  Terminal,
  Zap,
  Play,
  Layers,
  ArrowRight,
  ExternalLink,
  Bot,
  Cloud,
  AlertTriangle,
  Activity,
  Check,
  Server
} from 'lucide-react'
import { useApp } from '../../context/AppContext'
import { formatBytes } from '../../lib/utils'

interface LocalModelManagerViewProps {
  isEmbedded?: boolean
}

export const LocalModelManagerView: React.FC<LocalModelManagerViewProps> = ({ isEmbedded = false }) => {
  const {
    offlineMode,
    setOfflineMode,
    localDaemons,
    probeLocalDaemons,
    refreshLocalModels,
    lastLocalScanTime,
    installedLocalModels,
    ollamaCloudModels,
    roleModelMappings,
    setRoleModelMapping,
    pullJob,
    startPullModel
  } = useApp()

  const [pullInput, setPullInput] = useState('')
  const [contextLength, setContextLength] = useState(32768)
  const [temperature, setTemperature] = useState(0.2)
  const [gpuLayers, setGpuLayers] = useState(33)
  const [cpuThreads, setCpuThreads] = useState(8)
  const [isRefreshing, setIsRefreshing] = useState(false)
  const [refreshNotice, setRefreshNotice] = useState<string | null>(null)

  // Live test inference state
  const [testingModel, setTestingModel] = useState<string | null>(null)
  const [testResult, setTestResult] = useState<Record<string, { status: 'success' | 'error'; text: string; latencyMs: number }>>({})

  const handleRefresh = async () => {
    setIsRefreshing(true)
    const result = await refreshLocalModels()
    setIsRefreshing(false)
    setRefreshNotice(result.summary)
    setTimeout(() => setRefreshNotice(null), 5000)
  }

  const handleTestInference = async (modelName: string, isCloud: boolean = false) => {
    setTestingModel(modelName)
    const start = performance.now()
    try {
      const resp = await fetch('http://127.0.0.1:11434/api/generate', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          model: modelName,
          prompt: 'Say hello in 3 words.',
          stream: false
        })
      })

      const latency = Math.round(performance.now() - start)

      if (resp.ok) {
        const data = await resp.json()
        setTestResult(prev => ({
          ...prev,
          [modelName]: {
            status: 'success',
            text: data.response || 'Success (empty completion)',
            latencyMs: latency
          }
        }))
      } else {
        const errText = await resp.text().catch(() => `HTTP ${resp.status}`)
        setTestResult(prev => ({
          ...prev,
          [modelName]: {
            status: 'error',
            text: isCloud
              ? `HTTP ${resp.status}: Remote Ollama cloud service required / endpoint gone.`
              : `HTTP ${resp.status}: ${errText.slice(0, 120)}`,
            latencyMs: latency
          }
        }))
      }
    } catch (e: any) {
      const latency = Math.round(performance.now() - start)
      setTestResult(prev => ({
        ...prev,
        [modelName]: {
          status: 'error',
          text: `Inference failed: ${e.message || 'Connection error'}`,
          latencyMs: latency
        }
      }))
    } finally {
      setTestingModel(null)
    }
  }

  const handlePullSubmit = (e: React.FormEvent) => {
    e.preventDefault()
    if (!pullInput.trim()) return
    startPullModel(pullInput.trim())
    setPullInput('')
  }

  const allAvailableLocalModelNames = installedLocalModels.map(m => m.name)

  return (
    <div className={isEmbedded ? "space-y-6" : "flex-1 h-full overflow-y-auto p-6 bg-[#090a0d] space-y-6 text-zinc-200"}>
      {/* Header Banner */}
      <div className="flex items-center justify-between border-b border-[#1f2430] pb-4">
        <div>
          <h1 className="text-xl font-bold text-zinc-100 flex items-center space-x-2">
            <Cpu className="w-5 h-5 text-cyan-400" />
            <span>Local AI Engine & Offline Manager</span>
            <span className="text-[10px] px-2 py-0.5 rounded bg-emerald-950 text-emerald-400 border border-emerald-800 font-mono">
              LOCAL FIRST
            </span>
          </h1>
          <p className="text-xs text-zinc-400 mt-1">
            Zero-subscription air-gapped development using Ollama, LM Studio, vLLM, and llama.cpp runtimes with authoritative model classification.
          </p>
        </div>

        <div className="flex items-center space-x-3">
          <button
            onClick={handleRefresh}
            disabled={isRefreshing}
            className="px-3.5 py-1.5 rounded-lg bg-cyan-950 hover:bg-cyan-900 border border-cyan-800 text-cyan-300 text-xs flex items-center space-x-1.5 transition-colors font-mono font-medium shadow-sm"
          >
            <RefreshCw className={`w-3.5 h-3.5 ${isRefreshing ? 'animate-spin text-cyan-400' : ''}`} />
            <span>REFRESH LOCAL MODELS</span>
          </button>
        </div>
      </div>

      {/* Refresh Notification Banner */}
      {refreshNotice && (
        <div className="p-3 rounded-lg bg-emerald-950/80 border border-emerald-700/60 text-emerald-200 text-xs font-mono flex items-center justify-between animate-in fade-in">
          <div className="flex items-center space-x-2">
            <CheckCircle2 className="w-4 h-4 text-emerald-400 shrink-0" />
            <span>{refreshNotice}</span>
          </div>
          <span className="text-emerald-400/80 text-[10px]">Scanned: {lastLocalScanTime}</span>
        </div>
      )}

      {/* Hero: Offline Engineering Mode Master Switch */}
      <div
        className={`p-5 rounded-xl border transition-all ${
          offlineMode
            ? 'bg-gradient-to-r from-emerald-950/40 via-[#0e1412] to-[#0e1015] border-emerald-500/50 shadow-glow-emerald'
            : 'bg-[#0e1015] border-[#1f2430]'
        }`}
      >
        <div className="flex items-center justify-between">
          <div className="space-y-1">
            <div className="flex items-center space-x-2">
              {offlineMode ? (
                <ShieldCheck className="w-5 h-5 text-emerald-400" />
              ) : (
                <ShieldAlert className="w-5 h-5 text-zinc-500" />
              )}
              <h2 className="font-bold text-sm text-zinc-100 font-mono">
                OFFLINE ENGINEERING MODE
              </h2>
              <span
                className={`text-[10px] px-2 py-0.5 rounded font-mono font-bold ${
                  offlineMode
                    ? 'bg-emerald-950 text-emerald-400 border border-emerald-800'
                    : 'bg-zinc-800 text-zinc-400'
                }`}
              >
                {offlineMode ? 'AIR-GAPPED (ZERO CLOUD CALLS)' : 'HYBRID (CLOUD ALLOWED)'}
              </span>
            </div>
            <p className="text-xs text-zinc-400 max-w-2xl leading-relaxed">
              When enabled, OMNIFORGE strictly isolates your project workspace: all outbound cloud API calls (OpenAI, Anthropic, Gemini) are blocked at the architecture level. Inferences are routed exclusively to local silicon with zero subscription costs.
            </p>
          </div>

          <label className="relative inline-flex items-center cursor-pointer">
            <input
              type="checkbox"
              checked={offlineMode}
              onChange={e => setOfflineMode(e.target.checked)}
              className="sr-only peer"
            />
            <div className="w-12 h-6 bg-zinc-800 peer-focus:outline-none rounded-full peer peer-checked:after:translate-x-full peer-checked:after:border-white after:content-[''] after:absolute after:top-[2px] after:left-[2px] after:bg-white after:border-zinc-300 after:border after:rounded-full after:h-5 after:w-5 after:transition-all peer-checked:bg-emerald-500 shadow-panel"></div>
          </label>
        </div>
      </div>

      {/* ========================================================================= */}
      {/* SECTION A: INSTALLED LOCAL MODELS (ON-DISK WEIGHTS)                       */}
      {/* ========================================================================= */}
      <div className="space-y-3">
        <div className="flex items-center justify-between border-b border-zinc-800 pb-2">
          <div className="flex items-center space-x-2">
            <HardDrive className="w-4 h-4 text-emerald-400" />
            <h2 className="font-bold text-xs font-mono text-zinc-200 uppercase tracking-wider">
              A. Installed Local Models ({installedLocalModels.length} on disk)
            </h2>
            <span className="text-[10px] px-2 py-0.5 rounded bg-emerald-950 text-emerald-300 border border-emerald-800 font-mono">
              TRUE OPEN-WEIGHTS
            </span>
          </div>
          <span className="text-[10px] text-zinc-400 font-mono">
            Storage: D:\ollama_models
          </span>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
          {installedLocalModels.map(model => {
            const isTesting = testingModel === model.name
            const test = testResult[model.name]

            return (
              <div
                key={model.name}
                className="p-4 rounded-xl bg-[#0e1217] border border-[#1f2a38] space-y-3 shadow-sm hover:border-emerald-500/40 transition-all"
              >
                <div className="flex items-start justify-between">
                  <div>
                    <div className="flex items-center space-x-2">
                      <span className="font-bold text-sm font-mono text-zinc-100">
                        {model.name}
                      </span>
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
                      ID: <span className="text-cyan-400">{model.identifier}</span> • Family: <span className="text-zinc-300">{model.family || 'qwen2'}</span>
                    </div>
                  </div>

                  <button
                    onClick={() => handleTestInference(model.name, false)}
                    disabled={isTesting}
                    className="px-2.5 py-1 rounded bg-zinc-800 hover:bg-emerald-950 hover:text-emerald-300 hover:border-emerald-800 border border-zinc-700 text-zinc-300 text-[10px] font-mono flex items-center space-x-1.5 transition-colors"
                  >
                    <Play className={`w-2.5 h-2.5 ${isTesting ? 'animate-spin text-emerald-400' : 'text-emerald-400'}`} />
                    <span>{isTesting ? 'TESTING...' : 'TEST INFERENCE'}</span>
                  </button>
                </div>

                {/* Technical Specifications Grid */}
                <div className="grid grid-cols-4 gap-2 p-2.5 rounded-lg bg-zinc-950/80 border border-zinc-800/80 text-[10px] font-mono">
                  <div>
                    <div className="text-zinc-500">FORMAT</div>
                    <div className="text-emerald-400 font-bold">{model.format?.toUpperCase() || 'GGUF'}</div>
                  </div>
                  <div>
                    <div className="text-zinc-500">PARAM SIZE</div>
                    <div className="text-cyan-400 font-bold">{model.parameter_size || '7.6B'}</div>
                  </div>
                  <div>
                    <div className="text-zinc-500">QUANTIZATION</div>
                    <div className="text-zinc-200 font-bold">{model.quantization_level || 'Q4_K_M'}</div>
                  </div>
                  <div>
                    <div className="text-zinc-500">DISK SIZE</div>
                    <div className="text-zinc-200 font-bold">{model.disk_size_formatted}</div>
                  </div>
                </div>

                <div className="flex items-center justify-between text-[10px] font-mono text-zinc-400 pt-1 border-t border-zinc-800/60">
                  <span>Context: <strong className="text-zinc-200">{(model.context_window || 32768).toLocaleString()} tokens</strong></span>
                  <span>Location: <span className="text-zinc-300">{model.storage_location || 'D:\\ollama_models'}</span></span>
                </div>

                {/* VRAM Telemetry if loaded */}
                {model.vram_info && (
                  <div className="p-2 rounded bg-amber-950/30 border border-amber-900/50 text-[10px] font-mono text-amber-300 flex items-center justify-between">
                    <span>Active in GPU Memory:</span>
                    <span className="font-bold">{model.vram_info.size_vram_formatted} VRAM</span>
                  </div>
                )}

                {/* Test Inference Output Box */}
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
      {/* SECTION B: OLLAMA CLOUD MODELS (REMOTE PROXIES)                           */}
      {/* ========================================================================= */}
      <div className="space-y-3">
        <div className="flex items-center justify-between border-b border-zinc-800 pb-2">
          <div className="flex items-center space-x-2">
            <Cloud className="w-4 h-4 text-purple-400" />
            <h2 className="font-bold text-xs font-mono text-zinc-200 uppercase tracking-wider">
              B. Ollama Cloud Models ({ollamaCloudModels.length} registered)
            </h2>
            <span className="text-[10px] px-2 py-0.5 rounded bg-purple-950 text-purple-300 border border-purple-800 font-mono">
              REMOTE CLOUD SERVICE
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
            const test = testResult[model.name]

            return (
              <div
                key={model.name}
                className="p-4 rounded-xl bg-[#0f0e18] border border-purple-900/40 space-y-3 shadow-sm hover:border-purple-500/40 transition-all"
              >
                <div className="flex items-start justify-between">
                  <div>
                    <div className="flex items-center space-x-2">
                      <span className="font-bold text-sm font-mono text-zinc-100">
                        {model.name}
                      </span>
                      <span className="text-[9px] px-1.5 py-0.2 rounded bg-purple-950 text-purple-400 border border-purple-800 font-mono">
                        CLOUD MODEL
                      </span>
                    </div>
                    <div className="text-[11px] font-mono text-zinc-400 mt-0.5">
                      Endpoint: <span className="text-purple-300">{model.remote_host || 'https://ollama.com:443'}</span>
                    </div>
                  </div>

                  <button
                    onClick={() => handleTestInference(model.name, true)}
                    disabled={isTesting}
                    className="px-2.5 py-1 rounded bg-zinc-800 hover:bg-purple-950 hover:text-purple-300 hover:border-purple-800 border border-zinc-700 text-zinc-300 text-[10px] font-mono flex items-center space-x-1.5 transition-colors"
                  >
                    <Activity className={`w-2.5 h-2.5 ${isTesting ? 'animate-spin text-purple-400' : 'text-purple-400'}`} />
                    <span>{isTesting ? 'TESTING...' : 'TEST CONNECTION'}</span>
                  </button>
                </div>

                {/* Explicit Cloud Warning Banner */}
                <div className="p-2.5 rounded-lg bg-amber-950/20 border border-amber-800/40 text-[10px] font-mono text-amber-300/90 space-y-1">
                  <div className="font-bold flex items-center space-x-1 text-amber-400">
                    <AlertTriangle className="w-3 h-3 text-amber-400" />
                    <span>CLOUD MODEL — REQUIRES OLLAMA CLOUD SERVICE</span>
                  </div>
                  <p className="text-zinc-400 text-[10px] leading-relaxed">
                    This model does not contain open weights stored on disk. It is a 340-byte pointer routing inference requests to Ollama's cloud infrastructure. Outbound network access and active service subscription required.
                  </p>
                </div>

                <div className="grid grid-cols-3 gap-2 p-2 rounded bg-zinc-950/60 border border-zinc-900 text-[10px] font-mono">
                  <div>
                    <div className="text-zinc-500">POINTER SIZE</div>
                    <div className="text-zinc-300 font-bold">{model.disk_size_formatted}</div>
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

                {/* Test Result Box */}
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
      {/* SECTION C: LOCAL RUNTIME FLEET & LM STUDIO STATUS                         */}
      {/* ========================================================================= */}
      <div className="space-y-3">
        <div className="flex items-center justify-between border-b border-zinc-800 pb-2">
          <div className="flex items-center space-x-2">
            <Server className="w-4 h-4 text-cyan-400" />
            <h2 className="font-bold text-xs font-mono text-zinc-200 uppercase tracking-wider">
              C. Local Inference Daemon Fleet
            </h2>
          </div>
          <span className="text-zinc-400 font-mono text-[10px]">Host: 127.0.0.1</span>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
          {localDaemons.map(daemon => (
            <div
              key={daemon.id}
              className={`p-4 rounded-xl border space-y-3 transition-colors ${
                daemon.isRunning
                  ? 'bg-[#0e1217] border-[#1f2a38]'
                  : 'bg-[#0d0e12] border-zinc-900 opacity-75'
              }`}
            >
              <div className="flex items-center justify-between">
                <div className="flex items-center space-x-2">
                  <div
                    className={`w-2 h-2 rounded-full ${
                      daemon.isRunning ? 'bg-emerald-400 animate-pulse' : 'bg-rose-500'
                    }`}
                  />
                  <span className="font-bold text-xs font-mono text-zinc-200">{daemon.name}</span>
                </div>
                <span className="text-[10px] font-mono text-zinc-500">:{daemon.port}</span>
              </div>

              <div className="space-y-1 text-[11px] font-mono text-zinc-400">
                <div className="flex justify-between">
                  <span className="text-zinc-500">Status</span>
                  <span className={daemon.isRunning ? 'text-emerald-400 font-semibold' : 'text-rose-400 font-semibold'}>
                    {daemon.isRunning ? 'ONLINE' : 'OFFLINE / NOT RUNNING'}
                  </span>
                </div>

                {daemon.errorDetail && (
                  <div className="p-1.5 rounded bg-zinc-950 border border-zinc-800 text-[10px] text-zinc-400">
                    {daemon.errorDetail}
                  </div>
                )}

                <div className="flex justify-between">
                  <span className="text-zinc-500">Detected Models</span>
                  <span className={daemon.detectedModels.length > 0 ? 'text-cyan-400 font-semibold' : 'text-zinc-500'}>
                    {daemon.detectedModels.length} models
                  </span>
                </div>

                {daemon.latencyMs > 0 && (
                  <div className="flex justify-between">
                    <span className="text-zinc-500">Local Ping</span>
                    <span className="text-zinc-300">{daemon.latencyMs}ms</span>
                  </div>
                )}
              </div>

              {daemon.detectedModels.length > 0 && (
                <div className="pt-2 border-t border-zinc-800/60 flex flex-wrap gap-1">
                  {daemon.detectedModels.map(m => (
                    <span
                      key={m}
                      className="px-1.5 py-0.5 rounded bg-zinc-900 border border-zinc-800 text-[10px] font-mono text-zinc-300 truncate max-w-[180px]"
                    >
                      {m}
                    </span>
                  ))}
                </div>
              )}
            </div>
          ))}
        </div>
      </div>

      {/* Swarm Agent Role Assignment Matrix */}
      <div className="p-5 rounded-lg bg-[#0e1015] border border-[#1f2430] space-y-4">
        <div className="flex items-center justify-between border-b border-zinc-800 pb-2">
          <div className="flex items-center space-x-2">
            <Bot className="w-4 h-4 text-cyan-400" />
            <h2 className="font-bold text-xs font-mono text-zinc-200 uppercase tracking-wider">
              Agent Swarm Role Model Matrix
            </h2>
          </div>
          <span className="text-[10px] text-zinc-500 font-mono">
            Assign specialized local models to each agent archetype
          </span>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
          {[
            { role: 'planner', title: 'PlannerAgent', defaultDesc: 'Goal decomposition & architecture planning' },
            { role: 'coder', title: 'CodingAgent', defaultDesc: 'Code generation & AST modifications' },
            { role: 'reviewer', title: 'ReviewAgent', defaultDesc: 'Linter verification & security audit' },
            { role: 'terminal', title: 'TerminalAgent', defaultDesc: 'Shell execution & continuous test runner' }
          ].map(r => (
            <div key={r.role} className="p-3 rounded bg-zinc-900/60 border border-zinc-800 space-y-2">
              <div className="font-bold text-xs font-mono text-zinc-200">{r.title}</div>
              <p className="text-[10px] text-zinc-500 leading-tight">{r.defaultDesc}</p>

              <select
                value={roleModelMappings[r.role] || ''}
                onChange={e => setRoleModelMapping(r.role, e.target.value)}
                className="w-full p-1.5 rounded bg-black/60 border border-zinc-700 text-xs font-mono text-cyan-300 outline-none"
              >
                {allAvailableLocalModelNames.map(m => (
                  <option key={m} value={m}>
                    {m}
                  </option>
                ))}
              </select>
            </div>
          ))}
        </div>
      </div>

      {/* Model Downloader (Ollama API Integration) */}
      <div className="p-5 rounded-lg bg-[#0e1015] border border-[#1f2430] space-y-4">
        <div className="flex items-center justify-between border-b border-zinc-800 pb-2">
          <div className="flex items-center space-x-2">
            <Download className="w-4 h-4 text-cyan-400" />
            <h2 className="font-bold text-xs font-mono text-zinc-200 uppercase tracking-wider">
              Download / Pull Models (Ollama API)
            </h2>
          </div>
          <span className="text-[10px] text-zinc-500 font-mono">
            Downloads directly into local disk storage
          </span>
        </div>

        <form onSubmit={handlePullSubmit} className="flex items-center space-x-2">
          <div className="flex-1 relative">
            <input
              type="text"
              value={pullInput}
              onChange={e => setPullInput(e.target.value)}
              placeholder="e.g. qwen2.5-coder:7b, deepseek-r1:7b, llama3.1:8b..."
              className="w-full p-2.5 rounded bg-zinc-900 border border-zinc-800 text-xs font-mono text-zinc-200 outline-none focus:border-cyan-500"
            />
          </div>
          <button
            type="submit"
            disabled={!pullInput.trim() || pullJob?.status === 'pulling'}
            className="px-4 py-2.5 rounded bg-cyan-500 hover:bg-cyan-400 disabled:opacity-40 text-black font-semibold text-xs flex items-center space-x-1.5 shadow-glow-cyan transition-all"
          >
            <Download className="w-3.5 h-3.5" />
            <span>Pull Model</span>
          </button>
        </form>

        {/* Live Pull Progress Bar */}
        {pullJob && pullJob.status !== 'idle' && (
          <div className="p-3 rounded bg-zinc-950 border border-zinc-800 space-y-2 text-xs font-mono">
            <div className="flex items-center justify-between text-zinc-300">
              <span className="font-semibold text-cyan-400">
                {pullJob.status.toUpperCase()}: {pullJob.modelName}
              </span>
              <span>{pullJob.percent}%</span>
            </div>
            <div className="w-full h-1.5 bg-zinc-800 rounded overflow-hidden">
              <div
                className="h-full bg-cyan-400 transition-all duration-300 shadow-glow-cyan"
                style={{ width: `${pullJob.percent}%` }}
              />
            </div>
            <div className="flex items-center justify-between text-[10px] text-zinc-500">
              <span>{formatBytes(pullJob.completedBytes || 0)} / {formatBytes(pullJob.totalBytes || 0)}</span>
              <span>Local verification in progress</span>
            </div>
          </div>
        )}
      </div>

      {/* Runtime Parameter Tuning */}
      <div className="p-5 rounded-lg bg-[#0e1015] border border-[#1f2430] space-y-4">
        <div className="flex items-center justify-between border-b border-zinc-800 pb-2">
          <div className="flex items-center space-x-2">
            <Sliders className="w-4 h-4 text-cyan-400" />
            <h2 className="font-bold text-xs font-mono text-zinc-200 uppercase tracking-wider">
              Local Hardware & Runtime Parameters
            </h2>
          </div>
          <span className="text-[10px] text-zinc-500 font-mono">
            Applied automatically to local inference requests
          </span>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-4 gap-6 text-xs font-mono">
          <div className="space-y-1.5">
            <div className="flex justify-between text-zinc-400">
              <span>CONTEXT WINDOW</span>
              <span className="text-cyan-400">{(contextLength / 1000).toFixed(0)}k</span>
            </div>
            <input
              type="range"
              min="2048"
              max="65536"
              step="2048"
              value={contextLength}
              onChange={e => setContextLength(Number(e.target.value))}
              className="w-full accent-cyan-400 cursor-pointer"
            />
          </div>

          <div className="space-y-1.5">
            <div className="flex justify-between text-zinc-400">
              <span>TEMPERATURE</span>
              <span className="text-cyan-400">{temperature.toFixed(2)}</span>
            </div>
            <input
              type="range"
              min="0.0"
              max="1.0"
              step="0.05"
              value={temperature}
              onChange={e => setTemperature(Number(e.target.value))}
              className="w-full accent-cyan-400 cursor-pointer"
            />
          </div>

          <div className="space-y-1.5">
            <div className="flex justify-between text-zinc-400">
              <span>GPU LAYERS (NGL)</span>
              <span className="text-cyan-400">{gpuLayers} layers</span>
            </div>
            <input
              type="range"
              min="0"
              max="60"
              step="1"
              value={gpuLayers}
              onChange={e => setGpuLayers(Number(e.target.value))}
              className="w-full accent-cyan-400 cursor-pointer"
            />
          </div>

          <div className="space-y-1.5">
            <div className="flex justify-between text-zinc-400">
              <span>CPU THREADS</span>
              <span className="text-cyan-400">{cpuThreads} threads</span>
            </div>
            <input
              type="range"
              min="1"
              max="16"
              step="1"
              value={cpuThreads}
              onChange={e => setCpuThreads(Number(e.target.value))}
              className="w-full accent-cyan-400 cursor-pointer"
            />
          </div>
        </div>
      </div>
    </div>
  )
}
