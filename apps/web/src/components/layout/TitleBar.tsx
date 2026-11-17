import React from 'react'
import {
  Cpu,
  ShieldCheck,
  ShieldAlert,
  Search,
  Sparkles,
  ChevronDown,
  Terminal,
  Activity,
  Layers,
  Circle,
  Radio,
  HardDrive
} from 'lucide-react'
import { useApp } from '../../context/AppContext'

export const TitleBar: React.FC = () => {
  const {
    currentProject,
    activeModel,
    availableModels,
    setActiveModel,
    offlineMode,
    setOfflineMode
  } = useApp()

  return (
    <header className="h-10 bg-[#0a0b0f] border-b border-[#1f2430] flex items-center justify-between px-3 select-none text-xs z-30">
      {/* Left: Branding & Project */}
      <div className="flex items-center space-x-3">
        <div className="flex items-center space-x-2">
          <div className="w-5 h-5 rounded bg-gradient-to-br from-cyan-400 to-indigo-600 flex items-center justify-center shadow-glow-cyan">
            <span className="font-bold text-[10px] text-black tracking-wider">Ω</span>
          </div>
          <span className="font-semibold text-zinc-100 tracking-wider text-xs">OMNIFORGE</span>
          <span className="text-[10px] px-1.5 py-0.5 rounded bg-cyan-950/80 text-cyan-400 border border-cyan-800/50 font-mono font-medium">
            v0.1.0-alpha
          </span>
        </div>

        <div className="h-4 w-[1px] bg-zinc-800" />

        {/* Active Project & Git */}
        <div className="flex items-center space-x-2 text-zinc-400 hover:text-zinc-200 cursor-pointer transition-colors px-1.5 py-0.5 rounded hover:bg-zinc-900/60">
          <Layers className="w-3.5 h-3.5 text-zinc-500" />
          <span className="font-medium text-zinc-300">{currentProject.name}</span>
          <span className="text-[10px] text-zinc-500 font-mono">({currentProject.gitBranch})</span>
        </div>
      </div>

      {/* Center: Command Palette Input */}
      <div className="flex-1 max-w-md mx-4">
        <button
          onClick={() => {}}
          className="w-full h-6 px-2.5 rounded bg-[#13151b] border border-[#1f2430] hover:border-zinc-700 text-zinc-400 flex items-center justify-between transition-all group shadow-inner"
        >
          <div className="flex items-center space-x-2">
            <Search className="w-3 h-3 text-zinc-500 group-hover:text-cyan-400 transition-colors" />
            <span className="text-[11px] text-zinc-400">Search actions, files, or ask AI...</span>
          </div>
          <kbd className="text-[10px] bg-zinc-800/80 border border-zinc-700/60 px-1.5 py-0.2 rounded font-mono text-zinc-400">
            Ctrl K
          </kbd>
        </button>
      </div>

      {/* Right: Model Selector & Health Telemetry */}
      <div className="flex items-center space-x-3">
        {/* Model Quick Switcher */}
        <div className="relative group">
          <button className="flex items-center space-x-1.5 px-2 py-1 rounded bg-[#13151b] border border-[#1f2430] hover:border-cyan-500/40 text-zinc-300 hover:text-white transition-all text-[11px]">
            <Sparkles className="w-3 h-3 text-cyan-400" />
            <span className="font-mono text-zinc-200">{activeModel.name}</span>
            {activeModel.isLocal && (
              <span className="text-[9px] px-1 py-0.2 rounded bg-emerald-950 text-emerald-400 border border-emerald-800/40">
                LOCAL
              </span>
            )}
            <ChevronDown className="w-3 h-3 text-zinc-500" />
          </button>

          {/* Dropdown Menu */}
          <div className="absolute right-0 top-full mt-1 w-64 bg-[#111318] border border-[#1f2430] rounded shadow-panel p-1 hidden group-hover:block z-50">
            <div className="px-2 py-1 text-[10px] uppercase font-mono text-zinc-500 tracking-wider">
              Available Models ({availableModels.length})
            </div>
            {availableModels.map(m => (
              <button
                key={m.id}
                onClick={() => setActiveModel(m)}
                className={`w-full text-left px-2 py-1.5 rounded flex items-center justify-between text-xs transition-colors ${
                  activeModel.id === m.id
                    ? 'bg-cyan-950/40 text-cyan-300 border border-cyan-800/40'
                    : 'text-zinc-400 hover:bg-zinc-800/50 hover:text-zinc-200'
                }`}
              >
                <div>
                  <div className="font-medium text-[11px] text-zinc-200">{m.name}</div>
                  <div className="text-[9px] text-zinc-500 font-mono capitalize">
                    {m.provider} • {(m.contextWindow / 1000).toFixed(0)}k ctx
                  </div>
                </div>
                {m.isLocal ? (
                  <span className="text-[9px] px-1 rounded bg-emerald-950 text-emerald-400 font-mono">
                    OFFLINE
                  </span>
                ) : (
                  <span className="text-[9px] font-mono text-zinc-500">
                    ${m.costPer1k}/1k
                  </span>
                )}
              </button>
            ))}
          </div>
        </div>

        {/* Offline Engineering Mode Indicator & Switch */}
        <button
          onClick={() => setOfflineMode(!offlineMode)}
          title={
            offlineMode
              ? 'Offline Engineering Mode Active: Cloud AI APIs are strictly blocked. Click to switch to Online.'
              : 'Click to enable Offline Engineering Mode (Air-gapped local AI execution only).'
          }
          className={`flex items-center space-x-1 px-2 py-0.5 rounded text-[10px] font-mono transition-all ${
            offlineMode
              ? 'bg-emerald-950/80 border border-emerald-700/70 text-emerald-300 shadow-glow-emerald'
              : 'bg-zinc-900 border border-zinc-800 text-zinc-400 hover:border-zinc-700'
          }`}
        >
          {offlineMode ? (
            <>
              <HardDrive className="w-3 h-3 text-emerald-400 animate-pulse" />
              <span className="font-semibold tracking-wide">AIR-GAPPED OFFLINE</span>
            </>
          ) : (
            <>
              <Radio className="w-3 h-3 text-cyan-400" />
              <span>HYBRID CLOUD</span>
            </>
          )}
        </button>

        {/* Security Sandbox Badge */}
        <div
          title="Sandbox Active: Path Jailing & Three-Tier Command Guard enabled"
          className="flex items-center space-x-1 px-1.5 py-0.5 rounded bg-zinc-900 border border-zinc-800 text-zinc-400 text-[10px]"
        >
          <ShieldCheck className="w-3 h-3 text-emerald-400" />
          <span className="font-mono text-emerald-400">JAILED</span>
        </div>

        {/* Latency & Ping */}
        <div className="flex items-center space-x-1 text-[10px] font-mono text-zinc-500">
          <Circle className="w-1.5 h-1.5 fill-emerald-400 text-emerald-400 animate-pulse" />
          <span>{activeModel.latencyMs}ms</span>
        </div>
      </div>
    </header>
  )
}
