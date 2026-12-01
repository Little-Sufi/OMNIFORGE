import React, { useEffect, useMemo, useRef, useState } from 'react'
import {
  AtSign,
  Check,
  CheckCircle2,
  ChevronDown,
  ChevronRight,
  Copy,
  Cpu,
  Layers,
  MessageSquare,
  RotateCcw,
  Save,
  Send,
  ShieldAlert,
  Slash,
  Sparkles,
  Square,
  Terminal,
  Trash2,
  Type,
  Wrench,
  X,
  Zap
} from 'lucide-react'
import Editor from '@monaco-editor/react'
import { useApp } from '../../context/AppContext'
import { ProjectFile } from '../../types'
import {
  ChatTypographySettings,
  DEFAULT_CHAT_TYPOGRAPHY,
  RichMessageBody,
  resolveFontFamilyCss
} from './RichMessageBody'

const SLASH_COMMANDS = [
  { cmd: '/analyze', insert: 'Analyze the current workspace folder, read real files, and summarize what each component does.', desc: 'Read workspace files & map project' },
  { cmd: '/plan', insert: 'Create a detailed step-by-step architectural & implementation plan before editing files for: ', desc: 'Architect & plan implementation' },
  { cmd: '/fix', insert: 'Inspect relevant code, diagnose root cause, patch cleanly, and verify with tests: ', desc: 'Diagnose, patch & verify bug' },
  { cmd: '/review', insert: 'Review git status, diff, and code quality across modified files and highlight issues.', desc: 'Audit git diff & code quality' },
  { cmd: '/security', insert: 'Run `security_scan` on this workspace and audit permissions, secrets, and code risks.', desc: 'Run SAST & extension security audit' },
  { cmd: '/vpn', insert: 'Check `network_vpn_status` to inspect active VPN interfaces, allocated IPs, and route readiness.', desc: 'Inspect VPN tunnels & allocated IPs' },
  { cmd: '/test', insert: 'Run project tests using `execute_command` and report exact results.', desc: 'Execute automated test suite' },
  { cmd: '/clear', insert: '', desc: 'Clear current conversation' }
]

function flattenFilePaths(nodes: ProjectFile[], limit = 40): string[] {
  const out: string[] = []
  const walk = (arr: ProjectFile[]) => {
    for (const n of arr) {
      if (out.length >= limit) return
      if (n.type === 'file') out.push(n.path)
      if (n.children) walk(n.children)
    }
  }
  walk(nodes)
  return out
}

