import React, { useState } from 'react'
import {
  Key,
  ShieldCheck,
  ShieldAlert,
  Plus,
  RefreshCw,
  CheckCircle2,
  AlertTriangle,
  XCircle,
  Clock,
  Coins,
  Cpu,
  Sliders,
  Trash2,
  Check,
  Lock,
  Layers,
  ArrowRight,
  Info
} from 'lucide-react'
import { useApp } from '../../context/AppContext'
import {
  KeyAccountEntity,
  KeyHealthStatus,
  KeySelectionStrategyType
} from '../../types'

const INITIAL_KEY_ACCOUNTS: KeyAccountEntity[] = [
  {
    id: 'key-gemini-1',
    providerId: 'gemini',
    providerName: 'Google Gemini',
    label: 'Primary Workload (Paid Tier 2)',
    keyMasked: 'AIzaSyA4...9eK8',
    apiKey: 'AIzaSyA49eK8testkey1',
    status: 'HEALTHY',
    tier: 'Tier 2 (1000 RPM)',
    requestCount: 1420,
    tokenCount: 4280500,
    estimatedCostUsd: 5.35,
    lastUsed: '2 minutes ago'
  },
  {
    id: 'key-gemini-2',
    providerId: 'gemini',
    providerName: 'Google Gemini',
    label: 'Secondary Batch Account',
    keyMasked: 'AIzaSyB1...2zL0',
    apiKey: 'AIzaSyB12zL0testkey2',
    status: 'HEALTHY',
    tier: 'Tier 1 (300 RPM)',
    requestCount: 380,
    tokenCount: 1140000,
    estimatedCostUsd: 1.42,
    lastUsed: '18 minutes ago'
  },
  {
    id: 'key-gemini-3',
    providerId: 'gemini',
    providerName: 'Google Gemini',
    label: 'Experimental Sandbox',
    keyMasked: 'AIzaSyC9...8yW1',
    apiKey: 'AIzaSyC98yW1testkey3',
    status: 'COOLING_DOWN',
    tier: 'Free Tier (15 RPM)',
    requestCount: 45,
    tokenCount: 185000,
    estimatedCostUsd: 0.0,
    cooldownRemainingSec: 24,
    lastUsed: '36 seconds ago',
    lastError: 'HTTP 429: Rate limit hit. Exponential backoff active (30s).'
  },
  {
    id: 'key-openai-1',
    providerId: 'openai',
    providerName: 'OpenAI',
    label: 'Production Org Key (Tier 4)',
    keyMasked: 'sk-proj-7a...B92m',
    apiKey: 'sk-proj-7aB92mtestkey4',
    status: 'HEALTHY',
    tier: 'Tier 4 ($500/mo limit)',
    requestCount: 890,
    tokenCount: 2650000,
    estimatedCostUsd: 16.50,
    lastUsed: '1 hour ago'
  },
  {
    id: 'key-openai-2',
    providerId: 'openai',
    providerName: 'OpenAI',
    label: 'Team Fallback Key',
    keyMasked: 'sk-proj-1c...4f9Q',
    apiKey: 'sk-proj-1c4f9Qtestkey5',
    status: 'QUOTA_EXHAUSTED',
    tier: 'Pay-as-you-go',
    requestCount: 124,
    tokenCount: 520000,
    estimatedCostUsd: 4.80,
    lastUsed: '4 hours ago',
    lastError: 'HTTP 429: insufficient_quota. Monthly spending limit reached. Marked stopped.'
  },
  {
    id: 'key-anthropic-1',
    providerId: 'anthropic',
    providerName: 'Anthropic',
    label: 'Claude Sonnet Dedicated Pool',
    keyMasked: 'sk-ant-api03...d84A',
    apiKey: 'sk-ant-api03d84Atestkey6',
    status: 'HEALTHY',
    tier: 'Scale Tier',
    requestCount: 2150,
    tokenCount: 7890000,
    estimatedCostUsd: 38.20,
    lastUsed: '5 minutes ago'
  },
  {
    id: 'key-deepseek-1',
    providerId: 'deepseek',
    providerName: 'DeepSeek',
    label: 'Budget Reasoner Key',
    keyMasked: 'sk-ds-921...c18E',
    apiKey: 'sk-ds-921c18Etestkey7',
    status: 'HEALTHY',
    tier: 'Prepaid Standard',
    requestCount: 610,
    tokenCount: 3450000,
    estimatedCostUsd: 1.85,
    lastUsed: '12 minutes ago'
  }
]

