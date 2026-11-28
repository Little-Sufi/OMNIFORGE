import React, { useState } from 'react'
import {
  CheckCircle2,
  Key,
  Lock,
  Plus,
  RefreshCw,
  ShieldCheck,
  Trash2,
  XCircle
} from 'lucide-react'
import { useApp } from '../../context/AppContext'

export const MultiKeyVaultView: React.FC = () => {
  const {
    providers,
    vaultKeys,
    registerVaultKey,
    deleteVaultKey,
    testProviderConnection,
    refreshVaultKeys
  } = useApp()

  const [filterProvider, setFilterProvider] = useState<string>('all')
  const [isAddModalOpen, setIsAddModalOpen] = useState(false)
  const [testingProviderId, setTestingProviderId] = useState<string | null>(null)
  const [testNotice, setTestNotice] = useState<string | null>(null)

  const [newKeyProvider, setNewKeyProvider] = useState('openrouter')
  const [newKeyLabel, setNewKeyLabel] = useState('')
  const [newKeySecret, setNewKeySecret] = useState('')
  const [saving, setSaving] = useState(false)

  const cloudProviders = providers.filter(p => !p.isLocal)

  const handleAddAccount = async (e: React.FormEvent) => {
    e.preventDefault()
    if (!newKeySecret.trim()) return
    setSaving(true)
    const ok = await registerVaultKey(newKeyProvider, newKeySecret.trim(), newKeyLabel.trim() || 'Default Key')
    setSaving(false)
    if (ok) {
      setNewKeyLabel('')
      setNewKeySecret('')
      setIsAddModalOpen(false)
      setTestNotice(`Encrypted key saved for provider '${newKeyProvider}'.`)
      setTimeout(() => setTestNotice(null), 3500)
    }
  }

  const handleTestProvider = async (providerId: string) => {
    setTestingProviderId(providerId)
    const ok = await testProviderConnection(providerId)
    setTestingProviderId(null)
    setTestNotice(
      ok
        ? `Live provider test passed for '${providerId}'.`
        : `Provider '${providerId}' test failed or missing credentials.`
    )
    setTimeout(() => setTestNotice(null), 4000)
  }

  const filteredAccounts = vaultKeys.filter(acc => {
    if (filterProvider !== 'all' && acc.providerId !== filterProvider) return false
    return true
  })

  return (
    <div className="space-y-6 text-zinc-200">
      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 border-b border-[#1f2430] pb-4">
        <div>
          <h2 className="text-lg font-bold text-zinc-100 flex items-center space-x-2">
            <Key className="w-5 h-5 text-cyan-400" />
            <span>Encrypted Multi-Key Vault</span>
          </h2>
          <p className="text-xs text-zinc-400 mt-0.5">
            Keys are persisted with Fernet encryption in ~/.omniforge/vault.json and automatically injected into requests.
          </p>
        </div>

        <div className="flex items-center space-x-2">
          <button
            onClick={() => void refreshVaultKeys()}
            className="px-3 py-1.5 rounded-lg bg-zinc-900 hover:bg-zinc-800 border border-zinc-800 text-xs font-mono text-zinc-300 flex items-center space-x-1.5"
          >
            <RefreshCw className="w-3.5 h-3.5" />
            <span>Refresh</span>
          </button>

          <button
            onClick={() => setIsAddModalOpen(true)}
            className="px-3 py-1.5 rounded-lg bg-cyan-500 hover:bg-cyan-400 text-black font-semibold text-xs flex items-center space-x-1.5"
          >
            <Plus className="w-3.5 h-3.5" />
            <span>Add API Key</span>
          </button>
        </div>
      </div>

      {testNotice && (
        <div className="p-2.5 rounded-lg bg-cyan-950/50 border border-cyan-800/60 text-cyan-200 text-xs font-mono flex items-center space-x-2">
          <CheckCircle2 className="w-4 h-4 text-cyan-400 shrink-0" />
          <span>{testNotice}</span>
        </div>
      )}

      {/* Zero-Key Free Providers Banner */}
      <div className="p-3.5 rounded-xl bg-emerald-950/20 border border-emerald-800/40 flex items-center justify-between text-xs">
        <div className="flex items-center space-x-2.5">
          <ShieldCheck className="w-4 h-4 text-emerald-400 shrink-0" />
          <div>
            <div className="font-semibold text-emerald-300">Zero-Key Providers Active Out of the Box</div>
            <div className="text-[11px] text-zinc-400">
              Pollinations AI and local Ollama / LM Studio require no API key. Add free keys below for OpenRouter, Groq, Cerebras, Google Gemini, GitHub Models, Hugging Face, Mistral, NVIDIA NIM, or SambaNova.
            </div>
          </div>
        </div>
      </div>

      {/* Filter Bar */}
      <div className="flex items-center space-x-2 overflow-x-auto pb-1">
        <button
          onClick={() => setFilterProvider('all')}
          className={`px-2.5 py-1 rounded text-[11px] font-mono border ${
            filterProvider === 'all' ? 'bg-cyan-950/60 text-cyan-300 border-cyan-700' : 'bg-zinc-900 text-zinc-400 border-zinc-800'
          }`}
        >
          All ({vaultKeys.length})
        </button>
        {cloudProviders.slice(0, 12).map(p => (
          <button
            key={p.id}
            onClick={() => setFilterProvider(p.id)}
            className={`px-2.5 py-1 rounded text-[11px] font-mono border whitespace-nowrap ${
              filterProvider === p.id ? 'bg-cyan-950/60 text-cyan-300 border-cyan-700' : 'bg-zinc-900 text-zinc-400 border-zinc-800'
            }`}
          >
            {p.name}
          </button>
        ))}
      </div>

      {/* Keys Table */}
      {filteredAccounts.length === 0 ? (
        <div className="p-8 rounded-xl bg-[#0e1015] border border-[#1f2430] text-center space-y-2">
          <Lock className="w-7 h-7 text-zinc-600 mx-auto" />
          <div className="text-sm font-medium text-zinc-300">No stored API keys yet</div>
          <p className="text-xs text-zinc-500 max-w-md mx-auto">
            OMNIFORGE never seeds fake credentials. Add your own keys above for OpenRouter, Groq, Cerebras, Gemini, GitHub Models, or any compatible endpoint.
          </p>
        </div>
      ) : (
        <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
          {filteredAccounts.map(acc => (
            <div key={acc.id} className="p-4 rounded-xl bg-[#0e1015] border border-[#1f2430] space-y-3">
              <div className="flex items-center justify-between">
                <div>
                  <div className="font-semibold text-xs text-zinc-100">{acc.label}</div>
                  <div className="text-[11px] font-mono text-cyan-400">{acc.providerId}</div>
                </div>
                <span className="px-2 py-0.5 rounded bg-emerald-950/60 border border-emerald-800/60 text-emerald-300 text-[10px] font-mono">
                  {acc.status}
                </span>
              </div>

              <div className="p-2 rounded bg-black/50 border border-zinc-800 font-mono text-[11px] text-zinc-300 flex items-center justify-between">
                <span>{acc.keyMasked}</span>
                <span className="text-[10px] text-zinc-500">Reqs: {acc.requestCount}</span>
              </div>

              <div className="flex items-center justify-between pt-1">
                <button
                  onClick={() => void handleTestProvider(acc.providerId)}
                  disabled={testingProviderId === acc.providerId}
                  className="px-2.5 py-1 rounded bg-zinc-800 hover:bg-zinc-700 text-zinc-200 text-[11px] font-mono flex items-center space-x-1"
                >
                  <RefreshCw className={`w-3 h-3 ${testingProviderId === acc.providerId ? 'animate-spin text-cyan-400' : ''}`} />
                  <span>Test Provider</span>
                </button>
                <button
                  onClick={() => void deleteVaultKey(acc.providerId, acc.id)}
                  className="px-2.5 py-1 rounded bg-red-950/50 hover:bg-red-900/60 border border-red-800/50 text-red-300 text-[11px] flex items-center space-x-1"
                >
                  <Trash2 className="w-3 h-3" />
                  <span>Delete</span>
                </button>
              </div>
            </div>
          ))}
        </div>
      )}

      {/* Add Key Modal */}
      {isAddModalOpen && (
        <div className="fixed inset-0 bg-black/70 flex items-center justify-center z-50 p-4">
          <form
            onSubmit={handleAddAccount}
            className="w-full max-w-md bg-[#11131a] border border-zinc-700 rounded-xl p-5 space-y-4 shadow-2xl"
          >
            <div className="flex items-center justify-between">
              <h3 className="font-bold text-sm text-zinc-100 flex items-center space-x-2">
                <Key className="w-4 h-4 text-cyan-400" />
                <span>Store Encrypted Provider API Key</span>
              </h3>
              <button type="button" onClick={() => setIsAddModalOpen(false)} className="text-zinc-500 hover:text-zinc-200">
                <XCircle className="w-4 h-4" />
              </button>
            </div>

            <div className="space-y-3 text-xs">
              <div>
                <label className="text-zinc-400 font-mono text-[10px] block mb-1">PROVIDER</label>
                <select
                  value={newKeyProvider}
                  onChange={e => setNewKeyProvider(e.target.value)}
                  className="w-full p-2 rounded bg-[#090a0d] border border-zinc-700 text-zinc-200 outline-none"
                >
                  <option value="openrouter">OpenRouter (:free models available)</option>
                  <option value="groq">Groq (Fast LPU Free Tier)</option>
                  <option value="cerebras">Cerebras (Free Tier)</option>
                  <option value="gemini">Google Gemini AI Studio</option>
                  <option value="github_models">GitHub Models (Free with GitHub PAT)</option>
                  <option value="huggingface">Hugging Face Inference Router</option>
                  <option value="mistral">Mistral AI</option>
                  <option value="nvidia_nim">NVIDIA NIM</option>
                  <option value="sambanova">SambaNova Cloud</option>
                  <option value="cohere">Cohere</option>
                  <option value="deepseek">DeepSeek</option>
                  <option value="openai">OpenAI</option>
                  <option value="anthropic">Anthropic</option>
                </select>
              </div>

              <div>
                <label className="text-zinc-400 font-mono text-[10px] block mb-1">LABEL (OPTIONAL)</label>
                <input
                  type="text"
                  value={newKeyLabel}
                  onChange={e => setNewKeyLabel(e.target.value)}
                  placeholder="e.g. Free Tier Personal"
                  className="w-full p-2 rounded bg-[#090a0d] border border-zinc-700 text-zinc-200 outline-none"
                />
              </div>

              <div>
                <label className="text-zinc-400 font-mono text-[10px] block mb-1">API KEY / TOKEN</label>
                <input
                  type="password"
                  value={newKeySecret}
                  onChange={e => setNewKeySecret(e.target.value)}
                  placeholder="Paste API key..."
                  className="w-full p-2 rounded bg-[#090a0d] border border-zinc-700 text-zinc-200 font-mono outline-none"
                  required
                />
              </div>
            </div>

            <div className="flex justify-end space-x-2 pt-2">
              <button
                type="button"
                onClick={() => setIsAddModalOpen(false)}
                className="px-3 py-1.5 rounded bg-zinc-800 hover:bg-zinc-700 text-zinc-300 text-xs"
              >
                Cancel
              </button>
              <button
                type="submit"
                disabled={saving || !newKeySecret.trim()}
                className="px-4 py-1.5 rounded bg-cyan-500 hover:bg-cyan-400 text-black font-semibold text-xs disabled:opacity-50"
              >
                {saving ? 'Encrypting...' : 'Save to Vault'}
              </button>
            </div>
          </form>
        </div>
      )}
    </div>
  )
}
