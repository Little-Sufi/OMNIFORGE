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
  Bot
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
  const [isProbing, setIsProbing] = useState(false)

  const handleProbe = async () => {
    setIsProbing(true)
    await probeLocalDaemons()
    setIsProbing(false)
  }

  const handlePullSubmit = (e: React.FormEvent) => {
    e.preventDefault()
    if (!pullInput.trim()) return
    startPullModel(pullInput.trim())
    setPullInput('')
  }

  const allAvailableLocalModels = Array.from(
    new Set(localDaemons.flatMap(d => (d.isRunning ? d.detectedModels : [])))
  )

  const runningDaemonsCount = localDaemons.filter(d => d.isRunning).length

  return (
    <div className={isEmbedded ? "space-y-6" : "flex-1 h-full overflow-y-auto p-6 bg-[#090a0d] space-y-6 text-zinc-200"}>
      {/* Header Banner */}
      <div className="flex items-center justify-between border-b border-[#1f2430] pb-4">
        <div>
          <h1 className="text-xl font-bold text-zinc-100 flex items-center space-x-2">
            <Cpu className="w-5 h-5 text-cyan-400" />
            <span>Local AI Engine & Model Manager</span>
            <span className="text-[10px] px-2 py-0.5 rounded bg-emerald-950 text-emerald-400 border border-emerald-800 font-mono">
              LOCAL FIRST
            </span>
          </h1>
          <p className="text-xs text-zinc-400 mt-1">
            Zero-subscription air-gapped development using Ollama, LM Studio, vLLM, and llama.cpp runtimes.
          </p>
        </div>

        <button
          onClick={handleProbe}
          disabled={isProbing}
          className="px-3 py-1.5 rounded-lg bg-zinc-800 hover:bg-zinc-700 text-zinc-200 text-xs flex items-center space-x-1.5 transition-colors font-medium"
        >
          <RefreshCw className={`w-3.5 h-3.5 ${isProbing ? 'animate-spin' : ''}`} />
          <span>Scan Local Daemons</span>
        </button>
      </div>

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

      {/* Local Daemon Fleet Status */}
      <div className="space-y-3">
        <div className="flex items-center justify-between text-xs font-mono uppercase text-zinc-500 font-semibold tracking-wider">
          <span>Detected Local Inference Endpoints ({runningDaemonsCount}/{localDaemons.length} Active)</span>
          <span className="text-zinc-400">Host: 127.0.0.1</span>
        </div>

        <div className="grid grid-cols-3 gap-4">
          {localDaemons.map(daemon => (
            <div
              key={daemon.id}
              className={`p-4 rounded-lg border space-y-3 transition-colors ${
                daemon.isRunning
                  ? 'bg-[#0e1217] border-[#1f2a38]'
                  : 'bg-[#0d0e12] border-zinc-900 opacity-70'
              }`}
            >
              <div className="flex items-center justify-between">
                <div className="flex items-center space-x-2">
                  <div
                    className={`w-2 h-2 rounded-full ${
                      daemon.isRunning ? 'bg-emerald-400 animate-pulse' : 'bg-zinc-600'
                    }`}
                  />
                  <span className="font-bold text-xs font-mono text-zinc-200">{daemon.name}</span>
                </div>
                <span className="text-[10px] font-mono text-zinc-500">:{daemon.port}</span>
              </div>

              <div className="space-y-1 text-[11px] font-mono text-zinc-400">
                <div className="flex justify-between">
                  <span className="text-zinc-500">Status</span>
                  <span className={daemon.isRunning ? 'text-emerald-400 font-semibold' : 'text-zinc-500'}>
                    {daemon.isRunning ? 'ONLINE' : 'STOPPED'}
                  </span>
                </div>
                {daemon.version && (
                  <div className="flex justify-between">
                    <span className="text-zinc-500">Daemon Version</span>
                    <span className="text-zinc-300">v{daemon.version}</span>
                  </div>
                )}
                <div className="flex justify-between">
                  <span className="text-zinc-500">Installed Models</span>
                  <span className="text-cyan-400">{daemon.detectedModels.length} models</span>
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
            Downloads directly into local disk cache
          </span>
        </div>

        <form onSubmit={handlePullSubmit} className="flex items-center space-x-2">
          <div className="flex-1 relative">
            <input
              type="text"
              value={pullInput}
              onChange={e => setPullInput(e.target.value)}
              placeholder="e.g. qwen2.5-coder:14b, deepseek-r1:14b, llama3.1:8b..."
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

        {/* Quick Pull Suggestions */}
        <div className="flex items-center space-x-2 text-[11px] font-mono text-zinc-400">
          <span className="text-zinc-500">Quick Recommended:</span>
          {[
            { tag: 'qwen2.5-coder:14b', label: '14B Coding (Top Pick)' },
            { tag: 'deepseek-r1:14b', label: '14B Reasoning' },
            { tag: 'llama3.1:8b', label: '8B Fast Tests' },
            { tag: 'qwen2.5-coder:7b', label: '7B Low RAM' }
          ].map(item => (
            <button
              key={item.tag}
              onClick={() => setPullInput(item.tag)}
              className="px-2 py-0.5 rounded bg-zinc-900 hover:bg-zinc-800 border border-zinc-800 text-zinc-300 hover:text-cyan-400 transition-colors"
            >
              {item.label}
            </button>
          ))}
        </div>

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

        <div className="grid grid-cols-4 gap-4">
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
                {allAvailableLocalModels.map(m => (
                  <option key={m} value={m}>
                    {m}
                  </option>
                ))}
              </select>
            </div>
          ))}
        </div>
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

        <div className="grid grid-cols-4 gap-6 text-xs font-mono">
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

      {/* Meaningful Diagnostic Card (Setup Guide) */}
      <div className="p-4 rounded-lg bg-zinc-950 border border-zinc-800 space-y-2 text-xs font-mono text-zinc-400">
        <div className="text-zinc-200 font-semibold flex items-center space-x-2">
          <Terminal className="w-4 h-4 text-emerald-400" />
          <span>Local Engine Setup & Launch Quick Guide</span>
        </div>
        <p className="text-[11px] text-zinc-500">
          If local inference is stopped or models are missing, run these commands in your shell:
        </p>
        <div className="p-2.5 rounded bg-black border border-zinc-900 space-y-1 text-emerald-400 text-[11px]">
          <div># 1. Start Ollama local daemon</div>
          <div className="text-zinc-300">$ ollama serve</div>
          <div className="pt-1"># 2. Pull the default autonomous coding model</div>
          <div className="text-zinc-300">$ ollama pull qwen2.5-coder:14b</div>
          <div className="pt-1"># 3. Pull reasoning model for planning agent</div>
          <div className="text-zinc-300">$ ollama pull deepseek-r1:14b</div>
        </div>
      </div>
    </div>
  )
}