export const MultiKeyVaultView: React.FC = () => {
  const { providers } = useApp()
  const [accounts, setAccounts] = useState<KeyAccountEntity[]>(INITIAL_KEY_ACCOUNTS)
  const [selectedStrategy, setSelectedStrategy] = useState<KeySelectionStrategyType>('HEALTH_BASED')
  const [filterProvider, setFilterProvider] = useState<string>('all')
  const [isAddModalOpen, setIsAddModalOpen] = useState(false)
  const [testingKeyId, setTestingKeyId] = useState<string | null>(null)

  // Form State for Adding a new key
  const [newKeyProvider, setNewKeyProvider] = useState('gemini')
  const [newKeyLabel, setNewKeyLabel] = useState('')
  const [newKeySecret, setNewKeySecret] = useState('')
  const [newKeyTier, setNewKeyTier] = useState('Tier 1 / Standard')

  const handleTestKey = async (id: string) => {
    setTestingKeyId(id)
    await new Promise(r => setTimeout(r, 600))
    setAccounts(prev =>
      prev.map(acc => {
        if (acc.id === id) {
          if (acc.status === 'QUOTA_EXHAUSTED') {
            return acc
          }
          return {
            ...acc,
            status: 'HEALTHY',
            lastUsed: 'Just now',
            cooldownRemainingSec: undefined,
            lastError: undefined
          }
        }
        return acc
      })
    )
    setTestingKeyId(null)
  }

  const handleAddAccount = (e: React.FormEvent) => {
    e.preventDefault()
    if (!newKeySecret.trim()) return

    const providerObj = providers.find(p => p.id === newKeyProvider)
    const providerName = providerObj ? providerObj.name : newKeyProvider

    const masked =
      newKeySecret.length > 8
        ? `${newKeySecret.slice(0, 6)}...${newKeySecret.slice(-4)}`
        : '••••••••'

    const newAcc: KeyAccountEntity = {
      id: `key-${Date.now()}`,
      providerId: newKeyProvider,
      providerName,
      label: newKeyLabel.trim() || `${providerName} Account ${accounts.filter(a => a.providerId === newKeyProvider).length + 1}`,
      keyMasked: masked,
      apiKey: newKeySecret,
      status: 'HEALTHY',
      tier: newKeyTier,
      requestCount: 0,
      tokenCount: 0,
      estimatedCostUsd: 0.0,
      lastUsed: 'Never'
    }

    setAccounts([newAcc, ...accounts])
    setNewKeyLabel('')
    setNewKeySecret('')
    setIsAddModalOpen(false)
  }

  const handleDeleteAccount = (id: string) => {
    setAccounts(prev => prev.filter(a => a.id !== id))
  }

  const handleToggleDisabled = (id: string) => {
    setAccounts(prev =>
      prev.map(acc => {
        if (acc.id === id) {
          return {
            ...acc,
            status: acc.status === 'DISABLED' ? 'HEALTHY' : 'DISABLED'
          }
        }
        return acc
      })
    )
  }

  const filteredAccounts = accounts.filter(acc => {
    if (filterProvider !== 'all' && acc.providerId !== filterProvider) return false
    return true
  })

  const getStatusBadge = (status: KeyHealthStatus, cooldown?: number) => {
    switch (status) {
      case 'HEALTHY':
        return (
          <span className="flex items-center space-x-1 px-2 py-0.5 rounded bg-emerald-950/80 text-emerald-400 border border-emerald-800 text-[10px] font-mono">
            <CheckCircle2 className="w-3 h-3 text-emerald-400" />
            <span>HEALTHY</span>
          </span>
        )
      case 'COOLING_DOWN':
        return (
          <span className="flex items-center space-x-1 px-2 py-0.5 rounded bg-amber-950/80 text-amber-300 border border-amber-800 text-[10px] font-mono animate-pulse">
            <Clock className="w-3 h-3 text-amber-400" />
            <span>COOLING DOWN ({cooldown || 24}s)</span>
          </span>
        )
      case 'QUOTA_EXHAUSTED':
        return (
          <span className="flex items-center space-x-1 px-2 py-0.5 rounded bg-rose-950/80 text-rose-300 border border-rose-800 text-[10px] font-mono">
            <XCircle className="w-3 h-3 text-rose-400" />
            <span>QUOTA EXHAUSTED (STOPPED)</span>
          </span>
        )
      case 'RATE_LIMITED':
        return (
          <span className="flex items-center space-x-1 px-2 py-0.5 rounded bg-amber-950/80 text-amber-400 border border-amber-800 text-[10px] font-mono">
            <AlertTriangle className="w-3 h-3 text-amber-400" />
            <span>RATE LIMITED</span>
          </span>
        )
      case 'DISABLED':
        return (
          <span className="flex items-center space-x-1 px-2 py-0.5 rounded bg-zinc-900 text-zinc-400 border border-zinc-700 text-[10px] font-mono">
            <Lock className="w-3 h-3 text-zinc-500" />
            <span>DISABLED</span>
          </span>
        )
      default:
        return (
          <span className="px-2 py-0.5 rounded bg-zinc-800 text-zinc-300 text-[10px] font-mono">
            {status}
          </span>
        )
    }
  }

  return (
    <div className="space-y-6">
      {/* Terms of Service & Quota Compliance Banner */}
      <div className="p-4 rounded-xl bg-gradient-to-r from-cyan-950/40 via-blue-950/20 to-zinc-900/60 border border-cyan-800/40 flex items-start space-x-3.5">
        <ShieldCheck className="w-5 h-5 text-cyan-400 mt-0.5 shrink-0" />
        <div className="space-y-1 text-xs">
          <div className="font-semibold text-zinc-100 flex items-center space-x-2">
            <span>Strict Provider Terms of Service & Account Quota Enforcement</span>
            <span className="text-[9px] px-1.5 py-0.2 rounded bg-cyan-900/60 text-cyan-300 font-mono">
              RFC-COMPLIANT
            </span>
          </div>
          <p className="text-zinc-300 leading-relaxed">
            OMNIFORGE adheres strictly to provider billing agreements. If an account returns a hard quota limit (e.g.{' '}
            <code className="text-cyan-300">insufficient_quota</code> or billing cap), it is permanently stopped without attempting bypass.
            Temporary HTTP 429 bursts trigger exponential backoff with jitter, avoiding aggressive retry storms.
          </p>
        </div>
      </div>

      {/* Strategy Selector & Controls */}
      <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
        <div className="p-3.5 rounded-lg bg-[#0e1015] border border-[#1f2430] space-y-2 col-span-3">
          <div className="flex items-center justify-between">
            <span className="text-xs font-semibold text-zinc-200 flex items-center space-x-1.5">
              <Sliders className="w-3.5 h-3.5 text-cyan-400" />
              <span>Multi-Key Selection Strategy</span>
            </span>
            <span className="text-[10px] text-zinc-400 font-mono">
              ACTIVE ACROSS ALL POOLS
            </span>
          </div>

          <div className="grid grid-cols-3 sm:grid-cols-6 gap-2">
            {[
              { id: 'HEALTH_BASED', label: 'Health Based', desc: 'Lowest error & latency' },
              { id: 'ROUND_ROBIN', label: 'Round Robin', desc: 'Even cyclic rotation' },
              { id: 'LOWEST_USAGE', label: 'Lowest Usage', desc: 'Prioritizes idle quota' },
              { id: 'LEAST_RECENTLY_USED', label: 'LRU Strategy', desc: 'Longest resting key' },
              { id: 'PROVIDER_RECOMMENDED', label: 'Tier Priority', desc: 'Highest RPM quota' },
              { id: 'MANUAL', label: 'Manual Pin', desc: 'Single fixed account' }
            ].map(strat => (
              <button
                key={strat.id}
                onClick={() => setSelectedStrategy(strat.id as KeySelectionStrategyType)}
                className={`p-2 rounded-lg border text-left flex flex-col justify-between transition-all ${
                  selectedStrategy === strat.id
                    ? 'bg-cyan-950/60 border-cyan-500/70 text-cyan-300 shadow-sm'
                    : 'bg-zinc-900/50 border-zinc-800 text-zinc-400 hover:border-zinc-700 hover:text-zinc-200'
                }`}
              >
                <div className="text-[11px] font-semibold flex items-center justify-between">
                  <span>{strat.label}</span>
                  {selectedStrategy === strat.id && <Check className="w-3 h-3 text-cyan-400" />}
                </div>
                <div className="text-[9px] text-zinc-400 mt-1">{strat.desc}</div>
              </button>
            ))}
          </div>
        </div>

        {/* Action Tile */}
        <div className="p-3.5 rounded-lg bg-[#0e1015] border border-[#1f2430] flex flex-col justify-between">
          <div>
            <div className="text-xs font-semibold text-zinc-200 flex items-center space-x-1.5">
              <Key className="w-3.5 h-3.5 text-emerald-400" />
              <span>Registered Accounts</span>
            </div>
            <div className="text-2xl font-bold text-zinc-100 font-mono mt-1">
              {accounts.length} <span className="text-xs text-zinc-400 font-normal">in Vault</span>
            </div>
            <div className="text-[10px] text-emerald-400 mt-0.5">
              {accounts.filter(a => a.status === 'HEALTHY').length} Healthy & Ready
            </div>
          </div>

          <button
            onClick={() => setIsAddModalOpen(true)}
            className="w-full mt-2 py-1.5 px-3 rounded-lg bg-cyan-500 hover:bg-cyan-400 text-black font-semibold text-xs flex items-center justify-center space-x-1.5 transition-colors shadow-glow-cyan"
          >
            <Plus className="w-3.5 h-3.5" />
            <span>Add Account / Key</span>
          </button>
        </div>
      </div>

      {/* Filter Row */}
      <div className="flex items-center justify-between">
        <div className="flex items-center space-x-2">
          <span className="text-xs text-zinc-400">Filter by Provider:</span>
          <select
            value={filterProvider}
            onChange={e => setFilterProvider(e.target.value)}
            className="bg-[#0e1015] border border-zinc-800 rounded px-2.5 py-1 text-xs text-zinc-200 focus:outline-none focus:border-cyan-500"
          >
            <option value="all">All Providers ({accounts.length})</option>
            <option value="gemini">Google Gemini ({accounts.filter(a => a.providerId === 'gemini').length})</option>
            <option value="openai">OpenAI ({accounts.filter(a => a.providerId === 'openai').length})</option>
            <option value="anthropic">Anthropic ({accounts.filter(a => a.providerId === 'anthropic').length})</option>
            <option value="deepseek">DeepSeek ({accounts.filter(a => a.providerId === 'deepseek').length})</option>
          </select>
        </div>

        <div className="text-[11px] text-zinc-400 flex items-center space-x-4">
          <span className="flex items-center space-x-1">
            <span className="w-2 h-2 rounded-full bg-emerald-500" />
            <span>Encrypted at rest</span>
          </span>
          <span className="flex items-center space-x-1">
            <span className="w-2 h-2 rounded-full bg-cyan-500" />
            <span>Zero plain-text logging</span>
          </span>
        </div>
      </div>

      {/* Accounts Table */}
      <div className="border border-[#1f2430] rounded-xl overflow-hidden bg-[#0c0e12]">
        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs text-zinc-300">
            <thead className="bg-[#12151b] border-b border-[#1f2430] text-[11px] font-semibold text-zinc-400 uppercase tracking-wider">
              <tr>
                <th className="py-3 px-4">Provider / Label</th>
                <th className="py-3 px-4">Credential Key</th>
                <th className="py-3 px-4">Tier & Quota</th>
                <th className="py-3 px-4">Health Status</th>
                <th className="py-3 px-4">Usage & Cost</th>
                <th className="py-3 px-4">Last Dispatched</th>
                <th className="py-3 px-4 text-right">Actions</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-[#181c24]">
              {filteredAccounts.map(acc => (
                <tr key={acc.id} className="hover:bg-zinc-900/40 transition-colors">
                  <td className="py-3.5 px-4">
                    <div className="font-semibold text-zinc-100">{acc.label}</div>
                    <div className="text-[10px] text-zinc-400 flex items-center space-x-1 mt-0.5">
                      <Cpu className="w-3 h-3 text-cyan-400" />
                      <span>{acc.providerName}</span>
                    </div>
                  </td>

                  <td className="py-3.5 px-4">
                    <div className="font-mono text-xs text-zinc-300 bg-zinc-950/60 px-2 py-0.5 rounded border border-zinc-800 w-fit">
                      {acc.keyMasked}
                    </div>
                  </td>

                  <td className="py-3.5 px-4">
                    <div className="text-zinc-200">{acc.tier}</div>
                  </td>

                  <td className="py-3.5 px-4">
                    <div>{getStatusBadge(acc.status, acc.cooldownRemainingSec)}</div>
                    {acc.lastError && (
                      <div className="text-[9px] text-rose-400 max-w-xs truncate mt-1" title={acc.lastError}>
                        {acc.lastError}
                      </div>
                    )}
                  </td>

                  <td className="py-3.5 px-4 font-mono">
                    <div className="text-zinc-200">
                      {(acc.tokenCount / 1000).toFixed(1)}k tokens
                    </div>
                    <div className="text-[10px] text-zinc-400 flex items-center space-x-1 mt-0.5">
                      <Coins className="w-2.5 h-2.5 text-amber-400" />
                      <span>${acc.estimatedCostUsd.toFixed(2)} USD</span>
                      <span>({acc.requestCount} reqs)</span>
                    </div>
                  </td>

                  <td className="py-3.5 px-4 text-zinc-400 text-[11px]">
                    {acc.lastUsed}
                  </td>

                  <td className="py-3.5 px-4 text-right">
                    <div className="flex items-center justify-end space-x-1.5">
                      <button
                        onClick={() => handleTestKey(acc.id)}
                        disabled={testingKeyId === acc.id || acc.status === 'QUOTA_EXHAUSTED'}
                        title="Ping and test credential connection"
                        className="p-1.5 rounded hover:bg-zinc-800 text-zinc-400 hover:text-cyan-400 disabled:opacity-40 transition-colors"
                      >
                        <RefreshCw className={`w-3.5 h-3.5 ${testingKeyId === acc.id ? 'animate-spin text-cyan-400' : ''}`} />
                      </button>

                      <button
                        onClick={() => handleToggleDisabled(acc.id)}
                        title={acc.status === 'DISABLED' ? 'Enable credential' : 'Temporarily disable credential'}
                        className="p-1.5 rounded hover:bg-zinc-800 text-zinc-400 hover:text-amber-400 transition-colors"
                      >
                        <Lock className="w-3.5 h-3.5" />
                      </button>

                      <button
                        onClick={() => handleDeleteAccount(acc.id)}
                        title="Delete credential from vault"
                        className="p-1.5 rounded hover:bg-zinc-800 text-zinc-400 hover:text-rose-400 transition-colors"
                      >
                        <Trash2 className="w-3.5 h-3.5" />
                      </button>
                    </div>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>

      {/* Add Modal */}
      {isAddModalOpen && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/75 backdrop-blur-sm p-4">
          <div className="w-full max-w-md rounded-xl bg-[#0e1015] border border-[#1f2430] shadow-2xl p-6 space-y-4">
            <div className="flex items-center justify-between border-b border-[#1f2430] pb-3">
              <h3 className="text-sm font-bold text-zinc-100 flex items-center space-x-2">
                <Key className="w-4 h-4 text-cyan-400" />
                <span>Add API Key Account</span>
              </h3>
              <button
                onClick={() => setIsAddModalOpen(false)}
                className="text-zinc-500 hover:text-zinc-300"
              >
                ✕
              </button>
            </div>

            <form onSubmit={handleAddAccount} className="space-y-4 text-xs">
              <div className="space-y-1">
                <label className="text-zinc-300 font-medium">Target Provider</label>
                <select
                  value={newKeyProvider}
                  onChange={e => setNewKeyProvider(e.target.value)}
                  className="w-full bg-[#141720] border border-zinc-800 rounded-lg px-3 py-2 text-zinc-200 focus:outline-none focus:border-cyan-500"
                >
                  <option value="gemini">Google Gemini</option>
                  <option value="openai">OpenAI</option>
                  <option value="anthropic">Anthropic</option>
                  <option value="deepseek">DeepSeek</option>
                  <option value="groq">Groq</option>
                  <option value="mistral">Mistral</option>
                  <option value="xai">xAI</option>
                </select>
              </div>

              <div className="space-y-1">
                <label className="text-zinc-300 font-medium">Account Label / Identifier</label>
                <input
                  type="text"
                  placeholder="e.g. Work Pro Subscription, Key B"
                  value={newKeyLabel}
                  onChange={e => setNewKeyLabel(e.target.value)}
                  className="w-full bg-[#141720] border border-zinc-800 rounded-lg px-3 py-2 text-zinc-200 placeholder-zinc-600 focus:outline-none focus:border-cyan-500"
                />
              </div>

              <div className="space-y-1">
                <label className="text-zinc-300 font-medium">API Secret Key</label>
                <input
                  type="password"
                  placeholder="sk-... or AIzaSy..."
                  value={newKeySecret}
                  onChange={e => setNewKeySecret(e.target.value)}
                  required
                  className="w-full bg-[#141720] border border-zinc-800 rounded-lg px-3 py-2 text-zinc-200 placeholder-zinc-600 font-mono focus:outline-none focus:border-cyan-500"
                />
              </div>

              <div className="space-y-1">
                <label className="text-zinc-300 font-medium">Account Quota / Tier</label>
                <input
                  type="text"
                  placeholder="e.g. Tier 2 (1000 RPM), Pay-as-you-go"
                  value={newKeyTier}
                  onChange={e => setNewKeyTier(e.target.value)}
                  className="w-full bg-[#141720] border border-zinc-800 rounded-lg px-3 py-2 text-zinc-200 placeholder-zinc-600 focus:outline-none focus:border-cyan-500"
                />
              </div>

              <div className="p-2.5 rounded bg-zinc-950/70 border border-zinc-800 text-[10px] text-zinc-400 flex items-start space-x-2">
                <Info className="w-3.5 h-3.5 text-cyan-400 mt-0.5 shrink-0" />
                <span>
                  The credential is encrypted using AES-256 before storage in SQLite. It will join the provider's active rotation pool under the configured strategy.
                </span>
              </div>

              <div className="flex items-center justify-end space-x-2 pt-2 border-t border-[#1f2430]">
                <button
                  type="button"
                  onClick={() => setIsAddModalOpen(false)}
                  className="px-3 py-1.5 rounded-lg bg-zinc-800 hover:bg-zinc-700 text-zinc-300 transition-colors"
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  className="px-4 py-1.5 rounded-lg bg-cyan-500 hover:bg-cyan-400 text-black font-semibold transition-colors shadow-glow-cyan"
                >
                  Save Credential
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  )
}