export const CenterPanel: React.FC = () => {
  const {
    openFiles,
    activeFile,
    setActiveFile,
    closeFile,
    fileContents,
    updateFileContent,
    saveActiveFile,
    modifiedFiles,
    rollbackCheckpoint,
    fileTree,
    messages,
    sendMessage,
    stopGeneration,
    clearMessages,
    approveTool,
    rejectTool,
    isStreaming,
    activeModel,
    conversationMode,
    setConversationMode,
    runTerminalCommand,
    setActiveNav
  } = useApp()

  const [inputPrompt, setInputPrompt] = useState('')
  const [activeTab, setActiveTab] = useState<'editor' | 'conversation' | 'split'>('split')
  const [expandedThoughts, setExpandedThoughts] = useState<Record<string, boolean>>({})
  const [expandedTools, setExpandedTools] = useState<Record<string, boolean>>({})
  const [saveNotice, setSaveNotice] = useState<string | null>(null)
  const [copiedLast, setCopiedLast] = useState(false)
  const [showFontStudio, setShowFontStudio] = useState(false)

  const [typography, setTypography] = useState<ChatTypographySettings>(() => {
    try {
      const saved = localStorage.getItem('omniforge_chat_typography')
      return saved ? { ...DEFAULT_CHAT_TYPOGRAPHY, ...JSON.parse(saved) } : DEFAULT_CHAT_TYPOGRAPHY
    } catch {
      return DEFAULT_CHAT_TYPOGRAPHY
    }
  })

  useEffect(() => {
    try {
      localStorage.setItem('omniforge_chat_typography', JSON.stringify(typography))
    } catch {
      // ignore storage quota errors
    }
  }, [typography])

  useEffect(() => {
    const onExternalTypography = (ev: Event) => {
      const detail = (ev as CustomEvent<ChatTypographySettings>).detail
      if (detail) setTypography(detail)
    }
    window.addEventListener('omniforge:typography', onExternalTypography)
    return () => window.removeEventListener('omniforge:typography', onExternalTypography)
  }, [])

  const scrollRef = useRef<HTMLDivElement | null>(null)
  const userNearBottomRef = useRef(true)
  const [showScrollBtn, setShowScrollBtn] = useState(false)
  const handleChatScroll = () => {
    const el = scrollRef.current
    if (!el) return
    const near = (el.scrollHeight - el.scrollTop - el.clientHeight) < 96
    userNearBottomRef.current = near
    setShowScrollBtn(!near)
  }
  const scrollToBottom = () => {
    if (!scrollRef.current) return
    userNearBottomRef.current = true
    setShowScrollBtn(false)
    scrollRef.current.scrollTop = scrollRef.current.scrollHeight
  }
  useEffect(() => {
    if (scrollRef.current && userNearBottomRef.current) {
      scrollRef.current.scrollTop = scrollRef.current.scrollHeight
    }
  }, [messages, isStreaming])

  const allWorkspaceFiles = useMemo(() => flattenFilePaths(fileTree, 50), [fileTree])

  const showSlashPalette = inputPrompt.startsWith('/') && !inputPrompt.includes(' ')
  const atMatch = inputPrompt.match(/@([^\s]*)$/)
  const showAtPalette = Boolean(atMatch)
  const atFilter = (atMatch?.[1] || '').toLowerCase()
  const filteredAtFiles = useMemo(() => {
    const base = ['@git', '@security', '@vpn', ...allWorkspaceFiles]
    if (!atFilter) return base.slice(0, 10)
    return base.filter(x => x.toLowerCase().includes(atFilter)).slice(0, 10)
  }, [allWorkspaceFiles, atFilter])

  const toggleThought = (msgId: string) => {
    setExpandedThoughts(prev => ({ ...prev, [msgId]: !prev[msgId] }))
  }

  const toggleToolExpand = (toolId: string) => {
    setExpandedTools(prev => ({ ...prev, [toolId]: !prev[toolId] }))
  }

  const handleSave = async () => {
    if (!activeFile) return
    const ok = await saveActiveFile(activeFile.path)
    if (ok) {
      setSaveNotice(`Saved ${activeFile.name}`)
      setTimeout(() => setSaveNotice(null), 2000)
    }
  }

  useEffect(() => {
    const onKeyDown = (e: KeyboardEvent) => {
      if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === 's') {
        e.preventDefault()
        void handleSave()
      }
    }
    window.addEventListener('keydown', onKeyDown)
    return () => window.removeEventListener('keydown', onKeyDown)
  })

  const handleSend = (e: React.FormEvent) => {
    e.preventDefault()
    const trimmed = inputPrompt.trim()
    if (!trimmed || isStreaming) return
    if (trimmed === '/clear') {
      clearMessages()
      setInputPrompt('')
      return
    }
    void sendMessage(trimmed)
    setInputPrompt('')
  }

  const handleSelectSlash = (cmd: string, insert: string) => {
    if (cmd === '/clear') {
      clearMessages()
      setInputPrompt('')
      return
    }
    setInputPrompt(insert)
  }

  const handleSelectAt = (token: string) => {
    const formatted = token.startsWith('@') ? token : `@${token}`
    setInputPrompt(prev => prev.replace(/@([^\s]*)$/, `${formatted} `))
  }

  const handleCopyLastReply = () => {
    const last = [...messages].reverse().find(m => m.role === 'assistant' && m.content.trim())
    if (!last) return
    void navigator.clipboard.writeText(last.content)
    setCopiedLast(true)
    setTimeout(() => setCopiedLast(false), 1800)
  }

  const currentContent = activeFile
    ? fileContents[activeFile.path] ?? ''
    : '// No file open.\n// Select a file from Explorer or ask the Coding Agent to inspect, debug, or generate code.'

  return (
    <main className="flex-1 flex flex-col h-full bg-[#090a0d] min-w-0 select-text overflow-hidden">
      {/* Editor & View Tabs Bar */}
      <div className="h-8 bg-[#0b0c10] border-b border-[#1f2430] flex items-center justify-between px-2 text-xs select-none">
        <div className="flex items-center space-x-0.5 overflow-x-auto no-scrollbar flex-1 h-full">
          {openFiles.map(file => {
            const isActive = activeFile?.path === file.path
            const isDirty = Boolean(modifiedFiles[file.path])
            return (
              <div
                key={file.path}
                onClick={() => setActiveFile(file)}
                className={`h-full flex items-center space-x-1.5 px-3 border-r border-[#1f2430] cursor-pointer transition-colors text-[11px] group ${
                  isActive
                    ? 'bg-[#13151b] text-cyan-300 border-t-2 border-t-cyan-400 font-medium'
                    : 'text-zinc-500 hover:text-zinc-300 hover:bg-[#101217]'
                }`}
              >
                <span className="font-mono">{file.name}</span>
                {isDirty && <span className="w-1.5 h-1.5 rounded-full bg-amber-400" title="Unsaved changes" />}
                <button
                  onClick={e => {
                    e.stopPropagation()
                    closeFile(file.id)
                  }}
                  className="opacity-0 group-hover:opacity-100 hover:text-zinc-100 p-0.5 rounded transition-opacity"
                >
                  <X className="w-3 h-3" />
                </button>
              </div>
            )
          })}
        </div>

        <div className="flex items-center space-x-2">
          {saveNotice && <span className="text-[10px] font-mono text-emerald-400">{saveNotice}</span>}

          {activeFile && modifiedFiles[activeFile.path] && (
            <button
              onClick={() => void handleSave()}
              className="px-2 py-0.5 rounded bg-emerald-950/70 hover:bg-emerald-900 border border-emerald-700/60 text-emerald-300 text-[10px] font-mono flex items-center space-x-1"
              title="Save File (Ctrl+S)"
            >
              <Save className="w-3 h-3" />
              <span>Save</span>
            </button>
          )}

          <div className="flex items-center space-x-1 bg-zinc-900/80 p-0.5 rounded border border-zinc-800 text-[10px]">
            <button
              onClick={() => setActiveTab('editor')}
              className={`px-2 py-0.5 rounded transition-colors ${
                activeTab === 'editor' ? 'bg-zinc-800 text-cyan-400 font-medium' : 'text-zinc-500 hover:text-zinc-300'
              }`}
            >
              Code Only
            </button>
            <button
              onClick={() => setActiveTab('split')}
              className={`px-2 py-0.5 rounded transition-colors ${
                activeTab === 'split' ? 'bg-zinc-800 text-cyan-400 font-medium' : 'text-zinc-500 hover:text-zinc-300'
              }`}
            >
              Split Canvas
            </button>
            <button
              onClick={() => setActiveTab('conversation')}
              className={`px-2 py-0.5 rounded transition-colors ${
                activeTab === 'conversation' ? 'bg-zinc-800 text-cyan-400 font-medium' : 'text-zinc-500 hover:text-zinc-300'
              }`}
            >
              Agent Chat
            </button>
          </div>
        </div>
      </div>

      {/* Main Workspace Body */}
      <div className="flex-1 flex overflow-hidden">
        {(activeTab === 'editor' || activeTab === 'split') && (
          <div className={`h-full flex flex-col ${activeTab === 'split' ? 'w-3/5 border-r border-[#1f2430]' : 'w-full'}`}>
            <div className="flex-1 bg-[#090a0d] relative">
              <Editor
                height="100%"
                theme="vs-dark"
                path={activeFile?.path || 'untitled.txt'}
                defaultLanguage={activeFile?.language || 'plaintext'}
                language={activeFile?.language || 'plaintext'}
                value={currentContent}
                onChange={val => {
                  if (activeFile && val !== undefined) {
                    updateFileContent(activeFile.path, val)
                  }
                }}
                options={{
                  fontFamily: "'JetBrains Mono', Consolas, monospace",
                  fontSize: 12.5,
                  minimap: { enabled: false },
                  scrollBeyondLastLine: false,
                  automaticLayout: true,
                  tabSize: 2,
                  renderWhitespace: 'selection',
                  lineNumbers: 'on',
                  cursorBlinking: 'smooth',
                  smoothScrolling: true,
                  folding: true,
                  padding: { top: 8 }
                }}
              />
            </div>
          </div>
        )}

        {(activeTab === 'conversation' || activeTab === 'split') && (
          <div className={`h-full flex flex-col bg-[#0b0c10] relative ${activeTab === 'split' ? 'w-1/2' : 'w-full'}`}>
            {/* Premium Chat Studio Header */}
            <div className="px-3.5 py-2 border-b border-[#1c212e] bg-[#0d0f15]/95 flex items-center justify-between text-[11px] select-none">
              <div className="flex items-center space-x-2">
                <span className="font-semibold text-zinc-100 tracking-wide">OMNIFORGE Agentic Chat</span>
                <span className="text-[10px] font-mono px-1.5 py-0.5 rounded bg-cyan-950/60 border border-cyan-800/40 text-cyan-300">
                  {activeModel.provider} · {activeModel.name}
                </span>
              </div>

              <div className="flex items-center space-x-1.5 relative">
                {messages.length > 0 && (
                  <>
                    <button
                      type="button"
                      onClick={() => {
                        const full = messages
                          .map(m => `### ${m.role.toUpperCase()}\n${m.content || ''}`)
                          .join('\n\n---\n\n')
                        navigator.clipboard?.writeText(full)
                      }}
                      className="px-2 py-1 rounded bg-zinc-900 hover:bg-zinc-800 border border-zinc-800 text-zinc-300 text-[10px] flex items-center space-x-1 transition-colors"
                      title="Copy entire chat history"
                    >
                      <Copy className="w-3 h-3" />
                      <span>Copy Chat</span>
                    </button>
                    <button
                      type="button"
                      onClick={handleCopyLastReply}
                      className="px-2 py-1 rounded bg-zinc-900 hover:bg-zinc-800 border border-zinc-800 text-zinc-300 text-[10px] flex items-center space-x-1 transition-colors"
                    >
                      {copiedLast ? <Check className="w-3 h-3 text-emerald-400" /> : <Copy className="w-3 h-3" />}
                      <span>{copiedLast ? 'Copied' : 'Copy Reply'}</span>
                    </button>
                    <button
                      type="button"
                      onClick={clearMessages}
                      className="px-2 py-1 rounded bg-zinc-900 hover:bg-zinc-800 border border-zinc-800 text-zinc-400 hover:text-zinc-200 text-[10px] flex items-center space-x-1 transition-colors"
                    >
                      <Trash2 className="w-3 h-3" />
                      <span>New Chat</span>
                    </button>
                  </>
                )}

                <button
                  type="button"
                  onClick={() => setShowFontStudio(v => !v)}
                  className={`px-2 py-1 rounded border text-[10px] flex items-center space-x-1 transition-colors ${
                    showFontStudio
                      ? 'bg-cyan-500/20 border-cyan-500/40 text-cyan-300'
                      : 'bg-zinc-900 hover:bg-zinc-800 border-zinc-800 text-zinc-300'
                  }`}
                  title="Customize Chat Fonts, Size, Spacing & Ligatures"
                >
                  <Type className="w-3 h-3" />
                  <span>Fonts</span>
                </button>

                {/* Font Studio Popover */}
                {showFontStudio && (
                  <div className="absolute right-0 top-full mt-1.5 w-72 rounded-xl bg-[#12151e] border border-[#283044] shadow-2xl p-4 z-50 space-y-3 text-xs">
                    <div className="flex items-center justify-between border-b border-zinc-800 pb-2">
                      <span className="font-semibold text-zinc-100 flex items-center space-x-1.5">
                        <Type className="w-3.5 h-3.5 text-cyan-400" />
                        <span>Typography Studio</span>
                      </span>
                      <button
                        type="button"
                        onClick={() => setTypography(DEFAULT_CHAT_TYPOGRAPHY)}
                        className="text-[10px] text-cyan-400 hover:underline"
                      >
                        Reset
                      </button>
                    </div>

                    <div className="space-y-1">
                      <label className="text-[10px] font-mono text-zinc-400">FONT FAMILY</label>
                      <select
                        value={typography.fontFamily}
                        onChange={e => setTypography(t => ({ ...t, fontFamily: e.target.value as any }))}
                        className="w-full px-2.5 py-1.5 rounded bg-zinc-900 border border-zinc-700 text-zinc-100 text-xs"
                      >
                        <option value="inter">Inter (Modern UI Sans)</option>
                        <option value="jetbrains">JetBrains Mono</option>
                        <option value="fira">Fira Code (Programming)</option>
                        <option value="system">System Native UI</option>
                        <option value="serif">Editorial Serif</option>
                      </select>
                    </div>

                    <div className="space-y-1">
                      <div className="flex justify-between text-[10px] font-mono text-zinc-400">
                        <span>MESSAGE SIZE</span>
                        <span className="text-cyan-300">{typography.fontSizePx}px</span>
                      </div>
                      <input
                        type="range"
                        min={11}
                        max={20}
                        step={0.5}
                        value={typography.fontSizePx}
                        onChange={e => setTypography(t => ({ ...t, fontSizePx: Number(e.target.value) }))}
                        className="w-full accent-cyan-400"
                      />
                    </div>

                    <div className="space-y-1">
                      <div className="flex justify-between text-[10px] font-mono text-zinc-400">
                        <span>CODE BLOCK SIZE</span>
                        <span className="text-cyan-300">{typography.codeFontSizePx}px</span>
                      </div>
                      <input
                        type="range"
                        min={10}
                        max={18}
                        step={0.5}
                        value={typography.codeFontSizePx}
                        onChange={e => setTypography(t => ({ ...t, codeFontSizePx: Number(e.target.value) }))}
                        className="w-full accent-cyan-400"
                      />
                    </div>

                    <div className="space-y-1">
                      <div className="flex justify-between text-[10px] font-mono text-zinc-400">
                        <span>LINE HEIGHT</span>
                        <span className="text-cyan-300">{typography.lineHeight}</span>
                      </div>
                      <input
                        type="range"
                        min={1.3}
                        max={1.9}
                        step={0.05}
                        value={typography.lineHeight}
                        onChange={e => setTypography(t => ({ ...t, lineHeight: Number(e.target.value) }))}
                        className="w-full accent-cyan-400"
                      />
                    </div>

                    <div className="space-y-1">
                      <div className="flex justify-between text-[10px] font-mono text-zinc-400">
                        <span>LETTER SPACING</span>
                        <span className="text-cyan-300">{typography.letterSpacingEm}em</span>
                      </div>
                      <input
                        type="range"
                        min={-0.02}
                        max={0.05}
                        step={0.005}
                        value={typography.letterSpacingEm}
                        onChange={e => setTypography(t => ({ ...t, letterSpacingEm: Number(e.target.value) }))}
                        className="w-full accent-cyan-400"
                      />
                    </div>

                    <div className="flex items-center justify-between pt-1">
                      <label className="flex items-center space-x-2 text-[11px] text-zinc-300 cursor-pointer">
                        <input
                          type="checkbox"
                          checked={typography.ligatures}
                          onChange={e => setTypography(t => ({ ...t, ligatures: e.target.checked }))}
                          className="accent-cyan-400"
                        />
                        <span>Code Ligatures</span>
                      </label>
                      <label className="flex items-center space-x-2 text-[11px] text-zinc-300 cursor-pointer">
                        <input
                          type="checkbox"
                          checked={typography.compact}
                          onChange={e => setTypography(t => ({ ...t, compact: e.target.checked }))}
                          className="accent-cyan-400"
                        />
                        <span>Compact</span>
                      </label>
                    </div>
                  </div>
                )}
              </div>
            </div>

            {/* Messages Scroll Area */}
            <div ref={scrollRef} onScroll={handleChatScroll} className="flex-1 overflow-y-auto p-4 space-y-4">
              {messages.length === 0 && (
                <div className="h-full flex flex-col items-center justify-center text-center px-6 space-y-4">
                  <img
                    src="/omniforge-logo.svg"
                    alt="OMNIFORGE Studio"
                    className="w-12 h-12 rounded-xl shadow-glow-cyan"
                  />
                  <div className="space-y-1.5 max-w-md">
                    <h3 className="text-sm font-bold text-zinc-100">
                      OMNIFORGE Borderless Autonomous Coding Agent
                    </h3>
                    <p className="text-xs text-zinc-400 leading-relaxed">
                      Running in <span className="text-amber-300 font-mono">{conversationMode.toUpperCase()}</span> mode with{' '}
                      <span className="text-cyan-300 font-mono">{activeModel.name}</span>. Type <code className="text-cyan-300">/</code> for commands or <code className="text-cyan-300">@</code> to ground any workspace file cleanly.
                    </p>
                  </div>
                  <div className="flex flex-wrap gap-2 justify-center max-w-xl">
                    {[
                      'Analyze the current folder, read real files, and summarize what each script does',
                      'Run a SAST security & manifest permission audit across this workspace',
                      'Check active VPN interfaces and run an unprivileged port scan on 127.0.0.1'
                    ].map(prompt => (
                      <button
                        key={prompt}
                        onClick={() => void sendMessage(prompt)}
                        className="px-3 py-1.5 rounded-lg bg-[#121620] hover:bg-[#192030] border border-[#242c3f] text-[11px] text-zinc-300 text-left transition-colors"
                      >
                        {prompt}
                      </button>
                    ))}
                  </div>
                </div>
              )}

              <div className="max-w-3xl mx-auto w-full space-y-4">
              {messages.map(msg => (
                <div key={msg.id} className={`group space-y-1.5 ${msg.role === 'user' ? 'flex flex-col items-end' : ''}`}>
                  {msg.role !== 'user' && (
                    <div className="flex items-center justify-between text-[11px] text-zinc-500">
                      <div className="flex items-center space-x-2 font-mono">
                        <div className="flex items-center space-x-1.5 text-cyan-300">
                          <Sparkles className="w-3 h-3" />
                          <span className="font-semibold">{msg.modelId || activeModel.name}</span>
                        </div>
                        {msg.intent && (
                          <span className="text-[9px] px-1.5 py-0.5 rounded bg-zinc-800/90 text-zinc-300 border border-zinc-700/60 font-sans font-medium uppercase tracking-wider">
                            {msg.intent.replace(/_/g, ' ')}
                          </span>
                        )}
                      </div>
                      <span className="text-[10px] font-mono">{msg.timestamp}</span>
                    </div>
                  )}

                  <div
                    className={`transition-all ${
                      typography.compact ? 'p-2.5' : 'p-3.5'
                    } ${
                      msg.role === 'user'
                        ? 'max-w-[85%] rounded-2xl rounded-br-sm border bg-gradient-to-br from-[#1a2234] to-[#131927] border-cyan-800/40 text-zinc-100'
                        : 'rounded-xl border bg-gradient-to-br from-[#0f131b] to-[#0b0d13] border-[#1d2435] text-zinc-200 shadow-panel w-full'
                    }`}
                  >
                    {msg.thought && (
                      <div className="mb-3 rounded-lg bg-zinc-950/90 border border-zinc-800/80 overflow-hidden">
                        <button
                          onClick={() => toggleThought(msg.id)}
                          className="w-full px-2.5 py-1.5 flex items-center justify-between text-[10px] font-mono text-zinc-400 hover:text-zinc-200 bg-zinc-900/60"
                        >
                          <div className="flex items-center space-x-1.5">
                            <Cpu className="w-3 h-3 text-cyan-400" />
                            <span>REASONING TRACE</span>
                          </div>
                          {expandedThoughts[msg.id] ? <ChevronDown className="w-3 h-3" /> : <ChevronRight className="w-3 h-3" />}
                        </button>
                        {expandedThoughts[msg.id] && (
                          <div className="p-2.5 text-[11px] font-mono text-zinc-400 border-t border-zinc-800/60 leading-relaxed bg-[#08090c] whitespace-pre-wrap max-h-60 overflow-y-auto">
                            {msg.thought}
                          </div>
                        )}
                      </div>
                    )}

                    {/* Rich Markdown / Code Body */}
                    {msg.content && (
                      <RichMessageBody
                        content={msg.content}
                        typography={typography}
                        hasActiveFile={Boolean(activeFile)}
                        onApplyCode={code => {
                          if (activeFile) updateFileContent(activeFile.path, code)
                        }}
                        onRunCommand={cmd => {
                          void runTerminalCommand(cmd)
                          setActiveNav('terminal')
                        }}
                      />
                    )}

                    {/* Tool Execution Trace Cards */}
                    {msg.tools && msg.tools.length > 0 && (
                      <div className="mt-3 space-y-2">
                        <div className="text-[10px] font-mono text-cyan-300/90 px-2 py-1 rounded bg-cyan-950/30 border border-cyan-900/40 flex items-center justify-between">
                          <span>
                            Worked · {msg.tools.length} step{msg.tools.length > 1 ? 's' : ''} · Explored{' '}
                            {msg.tools.filter(t => /read|list|search|grep|glob/i.test(t.name)).length} · Edited{' '}
                            {msg.tools.filter(t => /write|edit|patch|create/i.test(t.name)).length} · Ran{' '}
                            {msg.tools.filter(t => /terminal|command|exec|shell|scan|fetch/i.test(t.name)).length}
                          </span>
                          <span className="text-zinc-500">Click any step to inspect</span>
                        </div>
                        {msg.tools.map(tool => {
                          const isOpen = expandedTools[tool.id] ?? Boolean(tool.diffText)
                          return (
                            <div
                              key={tool.id}
                              className="rounded-lg bg-[#080a0f] border border-[#222938] text-[11px] font-mono overflow-hidden"
                            >
                              <div
                                onClick={() => toggleToolExpand(tool.id)}
                                className="px-2.5 py-1.5 flex items-center justify-between text-zinc-300 cursor-pointer hover:bg-zinc-900/60"
                              >
                                <div className="flex items-center space-x-1.5 min-w-0">
                                  <Terminal className="w-3 h-3 text-cyan-400 shrink-0" />
                                  <span className="font-semibold text-cyan-300">{tool.name}</span>
                                  <span className="text-zinc-500 truncate max-w-[260px]">
                                    ({JSON.stringify(tool.arguments)})
                                  </span>
                                </div>
                                <div className="flex items-center space-x-1.5 shrink-0">
                                  {tool.checkpointId && (
                                    <button
                                      onClick={e => {
                                        e.stopPropagation()
                                        void rollbackCheckpoint(tool.checkpointId!)
                                      }}
                                      className="px-1.5 py-0.5 rounded bg-zinc-800 hover:bg-amber-950/70 text-amber-300 border border-zinc-700 text-[9px] flex items-center space-x-1"
                                    >
                                      <RotateCcw className="w-2.5 h-2.5" />
                                      <span>Undo</span>
                                    </button>
                                  )}
                                  <span
                                    className={`text-[9px] px-1.5 py-0.2 rounded uppercase ${
                                      tool.status === 'completed'
                                        ? 'bg-emerald-950 text-emerald-400'
                                        : tool.status === 'failed'
                                        ? 'bg-red-950 text-red-400'
                                        : 'bg-cyan-950 text-cyan-400'
                                    }`}
                                  >
                                    {tool.status}
                                  </span>
                                </div>
                              </div>

                              {isOpen && (
                                <div className="p-2 border-t border-[#1b202d] space-y-1.5">
                                  {tool.diffText && (
                                    <pre className="p-2 bg-[#06070a] border border-zinc-800/80 rounded text-[10px] overflow-x-auto leading-snug">
                                      {tool.diffText.split('\n').map((line, i) => (
                                        <div
                                          key={i}
                                          className={
                                            line.startsWith('+')
                                              ? 'text-emerald-400'
                                              : line.startsWith('-')
                                              ? 'text-red-400'
                                              : 'text-zinc-400'
                                          }
                                        >
                                          {line}
                                        </div>
                                      ))}
                                    </pre>
                                  )}
                                  {tool.output && (
                                    <pre className="p-2 bg-black/60 rounded text-[10px] text-zinc-400 overflow-x-auto whitespace-pre-wrap max-h-48">
                                      {tool.output}
                                    </pre>
                                  )}
                                </div>
                              )}
                            </div>
                          )
                        })}
                      </div>
                    )}

                    {/* Supervised Approval Card */}
                    {msg.approvalRequest && (
                      <div className="mt-3 p-3 rounded bg-amber-950/20 border border-amber-800/50 space-y-2">
                        <div className="flex items-center space-x-2 text-amber-400 font-medium text-xs">
                          <ShieldAlert className="w-4 h-4" />
                          <span>Approval Required ({msg.approvalRequest.risk.toUpperCase()} Risk)</span>
                        </div>
                        <p className="text-zinc-300 text-xs">{msg.approvalRequest.details}</p>
                        {msg.approvalRequest.approved === undefined ? (
                          <div className="flex items-center space-x-2 pt-1">
                            <button
                              onClick={() => void approveTool(msg.id, 't_approval')}
                              className="px-3 py-1 rounded bg-emerald-500 hover:bg-emerald-400 text-black font-semibold text-xs flex items-center space-x-1"
                            >
                              <Check className="w-3.5 h-3.5" />
                              <span>Authorize</span>
                            </button>
                            <button
                              onClick={() => rejectTool(msg.id, 't_approval')}
                              className="px-3 py-1 rounded bg-zinc-800 hover:bg-zinc-700 text-zinc-300 text-xs"
                            >
                              Reject
                            </button>
                          </div>
                        ) : (
                          <div className="text-[11px] text-emerald-400 font-mono flex items-center space-x-1">
                            <CheckCircle2 className="w-3.5 h-3.5" />
                            <span>{msg.approvalRequest.approved ? 'Authorized.' : 'Denied.'}</span>
                          </div>
                        )}
                      </div>
                    )}
                  </div>
                  <div className="flex items-center gap-2 opacity-0 group-hover:opacity-100 transition-opacity text-[10px] text-zinc-400 px-1">
                    <button
                      onClick={() => navigator.clipboard?.writeText(msg.content || '')}
                      className="hover:text-zinc-100 px-1.5 py-0.5 rounded hover:bg-zinc-800/70"
                    >
                      Copy
                    </button>
                    {msg.role === 'assistant' && (
                      <>
                        {(((msg.content || '').match(/```/g) || []).length % 2 === 1 || /\[(Stopped|Truncated|Incomplete)\]/i.test(msg.content || '')) && (
                          <button
                            onClick={() => void sendMessage('Continue from where you stopped cleanly.')}
                            className="hover:text-zinc-100 px-1.5 py-0.5 rounded hover:bg-zinc-800/70"
                          >
                            Continue
                          </button>
                        )}
                        {msg.tools && msg.tools.some(t => t.checkpointId) && (
                          <button
                            onClick={() => {
                              if (isStreaming) stopGeneration()
                              const cp = msg.tools?.find(t => t.checkpointId)?.checkpointId
                              if (cp) void rollbackCheckpoint(cp)
                            }}
                            className="hover:text-amber-300 px-1.5 py-0.5 rounded hover:bg-zinc-800/70 flex items-center space-x-1"
                            title="Stop active generation and rollback file changes made in this turn"
                          >
                            <RotateCcw className="w-2.5 h-2.5" />
                            <span>Rollback</span>
                          </button>
                        )}
                      </>
                    )}
                    {msg.role === 'user' && (
                      <>
                        <button
                          onClick={() => setInputPrompt(msg.content || '')}
                          className="hover:text-zinc-100 px-1.5 py-0.5 rounded hover:bg-zinc-800/70"
                        >
                          Edit
                        </button>
                        <button
                          onClick={() => void sendMessage(msg.content || '')}
                          className="hover:text-zinc-100 px-1.5 py-0.5 rounded hover:bg-zinc-800/70"
                        >
                          Resend
                        </button>
                      </>
                    )}
                  </div>
                </div>
              ))}
              </div>

              {isStreaming && (
                <div className="flex items-center justify-between text-xs text-cyan-400 font-mono py-2 px-3 rounded-lg bg-cyan-950/20 border border-cyan-800/30">
                  <div className="flex items-center space-x-2">
                    <Sparkles className="w-3.5 h-3.5 animate-spin" />
                    <span>Thinking &amp; running workspace tools...</span>
                  </div>
                  <button
                    onClick={stopGeneration}
                    className="px-2 py-0.5 rounded bg-red-950/80 hover:bg-red-900 border border-red-800 text-red-300 text-[10px] flex items-center space-x-1"
                  >
                    <Square className="w-2.5 h-2.5 fill-current" />
                    <span>Stop</span>
                  </button>
                </div>
              )}
            </div>

            {showScrollBtn && (
              <button
                onClick={scrollToBottom}
                title="Scroll to bottom"
                className="mx-auto -mt-9 mb-2 z-20 w-8 h-8 rounded-full bg-zinc-800/95 hover:bg-zinc-700 border border-zinc-600 text-zinc-100 shadow-lg flex items-center justify-center text-sm"
              >
                ↓
              </button>
            )}

            {/* Composer + Slash / @File Palettes */}
            <form onSubmit={handleSend} className="p-3 border-t border-[#1f2430] bg-[#0d0f15] relative">
              {showSlashPalette && (
                <div className="absolute left-3 right-3 bottom-full mb-1.5 rounded-xl bg-[#131722] border border-[#2a3347] shadow-2xl p-1.5 z-40 max-h-56 overflow-y-auto">
                  {SLASH_COMMANDS.filter(c => c.cmd.includes(inputPrompt.toLowerCase())).map(c => (
                    <button
                      key={c.cmd}
                      type="button"
                      onClick={() => handleSelectSlash(c.cmd, c.insert)}
                      className="w-full px-3 py-1.5 rounded-lg hover:bg-zinc-800/80 flex items-center justify-between text-xs text-left"
                    >
                      <span className="font-mono text-cyan-300 font-semibold">{c.cmd}</span>
                      <span className="text-[11px] text-zinc-400">{c.desc}</span>
                    </button>
                  ))}
                </div>
              )}

              {showAtPalette && (
                <div className="absolute left-3 right-3 bottom-full mb-1.5 rounded-xl bg-[#131722] border border-[#2a3347] shadow-2xl p-1.5 z-40 max-h-52 overflow-y-auto">
                  {filteredAtFiles.map(item => (
                    <button
                      key={item}
                      type="button"
                      onClick={() => handleSelectAt(item)}
                      className="w-full px-3 py-1.5 rounded-lg hover:bg-zinc-800/80 flex items-center justify-between text-xs font-mono text-zinc-200 text-left"
                    >
                      <span>{item.startsWith('@') ? item : `@${item}`}</span>
                      <span className="text-[10px] text-zinc-500">Inject context</span>
                    </button>
                  ))}
                </div>
              )}

              <div className="flex items-center justify-between mb-2 px-0.5 flex-wrap gap-1">
                <div className="flex items-center space-x-1.5 text-[11px] font-mono">
                  <span className="text-zinc-500 text-[10px] uppercase font-bold tracking-wider">MODE:</span>
                  <div className="inline-flex p-0.5 rounded bg-zinc-950 border border-zinc-800">
                    {[
                      { id: 'unrestricted', label: 'UNRESTRICTED', icon: <Zap className="w-2.5 h-2.5 text-amber-400" />, activeCls: 'bg-amber-500/20 text-amber-300 border border-amber-500/40' },
                      { id: 'autonomous', label: 'AUTONOMOUS', icon: <Layers className="w-2.5 h-2.5 text-purple-400" />, activeCls: 'bg-purple-500/20 text-purple-300 border border-purple-500/40' },
                      { id: 'assisted', label: 'ASSISTED', icon: <Wrench className="w-2.5 h-2.5" />, activeCls: 'bg-cyan-500/20 text-cyan-300 border border-cyan-500/40' },
                      { id: 'chat', label: 'CHAT', icon: <MessageSquare className="w-2.5 h-2.5" />, activeCls: 'bg-emerald-500/20 text-emerald-300 border border-emerald-500/40' }
                    ].map(m => (
                      <button
                        key={m.id}
                        type="button"
                        onClick={() => setConversationMode(m.id as any)}
                        className={`flex items-center space-x-1 px-2 py-0.5 rounded text-[10px] font-medium transition-colors ${
                          conversationMode === m.id ? m.activeCls : 'text-zinc-500 hover:text-zinc-300'
                        }`}
                      >
                        {m.icon}
                        <span>{m.label}</span>
                      </button>
                    ))}
                  </div>
                </div>

                <div className="flex items-center space-x-1 text-[10px] text-zinc-500 font-mono">
                  {messages.length >= 2 && (
                    <button
                      type="button"
                      onClick={() =>
                        void sendMessage(
                          'Summarize and compact the entire chat history so far into a concise structured brief (goals, files, commands, findings, next steps) so we can continue with minimal context.'
                        )
                      }
                      className="px-1.5 py-0.5 rounded bg-zinc-900 hover:bg-zinc-800 border border-zinc-800 text-zinc-300 flex items-center space-x-0.5"
                      title="Compact & summarize entire chat history"
                    >
                      <span>Compact Chat</span>
                    </button>
                  )}
                  <button
                    type="button"
                    onClick={() => setInputPrompt('/')}
                    className="px-1.5 py-0.5 rounded bg-zinc-900 hover:bg-zinc-800 border border-zinc-800 flex items-center space-x-0.5"
                    title="Slash commands"
                  >
                    <Slash className="w-2.5 h-2.5" />
                    <span>Commands</span>
                  </button>
                  <button
                    type="button"
                    onClick={() => setInputPrompt(p => `${p}${p && !p.endsWith(' ') ? ' ' : ''}@`)}
                    className="px-1.5 py-0.5 rounded bg-zinc-900 hover:bg-zinc-800 border border-zinc-800 flex items-center space-x-0.5"
                    title="Mention file"
                  >
                    <AtSign className="w-2.5 h-2.5" />
                    <span>Files</span>
                  </button>
                </div>
              </div>

              <div className="relative rounded-xl bg-[#13151b] border border-[#242a3a] focus-within:border-cyan-500/50 shadow-inner">
                <textarea
                  value={inputPrompt}
                  onChange={e => setInputPrompt(e.target.value)}
                  onKeyDown={e => {
                    if (e.key === 'Enter' && !e.shiftKey) {
                      e.preventDefault()
                      handleSend(e)
                    }
                  }}
                  style={{ fontFamily: resolveFontFamilyCss(typography.fontFamily) }}
                  placeholder={
                    conversationMode === 'chat'
                      ? 'Chat mode: direct conversation (0 tools)...'
                      : 'Ask OMNIFORGE Agent (`/plan`, `/fix`, `/security`, `/vpn`, or `@filename`)...'
                  }
                  rows={2}
                  className="w-full bg-transparent p-2.5 text-xs text-zinc-100 placeholder-zinc-500 resize-none outline-none"
                />

                <div className="flex items-center justify-between px-2.5 py-1.5 border-t border-zinc-800/40 text-xs">
                  <div className="flex items-center space-x-2 text-zinc-500 text-[10px]">
                    <span className="font-mono bg-zinc-800 px-1.5 py-0.5 rounded text-zinc-300">
                      {activeModel.name}
                    </span>
                    <span className="hidden sm:inline">Enter to send • Shift+Enter for newline</span>
                  </div>

                  {isStreaming ? (
                    <button
                      type="button"
                      onClick={stopGeneration}
                      className="px-3 py-1 rounded-lg bg-red-500 hover:bg-red-400 text-black font-semibold text-xs flex items-center space-x-1"
                    >
                      <Square className="w-3 h-3 fill-current" />
                      <span>Stop</span>
                    </button>
                  ) : (
                    <button
                      type="submit"
                      disabled={!inputPrompt.trim()}
                      className="px-3.5 py-1 rounded-lg bg-cyan-500 hover:bg-cyan-400 disabled:opacity-40 disabled:cursor-not-allowed text-black font-semibold text-xs flex items-center space-x-1 transition-all"
                    >
                      <span>Execute</span>
                      <Send className="w-3 h-3" />
                    </button>
                  )}
                </div>
              </div>
            </form>
          </div>
        )}
      </div>
    </main>
  )
}
