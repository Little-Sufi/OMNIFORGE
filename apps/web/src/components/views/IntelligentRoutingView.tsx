import React, { useState } from 'react'
import {
  Route,
  Zap,
  TrendingDown,
  Sparkles,
  HardDrive,
  Cloud,
  Sliders,
  ShieldCheck,
  CheckCircle2,
  AlertTriangle,
  ArrowRight,
  RefreshCw,
  Play,
  RotateCcw,
  Check,
  Layers,
  Database,
  Cpu,
  History
} from 'lucide-react'
import { useApp } from '../../context/AppContext'
import { RoutingStrategyType } from '../../types'

interface FailoverEventLog {
  id: string
  timestamp: string
  stage: 'primary' | 'secondary' | 'tertiary' | 'fallback' | 'terminal'
  provider: string
  model: string
  status: 'attempted' | 'failed' | 'succeeded'
  reason?: string
}

export const IntelligentRoutingView: React.FC = () => {
  const { providers, availableModels, offlineMode } = useApp()

  const [activeStrategy, setActiveStrategy] = useState<RoutingStrategyType>('BALANCED')
  const [primaryProvider, setPrimaryProvider] = useState('gemini')
  const [primaryModel, setPrimaryModel] = useState('gemini-1.5-pro')
  const [secondaryProvider, setSecondaryProvider] = useState('openai')
  const [secondaryModel, setSecondaryModel] = useState('gpt-4o')
  const [tertiaryProvider, setTertiaryProvider] = useState('deepseek')
  const [tertiaryModel, setTertiaryModel] = useState('deepseek-chat')
  const [fallbackProvider, setFallbackProvider] = useState('ollama')
  const [fallbackModel, setFallbackModel] = useState('llama3.3:70b')
  const [preserveTaskState, setPreserveTaskState] = useState(true)
  const [maxRetries, setMaxRetries] = useState(2)

  // Simulation State
  const [isSimulating, setIsSimulating] = useState(false)
  const [simulationLogs, setSimulationLogs] = useState<FailoverEventLog[]>([])
  const [simulationStatus, setSimulationStatus] = useState<'idle' | 'running' | 'resolved' | 'failed'>('idle')

  const runSimulation = async () => {
    setIsSimulating(true)
    setSimulationStatus('running')
    setSimulationLogs([])

    const now = () => new Date().toLocaleTimeString()

    // 1. Primary Attempt
    await new Promise(r => setTimeout(r, 600))
    setSimulationLogs(prev => [
      ...prev,
      {
        id: '1',
        timestamp: now(),
        stage: 'primary',
        provider: 'Google Gemini',
        model: primaryModel,
        status: 'attempted'
      }
    ])

    // Primary Fails with 429
    await new Promise(r => setTimeout(r, 700))
    setSimulationLogs(prev => [
      ...prev,
      {
        id: '2',
        timestamp: now(),
        stage: 'primary',
        provider: 'Google Gemini',
        model: primaryModel,
        status: 'failed',
        reason: 'HTTP 429: Rate limit exceeded. Exponential backoff triggered.'
      }
    ])

    // 2. Cascade to Secondary
    await new Promise(r => setTimeout(r, 800))
    setSimulationLogs(prev => [
      ...prev,
      {
        id: '3',
        timestamp: now(),
        stage: 'secondary',
        provider: 'OpenAI',
        model: secondaryModel,
        status: 'attempted'
      }
    ])

    // Secondary succeeds
    await new Promise(r => setTimeout(r, 900))
    setSimulationLogs(prev => [
      ...prev,
      {
        id: '4',
        timestamp: now(),
        stage: 'secondary',
        provider: 'OpenAI',
        model: secondaryModel,
        status: 'succeeded',
        reason: 'Successfully completed generation. Task state preserved seamlessly.'
      }
    ])

    setIsSimulating(false)
    setSimulationStatus('resolved')
  }

  const STRATEGIES: {
    id: RoutingStrategyType
    name: string
    icon: React.ElementType
    color: string
    description: string
    bestFor: string
  }[] = [
    {
      id: 'BEST_QUALITY',
      name: 'Best Quality',
      icon: Sparkles,
      color: 'text-amber-400',
      description: 'Prioritizes frontier models with highest reasoning and benchmark scores.',
      bestFor: 'Complex architectures, difficult debugging, deep refactoring'
    },
    {
      id: 'BEST_SPEED',
      name: 'Best Speed',
      icon: Zap,
      color: 'text-cyan-400',
      description: 'Prioritizes ultra-low latency and fast token throughput runtimes.',
      bestFor: 'Autocomplete, quick inspections, rapid shell commands'
    },
    {
      id: 'LOWEST_COST',
      name: 'Lowest Cost',
      icon: TrendingDown,
      color: 'text-emerald-400',
      description: 'Routes to the most cost-effective provider or free local runtime.',
      bestFor: 'Bulk indexing, file summaries, background documentation'
    },
    {
      id: 'LOCAL_FIRST',
      name: 'Local First',
      icon: HardDrive,
      color: 'text-emerald-400',
      description: 'Routes all solvable requests to on-device hardware before cloud.',
      bestFor: 'Privacy-sensitive code, air-gapped workflows, zero API costs'
    },
    {
      id: 'CLOUD_FIRST',
      name: 'Cloud First',
      icon: Cloud,
      color: 'text-blue-400',
      description: 'Leverages cloud frontier models first; falls back to local on failure.',
      bestFor: 'Maximum reasoning power with local reliability backstop'
    },
    {
      id: 'BALANCED',
      name: 'Balanced (Recommended)',
      icon: Route,
      color: 'text-purple-400',
      description: 'Multi-objective Pareto optimization balancing quality, speed, and cost.',
      bestFor: 'General software engineering, full-stack implementation'
    },
    {
      id: 'USER_DEFINED',
      name: 'User Defined',
      icon: Sliders,
      color: 'text-zinc-300',
      description: 'Strict manual execution according to user-configured priority cascade.',
      bestFor: 'Custom enterprise policies and strict account priority'
    }
  ]

  return (
    <div className="space-y-6">
      {/* Decoupled Routing Architecture Banner */}
      <div className="p-4 rounded-xl bg-gradient-to-r from-purple-950/40 via-blue-950/20 to-zinc-900/60 border border-purple-800/40 flex items-start space-x-3.5">
        <Route className="w-5 h-5 text-purple-400 mt-0.5 shrink-0" />
        <div className="space-y-1 text-xs">
          <div className="font-semibold text-zinc-100 flex items-center space-x-2">
            <span>Provider-Independent Dynamic Model Router</span>
            <span className="text-[9px] px-1.5 py-0.2 rounded bg-purple-900/60 text-purple-300 font-mono">
              ZERO AGENT DEPENDENCY
            </span>
          </div>
          <p className="text-zinc-300 leading-relaxed">
            The Intelligent Router sits directly between the agent execution engine and the provider adapters.
            When a provider fails or experiences rate limits, the router dynamically cascades through alternate eligible providers
            without interrupting the agent's internal plan or losing task context.
          </p>
        </div>
      </div>

      {/* Strategy Grid */}
      <div className="space-y-2">
        <div className="text-xs font-semibold text-zinc-200 flex items-center space-x-2">
          <Sliders className="w-3.5 h-3.5 text-cyan-400" />
          <span>Active Routing Strategy</span>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4 gap-3">
          {STRATEGIES.map(strat => {
            const Icon = strat.icon
            const isSelected = activeStrategy === strat.id
            return (
              <button
                key={strat.id}
                onClick={() => setActiveStrategy(strat.id)}
                className={`p-3.5 rounded-xl border text-left flex flex-col justify-between transition-all ${
                  isSelected
                    ? 'bg-purple-950/50 border-purple-500/80 shadow-glow-purple text-zinc-100'
                    : 'bg-[#0e1015] border-[#1f2430] text-zinc-400 hover:border-zinc-700 hover:text-zinc-200'
                }`}
              >
                <div>
                  <div className="flex items-center justify-between">
                    <div className="flex items-center space-x-2">
                      <Icon className={`w-4 h-4 ${strat.color}`} />
                      <span className="font-semibold text-xs text-zinc-100">{strat.name}</span>
                    </div>
                    {isSelected && <Check className="w-3.5 h-3.5 text-purple-400" />}
                  </div>
                  <p className="text-[11px] text-zinc-300 mt-2 leading-relaxed">
                    {strat.description}
                  </p>
                </div>
                <div className="text-[10px] text-zinc-400 mt-3 pt-2 border-t border-zinc-800/60 font-mono">
                  Best for: {strat.bestFor}
                </div>
              </button>
            )
          })}
        </div>
      </div>

      {/* Failover Cascade Chain Designer */}
      <div className="p-5 rounded-xl bg-[#0e1015] border border-[#1f2430] space-y-4">
        <div className="flex items-center justify-between border-b border-[#1f2430] pb-3">
          <div>
            <h3 className="text-xs font-bold text-zinc-100 flex items-center space-x-2">
              <Layers className="w-4 h-4 text-cyan-400" />
              <span>Multi-Provider Automatic Failover Cascade</span>
            </h3>
            <p className="text-[11px] text-zinc-400 mt-0.5">
              If the primary model fails or encounters rate limits, execution falls back sequentially down the cascade.
            </p>
          </div>

          <div className="flex items-center space-x-4 text-xs">
            <label className="flex items-center space-x-2 cursor-pointer">
              <input
                type="checkbox"
                checked={preserveTaskState}
                onChange={e => setPreserveTaskState(e.target.checked)}
                className="rounded border-zinc-700 bg-zinc-800 text-cyan-500 focus:ring-0"
              />
              <span className="text-zinc-300 font-medium">Preserve Task State on Terminal Failure</span>
            </label>
          </div>
        </div>

        {/* Chain Flow Blocks */}
        <div className="grid grid-cols-1 md:grid-cols-4 gap-3 items-center">
          {/* Step 1: Primary */}
          <div className="p-3.5 rounded-lg bg-[#141720] border border-cyan-800/50 space-y-2">
            <div className="flex items-center justify-between">
              <span className="text-[10px] font-mono uppercase font-bold text-cyan-400">
                1. Primary Provider
              </span>
              <span className="w-2 h-2 rounded-full bg-cyan-400" />
            </div>
            <select
              value={primaryProvider}
              onChange={e => setPrimaryProvider(e.target.value)}
              className="w-full bg-[#0a0c10] border border-zinc-800 rounded px-2.5 py-1 text-xs text-zinc-200 focus:outline-none focus:border-cyan-500"
            >
              <option value="gemini">Google Gemini</option>
              <option value="openai">OpenAI</option>
              <option value="anthropic">Anthropic</option>
              <option value="deepseek">DeepSeek</option>
              <option value="groq">Groq</option>
            </select>
            <input
              type="text"
              value={primaryModel}
              onChange={e => setPrimaryModel(e.target.value)}
              className="w-full bg-[#0a0c10] border border-zinc-800 rounded px-2.5 py-1 text-[11px] text-zinc-300 font-mono focus:outline-none focus:border-cyan-500"
            />
          </div>

          {/* Step 2: Secondary */}
          <div className="p-3.5 rounded-lg bg-[#141720] border border-blue-800/40 space-y-2">
            <div className="flex items-center justify-between">
              <span className="text-[10px] font-mono uppercase font-bold text-blue-400">
                2. Secondary Fallback
              </span>
              <span className="w-2 h-2 rounded-full bg-blue-400" />
            </div>
            <select
              value={secondaryProvider}
              onChange={e => setSecondaryProvider(e.target.value)}
              className="w-full bg-[#0a0c10] border border-zinc-800 rounded px-2.5 py-1 text-xs text-zinc-200 focus:outline-none focus:border-blue-500"
            >
              <option value="openai">OpenAI</option>
              <option value="gemini">Google Gemini</option>
              <option value="anthropic">Anthropic</option>
              <option value="deepseek">DeepSeek</option>
            </select>
            <input
              type="text"
              value={secondaryModel}
              onChange={e => setSecondaryModel(e.target.value)}
              className="w-full bg-[#0a0c10] border border-zinc-800 rounded px-2.5 py-1 text-[11px] text-zinc-300 font-mono focus:outline-none focus:border-blue-500"
            />
          </div>

          {/* Step 3: Tertiary */}
          <div className="p-3.5 rounded-lg bg-[#141720] border border-purple-800/40 space-y-2">
            <div className="flex items-center justify-between">
              <span className="text-[10px] font-mono uppercase font-bold text-purple-400">
                3. Tertiary Fallback
              </span>
              <span className="w-2 h-2 rounded-full bg-purple-400" />
            </div>
            <select
              value={tertiaryProvider}
              onChange={e => setTertiaryProvider(e.target.value)}
              className="w-full bg-[#0a0c10] border border-zinc-800 rounded px-2.5 py-1 text-xs text-zinc-200 focus:outline-none focus:border-purple-500"
            >
              <option value="deepseek">DeepSeek</option>
              <option value="groq">Groq</option>
              <option value="mistral">Mistral</option>
              <option value="together">Together AI</option>
            </select>
            <input
              type="text"
              value={tertiaryModel}
              onChange={e => setTertiaryModel(e.target.value)}
              className="w-full bg-[#0a0c10] border border-zinc-800 rounded px-2.5 py-1 text-[11px] text-zinc-300 font-mono focus:outline-none focus:border-purple-500"
            />
          </div>

          {/* Step 4: Local Fallback */}
          <div className="p-3.5 rounded-lg bg-[#141720] border border-emerald-800/50 space-y-2">
            <div className="flex items-center justify-between">
              <span className="text-[10px] font-mono uppercase font-bold text-emerald-400">
                4. Air-Gapped Local
              </span>
              <span className="w-2 h-2 rounded-full bg-emerald-400" />
            </div>
            <select
              value={fallbackProvider}
              onChange={e => setFallbackProvider(e.target.value)}
              className="w-full bg-[#0a0c10] border border-zinc-800 rounded px-2.5 py-1 text-xs text-zinc-200 focus:outline-none focus:border-emerald-500"
            >
              <option value="ollama">Ollama (Local)</option>
              <option value="lm_studio">LM Studio (Local)</option>
              <option value="vllm">vLLM (Local)</option>
              <option value="llama_cpp">llama.cpp (Local)</option>
            </select>
            <input
              type="text"
              value={fallbackModel}
              onChange={e => setFallbackModel(e.target.value)}
              className="w-full bg-[#0a0c10] border border-zinc-800 rounded px-2.5 py-1 text-[11px] text-zinc-300 font-mono focus:outline-none focus:border-emerald-500"
            />
          </div>
        </div>

        {/* Simulation Sandbox */}
        <div className="mt-4 pt-4 border-t border-[#1f2430] flex flex-col space-y-3">
          <div className="flex items-center justify-between">
            <div className="text-xs font-semibold text-zinc-200 flex items-center space-x-1.5">
              <History className="w-3.5 h-3.5 text-cyan-400" />
              <span>Interactive Failover Simulator</span>
            </div>

            <button
              onClick={runSimulation}
              disabled={isSimulating}
              className="px-3.5 py-1.5 rounded-lg bg-zinc-800 hover:bg-zinc-700 text-cyan-400 border border-cyan-800/50 text-xs font-semibold flex items-center space-x-1.5 disabled:opacity-50 transition-colors"
            >
              <Play className={`w-3 h-3 ${isSimulating ? 'animate-spin' : ''}`} />
              <span>{isSimulating ? 'Simulating Cascade...' : 'Simulate Provider 429 Outage'}</span>
            </button>
          </div>

          {simulationLogs.length > 0 && (
            <div className="p-3 rounded-lg bg-[#090b0e] border border-zinc-800/80 space-y-2 font-mono text-xs">
              {simulationLogs.map(log => (
                <div key={log.id} className="flex items-start space-x-2 text-[11px]">
                  <span className="text-zinc-500">[{log.timestamp}]</span>
                  <span
                    className={`font-bold ${
                      log.status === 'succeeded'
                        ? 'text-emerald-400'
                        : log.status === 'failed'
                        ? 'text-rose-400'
                        : 'text-cyan-400'
                    }`}
                  >
                    [{log.status.toUpperCase()}]
                  </span>
                  <span className="text-zinc-300 font-semibold">{log.provider} ({log.model})</span>
                  {log.reason && <span className="text-zinc-400 font-normal">→ {log.reason}</span>}
                </div>
              ))}
            </div>
          )}
        </div>
      </div>
    </div>
  )
}
