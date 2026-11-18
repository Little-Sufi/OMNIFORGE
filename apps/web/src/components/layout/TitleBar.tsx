import React, { useState, useMemo } from 'react'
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
  HardDrive,
  RefreshCw,
  Check,
  CheckCircle2,
  Cloud,
  Star,
  Server
} from 'lucide-react'
import { useApp } from '../../context/AppContext'
import { ModelConfig } from '../../types'

type SelectorCategoryFilter =
  | 'All Models'
  | 'Installed Locally'
  | 'Ollama Cloud'
  | 'Cloud Providers'
  | 'Verified'
  | 'Offline'
  | 'Favorites'

export const TitleBar: React.FC = () => {
  const {
    currentProject,
    activeModel,
    availableModels,
    setActiveModel,
    offlineMode,
    setOfflineMode,
    refreshLocalModels,
    lastLocalScanTime
  } = useApp()

  const [isDropdownOpen, setIsDropdownOpen] = useState(false)
  const [selectedFilter, setSelectedFilter] = useState<SelectorCategoryFilter>('All Models')
  const [isRefreshing, setIsRefreshing] = useState(false)
  const [refreshNotification, setRefreshNotification] = useState<string | null>(null)

  const handleRefresh = async (e: React.MouseEvent) => {
    e.stopPropagation()
    setIsRefreshing(true)
    const result = await refreshLocalModels()
    setIsRefreshing(false)
    setRefreshNotification(result.summary)
    setTimeout(() => setRefreshNotification(null), 4000)
  }

  const filteredModels = useMemo(() => {
    return availableModels.filter(m => {
      if (selectedFilter === 'Installed Locally') {
        return m.isLocal && m.hostingType === 'Local'
      }
      if (selectedFilter === 'Ollama Cloud') {
        return m.hostingType === 'Ollama Cloud' || m.category === 'Ollama Cloud'
      }
      if (selectedFilter === 'Cloud Providers') {
        return !m.isLocal && m.hostingType !== 'Ollama Cloud'
      }
      if (selectedFilter === 'Verified') {
        return m.isVerified || m.status === 'online'
      }
      if (selectedFilter === 'Offline') {
        return m.status === 'offline'
      }
      if (selectedFilter === 'Favorites') {
        return m.isFavorite
      }
      return true
    })
  }, [availableModels, selectedFilter])

  const FILTER_TABS: SelectorCategoryFilter[] = [
    'All Models',
    'Installed Locally',
    'Ollama Cloud',
    'Cloud Providers',
    'Verified',
    'Offline',
    'Favorites'
  ]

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
        <div className="relative">
          <button
            onClick={() => setIsDropdownOpen(!isDropdownOpen)}
            className="flex items-center space-x-1.5 px-2 py-1 rounded bg-[#13151b] border border-[#1f2430] hover:border-cyan-500/40 text-zinc-300 hover:text-white transition-all text-[11px]"
          >
            <Sparkles className="w-3 h-3 text-cyan-400" />
            <span className="font-mono text-zinc-200">{activeModel.name}</span>
            {activeModel.isLocal && activeModel.hostingType === 'Local' ? (
              <span className="text-[9px] px-1 py-0.2 rounded bg-emerald-950 text-emerald-400 border border-emerald-800/40 font-mono">
                LOCAL (ON-DISK)
              </span>
            ) : activeModel.hostingType === 'Ollama Cloud' ? (
              <span className="text-[9px] px-1 py-0.2 rounded bg-purple-950 text-purple-400 border border-purple-800/40 font-mono">
                OLLAMA CLOUD
              </span>
            ) : (
              <span className="text-[9px] px-1 py-0.2 rounded bg-blue-950 text-blue-400 border border-blue-800/40 font-mono">
                CLOUD
              </span>
            )}
            <ChevronDown className={`w-3 h-3 text-zinc-500 transition-transform ${isDropdownOpen ? 'rotate-180' : ''}`} />
          </button>

          {/* Model Selector Dropdown with Categories & Refresh */}
          {isDropdownOpen && (
            <>
              <div
                className="fixed inset-0 z-40"
                onClick={() => setIsDropdownOpen(false)}
              />
              <div className="absolute right-0 top-full mt-1.5 w-96 bg-[#111318] border border-[#1f2430] rounded-lg shadow-2xl p-2 z-50 text-zinc-200 space-y-2 animate-in fade-in duration-100">
                {/* Header & Refresh Action */}
                <div className="flex items-center justify-between pb-2 border-b border-zinc-800/80 px-1">
                  <div className="flex items-center space-x-1.5">
                    <Cpu className="w-3.5 h-3.5 text-cyan-400" />
                    <span className="text-[10px] uppercase font-mono font-bold text-zinc-300 tracking-wider">
                      Model Selector ({availableModels.length})
                    </span>
                  </div>

                  <button
                    onClick={handleRefresh}
                    disabled={isRefreshing}
                    className="px-2 py-0.5 rounded bg-zinc-800 hover:bg-zinc-700 text-zinc-300 hover:text-white text-[10px] font-mono flex items-center space-x-1 transition-colors border border-zinc-700"
                    title="Rescan localhost:11434 and 1234 dynamically"
                  >
                    <RefreshCw className={`w-2.5 h-2.5 ${isRefreshing ? 'animate-spin text-cyan-400' : ''}`} />
                    <span>REFRESH LOCAL MODELS</span>
                  </button>
                </div>

                {/* Refresh Notification Banner */}
                {refreshNotification && (
                  <div className="px-2 py-1 rounded bg-emerald-950/80 border border-emerald-700/60 text-emerald-300 text-[10px] font-mono flex items-center space-x-1.5">
                    <CheckCircle2 className="w-3 h-3 text-emerald-400 shrink-0" />
                    <span>{refreshNotification}</span>
                  </div>
                )}

                {/* 7 Category Filter Tabs */}
                <div className="flex flex-wrap gap-1 pb-1">
                  {FILTER_TABS.map(tab => (
                    <button
                      key={tab}
                      onClick={() => setSelectedFilter(tab)}
                      className={`px-1.5 py-0.5 rounded text-[10px] font-mono transition-all ${
                        selectedFilter === tab
                          ? 'bg-cyan-500/20 text-cyan-300 border border-cyan-500/50 font-semibold'
                          : 'bg-zinc-900/80 text-zinc-400 hover:text-zinc-200 border border-zinc-800'
                      }`}
                    >
                      {tab}
                    </button>
                  ))}
                </div>

                {/* Filtered Models List */}
                <div className="max-h-72 overflow-y-auto space-y-1 pr-1 divide-y divide-zinc-800/40">
                  {filteredModels.length === 0 ? (
                    <div className="py-4 text-center text-zinc-500 font-mono text-[11px]">
                      No models matching '{selectedFilter}'
                    </div>
                  ) : (
                    filteredModels.map(m => {
                      const isSelected = activeModel.id === m.id
                      const isInstalledLocal = m.isLocal && m.hostingType === 'Local'
                      const isOllamaCloud = m.hostingType === 'Ollama Cloud' || m.category === 'Ollama Cloud'

                      return (
                        <button
                          key={m.id}
                          onClick={() => {
                            setActiveModel(m)
                            setIsDropdownOpen(false)
                          }}
                          className={`w-full text-left p-2 rounded-md flex items-center justify-between text-xs transition-colors ${
                            isSelected
                              ? 'bg-cyan-950/50 text-cyan-200 border border-cyan-800/60 shadow-sm'
                              : 'text-zinc-400 hover:bg-zinc-800/60 hover:text-zinc-100 border border-transparent'
                          }`}
                        >
                          <div className="space-y-0.5 flex-1 min-w-0 pr-2">
                            <div className="flex items-center space-x-1.5">
                              <span className="font-semibold text-[11px] text-zinc-200 font-mono truncate">
                                {m.name}
                              </span>
                              {m.isLoaded && (
                                <span className="text-[9px] px-1 py-0.2 rounded bg-amber-950 text-amber-300 border border-amber-800 font-mono">
                                  IN VRAM
                                </span>
                              )}
                            </div>

                            {/* Detailed Metadata Line */}
                            {isInstalledLocal ? (
                              <div className="text-[10px] text-zinc-400 font-mono flex items-center space-x-1.5">
                                <span className="text-cyan-400 font-medium">{m.parameterSize || '7.6B'}</span>
                                <span>•</span>
                                <span className="text-zinc-300">{m.quantization || 'Q4_K_M'}</span>
                                <span>•</span>
                                <span className="text-zinc-300">{m.diskSizeFormatted || '4.36 GB'}</span>
                                <span>•</span>
                                <span className="text-emerald-400">{m.format?.toUpperCase() || 'GGUF'}</span>
                              </div>
                            ) : isOllamaCloud ? (
                              <div className="text-[10px] text-purple-400 font-mono flex items-center space-x-1.5">
                                <span>Cloud Pointer</span>
                                <span>•</span>
                                <span className="text-zinc-400">{m.diskSizeFormatted || '340 B'}</span>
                                <span>•</span>
                                <span className="text-purple-300 truncate max-w-[130px]">{m.remoteHost || 'ollama.com'}</span>
                              </div>
                            ) : (
                              <div className="text-[10px] text-zinc-500 font-mono">
                                {m.provider} • {(m.contextWindow / 1000).toFixed(0)}k ctx • ${m.costPer1k}/1k
                              </div>
                            )}
                          </div>

                          <div className="flex flex-col items-end space-y-1 shrink-0">
                            {isInstalledLocal ? (
                              <span className="text-[9px] px-1.5 py-0.5 rounded bg-emerald-950 text-emerald-400 border border-emerald-800/50 font-mono">
                                ON-DISK
                              </span>
                            ) : isOllamaCloud ? (
                              <span className="text-[9px] px-1.5 py-0.5 rounded bg-purple-950 text-purple-400 border border-purple-800/50 font-mono">
                                CLOUD STUB
                              </span>
                            ) : (
                              <span className={`text-[9px] px-1.5 py-0.5 rounded font-mono ${
                                m.status === 'online' ? 'bg-cyan-950 text-cyan-400 border border-cyan-800/50' : 'bg-zinc-800 text-zinc-500'
                              }`}>
                                {m.status.toUpperCase()}
                              </span>
                            )}

                            {isSelected && (
                              <span className="flex items-center space-x-1 text-[9px] font-mono text-cyan-400">
                                <Check className="w-2.5 h-2.5" />
                                <span>Active</span>
                              </span>
                            )}
                          </div>
                        </button>
                      )
                    })
                  )}
                </div>

                {/* Footer Telemetry */}
                <div className="pt-1.5 border-t border-zinc-800/80 flex items-center justify-between text-[10px] font-mono text-zinc-500 px-1">
                  <span>Last Scan: {lastLocalScanTime}</span>
                  <span className="text-zinc-400">Host: 127.0.0.1:11434</span>
                </div>
              </div>
            </>
          )}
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
