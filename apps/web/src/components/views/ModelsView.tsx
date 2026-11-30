import React, { useState } from 'react'
import {
  Cpu,
  Plus,
  Sparkles,
  Key,
  CheckCircle2,
  XCircle,
  Circle,
  RefreshCw,
  Zap,
  Trash2,
  Edit2,
  ExternalLink,
  ShieldCheck,
  Search,
  Check,
  X,
  Server,
  Radio,
  HardDrive,
  Route
} from 'lucide-react'
import { useApp } from '../../context/AppContext'
import { ProviderEntity } from '../../types'
import { LocalModelManagerView } from './LocalModelManagerView'
import { MultiKeyVaultView } from './MultiKeyVaultView'
import { IntelligentRoutingView } from './IntelligentRoutingView'
import { ModelDiscoveryView } from './ModelDiscoveryView'
import { ModelEvaluationView } from './ModelEvaluationView'
import { SeparatedModelCataloguesView } from './SeparatedModelCataloguesView'
import { Award, Cloud, Layers as LayersIcon } from 'lucide-react'
import { FreeCloudHubView } from './FreeCloudHubView'

export const ModelsView: React.FC = () => {
  const {
    providers,
    addProvider,
    updateProvider,
    removeProvider,
    testProviderConnection,
    activeModel,
    setActiveModel,
    availableModels,
    offlineMode,
    refreshLocalModels,
    lastLocalScanTime
  } = useApp()

  const [activeTab, setActiveTab] = useState<'catalogues' | 'free-cloud' | 'discovery' | 'evaluation' | 'matrix' | 'vault' | 'routing' | 'local-engine'>('catalogues')
  const [searchQuery, setSearchQuery] = useState('')
  const [filterMode, setFilterMode] = useState<'all' | 'local' | 'cloud' | 'tools' | 'vision'>('all')
  const [isModalOpen, setIsModalOpen] = useState(false)
  const [editingProviderId, setEditingProviderId] = useState<string | null>(null)
  const [testingId, setTestingId] = useState<string | null>(null)
  const [isRefreshingLocal, setIsRefreshingLocal] = useState(false)
  const [refreshNotice, setRefreshNotice] = useState<string | null>(null)

  // Form State for Add / Edit
  const [formData, setFormData] = useState<{
    name: string
    type: string
    baseUrl: string
    apiKey: string
    defaultModel: string
    contextWindow: number
    isLocal: boolean
    supportsTools: boolean
    supportsVision: boolean
    supportsJsonSchema: boolean
    supportsReasoning: boolean
  }>({
    name: '',
    type: 'custom',
    baseUrl: 'http://localhost:8000/v1',
    apiKey: '',
    defaultModel: 'custom-model',
    contextWindow: 32768,
    isLocal: true,
    supportsTools: true,
    supportsVision: false,
    supportsJsonSchema: true,
    supportsReasoning: false
  })

  const openAddModal = () => {
    setEditingProviderId(null)
    setFormData({
      name: '',
      type: 'custom',
      baseUrl: 'http://localhost:8000/v1',
      apiKey: '',
      defaultModel: 'custom-model',
      contextWindow: 32768,
      isLocal: true,
      supportsTools: true,
      supportsVision: false,
      supportsJsonSchema: true,
      supportsReasoning: false
    })
    setIsModalOpen(true)
  }

  const openEditModal = (p: ProviderEntity) => {
    setEditingProviderId(p.id)
    setFormData({
      name: p.name,
      type: p.type,
      baseUrl: p.baseUrl,
      apiKey: p.apiKeys[0] || '',
      defaultModel: p.defaultModel,
      contextWindow: p.contextWindow,
      isLocal: p.isLocal,
      supportsTools: p.supportsTools,
      supportsVision: p.supportsVision,
      supportsJsonSchema: p.supportsJsonSchema,
      supportsReasoning: p.supportsReasoning
    })
    setIsModalOpen(true)
  }

  const handleSave = async (e: React.FormEvent) => {
    e.preventDefault()
    if (!formData.name.trim() || !formData.baseUrl.trim()) return

    let targetId = editingProviderId || formData.name.trim().toLowerCase().replace(/[^a-z0-9]+/g, '_')
    if (editingProviderId) {
      updateProvider(editingProviderId, {
        name: formData.name,
        type: formData.type,
        baseUrl: formData.baseUrl,
        apiKeys: formData.apiKey ? [formData.apiKey] : [],
        defaultModel: formData.defaultModel,
        contextWindow: formData.contextWindow,
        isLocal: formData.isLocal,
        supportsTools: formData.supportsTools,
        supportsVision: formData.supportsVision,
        supportsJsonSchema: formData.supportsJsonSchema,
        supportsReasoning: formData.supportsReasoning
      })
    } else {
      const newProv: ProviderEntity = {
        id: targetId,
        name: formData.name,
        type: formData.type,
        baseUrl: formData.baseUrl,
        apiKeys: formData.apiKey ? [formData.apiKey] : [],
        isLocal: formData.isLocal,
        requiresApiKey: !formData.isLocal,
        defaultModel: formData.defaultModel,
        contextWindow: formData.contextWindow,
        supportsTools: formData.supportsTools,
        supportsVision: formData.supportsVision,
        supportsJsonSchema: formData.supportsJsonSchema,
        supportsReasoning: formData.supportsReasoning,
        status: 'testing',
        latencyMs: 0,
        discoveredModels: [formData.defaultModel],
        lastTested: 'Just now'
      }
      await addProvider(newProv)
    }

    setIsModalOpen(false)
    const ok = await testProviderConnection(targetId)
    setRefreshNotice(
      ok
        ? `Saved & connected to '${formData.name}' (${formData.baseUrl}).`
        : `Saved '${formData.name}', but live endpoint probe returned offline — check API key or URL.`
    )
    setTimeout(() => setRefreshNotice(null), 5000)
  }

  const handleTest = async (id: string) => {
    setTestingId(id)
    await testProviderConnection(id)
    setTestingId(null)
  }

  const filteredProviders = providers.filter(p => {
    const matchesSearch =
      p.name.toLowerCase().includes(searchQuery.toLowerCase()) ||
      p.baseUrl.toLowerCase().includes(searchQuery.toLowerCase()) ||
      p.defaultModel.toLowerCase().includes(searchQuery.toLowerCase()) ||
      p.type.toLowerCase().includes(searchQuery.toLowerCase())

    if (!matchesSearch) return false

    if (filterMode === 'local') return p.isLocal
    if (filterMode === 'cloud') return !p.isLocal
    if (filterMode === 'tools') return p.supportsTools
    if (filterMode === 'vision') return p.supportsVision
    return true
  })

  return (
    <div className="flex-1 h-full overflow-y-auto p-6 bg-[#090a0d] space-y-6 text-zinc-200">
      {/* Header Banner */}
      <div className="flex items-center justify-between border-b border-[#1f2430] pb-4">
        <div>
          <h1 className="text-xl font-bold text-zinc-100 flex items-center space-x-2">
            <Cpu className="w-5 h-5 text-cyan-400" />
            <span>Model Control Center</span>
            <span className="text-[10px] px-2 py-0.5 rounded bg-cyan-950 text-cyan-400 border border-cyan-800 font-mono">
              {providers.length} PROVIDERS REGISTERED
            </span>
          </h1>
          <p className="text-xs text-zinc-400 mt-1">
            Configure local hardware runtimes, cloud AI gateways, multi-key rotation, and capability detection.
          </p>
        </div>

        <div className="flex items-center space-x-2">
          <button
            onClick={async () => {
              setIsRefreshingLocal(true)
              const res = await refreshLocalModels()
              setIsRefreshingLocal(false)
              setRefreshNotice(res.summary)
              setTimeout(() => setRefreshNotice(null), 5000)
            }}
            disabled={isRefreshingLocal}
            className="px-3 py-1.5 rounded-lg bg-cyan-950 hover:bg-cyan-900 border border-cyan-800 text-cyan-300 font-mono text-xs flex items-center space-x-1.5 transition-all shadow-sm"
          >
            <RefreshCw className={`w-3.5 h-3.5 ${isRefreshingLocal ? 'animate-spin text-cyan-400' : ''}`} />
            <span>REFRESH LOCAL MODELS</span>
          </button>
          <button
            onClick={() => {
              providers.forEach(p => testProviderConnection(p.id))
            }}
            className="px-3 py-1.5 rounded-lg bg-zinc-800 hover:bg-zinc-700 text-zinc-200 text-xs flex items-center space-x-1.5 transition-colors"
          >
            <RefreshCw className="w-3.5 h-3.5" />
            <span>Probe All Endpoints</span>
          </button>
          <button
            onClick={openAddModal}
            className="px-3 py-1.5 rounded-lg bg-cyan-500 hover:bg-cyan-400 text-black font-semibold text-xs flex items-center space-x-1.5 shadow-glow-cyan transition-all"
          >
            <Plus className="w-3.5 h-3.5" />
            <span>Add Custom Endpoint</span>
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

      {/* Sub-View Navigation Tabs */}
      <div className="flex items-center space-x-2 border-b border-[#1f2430] pb-3 overflow-x-auto">
        <button
          onClick={() => setActiveTab('catalogues')}
          className={`px-3 py-1.5 rounded-lg text-xs font-medium flex items-center space-x-2 transition-all ${
            activeTab === 'catalogues'
              ? 'bg-zinc-800 text-cyan-400 border border-zinc-700 shadow-sm'
              : 'text-zinc-400 hover:text-zinc-200 hover:bg-zinc-900/60'
          }`}
        >
          <LayersIcon className="w-3.5 h-3.5 text-cyan-400" />
          <span>Separated Model Catalogues (5 Tiers)</span>
        </button>

        <button
          onClick={() => setActiveTab('free-cloud')}
          className={`px-3 py-1.5 rounded-lg text-xs font-medium flex items-center space-x-2 transition-all ${
            activeTab === 'free-cloud'
              ? 'bg-zinc-800 text-emerald-400 border border-zinc-700 shadow-sm'
              : 'text-zinc-400 hover:text-zinc-200 hover:bg-zinc-900/60'
          }`}
        >
          <Cloud className="w-3.5 h-3.5 text-emerald-400" />
          <span>Free Cloud Models (Google Auth)</span>
        </button>

        <button
          onClick={() => setActiveTab('discovery')}
          className={`px-3 py-1.5 rounded-lg text-xs font-medium flex items-center space-x-2 transition-all ${
            activeTab === 'discovery'
              ? 'bg-zinc-800 text-cyan-400 border border-zinc-700 shadow-sm'
              : 'text-zinc-400 hover:text-zinc-200 hover:bg-zinc-900/60'
          }`}
        >
          <Sparkles className="w-3.5 h-3.5 text-cyan-400" />
          <span>Universal Free Model Discovery</span>
        </button>

        <button
          onClick={() => setActiveTab('evaluation')}
          className={`px-3 py-1.5 rounded-lg text-xs font-medium flex items-center space-x-2 transition-all ${
            activeTab === 'evaluation'
              ? 'bg-zinc-800 text-amber-400 border border-zinc-700 shadow-sm'
              : 'text-zinc-400 hover:text-zinc-200 hover:bg-zinc-900/60'
          }`}
        >
          <Award className="w-3.5 h-3.5 text-amber-400" />
          <span>Model Intelligence & Evaluation</span>
        </button>

        <button
          onClick={() => setActiveTab('matrix')}
          className={`px-3 py-1.5 rounded-lg text-xs font-medium flex items-center space-x-2 transition-all ${
            activeTab === 'matrix'
              ? 'bg-zinc-800 text-cyan-400 border border-zinc-700 shadow-sm'
              : 'text-zinc-400 hover:text-zinc-200 hover:bg-zinc-900/60'
          }`}
        >
          <Cpu className="w-3.5 h-3.5" />
          <span>Universal Provider Matrix ({providers.length})</span>
        </button>

        <button
          onClick={() => setActiveTab('vault')}
          className={`px-3 py-1.5 rounded-lg text-xs font-medium flex items-center space-x-2 transition-all ${
            activeTab === 'vault'
              ? 'bg-zinc-800 text-amber-400 border border-zinc-700 shadow-sm'
              : 'text-zinc-400 hover:text-zinc-200 hover:bg-zinc-900/60'
          }`}
        >
          <Key className="w-3.5 h-3.5" />
          <span>Multi-Key Vault & Accounts</span>
        </button>

        <button
          onClick={() => setActiveTab('routing')}
          className={`px-3 py-1.5 rounded-lg text-xs font-medium flex items-center space-x-2 transition-all ${
            activeTab === 'routing'
              ? 'bg-zinc-800 text-purple-400 border border-zinc-700 shadow-sm'
              : 'text-zinc-400 hover:text-zinc-200 hover:bg-zinc-900/60'
          }`}
        >
          <Route className="w-3.5 h-3.5" />
          <span>Intelligent Routing & Failover</span>
        </button>

        <button
          onClick={() => setActiveTab('local-engine')}
          className={`px-3 py-1.5 rounded-lg text-xs font-medium flex items-center space-x-2 transition-all ${
            activeTab === 'local-engine'
              ? 'bg-zinc-800 text-emerald-400 border border-zinc-700 shadow-sm'
              : 'text-zinc-400 hover:text-zinc-200 hover:bg-zinc-900/60'
          }`}
        >
          <HardDrive className="w-3.5 h-3.5" />
          <span>Local AI Engine & Offline Manager</span>
          {offlineMode && (
            <span className="text-[9px] px-1.5 py-0.2 rounded bg-emerald-950 text-emerald-400 border border-emerald-800 font-mono">
              AIR-GAPPED ACTIVE
            </span>
          )}
        </button>
      </div>

      {activeTab === 'catalogues' ? (
        <SeparatedModelCataloguesView />
      ) : activeTab === 'free-cloud' ? (
        <FreeCloudHubView />
      ) : activeTab === 'discovery' ? (
        <ModelDiscoveryView />
      ) : activeTab === 'evaluation' ? (
        <ModelEvaluationView />
      ) : activeTab === 'vault' ? (
        <MultiKeyVaultView />
      ) : activeTab === 'routing' ? (
        <IntelligentRoutingView />
      ) : activeTab === 'local-engine' ? (
        <LocalModelManagerView isEmbedded />
      ) : (
        <>
          {/* Filter & Search Bar */}
          <div className="flex items-center justify-between space-x-4 bg-[#0e1015] p-2.5 rounded-lg border border-[#1f2430]">
        <div className="flex items-center space-x-2 flex-1 max-w-sm">
          <Search className="w-4 h-4 text-zinc-500 ml-1" />
          <input
            type="text"
            value={searchQuery}
            onChange={e => setSearchQuery(e.target.value)}
            placeholder="Search providers, models, or endpoints..."
            className="w-full bg-transparent text-xs text-zinc-200 outline-none placeholder-zinc-500 font-mono"
          />
        </div>

        <div className="flex items-center space-x-1 bg-zinc-900/80 p-0.5 rounded border border-zinc-800 text-[11px]">
          {(['all', 'local', 'cloud', 'tools', 'vision'] as const).map(mode => (
            <button
              key={mode}
              onClick={() => setFilterMode(mode)}
              className={`px-2.5 py-1 rounded capitalize transition-colors ${
                filterMode === mode
                  ? 'bg-zinc-800 text-cyan-400 font-medium'
                  : 'text-zinc-500 hover:text-zinc-300'
              }`}
            >
              {mode === 'all'
                ? `All (${providers.length})`
                : mode === 'local'
                ? 'Local Silicon'
                : mode === 'cloud'
                ? 'Cloud APIs'
                : mode}
            </button>
          ))}
        </div>
      </div>

      {/* Providers Grid */}
      <div className="grid grid-cols-2 gap-4">
        {filteredProviders.map(prov => {
          const isCurrentActive =
            activeModel.provider === prov.type || activeModel.name.includes(prov.name)

          return (
            <div
              key={prov.id}
              className={`p-4 rounded-lg border transition-all ${
                isCurrentActive
                  ? 'bg-[#12151d] border-cyan-500/50 shadow-glow-cyan'
                  : 'bg-[#0e1015] border-[#1f2430] hover:border-zinc-700'
              }`}
            >
              {/* Card Header */}
              <div className="flex items-center justify-between">
                <div className="flex items-center space-x-2">
                  <div
                    className={`w-2.5 h-2.5 rounded-full ${
                      prov.status === 'online'
                        ? 'bg-emerald-400 shadow-glow-emerald animate-pulse'
                        : prov.status === 'testing'
                        ? 'bg-amber-400 animate-spin'
                        : 'bg-zinc-600'
                    }`}
                  />
                  <span className="font-bold text-sm text-zinc-100 font-mono">{prov.name}</span>
                </div>

                <div className="flex items-center space-x-1.5">
                  {prov.isLocal ? (
                    <span className="text-[10px] px-2 py-0.5 rounded bg-emerald-950 text-emerald-400 border border-emerald-800/40 font-mono">
                      OFFLINE SILICON
                    </span>
                  ) : (
                    <span className="text-[10px] px-2 py-0.5 rounded bg-zinc-800 text-zinc-300 font-mono">
                      CLOUD API
                    </span>
                  )}
                  {isCurrentActive && (
                    <span className="text-[10px] px-2 py-0.5 rounded bg-cyan-950 text-cyan-300 border border-cyan-800 font-mono">
                      ACTIVE
                    </span>
                  )}
                </div>
              </div>

              {/* URL & Model Spec */}
              <div className="mt-2.5 space-y-1 text-xs font-mono text-zinc-400 bg-black/40 p-2.5 rounded border border-zinc-800/60">
                <div className="flex items-center justify-between">
                  <span className="text-zinc-500">ENDPOINT</span>
                  <span className="text-zinc-300 truncate max-w-[240px]">{prov.baseUrl}</span>
                </div>
                <div className="flex items-center justify-between">
                  <span className="text-zinc-500">DEFAULT MODEL</span>
                  <span className="text-cyan-400">{prov.defaultModel}</span>
                </div>
                <div className="flex items-center justify-between">
                  <span className="text-zinc-500">CONTEXT LIMIT</span>
                  <span className="text-zinc-200">{(prov.contextWindow / 1000).toFixed(0)}k tokens</span>
                </div>
              </div>

              {/* Capabilities Tags */}
              <div className="mt-2.5 flex flex-wrap gap-1 text-[10px] font-mono">
                {prov.supportsTools && (
                  <span className="px-1.5 py-0.5 rounded bg-zinc-900 border border-zinc-800 text-cyan-400">
                    ✓ Tools (FC)
                  </span>
                )}
                {prov.supportsVision && (
                  <span className="px-1.5 py-0.5 rounded bg-zinc-900 border border-zinc-800 text-emerald-400">
                    ✓ Vision
                  </span>
                )}
                {prov.supportsJsonSchema && (
                  <span className="px-1.5 py-0.5 rounded bg-zinc-900 border border-zinc-800 text-indigo-400">
                    ✓ JSON Schema
                  </span>
                )}
                {prov.supportsReasoning && (
                  <span className="px-1.5 py-0.5 rounded bg-zinc-900 border border-zinc-800 text-amber-400">
                    ✓ Reasoning
                  </span>
                )}
                {prov.apiKeys.length > 1 && (
                  <span className="px-1.5 py-0.5 rounded bg-zinc-900 border border-zinc-800 text-zinc-300">
                    Key Vault: {prov.apiKeys.length} keys
                  </span>
                )}
              </div>

              {/* Card Bottom Actions */}
              <div className="mt-3 pt-2.5 border-t border-zinc-800/80 flex items-center justify-between text-xs">
                <div className="flex items-center space-x-1.5 font-mono text-[11px] text-zinc-400">
                  <span>Ping: {prov.latencyMs}ms</span>
                  {prov.lastTested && <span className="text-zinc-600">• {prov.lastTested}</span>}
                </div>

                <div className="flex items-center space-x-1">
                  <button
                    onClick={() => handleTest(prov.id)}
                    disabled={testingId === prov.id}
                    className="px-2 py-1 rounded bg-zinc-800 hover:bg-zinc-700 text-zinc-300 text-[11px] font-medium transition-colors flex items-center space-x-1"
                  >
                    <RefreshCw className={`w-3 h-3 ${testingId === prov.id ? 'animate-spin' : ''}`} />
                    <span>Test</span>
                  </button>

                  <button
                    onClick={() => {
                      const matched = availableModels.find(
                        m => m.provider === prov.type || m.name.includes(prov.defaultModel)
                      )
                      if (matched) {
                        setActiveModel(matched)
                      }
                    }}
                    className={`px-2.5 py-1 rounded text-[11px] font-medium transition-colors ${
                      isCurrentActive
                        ? 'bg-cyan-950 text-cyan-400 border border-cyan-800'
                        : 'bg-zinc-800 hover:bg-zinc-700 text-zinc-300'
                    }`}
                  >
                    {isCurrentActive ? 'Selected' : 'Select'}
                  </button>

                  <button
                    onClick={() => openEditModal(prov)}
                    className="p-1 text-zinc-500 hover:text-zinc-200 rounded"
                    title="Edit Endpoint Configuration"
                  >
                    <Edit2 className="w-3.5 h-3.5" />
                  </button>

                  <button
                    onClick={() => removeProvider(prov.id)}
                    className="p-1 text-zinc-500 hover:text-crimson-400 rounded"
                    title="Remove Provider"
                  >
                    <Trash2 className="w-3.5 h-3.5" />
                  </button>
                </div>
              </div>
            </div>
          )
        })}
      </div>
      </>
      )}

      {/* Add / Edit Provider Modal */}
      {isModalOpen && (
        <div className="fixed inset-0 bg-black/70 backdrop-blur-sm flex items-center justify-center p-4 z-50">
          <div className="w-full max-w-lg bg-[#0e1015] border border-[#272d3b] rounded-xl shadow-panel p-5 space-y-4">
            <div className="flex items-center justify-between border-b border-zinc-800 pb-3">
              <h2 className="text-sm font-bold text-zinc-100 flex items-center space-x-2">
                <Cpu className="w-4 h-4 text-cyan-400" />
                <span>{editingProviderId ? 'Edit AI Provider' : 'Add Custom AI Provider Endpoint'}</span>
              </h2>
              <button
                onClick={() => setIsModalOpen(false)}
                className="text-zinc-500 hover:text-zinc-300 p-1"
              >
                <X className="w-4 h-4" />
              </button>
            </div>

            <form onSubmit={handleSave} className="space-y-3 text-xs">
              <div>
                <label className="block text-zinc-400 font-mono text-[11px] mb-1">
                  PROVIDER NAME *
                </label>
                <input
                  type="text"
                  required
                  value={formData.name}
                  onChange={e => setFormData({ ...formData, name: e.target.value })}
                  placeholder="e.g. Private vLLM Cluster, Local llama.cpp"
                  className="w-full p-2 rounded bg-zinc-900 border border-zinc-800 text-zinc-200 outline-none focus:border-cyan-500 font-sans"
                />
              </div>

              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="block text-zinc-400 font-mono text-[11px] mb-1">
                    PROTOCOL ADAPTER
                  </label>
                  <select
                    value={formData.type}
                    onChange={e => setFormData({ ...formData, type: e.target.value })}
                    className="w-full p-2 rounded bg-zinc-900 border border-zinc-800 text-zinc-200 outline-none font-mono"
                  >
                    <option value="openai">OpenAI Compatible</option>
                    <option value="anthropic">Anthropic Messages</option>
                    <option value="google">Google Gemini REST</option>
                    <option value="ollama">Ollama Local</option>
                    <option value="lmstudio">LM Studio</option>
                    <option value="vllm">vLLM Engine</option>
                    <option value="llamacpp">llama.cpp</option>
                    <option value="deepseek">DeepSeek</option>
                    <option value="groq">Groq LPU</option>
                    <option value="custom">Custom Endpoint</option>
                  </select>
                </div>

                <div>
                  <label className="block text-zinc-400 font-mono text-[11px] mb-1">
                    DEFAULT MODEL ID *
                  </label>
                  <input
                    type="text"
                    required
                    value={formData.defaultModel}
                    onChange={e => setFormData({ ...formData, defaultModel: e.target.value })}
                    placeholder="e.g. gpt-4o, deepseek-chat, coder:3b-fast-gpu"
                    className="w-full p-2 rounded bg-zinc-900 border border-zinc-800 text-zinc-200 outline-none font-mono"
                  />
                </div>
              </div>

              <div>
                <label className="block text-zinc-400 font-mono text-[11px] mb-1">
                  BASE URL (API ENDPOINT) *
                </label>
                <input
                  type="text"
                  required
                  value={formData.baseUrl}
                  onChange={e => setFormData({ ...formData, baseUrl: e.target.value })}
                  placeholder="https://api.openai.com/v1 or http://127.0.0.1:11434"
                  className="w-full p-2 rounded bg-zinc-900 border border-zinc-800 text-zinc-200 outline-none font-mono"
                />
              </div>

              <div>
                <label className="block text-zinc-400 font-mono text-[11px] mb-1">
                  API KEY (STORED WITH AES-256-GCM)
                </label>
                <input
                  type="password"
                  value={formData.apiKey}
                  onChange={e => setFormData({ ...formData, apiKey: e.target.value })}
                  placeholder="Leave empty for local silicon (Ollama / LM Studio)"
                  className="w-full p-2 rounded bg-zinc-900 border border-zinc-800 text-zinc-200 outline-none font-mono"
                />
              </div>

              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="block text-zinc-400 font-mono text-[11px] mb-1">
                    CONTEXT WINDOW
                  </label>
                  <input
                    type="number"
                    value={formData.contextWindow}
                    onChange={e => setFormData({ ...formData, contextWindow: Number(e.target.value) })}
                    className="w-full p-2 rounded bg-zinc-900 border border-zinc-800 text-zinc-200 outline-none font-mono"
                  />
                </div>
                <div className="flex items-center pt-5">
                  <label className="flex items-center space-x-2 cursor-pointer">
                    <input
                      type="checkbox"
                      checked={formData.isLocal}
                      onChange={e => setFormData({ ...formData, isLocal: e.target.checked })}
                      className="rounded bg-zinc-800 text-cyan-400"
                    />
                    <span className="text-zinc-300 font-mono text-[11px]">Local Silicon (Offline Free)</span>
                  </label>
                </div>
              </div>

              {/* Capabilities Checkboxes */}
              <div className="pt-2 border-t border-zinc-800/80 space-y-1.5">
                <span className="text-zinc-500 font-mono text-[10px] uppercase block">
                  Declared Capabilities
                </span>
                <div className="grid grid-cols-2 gap-2 text-[11px] font-mono text-zinc-300">
                  <label className="flex items-center space-x-2 cursor-pointer">
                    <input
                      type="checkbox"
                      checked={formData.supportsTools}
                      onChange={e => setFormData({ ...formData, supportsTools: e.target.checked })}
                      className="rounded bg-zinc-800 text-cyan-400"
                    />
                    <span>Function Calling / Tools</span>
                  </label>
                  <label className="flex items-center space-x-2 cursor-pointer">
                    <input
                      type="checkbox"
                      checked={formData.supportsVision}
                      onChange={e => setFormData({ ...formData, supportsVision: e.target.checked })}
                      className="rounded bg-zinc-800 text-cyan-400"
                    />
                    <span>Vision / Multimodal</span>
                  </label>
                  <label className="flex items-center space-x-2 cursor-pointer">
                    <input
                      type="checkbox"
                      checked={formData.supportsJsonSchema}
                      onChange={e => setFormData({ ...formData, supportsJsonSchema: e.target.checked })}
                      className="rounded bg-zinc-800 text-cyan-400"
                    />
                    <span>Structured JSON Schema</span>
                  </label>
                  <label className="flex items-center space-x-2 cursor-pointer">
                    <input
                      type="checkbox"
                      checked={formData.supportsReasoning}
                      onChange={e => setFormData({ ...formData, supportsReasoning: e.target.checked })}
                      className="rounded bg-zinc-800 text-cyan-400"
                    />
                    <span>Reasoning Tokens (R1/o1)</span>
                  </label>
                </div>
              </div>

              {/* Buttons */}
              <div className="flex items-center justify-end space-x-2 pt-3 border-t border-zinc-800">
                <button
                  type="button"
                  onClick={() => setIsModalOpen(false)}
                  className="px-3 py-1.5 rounded bg-zinc-800 hover:bg-zinc-700 text-zinc-300"
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  className="px-4 py-1.5 rounded bg-cyan-500 hover:bg-cyan-400 text-black font-semibold shadow-glow-cyan"
                >
                  {editingProviderId ? 'Update Provider' : 'Register Provider'}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  )
}
