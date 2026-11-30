import React, { useEffect, useState } from 'react'
import { CheckCircle2, RotateCcw, Save, Settings, ShieldCheck, Terminal, Type, Zap } from 'lucide-react'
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
          </div>

          <div className="text-[11px] text-zinc-500 flex items-center space-x-1.5 pt-1">
            <ShieldCheck className="w-3.5 h-3.5 text-emerald-400" />
            <span>Inside the native Tauri desktop app, port and ephemeral token are automatically managed over IPC.</span>
          </div>
        </div>
      </div>
    </div>
  )
}
