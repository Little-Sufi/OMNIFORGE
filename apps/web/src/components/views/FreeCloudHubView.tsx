import React, { useEffect, useMemo, useState } from 'react'
import {
  CheckCircle2,
  Cloud,
  ExternalLink,
  Key,
  Lock,
  LogOut,
  Play,
  RefreshCw,
  Server,
  ShieldCheck,
  Sparkles,
  Unlock,
  XCircle
} from 'lucide-react'
import { FreeCloudModelItem, useApp } from '../../context/AppContext'

interface TestResultState {
  status: 'testing' | 'ok' | 'error'
  latencyMs?: number
  response?: string
  error?: string
}

export const FreeCloudHubView: React.FC<{ onClose?: () => void }> = ({ onClose }) => {
  const {
    googleAuth,
    freeCloudCatalog,
    refreshGoogleAuth,
    refreshFreeCloudCatalog,
    verifyGoogleToken,
    startGoogleOAuth,
    startOpenRouterGoogleOAuth,
    logoutGoogleAuth,
    testFreeCloudModel,
    activeModel,
    setActiveModel,
    setActiveNav
  } = useApp()

  const [isLoading, setIsLoading] = useState(false)
  const [authNotice, setAuthNotice] = useState<{ ok: boolean; msg: string } | null>(null)
  const [showTokenBox, setShowTokenBox] = useState(false)
  const [tokenInput, setTokenInput] = useState('')
  const [tokenMode, setTokenMode] = useState<'id_token' | 'access_token'>('id_token')
  const [googleClientId, setGoogleClientId] = useState('')
  const [serverFilter, setServerFilter] = useState<string>('all')
  const [testResults, setTestResults] = useState<Record<string, TestResultState>>({})
  const [isTestingAll, setIsTestingAll] = useState(false)

  useEffect(() => {
    void refreshFreeCloudCatalog(false)
  }, [refreshFreeCloudCatalog])

  const handleOpenRouterGoogle = async () => {
    setAuthNotice({ ok: true, msg: 'Opening Google / OpenRouter OAuth window in your browser...' })
    const res = await startOpenRouterGoogleOAuth()
    if (!res.success) {
      setAuthNotice({ ok: false, msg: res.error || 'Could not start OpenRouter Google OAuth.' })
    }
  }

  const handleGoogleOAuth = async () => {
    const res = await startGoogleOAuth(googleClientId.trim())
    if (!res.success) {
      setAuthNotice({ ok: false, msg: res.error || 'Google OAuth could not start.' })
    } else {
      setAuthNotice({ ok: true, msg: 'Google Sign-In opened. Complete verification in browser and return here.' })
    }
  }

  const handleVerifyToken = async () => {
    if (!tokenInput.trim()) return
    setIsLoading(true)
    const res = await verifyGoogleToken(
      tokenMode === 'id_token' ? { idToken: tokenInput.trim() } : { accessToken: tokenInput.trim() }
    )
    setIsLoading(false)
    if (res.verified) {
      setAuthNotice({ ok: true, msg: `Verified Google account: ${res.email}` })
      setTokenInput('')
    } else {
      setAuthNotice({ ok: false, msg: res.error || 'Token verification rejected by Google.' })
    }
  }

  const handleRefresh = async () => {
    setIsLoading(true)
    await refreshGoogleAuth()
    await refreshFreeCloudCatalog(true)
    setIsLoading(false)
  }

  const handleTestModel = async (model: FreeCloudModelItem) => {
    if (!googleAuth.verified) {
      setAuthNotice({
        ok: false,
        msg: 'Google account verification is required before running or testing Free Cloud models.'
      })
      return
    }
    setTestResults(prev => ({ ...prev, [model.id]: { status: 'testing' } }))
    const res = await testFreeCloudModel(model.id, 'Reply with OK and your model name in one short line.')
    setTestResults(prev => ({
      ...prev,
      [model.id]: res.success
        ? { status: 'ok', latencyMs: res.latency_ms, response: res.response }
        : { status: 'error', latencyMs: res.latency_ms, error: res.error || 'Failed to respond.' }
    }))
  }

  const handleTestAllUnlocked = async () => {
    if (!googleAuth.verified) {
      setAuthNotice({ ok: false, msg: 'Verify your Google account first to probe Free Cloud servers.' })
      return
    }
    const unlocked = (freeCloudCatalog?.models || []).filter(m => m.unlocked).slice(0, 6)
    if (unlocked.length === 0) return
    setIsTestingAll(true)
    for (const m of unlocked) {
      await handleTestModel(m)
    }
    setIsTestingAll(false)
  }

  const handleUseModel = (m: FreeCloudModelItem) => {
    if (!googleAuth.verified) {
      setAuthNotice({ ok: false, msg: 'Verify your Google account first to activate Free Cloud models.' })
      return
    }
    if (!m.unlocked) {
      setAuthNotice({
        ok: false,
        msg: `${m.server_name} requires a free-tier API key or 1-Click OAuth before activating ${m.display_name}.`
      })
      return
    }
    setActiveModel({
      id: m.id,
      name: m.display_name,
      provider: m.server_name,
      isLocal: false,
      requiresApiKey: m.requires_api_key,
      contextWindow: m.context_window,
      supportsTools: m.supports_tools,
      supportsVision: m.provider_id === 'pollinations',
      costPer1k: 0,
      status: 'online',
      latencyMs: testResults[m.id]?.latencyMs || 0,
      hostingType: 'Cloud Provider',
      category: 'Cloud Providers',
      isVerified: testResults[m.id]?.status === 'ok'
    })
    setAuthNotice({ ok: true, msg: `Activated ${m.display_name} (${m.id}) for chat.` })
    if (onClose) onClose()
  }

  const servers = freeCloudCatalog?.servers || []
  const models = freeCloudCatalog?.models || []

  const filteredModels = useMemo(() => {
    if (serverFilter === 'all') return models
    return models.filter(m => m.provider_id === serverFilter)
  }, [models, serverFilter])

  return (
    <div className="space-y-5 text-zinc-200">
      {/* Header & Google Verification Gate */}
      <div className="p-4 rounded-xl bg-[#0e1118] border border-[#1f2636] space-y-4">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div className="space-y-1">
            <div className="flex items-center space-x-2">
              <Cloud className="w-5 h-5 text-cyan-400" />
              <h2 className="text-base font-bold text-white">OMNIFORGE Free Cloud Models Hub</h2>
              <span
                className={`text-[10px] px-2 py-0.5 rounded font-mono border ${
                  googleAuth.verified
                    ? 'bg-emerald-950/80 text-emerald-300 border-emerald-700/60'
                    : 'bg-amber-950/80 text-amber-300 border-amber-700/60'
                }`}
              >
                {googleAuth.verified ? 'GOOGLE VERIFIED' : 'GOOGLE VERIFICATION REQUIRED'}
              </span>
            </div>
            <p className="text-xs text-zinc-400">
              Verify your OMNIFORGE account with Google Authentication to unlock live free cloud models across cloud servers.
            </p>
          </div>

          <div className="flex items-center space-x-2">
            <button
              onClick={handleRefresh}
              disabled={isLoading}
              className="px-3 py-1.5 rounded-lg bg-zinc-900 hover:bg-zinc-800 border border-zinc-700 text-xs font-mono flex items-center space-x-1.5"
            >
              <RefreshCw className={`w-3.5 h-3.5 ${isLoading ? 'animate-spin text-cyan-400' : ''}`} />
              <span>Sync Cloud Servers</span>
            </button>
            {googleAuth.verified && (
              <button
                onClick={handleTestAllUnlocked}
                disabled={isTestingAll}
                className="px-3 py-1.5 rounded-lg bg-cyan-950 hover:bg-cyan-900 border border-cyan-700/60 text-cyan-300 text-xs font-mono flex items-center space-x-1.5"
              >
                <Play className="w-3.5 h-3.5" />
                <span>{isTestingAll ? 'Probing Free Models...' : 'Test Unlocked Cloud Models'}</span>
              </button>
            )}
          </div>
        </div>

        {/* Auth Card */}
        {googleAuth.verified ? (
          <div className="flex flex-wrap items-center justify-between gap-3 p-3 rounded-lg bg-emerald-950/30 border border-emerald-800/50">
            <div className="flex items-center space-x-3">
              <ShieldCheck className="w-5 h-5 text-emerald-400 shrink-0" />
              <div className="text-xs">
                <div className="font-semibold text-emerald-200">
                  Signed in & Verified: {googleAuth.name || googleAuth.email}
                </div>
                <div className="text-[11px] font-mono text-emerald-400/80">
                  {googleAuth.email} · method: {googleAuth.auth_method || 'verified'}
                </div>
              </div>
            </div>
            <div className="flex items-center space-x-2">
              {!googleAuth.openrouter_linked && (
                <button
                  onClick={handleOpenRouterGoogle}
                  className="px-2.5 py-1 rounded bg-purple-950/70 hover:bg-purple-900/70 border border-purple-700/60 text-purple-200 text-[11px] font-mono flex items-center space-x-1"
                >
                  <ExternalLink className="w-3 h-3" />
                  <span>Link OpenRouter :free Pool</span>
                </button>
              )}
              <button
                onClick={() => void logoutGoogleAuth()}
                className="px-2.5 py-1 rounded bg-zinc-900 hover:bg-zinc-800 border border-zinc-700 text-zinc-300 text-[11px] font-mono flex items-center space-x-1"
              >
                <LogOut className="w-3 h-3" />
                <span>Sign Out</span>
              </button>
            </div>
          </div>
        ) : (
          <div className="p-3.5 rounded-lg bg-zinc-950/80 border border-amber-700/50 space-y-3">
            <div className="flex items-start space-x-2.5 text-xs text-amber-200">
              <Lock className="w-4 h-4 text-amber-400 mt-0.5 shrink-0" />
              <span>
                Free cloud models are locked until you verify your account with Google. Use 1-Click Google/OpenRouter OAuth (unlocks both Pollinations zero-key models and OpenRouter `:free` models) or verify a Google ID / Access Token directly against Google OAuth2.
              </span>
            </div>

            <div className="flex flex-wrap items-center gap-2">
              <button
                onClick={handleOpenRouterGoogle}
                className="px-3.5 py-2 rounded-lg bg-cyan-500 hover:bg-cyan-400 text-black font-semibold text-xs flex items-center space-x-2 shadow-glow-cyan transition-all"
              >
                <ShieldCheck className="w-4 h-4" />
                <span>Verify with Google (1-Click OpenRouter OAuth)</span>
              </button>

              <button
                onClick={() => setShowTokenBox(v => !v)}
                className="px-3 py-2 rounded-lg bg-zinc-900 hover:bg-zinc-800 border border-zinc-700 text-zinc-200 text-xs font-mono"
              >
                {showTokenBox ? 'Hide Direct Google Verification' : 'Verify via Google Token / Client ID'}
              </button>
            </div>

            {showTokenBox && (
              <div className="grid grid-cols-1 md:grid-cols-2 gap-3 pt-2 border-t border-zinc-800/80 text-xs">
                <div className="space-y-2 p-2.5 rounded bg-[#0c0e14] border border-zinc-800">
                  <div className="font-mono text-[11px] text-zinc-300">Direct Google OAuth 2.0 Client ID</div>
                  <div className="flex space-x-2">
                    <input
                      type="text"
                      value={googleClientId}
                      onChange={e => setGoogleClientId(e.target.value)}
                      placeholder="xxxxxx.apps.googleusercontent.com"
                      className="flex-1 px-2.5 py-1.5 rounded bg-zinc-900 border border-zinc-700 text-xs font-mono text-zinc-200 outline-none focus:border-cyan-500"
                    />
                    <button
                      onClick={handleGoogleOAuth}
                      className="px-3 py-1.5 rounded bg-zinc-800 hover:bg-zinc-700 text-zinc-100 font-mono text-[11px]"
                    >
                      Launch Google Sign-In
                    </button>
                  </div>
                </div>

                <div className="space-y-2 p-2.5 rounded bg-[#0c0e14] border border-zinc-800">
                  <div className="flex items-center justify-between font-mono text-[11px] text-zinc-300">
                    <span>Live Google Token Verification</span>
                    <select
                      value={tokenMode}
                      onChange={e => setTokenMode(e.target.value as 'id_token' | 'access_token')}
                      className="bg-zinc-900 border border-zinc-700 rounded px-1.5 py-0.5 text-[10px]"
                    >
                      <option value="id_token">ID Token (JWT)</option>
                      <option value="access_token">OAuth Access Token</option>
                    </select>
                  </div>
                  <div className="flex space-x-2">
                    <input
                      type="password"
                      value={tokenInput}
                      onChange={e => setTokenInput(e.target.value)}
                      placeholder={tokenMode === 'id_token' ? 'Paste Google id_token...' : 'Paste Google ya29... access_token'}
                      className="flex-1 px-2.5 py-1.5 rounded bg-zinc-900 border border-zinc-700 text-xs font-mono text-zinc-200 outline-none focus:border-cyan-500"
                    />
                    <button
                      onClick={handleVerifyToken}
                      disabled={isLoading || !tokenInput.trim()}
                      className="px-3 py-1.5 rounded bg-emerald-600 hover:bg-emerald-500 text-white font-semibold text-[11px] disabled:opacity-50"
                    >
                      Verify Live
                    </button>
                  </div>
                </div>
              </div>
            )}
          </div>
        )}

        {authNotice && (
          <div
            className={`p-2.5 rounded-lg text-xs font-mono border flex items-center space-x-2 ${
              authNotice.ok
                ? 'bg-emerald-950/60 border-emerald-700/60 text-emerald-200'
                : 'bg-red-950/60 border-red-700/60 text-red-200'
            }`}
          >
            {authNotice.ok ? <CheckCircle2 className="w-4 h-4 text-emerald-400 shrink-0" /> : <XCircle className="w-4 h-4 text-red-400 shrink-0" />}
            <span>{authNotice.msg}</span>
          </div>
        )}
      </div>

      {/* Cloud Servers Row */}
      <div className="space-y-2">
        <div className="flex items-center justify-between text-xs font-mono text-zinc-400">
          <span className="flex items-center space-x-1.5">
            <Server className="w-3.5 h-3.5 text-cyan-400" />
            <span>FREE CLOUD PROVIDERS & SERVERS ({servers.length})</span>
          </span>
          <button
            onClick={() => setServerFilter('all')}
            className={`px-2 py-0.5 rounded text-[10px] ${
              serverFilter === 'all' ? 'bg-cyan-950 text-cyan-300 border border-cyan-700/60' : 'text-zinc-500 hover:text-zinc-300'
            }`}
          >
            Show All Servers
          </button>
        </div>
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-2.5">
          {servers.map(srv => (
            <button
              key={srv.id}
              onClick={() => setServerFilter(serverFilter === srv.id ? 'all' : srv.id)}
              className={`text-left p-3 rounded-lg border transition-all ${
                serverFilter === srv.id
                  ? 'bg-cyan-950/30 border-cyan-500/60'
                  : 'bg-[#0e1118] border-[#1f2430] hover:border-zinc-700'
              }`}
            >
              <div className="flex items-center justify-between mb-1">
                <span className="text-xs font-semibold text-zinc-100 truncate">{srv.name}</span>
                {srv.unlocked ? (
                  <Unlock className="w-3.5 h-3.5 text-emerald-400 shrink-0" />
                ) : (
                  <Lock className="w-3.5 h-3.5 text-amber-400 shrink-0" />
                )}
              </div>
              <div className="text-[10px] font-mono text-cyan-400/90 truncate">{srv.tier}</div>
              <div className="text-[10px] text-zinc-500 truncate mt-1">{srv.endpoint}</div>
            </button>
          ))}
        </div>
      </div>

      {/* Models List */}
      <div className="space-y-2">
        <div className="flex items-center justify-between text-xs font-mono text-zinc-400">
          <span className="flex items-center space-x-1.5">
            <Sparkles className="w-3.5 h-3.5 text-cyan-400" />
            <span>
              AVAILABLE FREE CLOUD MODELS ({filteredModels.length})
              {freeCloudCatalog?.openrouter_live_crawled ? ' · OPENROUTER LIVE' : ''}
            </span>
          </span>
          {!googleAuth.verified && <span className="text-amber-400 text-[11px]">Locked until Google Auth verified</span>}
        </div>

        <div className="divide-y divide-[#1f2430] rounded-xl border border-[#1f2430] bg-[#0b0d13] overflow-hidden">
          {filteredModels.map(m => {
            const tr = testResults[m.id]
            const isSelected = activeModel.id === m.id
            return (
              <div key={m.id} className="p-3 flex flex-col sm:flex-row sm:items-center justify-between gap-3 hover:bg-zinc-900/40">
                <div className="space-y-1 min-w-0">
                  <div className="flex flex-wrap items-center gap-2">
                    <span className="text-xs font-semibold text-zinc-100">{m.display_name}</span>
                    <span className="text-[10px] px-1.5 py-0.5 rounded bg-zinc-900 border border-zinc-700 font-mono text-cyan-300">
                      {m.server_name}
                    </span>
                    {!m.requires_api_key ? (
                      <span className="text-[10px] px-1.5 py-0.5 rounded bg-emerald-950/70 border border-emerald-800/60 font-mono text-emerald-300">
                        ZERO-KEY FREE
                      </span>
                    ) : (
                      <span className="text-[10px] px-1.5 py-0.5 rounded bg-purple-950/70 border border-purple-800/60 font-mono text-purple-300">
                        {m.has_key ? 'FREE TIER LINKED' : 'FREE KEY / OAUTH'}
                      </span>
                    )}
                    {isSelected && (
                      <span className="text-[10px] px-1.5 py-0.5 rounded bg-cyan-950 border border-cyan-600 font-mono text-cyan-300">
                        ACTIVE
                      </span>
                    )}
                  </div>
                  <div className="text-[11px] font-mono text-zinc-500 truncate">
                    {m.id} · ctx {(m.context_window / 1000).toFixed(0)}k
                  </div>
                  {tr && (
                    <div
                      className={`text-[11px] font-mono mt-1 px-2 py-1 rounded ${
                        tr.status === 'ok'
                          ? 'bg-emerald-950/50 text-emerald-300 border border-emerald-800/40'
                          : tr.status === 'error'
                            ? 'bg-red-950/50 text-red-300 border border-red-800/40'
                            : 'bg-zinc-900 text-zinc-400'
                      }`}
                    >
                      {tr.status === 'testing'
                        ? 'Sending live inference probe...'
                        : tr.status === 'ok'
                          ? `LIVE OK (${tr.latencyMs}ms): "${tr.response}"`
                          : `ERROR (${tr.latencyMs || 0}ms): ${tr.error}`}
                    </div>
                  )}
                </div>

                <div className="flex items-center space-x-2 shrink-0">
                  <button
                    onClick={() => void handleTestModel(m)}
                    disabled={!googleAuth.verified || tr?.status === 'testing'}
                    title={googleAuth.verified ? 'Send a live inference request to verify response' : 'Verify Google account first'}
                    className="px-2.5 py-1.5 rounded-lg bg-zinc-900 hover:bg-zinc-800 border border-zinc-700 text-zinc-200 text-[11px] font-mono flex items-center space-x-1 disabled:opacity-40"
                  >
                    <Play className="w-3 h-3 text-cyan-400" />
                    <span>Test Response</span>
                  </button>

                  {m.requires_api_key && !m.has_key ? (
                    <button
                      onClick={() => {
                        if (m.provider_id === 'openrouter') {
                          void handleOpenRouterGoogle()
                        } else {
                          setActiveNav('models')
                          if (onClose) onClose()
                        }
                      }}
                      className="px-2.5 py-1.5 rounded-lg bg-amber-950/70 hover:bg-amber-900/70 border border-amber-700/60 text-amber-200 text-[11px] font-mono flex items-center space-x-1"
                    >
                      <Key className="w-3 h-3" />
                      <span>{m.provider_id === 'openrouter' ? 'Unlock via OAuth' : 'Add Free Key'}</span>
                    </button>
                  ) : (
                    <button
                      onClick={() => handleUseModel(m)}
                      disabled={!googleAuth.verified}
                      className="px-3 py-1.5 rounded-lg bg-cyan-500 hover:bg-cyan-400 text-black font-semibold text-[11px] disabled:opacity-40"
                    >
                      Use Model
                    </button>
                  )}
                </div>
              </div>
            )
          })}
        </div>
      </div>
    </div>
  )
}
