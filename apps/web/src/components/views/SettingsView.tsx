import React, { useEffect, useState } from 'react'
import { CheckCircle2, Copy, Download, ExternalLink, Globe, RefreshCw, RotateCcw, Save, Settings, ShieldCheck, Smartphone, Terminal, Type, Zap } from 'lucide-react'
import { useApp } from '../../context/AppContext'
import { DesktopBridge } from '../../services/desktopBridge'
import { ChatTypographySettings, DEFAULT_CHAT_TYPOGRAPHY } from '../workspace/RichMessageBody'

export const SettingsView: React.FC = () => {
  const { conversationMode, setConversationMode, offlineMode, setOfflineMode, sidecarOnline } = useApp()
  const [portInput, setPortInput] = useState(
    (typeof localStorage !== 'undefined' && localStorage.getItem('omniforge_sidecar_port')) || '8484'
  )
  const [tokenInput, setTokenInput] = useState(
    (typeof localStorage !== 'undefined' && localStorage.getItem('omniforge_sidecar_token')) || 'web-dev-preview-token'
  )
  const [typography, setTypography] = useState<ChatTypographySettings>(() => {
    try {
      const saved = typeof localStorage !== 'undefined' ? localStorage.getItem('omniforge_chat_typography') : null
      return saved ? { ...DEFAULT_CHAT_TYPOGRAPHY, ...JSON.parse(saved) } : DEFAULT_CHAT_TYPOGRAPHY
    } catch {
      return DEFAULT_CHAT_TYPOGRAPHY
    }
  })
  const [savedNotice, setSavedNotice] = useState(false)
  const [updateInfo, setUpdateInfo] = useState<any>(null)
  const [checkingUpdate, setCheckingUpdate] = useState(false)
  const [downloadingUpdate, setDownloadingUpdate] = useState(false)
  const [updateStatusMsg, setUpdateStatusMsg] = useState<string | null>(null)
  const [numCtx, setNumCtx] = useState<string>(
    (typeof localStorage !== 'undefined' && localStorage.getItem('omniforge_num_ctx')) || 'auto'
  )
  const [remoteStatus, setRemoteStatus] = useState<any>(null)
  const [remoteBusy, setRemoteBusy] = useState(false)
  const [remoteMsg, setRemoteMsg] = useState<string | null>(null)

  const fetchRemoteStatus = async () => {
    try {
      const res = await DesktopBridge.sidecarFetch('/api/remote/status')
      if (res.ok) {
        const data = await res.json()
        setRemoteStatus(data)
      }
    } catch {
      // ignore if offline
    }
  }

  useEffect(() => {
    if (sidecarOnline) void fetchRemoteStatus()
  }, [sidecarOnline])

  const handleToggleRemote = async (enabled: boolean) => {
    setRemoteBusy(true)
    setRemoteMsg(null)
    try {
      const res = await DesktopBridge.sidecarFetch('/api/remote/enable', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ enabled }),
      })
      const data = await res.json()
      setRemoteStatus(data)
      setRemoteMsg(enabled ? '✅ Remote Control enabled. Scan or open the Mobile URL on your phone.' : '🔒 Remote Control disabled (bound to 127.0.0.1 only).')
    } catch (e: any) {
      setRemoteMsg(`❌ Remote toggle failed: ${e?.message || e}`)
    } finally {
      setRemoteBusy(false)
    }
  }

  const handleRotateRemoteToken = async () => {
    setRemoteBusy(true)
    try {
      const res = await DesktopBridge.sidecarFetch('/api/remote/rotate-token', { method: 'POST' })
      const data = await res.json()
      setRemoteStatus(data)
      setRemoteMsg('🔑 Pairing token rotated. Previously paired phones must re-pair.')
    } catch (e: any) {
      setRemoteMsg(`❌ Rotate failed: ${e?.message || e}`)
    } finally {
      setRemoteBusy(false)
    }
  }

  const handleTunnelAction = async (action: 'start' | 'stop') => {
    setRemoteBusy(true)
    setRemoteMsg(action === 'start' ? 'Starting Cloudflare Quick Tunnel (may download cloudflared on first run)...' : 'Stopping tunnel...')
    try {
      const res = await DesktopBridge.sidecarFetch('/api/remote/tunnel', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ action, auto_install: true }),
      })
      const data = await res.json()
      setRemoteStatus(data)
      if (data.tunnel_active) {
        setRemoteMsg(`🌐 Public Tunnel live! Open ${data.tunnel_remote_url} on your phone from anywhere.`)
      } else if (action === 'stop') {
        setRemoteMsg('Tunnel stopped.')
      } else {
        setRemoteMsg(`⚠️ ${data.error || data.tunnel_error || 'Tunnel failed to start.'}`)
      }
    } catch (e: any) {
      setRemoteMsg(`❌ Tunnel error: ${e?.message || e}`)
    } finally {
      setRemoteBusy(false)
    }
  }

  const copyText = (txt: string) => {
    if (typeof navigator !== 'undefined' && navigator.clipboard) {
      void navigator.clipboard.writeText(txt)
      setRemoteMsg('📋 Copied to clipboard!')
    }
  }

  const handleNumCtxChange = async (val: string) => {
    setNumCtx(val)
    if (typeof localStorage !== 'undefined') localStorage.setItem('omniforge_num_ctx', val)
    try {
      await DesktopBridge.sidecarFetch('/api/settings/context-window', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ num_ctx: val === 'auto' ? 'auto' : Number(val) }),
      })
    } catch {
      // ignore if offline
    }
  }

  const handleCheckUpdates = async () => {
    setCheckingUpdate(true)
    setUpdateStatusMsg(null)
    try {
      const res = await DesktopBridge.sidecarFetch('/api/updates/check')
      const data = await res.json()
      setUpdateInfo(data)
      if (!data.success) {
        setUpdateStatusMsg(`Update check error: ${data.error || 'Failed to reach GitHub Releases'}`)
      }
    } catch (e: any) {
      setUpdateStatusMsg(`Update check error: ${e?.message || e}`)
    } finally {
      setCheckingUpdate(false)
    }
  }

  const handleDownloadInstallUpdate = async (assetUrl: string, filename: string) => {
    setDownloadingUpdate(true)
    setUpdateStatusMsg(`Downloading ${filename}...`)
    try {
      const res = await DesktopBridge.sidecarFetch('/api/updates/download', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ asset_url: assetUrl, filename, launch: true }),
      })
      const data = await res.json()
      setUpdateStatusMsg(data.success ? `✅ ${data.message}` : `❌ ${data.error || 'Download failed'}`)
    } catch (e: any) {
      setUpdateStatusMsg(`❌ Download error: ${e?.message || e}`)
    } finally {
      setDownloadingUpdate(false)
    }
  }

  useEffect(() => {
    try {
      if (typeof localStorage !== 'undefined') {
        localStorage.setItem('omniforge_chat_typography', JSON.stringify(typography))
      }
      if (typeof window !== 'undefined') {
        window.dispatchEvent(new CustomEvent('omniforge:typography', { detail: typography }))
      }
    } catch {
      // ignore storage errors
    }
  }, [typography])

  const handleSave = () => {
    if (typeof localStorage !== 'undefined') {
      localStorage.setItem('omniforge_sidecar_port', portInput.trim() || '8484')
      localStorage.setItem('omniforge_sidecar_token', tokenInput.trim() || 'web-dev-preview-token')
      localStorage.setItem('omniforge_chat_typography', JSON.stringify(typography))
      DesktopBridge.clearCache()
    }
    setSavedNotice(true)
    setTimeout(() => setSavedNotice(false), 3000)
  }

  return (
    <div className="flex-1 h-full overflow-y-auto p-6 bg-[#090a0d] space-y-6 text-zinc-200">
      <div className="flex items-center justify-between border-b border-[#1f2430] pb-4">
        <div>
          <h1 className="text-xl font-bold text-zinc-100 flex items-center space-x-2">
            <Settings className="w-5 h-5 text-cyan-400" />
            <span>Platform Configuration & Typography Studio</span>
          </h1>
          <p className="text-xs text-zinc-400 mt-1">
            Configure unrestricted coding mode, chat fonts, local air-gapped routing, and sidecar IPC port.
          </p>
        </div>

        <button
          onClick={handleSave}
          className="px-3 py-1.5 rounded-lg bg-cyan-500 hover:bg-cyan-400 text-black font-semibold text-xs flex items-center space-x-1.5"
        >
          <Save className="w-3.5 h-3.5" />
          <span>Save Configuration</span>
        </button>
      </div>

      {savedNotice && (
        <div className="p-2.5 rounded bg-emerald-950/60 border border-emerald-700/60 text-emerald-300 text-xs flex items-center space-x-2 max-w-3xl">
          <CheckCircle2 className="w-4 h-4 text-emerald-400" />
          <span>Configuration & typography saved cleanly.</span>
        </div>
      )}

      <div className="max-w-3xl space-y-6 text-xs">
        <div className="p-4 rounded-lg bg-[#0e1015] border border-[#1f2430] space-y-3">
          <h2 className="font-semibold text-sm text-zinc-100 flex items-center space-x-2">
            <Zap className="w-4 h-4 text-amber-400" />
            <span>Coding Agent Autonomy & Network Controls</span>
          </h2>

          <div className="space-y-2 pt-1">
            <label className="flex items-center justify-between p-2.5 rounded bg-zinc-900 border border-zinc-800 cursor-pointer">
              <div>
                <span className="font-medium text-zinc-200 block">Unrestricted Cline Auto Execution</span>
                <span className="text-[11px] text-zinc-500">
                  Allow full workspace file edits, refactoring, builds, and test execution without approval interruptions
                </span>
              </div>
              <input
                type="checkbox"
                checked={conversationMode === 'unrestricted'}
                onChange={e => setConversationMode(e.target.checked ? 'unrestricted' : 'assisted')}
                className="rounded bg-zinc-800 text-cyan-400"
              />
            </label>

            <label className="flex items-center justify-between p-2.5 rounded bg-zinc-900 border border-zinc-800 cursor-pointer">
              <div>
                <span className="font-medium text-zinc-200 block">Offline Local-Only Routing</span>
                <span className="text-[11px] text-zinc-500">
                  Restrict inference exclusively to local Ollama / LM Studio runtimes
                </span>
              </div>
              <input
                type="checkbox"
                checked={offlineMode}
                onChange={e => setOfflineMode(e.target.checked)}
                className="rounded bg-zinc-800 text-cyan-400"
              />
            </label>
          </div>
        </div>

        {/* Chat Typography & Font Studio */}
        <div className="p-4 rounded-lg bg-[#0e1015] border border-[#1f2430] space-y-3">
          <div className="flex items-center justify-between">
            <h2 className="font-semibold text-sm text-zinc-100 flex items-center space-x-2">
              <Type className="w-4 h-4 text-cyan-400" />
              <span>Chat Font Studio & Readability</span>
            </h2>
            <button
              onClick={() => setTypography(DEFAULT_CHAT_TYPOGRAPHY)}
              className="text-[11px] font-mono text-zinc-400 hover:text-cyan-300 flex items-center space-x-1"
            >
              <RotateCcw className="w-3 h-3" />
              <span>Reset Defaults</span>
            </button>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
            <div>
              <label className="text-[11px] font-mono text-zinc-400 block mb-1">FONT FAMILY</label>
              <select
                value={typography.fontFamily}
                onChange={e => setTypography(t => ({ ...t, fontFamily: e.target.value as any }))}
                className="w-full p-2 rounded bg-zinc-900 border border-zinc-800 text-zinc-200 font-mono text-xs outline-none"
              >
                <option value="inter">Inter / Clean Sans</option>
                <option value="system">System UI Default</option>
                <option value="jetbrains">JetBrains Mono (Code)</option>
                <option value="fira">Fira Code (Ligatures)</option>
                <option value="georgia">Editorial Serif (Georgia)</option>
              </select>
            </div>
            <div>
              <label className="text-[11px] font-mono text-zinc-400 block mb-1">
                CHAT BODY SIZE: {typography.fontSizePx}px
              </label>
              <input
                type="range"
                min={11}
                max={20}
                step={0.5}
                value={typography.fontSizePx}
                onChange={e => setTypography(t => ({ ...t, fontSizePx: Number(e.target.value) }))}
                className="w-full accent-cyan-400 mt-2"
              />
            </div>
          </div>
        </div>

        <div className="p-4 rounded-lg bg-[#0e1015] border border-[#1f2430] space-y-3">
          <div className="flex items-center justify-between">
            <h2 className="font-semibold text-sm text-zinc-100 flex items-center space-x-2">
              <Terminal className="w-4 h-4 text-cyan-400" />
              <span>Desktop Sidecar / FastAPI Gateway</span>
            </h2>
            <span className={`text-[10px] font-mono ${sidecarOnline ? 'text-emerald-400' : 'text-amber-400'}`}>
              {sidecarOnline ? 'CONNECTED' : 'DISCONNECTED'}
            </span>
          </div>

          <div className="space-y-2">
            <div>
              <label className="text-[11px] font-mono text-zinc-400 block mb-1">SIDECAR PORT</label>
              <input
                type="text"
                value={portInput}
                onChange={e => setPortInput(e.target.value)}
                className="w-full p-2 rounded bg-zinc-900 border border-zinc-800 text-zinc-200 font-mono text-xs outline-none"
              />
            </div>
            <div>
              <label className="text-[11px] font-mono text-zinc-400 block mb-1">SESSION AUTH TOKEN (OVERRIDE)</label>
              <input
                type="password"
                value={tokenInput}
                onChange={e => setTokenInput(e.target.value)}
                className="w-full p-2 rounded bg-zinc-900 border border-zinc-800 text-zinc-200 font-mono text-xs outline-none"
              />
            </div>
            <div>
              <label className="text-[11px] font-mono text-zinc-400 block mb-1">LOCAL OLLAMA CONTEXT WINDOW (num_ctx)</label>
              <select
                value={numCtx}
                onChange={e => void handleNumCtxChange(e.target.value)}
                className="w-full p-2 rounded bg-zinc-900 border border-zinc-800 text-zinc-200 font-mono text-xs outline-none"
              >
                <option value="auto">Auto (Adaptive by Model Size)</option>
                <option value="2048">2,048 tokens (Ultra-Low VRAM)</option>
                <option value="4096">4,096 tokens (Safe GPU Default)</option>
                <option value="8192">8,192 tokens (Medium VRAM)</option>
                <option value="16384">16,384 tokens (High VRAM 12GB+)</option>
                <option value="32768">32,768 tokens (24GB+ VRAM)</option>
                <option value="65536">65,536 tokens (Max Context)</option>
              </select>
            </div>
          </div>

          <div className="text-[11px] text-zinc-500 flex items-center space-x-1.5 pt-1">
            <ShieldCheck className="w-3.5 h-3.5 text-emerald-400" />
            <span>Inside the native Tauri desktop app, port and ephemeral token are automatically managed over IPC.</span>
          </div>
        </div>

        {/* Mobile Remote Control (Phone / Anywhere) */}
        <div className="p-4 rounded-xl bg-[#0e1118] border border-[#1f2430] space-y-3">
          <div className="flex items-center justify-between gap-2">
            <div className="flex items-center space-x-2 text-xs font-mono text-zinc-300 font-semibold">
              <Smartphone className="w-4 h-4 text-cyan-400" />
              <span>MOBILE REMOTE CONTROL (PHONE / ANYWHERE)</span>
            </div>
            <button
              onClick={() => void handleToggleRemote(!remoteStatus?.remote_enabled)}
              disabled={remoteBusy || !sidecarOnline}
              className={`px-3 py-1.5 rounded text-xs font-semibold transition-colors disabled:opacity-50 ${
                remoteStatus?.remote_enabled
                  ? 'bg-emerald-500 hover:bg-emerald-400 text-black'
                  : 'bg-zinc-800 hover:bg-zinc-700 text-zinc-200 border border-zinc-700'
              }`}
            >
              {remoteStatus?.remote_enabled ? 'Remote Enabled (Click to Disable)' : 'Enable Remote Control'}
            </button>
          </div>
          <p className="text-xs text-zinc-400">
            Command your home PC from your phone: run the AI coding agent, edit workspace files, and execute terminal commands over Wi-Fi (LAN) or anywhere via Cloudflare Quick Tunnel.
          </p>

          {remoteStatus?.remote_enabled && (
            <div className="p-3 rounded-lg bg-zinc-950/70 border border-zinc-800 space-y-2.5 text-xs font-mono">
              <div className="flex items-center justify-between gap-2">
                <span className="text-zinc-400 truncate">
                  Pairing Token: <strong className="text-cyan-300">{remoteStatus.remote_token}</strong>
                </span>
                <div className="flex items-center space-x-1.5 shrink-0">
                  <button
                    onClick={() => copyText(remoteStatus.remote_token)}
                    className="px-2 py-1 rounded bg-zinc-900 hover:bg-zinc-800 border border-zinc-700 text-zinc-300 flex items-center space-x-1"
                  >
                    <Copy className="w-3 h-3" />
                    <span>Copy</span>
                  </button>
                  <button
                    onClick={() => void handleRotateRemoteToken()}
                    disabled={remoteBusy}
                    className="px-2 py-1 rounded bg-zinc-900 hover:bg-zinc-800 border border-zinc-700 text-amber-300 flex items-center space-x-1"
                  >
                    <RotateCcw className="w-3 h-3" />
                    <span>Rotate</span>
                  </button>
                </div>
              </div>

              {(remoteStatus.lan_urls || []).map((u: string) => (
                <div key={u} className="flex items-center justify-between gap-2 pt-1 border-t border-zinc-800/80">
                  <span className="text-zinc-300 truncate">Wi-Fi / LAN URL: {u}</span>
                  <div className="flex items-center space-x-1.5 shrink-0">
                    <button
                      onClick={() => copyText(u)}
                      className="px-2 py-1 rounded bg-zinc-900 hover:bg-zinc-800 border border-zinc-700 text-zinc-300"
                    >
                      Copy URL
                    </button>
                    <a
                      href={u}
                      target="_blank"
                      rel="noreferrer"
                      className="px-2 py-1 rounded bg-cyan-950 hover:bg-cyan-900 border border-cyan-700 text-cyan-300 flex items-center space-x-1"
                    >
                      <ExternalLink className="w-3 h-3" />
                      <span>Open</span>
                    </a>
                  </div>
                </div>
              ))}

              <div className="flex items-center justify-between gap-2 pt-2 border-t border-zinc-800">
                <div className="flex items-center space-x-2 min-w-0">
                  <Globe className="w-4 h-4 text-emerald-400 shrink-0" />
                  <span className="text-zinc-300 truncate">
                    {remoteStatus.tunnel_active
                      ? `Public Tunnel: ${remoteStatus.tunnel_remote_url}`
                      : 'Internet Tunnel (Anywhere): Stopped'}
                  </span>
                </div>
                <div className="flex items-center space-x-1.5 shrink-0">
                  {remoteStatus.tunnel_active && (
                    <button
                      onClick={() => copyText(remoteStatus.tunnel_remote_url)}
                      className="px-2.5 py-1 rounded bg-zinc-900 hover:bg-zinc-800 border border-zinc-700 text-cyan-300"
                    >
                      Copy Public URL
                    </button>
                  )}
                  <button
                    onClick={() => void handleTunnelAction(remoteStatus.tunnel_active ? 'stop' : 'start')}
                    disabled={remoteBusy}
                    className={`px-3 py-1 rounded font-semibold ${
                      remoteStatus.tunnel_active
                        ? 'bg-red-950 hover:bg-red-900 text-red-300 border border-red-700'
                        : 'bg-cyan-500 hover:bg-cyan-400 text-black'
                    }`}
                  >
                    {remoteStatus.tunnel_active ? 'Stop Tunnel' : 'Start Internet Tunnel'}
                  </button>
                </div>
              </div>
            </div>
          )}

          {remoteMsg && (
            <div className="text-xs font-mono text-cyan-300 bg-cyan-950/30 border border-cyan-900/50 rounded p-2 break-all">
              {remoteMsg}
            </div>
          )}
        </div>

        {/* Application Auto-Updater (GitHub Releases) */}
        <div className="p-4 rounded-xl bg-[#0e1118] border border-[#1f2430] space-y-3">
          <div className="flex items-center justify-between">
            <div className="flex items-center space-x-2 text-xs font-mono text-zinc-300 font-semibold">
              <Download className="w-4 h-4 text-cyan-400" />
              <span>SOFTWARE AUTO-UPDATER (GITHUB RELEASES)</span>
            </div>
            <button
              onClick={() => void handleCheckUpdates()}
              disabled={checkingUpdate}
              className="px-3 py-1.5 rounded bg-zinc-900 hover:bg-zinc-800 border border-zinc-700 text-zinc-200 text-xs font-mono flex items-center space-x-1.5 disabled:opacity-50"
            >
              <RefreshCw className={`w-3.5 h-3.5 text-cyan-400 ${checkingUpdate ? 'animate-spin' : ''}`} />
              <span>{checkingUpdate ? 'Checking...' : 'Check for Updates'}</span>
            </button>
          </div>

          {updateInfo && updateInfo.success && (
            <div className="p-3 rounded-lg bg-zinc-950/70 border border-zinc-800 space-y-2 text-xs font-mono">
              <div className="flex items-center justify-between">
                <span className="text-zinc-400">
                  Installed: <strong className="text-zinc-200">v{updateInfo.current_version}</strong> · Latest:{' '}
                  <strong className="text-cyan-300">v{updateInfo.latest_version}</strong>
                </span>
                {updateInfo.update_available ? (
                  <span className="px-2 py-0.5 rounded bg-emerald-950 text-emerald-300 border border-emerald-700 text-[10px]">
                    UPDATE AVAILABLE
                  </span>
                ) : (
                  <span className="px-2 py-0.5 rounded bg-zinc-900 text-zinc-400 border border-zinc-700 text-[10px]">
                    UP TO DATE
                  </span>
                )}
              </div>

              {updateInfo.recommended_asset && (
                <div className="flex items-center justify-between pt-1 gap-2">
                  <span className="text-[11px] text-zinc-400 truncate">
                    Installer: {updateInfo.recommended_asset.name} ({updateInfo.recommended_asset.size_mb} MB)
                  </span>
                  <button
                    onClick={() =>
                      void handleDownloadInstallUpdate(
                        updateInfo.recommended_asset.url,
                        updateInfo.recommended_asset.name
                      )
                    }
                    disabled={downloadingUpdate}
                    className="px-3 py-1.5 rounded bg-emerald-500 hover:bg-emerald-400 text-black font-semibold text-xs flex items-center space-x-1.5 shrink-0 disabled:opacity-50"
                  >
                    <Download className="w-3.5 h-3.5" />
                    <span>{downloadingUpdate ? 'Downloading...' : 'Download & Install'}</span>
                  </button>
                </div>
              )}
            </div>
          )}

          {updateStatusMsg && (
            <div className="text-xs font-mono text-cyan-300 bg-cyan-950/30 border border-cyan-900/50 rounded p-2">
              {updateStatusMsg}
            </div>
          )}
        </div>
      </div>
    </div>
  )
}
