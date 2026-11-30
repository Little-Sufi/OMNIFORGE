import React, { useMemo, useState } from 'react'
import {
  Check,
  CheckCircle2,
  ChevronDown,
  Circle,
  Cpu,
  FolderOpen,
  HardDrive,
  Layers,
  Minus,
  Radio,
  RefreshCw,
  Search,
  ShieldAlert,
  ShieldCheck,
  Sparkles,
  Square,
  X,
  Zap
} from 'lucide-react'
import { useApp } from '../../context/AppContext'
import { DesktopBridge } from '../../services/desktopBridge'

type SelectorCategoryFilter =
  | 'All Models'
  | 'Installed Locally'
  | 'Ollama Cloud'
  | 'Cloud Providers'
  | 'Verified'
  | 'Offline'

export const TitleBar: React.FC = () => {
  const {
    currentProject,
    activeModel,
    availableModels,
    setActiveModel,
    offlineMode,
    setOfflineMode,
    refreshLocalModels,
    lastLocalScanTime,
    conversationMode,
    setConversationMode,
    switchWorkspace,
    sidecarOnline,
    setActiveNav
  } = useApp()

  const [isDropdownOpen, setIsDropdownOpen] = useState(false)
  const [selectedFilter, setSelectedFilter] = useState<SelectorCategoryFilter>('All Models')
  const [isRefreshing, setIsRefreshing] = useState(false)
  const [refreshNotification, setRefreshNotification] = useState<string | null>(null)
  const [showFolderModal, setShowFolderModal] = useState(false)
  const [folderInput, setFolderInput] = useState('')
  const [folderError, setFolderError] = useState<string | null>(null)

  const handleRefresh = async (e: React.MouseEvent) => {
    e.stopPropagation()
    setIsRefreshing(true)
    const result = await refreshLocalModels()
    setIsRefreshing(false)
    setRefreshNotification(result.summary)
    setTimeout(() => setRefreshNotification(null), 4000)
  }

  const handleOpenWorkspacePicker = async () => {
    const picked = await DesktopBridge.pickWorkspaceFolder()
    if (picked) {
      await switchWorkspace(picked)
      return
    }
    setFolderInput(currentProject.rootPath || '')
    setFolderError(null)
    setShowFolderModal(true)
  }

  const handleApplyWorkspacePath = async (e: React.FormEvent) => {
    e.preventDefault()
    if (!folderInput.trim()) return
    const res = await switchWorkspace(folderInput.trim())
    if (res.success) {
      setShowFolderModal(false)
      setFolderError(null)
    } else {
      setFolderError(res.error || 'Failed to attach folder.')
    }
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
        return Boolean(m.isVerified || m.status === 'online')
      }
      if (selectedFilter === 'Offline') {
        return m.status === 'offline'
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
    'Offline'
  ]

  const isUnrestricted = conversationMode === 'unrestricted'
  const isNative = DesktopBridge.isNativeDesktop()

  return (
    <header
      data-tauri-drag-region
      onDoubleClick={e => {
        if (isNative && e.target === e.currentTarget) {
          void DesktopBridge.windowControl('maximize')
        }
      }}
      className="h-10 bg-[#0a0b0f] border-b border-[#1f2430] flex items-center justify-between px-3 select-none text-xs z-30"
    >
      {/* Left: Branding & Active Project Picker */}
      <div className="flex items-center space-x-3">
        <div className="flex items-center space-x-2" data-tauri-drag-region>
          <img
            src="/omniforge-logo.svg"
            alt="OMNIFORGE"
            className="w-5 h-5 rounded object-contain shadow-glow-cyan"
          />
          <span className="font-semibold text-zinc-100 tracking-wider text-xs">OMNIFORGE</span>
          <span className="text-[10px] px-1.5 py-0.5 rounded bg-cyan-950/80 text-cyan-400 border border-cyan-800/50 font-mono font-medium">
            v1.0.2
          </span>
        </div>

        <div className="h-4 w-[1px] bg-zinc-800" />

        <button
          onClick={handleOpenWorkspacePicker}
          title={`Active workspace: ${currentProject.rootPath}\nClick to open another folder`}
          className="flex items-center space-x-2 text-zinc-400 hover:text-zinc-200 cursor-pointer transition-colors px-1.5 py-0.5 rounded hover:bg-zinc-900/60"
        >
          <FolderOpen className="w-3.5 h-3.5 text-cyan-400" />
          <span className="font-medium text-zinc-300 max-w-[160px] truncate">{currentProject.name}</span>
          <span className="text-[10px] text-zinc-500 font-mono">({currentProject.gitBranch})</span>
        </button>
      </div>

      {/* Center: Quick Navigation / Search */}
      <div className="flex-1 max-w-md mx-4">
        <button
          onClick={() => setActiveNav('models')}
          className="w-full h-6 px-2.5 rounded bg-[#13151b] border border-[#1f2430] hover:border-zinc-700 text-zinc-400 flex items-center justify-between transition-all group shadow-inner"
        >
          <div className="flex items-center space-x-2">
            <Search className="w-3 h-3 text-zinc-500 group-hover:text-cyan-400 transition-colors" />
            <span className="text-[11px] text-zinc-400 truncate">
              Open Model Catalogues, Vault Keys, or Free Cloud Models...
            </span>
          </div>
          <kbd className="text-[10px] bg-zinc-800/80 border border-zinc-700/60 px-1.5 py-0.2 rounded font-mono text-zinc-400">
            Models
          </kbd>
        </button>
      </div>

      {/* Right: Model Selector & Runtime Telemetry */}
      <div className="flex items-center space-x-2.5">
        {/* Model Quick Switcher */}
        <div className="relative">
          <button
            onClick={() => setIsDropdownOpen(!isDropdownOpen)}
            className="flex items-center space-x-1.5 px-2 py-1 rounded bg-[#13151b] border border-[#1f2430] hover:border-cyan-500/40 text-zinc-300 hover:text-white transition-all text-[11px]"
          >
            <Sparkles className="w-3 h-3 text-cyan-400" />
            <span className="font-mono text-zinc-200 max-w-[170px] truncate">{activeModel.name}</span>
            {activeModel.isLocal ? (
              <span className="text-[9px] px-1 py-0.2 rounded bg-emerald-950 text-emerald-400 border border-emerald-800/40 font-mono">
                LOCAL
              </span>
            ) : activeModel.hostingType === 'Ollama Cloud' ? (
              <span className="text-[9px] px-1 py-0.2 rounded bg-purple-950 text-purple-400 border border-purple-800/40 font-mono">
                OLLAMA CLOUD
              </span>
            ) : (
              <span className="text-[9px] px-1 py-0.2 rounded bg-blue-950 text-blue-400 border border-blue-800/40 font-mono">
                {activeModel.requiresApiKey === false ? 'FREE CLOUD' : 'CLOUD'}
              </span>
            )}
            <ChevronDown className={`w-3 h-3 text-zinc-500 transition-transform ${isDropdownOpen ? 'rotate-180' : ''}`} />
          </button>

          {isDropdownOpen && (
            <>
              <div className="fixed inset-0 z-40" onClick={() => setIsDropdownOpen(false)} />
              <div className="absolute right-0 top-full mt-1.5 w-96 bg-[#111318] border border-[#1f2430] rounded-lg shadow-2xl p-2 z-50 text-zinc-200 space-y-2">
                <div className="flex items-center justify-between pb-2 border-b border-zinc-800/80 px-1">
                  <div className="flex items-center space-x-1.5">
                    <Cpu className="w-3.5 h-3.5 text-cyan-400" />
                    <span className="text-[10px] uppercase font-mono font-bold text-zinc-300 tracking-wider">
                      Available Models ({availableModels.length})
                    </span>
                  </div>

                  <button
                    onClick={handleRefresh}
                    disabled={isRefreshing}
                    className="px-2 py-0.5 rounded bg-zinc-800 hover:bg-zinc-700 text-zinc-300 hover:text-white text-[10px] font-mono flex items-center space-x-1 transition-colors border border-zinc-700"
                    title="Rescan local Ollama & LM Studio dynamically"
                  >
                    <RefreshCw className={`w-2.5 h-2.5 ${isRefreshing ? 'animate-spin text-cyan-400' : ''}`} />
                    <span>REFRESH</span>
                  </button>
                </div>

                {refreshNotification && (
                  <div className="px-2 py-1 rounded bg-emerald-950/80 border border-emerald-700/60 text-emerald-300 text-[10px] font-mono flex items-center space-x-1.5">
                    <CheckCircle2 className="w-3 h-3 text-emerald-400 shrink-0" />
                    <span>{refreshNotification}</span>
                  </div>
                )}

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

                <div className="max-h-72 overflow-y-auto space-y-1 pr-1 divide-y divide-zinc-800/40">
                  {filteredModels.length === 0 ? (
                    <div className="py-4 text-center text-zinc-500 font-mono text-[11px]">
                      No live models matching &apos;{selectedFilter}&apos;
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
                              <span className="font-semibold text-[11px] text-zinc-200 font-mono truncate">{m.name}</span>
                              {m.isLoaded && (
                                <span className="text-[9px] px-1 py-0.2 rounded bg-amber-950 text-amber-300 border border-amber-800 font-mono">
                                  IN VRAM
                                </span>
                              )}
                            </div>

                            {isInstalledLocal ? (
                              <div className="text-[10px] text-zinc-400 font-mono flex items-center space-x-1.5">
                                <span className="text-cyan-400 font-medium">{m.parameterSize || 'Local'}</span>
                                <span>•</span>
                                <span className="text-zinc-300">{m.quantization || '-'}</span>
                                <span>•</span>
                                <span className="text-zinc-300">{m.diskSizeFormatted || '-'}</span>
                                <span>•</span>
                                <span className="text-emerald-400">{m.format?.toUpperCase() || 'GGUF'}</span>
                              </div>
                            ) : isOllamaCloud ? (
                              <div className="text-[10px] text-purple-400 font-mono flex items-center space-x-1.5">
                                <span>Ollama Cloud</span>
                                <span>•</span>
                                <span className="text-purple-300 truncate max-w-[140px]">{m.remoteHost || 'ollama.com'}</span>
                              </div>
                            ) : (
                              <div className="text-[10px] text-zinc-500 font-mono">
                                {m.provider} • {(m.contextWindow / 1000).toFixed(0)}k ctx • {m.costPer1k === 0 ? 'FREE' : `$${m.costPer1k}/1k`}
                              </div>
                            )}
                          </div>

                          <div className="flex flex-col items-end space-y-1 shrink-0">
                            <span
                              className={`text-[9px] px-1.5 py-0.5 rounded font-mono ${
                                m.status === 'online'
                                  ? 'bg-emerald-950 text-emerald-400 border border-emerald-800/50'
                                  : 'bg-zinc-800 text-zinc-400'
                              }`}
                            >
                              {isInstalledLocal ? 'ON-DISK' : m.status.toUpperCase()}
                            </span>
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

                <div className="pt-1.5 border-t border-zinc-800/80 flex items-center justify-between text-[10px] font-mono text-zinc-500 px-1">
                  <span>Last Scan: {lastLocalScanTime}</span>
                  <span className={sidecarOnline ? 'text-emerald-400' : 'text-amber-400'}>
                    Sidecar: {sidecarOnline ? 'ONLINE' : 'OFFLINE'}
                  </span>
                </div>
              </div>
            </>
          )}
        </div>

        {/* Unrestricted Mode Toggle */}
        <button
          onClick={() => setConversationMode(isUnrestricted ? 'assisted' : 'unrestricted')}
          title={
            isUnrestricted
              ? 'Unrestricted Cline Auto Mode Active: agent has full workspace & terminal autonomy. Click for Assisted approval mode.'
              : 'Click to enable Unrestricted Cline Auto Execution.'
          }
          className={`flex items-center space-x-1 px-2 py-0.5 rounded text-[10px] font-mono transition-all border ${
            isUnrestricted
              ? 'bg-amber-950/70 border-amber-700/70 text-amber-300'
              : 'bg-zinc-900 border-zinc-800 text-zinc-400 hover:border-zinc-700'
          }`}
        >
          {isUnrestricted ? <Zap className="w-3 h-3 text-amber-400" /> : <ShieldCheck className="w-3 h-3 text-emerald-400" />}
          <span>{isUnrestricted ? 'UNRESTRICTED' : 'SUPERVISED'}</span>
        </button>

        {/* Offline Engineering Mode Toggle */}
        <button
          onClick={() => setOfflineMode(!offlineMode)}
          className={`flex items-center space-x-1 px-2 py-0.5 rounded text-[10px] font-mono transition-all ${
            offlineMode
              ? 'bg-emerald-950/80 border border-emerald-700/70 text-emerald-300'
              : 'bg-zinc-900 border border-zinc-800 text-zinc-400 hover:border-zinc-700'
          }`}
        >
          {offlineMode ? (
            <>
              <HardDrive className="w-3 h-3 text-emerald-400" />
              <span>LOCAL ONLY</span>
            </>
          ) : (
            <>
              <Radio className="w-3 h-3 text-cyan-400" />
              <span>HYBRID</span>
            </>
          )}
        </button>

        {/* Sidecar Live Health Indicator */}
        <div
          title={sidecarOnline ? 'OMNIFORGE Sidecar Connected' : 'Waiting for OMNIFORGE Sidecar'}
          className="flex items-center space-x-1 text-[10px] font-mono text-zinc-500"
        >
          <Circle
            className={`w-2 h-2 ${
              sidecarOnline ? 'fill-emerald-400 text-emerald-400' : 'fill-amber-400 text-amber-400 animate-pulse'
            }`}
          />
          <span>{activeModel.latencyMs > 0 ? `${activeModel.latencyMs}ms` : sidecarOnline ? 'READY' : 'SYNC'}</span>
        </div>

        {isNative && (
          <div className="flex items-center space-x-0.5 pl-2 ml-1 border-l border-zinc-800">
            <button
              onClick={() => void DesktopBridge.windowControl('minimize')}
              className="w-6 h-6 rounded hover:bg-zinc-800 text-zinc-400 hover:text-zinc-100 flex items-center justify-center transition-colors"
              title="Minimize"
            >
              <Minus className="w-3.5 h-3.5" />
            </button>
            <button
              onClick={() => void DesktopBridge.windowControl('maximize')}
              className="w-6 h-6 rounded hover:bg-zinc-800 text-zinc-400 hover:text-zinc-100 flex items-center justify-center transition-colors"
              title="Maximize / Restore"
            >
              <Square className="w-3 h-3" />
            </button>
            <button
              onClick={() => void DesktopBridge.windowControl('close')}
              className="w-6 h-6 rounded hover:bg-rose-600/80 text-zinc-400 hover:text-white flex items-center justify-center transition-colors"
              title="Close Window"
            >
              <X className="w-3.5 h-3.5" />
            </button>
          </div>
        )}
      </div>

      {/* Browser fallback Workspace Path Modal */}
      {showFolderModal && (
        <div className="fixed inset-0 z-50 bg-black/70 flex items-center justify-center p-4">
          <form
            onSubmit={handleApplyWorkspacePath}
            className="w-full max-w-md bg-[#111318] border border-zinc-700 rounded-lg p-4 space-y-3 shadow-2xl"
          >
            <div className="flex items-center space-x-2 text-zinc-100 font-semibold text-sm">
              <Layers className="w-4 h-4 text-cyan-400" />
              <span>Open Workspace Folder</span>
            </div>
            <p className="text-[11px] text-zinc-400">
              Enter an existing directory path on the host machine to mount as your active coding workspace.
            </p>
            <input
              type="text"
              value={folderInput}
              onChange={e => setFolderInput(e.target.value)}
              placeholder="/path/to/project or C:\Projects\MyApp"
              className="w-full px-3 py-2 rounded bg-[#090a0d] border border-zinc-700 text-zinc-200 font-mono text-xs outline-none focus:border-cyan-500"
              autoFocus
            />
            {folderError && (
              <div className="flex items-center space-x-1.5 text-[11px] text-red-400">
                <ShieldAlert className="w-3.5 h-3.5 shrink-0" />
                <span>{folderError}</span>
              </div>
            )}
            <div className="flex justify-end space-x-2">
              <button
                type="button"
                onClick={() => setShowFolderModal(false)}
                className="px-3 py-1 rounded bg-zinc-800 hover:bg-zinc-700 text-zinc-300 text-xs"
              >
                Cancel
              </button>
              <button
                type="submit"
                className="px-3 py-1 rounded bg-cyan-500 hover:bg-cyan-400 text-black font-semibold text-xs"
              >
                Open Workspace
              </button>
            </div>
          </form>
        </div>
      )}
    </header>
  )
}
