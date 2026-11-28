import React, { useEffect, useState } from 'react'
import {
  Check,
  CheckCircle2,
  ChevronDown,
  ChevronRight,
  Cpu,
  Layers,
  MessageSquare,
  RotateCcw,
  Save,
  Send,
  ShieldAlert,
  Sparkles,
  Square,
  Terminal,
  Trash2,
  Wrench,
  X,
  Zap
} from 'lucide-react'
import Editor from '@monaco-editor/react'
import { useApp } from '../../context/AppContext'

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
    messages,
    sendMessage,
    stopGeneration,
    clearMessages,
    approveTool,
    rejectTool,
    isStreaming,
    activeModel,
    conversationMode,
    setConversationMode
  } = useApp()

  const [inputPrompt, setInputPrompt] = useState('')
  const [activeTab, setActiveTab] = useState<'editor' | 'conversation' | 'split'>('split')
  const [expandedThoughts, setExpandedThoughts] = useState<Record<string, boolean>>({})
  const [saveNotice, setSaveNotice] = useState<string | null>(null)

  const toggleThought = (msgId: string) => {
    setExpandedThoughts(prev => ({
      ...prev,
      [msgId]: !prev[msgId]
    }))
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
    if (!inputPrompt.trim() || isStreaming) return
    void sendMessage(inputPrompt)
    setInputPrompt('')
  }

  const currentContent = activeFile
    ? fileContents[activeFile.path] ?? ''
    : '// No file open.\n// Select a file from Explorer or ask the OMNIFORGE agent to inspect or generate code.'

  return (
    <main className="flex-1 flex flex-col h-full bg-[#090a0d] min-w-0 select-text overflow-hidden">
      {/* Editor & View Tabs Bar */}
      <div className="h-8 bg-[#0b0c10] border-b border-[#1f2430] flex items-center justify-between px-2 text-xs select-none">
        {/* Open File Tabs */}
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

        {/* Save button & Layout Mode Switcher */}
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
        {/* Monaco Editor Pane */}
        {(activeTab === 'editor' || activeTab === 'split') && (
          <div className={`h-full flex flex-col ${activeTab === 'split' ? 'w-1/2 border-r border-[#1f2430]' : 'w-full'}`}>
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

        {/* AI Conversation & Agent Stream */}
        {(activeTab === 'conversation' || activeTab === 'split') && (
          <div className={`h-full flex flex-col bg-[#0b0c10] ${activeTab === 'split' ? 'w-1/2' : 'w-full'}`}>
            {/* Stream Header */}
            {messages.length > 0 && (
              <div className="px-3 py-1.5 border-b border-zinc-800/70 flex items-center justify-between text-[10px] text-zinc-500 font-mono">
                <span>
                  Session: {messages.length} turns • Mode: {conversationMode.toUpperCase()}
                </span>
                <button
                  onClick={clearMessages}
                  className="flex items-center space-x-1 hover:text-zinc-300"
                  title="Clear Conversation"
                >
                  <Trash2 className="w-3 h-3" />
                  <span>Clear</span>
                </button>
              </div>
            )}

            {/* Messages Scroll Area */}
            <div className="flex-1 overflow-y-auto p-4 space-y-4">
              {messages.length === 0 && (
                <div className="h-full flex flex-col items-center justify-center text-center px-6 space-y-4">
                  <img
                    src="/omniforge-logo.svg"
                    alt="OMNIFORGE Studio"
                    className="w-12 h-12 rounded-xl shadow-glow-cyan"
                  />
                  <div className="space-y-1 max-w-md">
                    <h3 className="text-sm font-semibold text-zinc-200">
                      OMNIFORGE Native Coding Agent
                    </h3>
                    <p className="text-xs text-zinc-400 leading-relaxed">
                      Running in <span className="text-amber-300 font-mono">{conversationMode.toUpperCase()}</span> mode with{' '}
                      <span className="text-cyan-300 font-mono">{activeModel.name}</span>. Every edit creates an instant rollback checkpoint with live diff inspection.
                    </p>
                  </div>
                  <div className="flex flex-wrap gap-2 justify-center max-w-lg">
                    {[
                      'Inspect this workspace structure and summarize key modules',
                      'Run the backend pytest suite and diagnose any failures',
                      'Review uncommitted git changes cleanly'
                    ].map(prompt => (
                      <button
                        key={prompt}
                        onClick={() => void sendMessage(prompt)}
                        className="px-2.5 py-1.5 rounded bg-zinc-900/80 hover:bg-zinc-800 border border-zinc-800 text-[11px] text-zinc-300 text-left transition-colors"
                      >
                        {prompt}
                      </button>
                    ))}
                  </div>
                </div>
              )}

              {messages.map(msg => (
                <div key={msg.id} className="space-y-2">
                  {/* Role Header */}
                  <div className="flex items-center justify-between text-[11px] text-zinc-500">
                    <div className="flex items-center space-x-2 font-mono">
                      {msg.role === 'user' ? (
                        <span className="font-semibold text-zinc-300">DEVELOPER</span>
                      ) : (
                        <div className="flex items-center space-x-1 text-cyan-400">
                          <Sparkles className="w-3 h-3" />
                          <span className="font-semibold">{msg.modelId || activeModel.name}</span>
                        </div>
                      )}
                      {msg.intent && (
                        <span className="text-[9px] px-1.5 py-0.5 rounded bg-zinc-800/90 text-zinc-300 border border-zinc-700/60 font-sans font-medium uppercase tracking-wider">
                          {msg.intent.replace(/_/g, ' ')}
                        </span>
                      )}
                      {msg.isFastPath && (
                        <span className="text-[9px] px-1.5 py-0.5 rounded bg-emerald-950/80 text-emerald-300 border border-emerald-800/50 font-sans font-medium flex items-center space-x-1">
                          <span className="w-1.5 h-1.5 rounded-full bg-emerald-400 inline-block"></span>
                          <span>Fast Path</span>
                        </span>
                      )}
                    </div>
                    <div className="flex items-center space-x-2">
                      {msg.role === 'user' && (
                        <>
                          <button
                            onClick={() => void navigator.clipboard.writeText(msg.content)}
                            className="px-1.5 py-0.5 rounded bg-zinc-800 hover:bg-zinc-700 text-zinc-300 text-[10px]"
                            title="Copy prompt"
                          >
                            Copy
                          </button>
                          <button
                            onClick={() => setInput(msg.content)}
                            className="px-1.5 py-0.5 rounded bg-zinc-800 hover:bg-zinc-700 text-cyan-300 text-[10px]"
                            title="Load prompt into editor to edit & resend"
                          >
                            Edit
                          </button>
                        </>
                      )}
                      <span className="text-[10px]">{msg.timestamp}</span>
                    </div>
                  </div>

                  {/* Message Body */}
                  <div
                    className={`p-3 rounded-lg border text-xs leading-relaxed ${
                      msg.role === 'user'
                        ? 'bg-[#13151b] border-[#222735] text-zinc-200'
                        : 'bg-[#0f1117] border-[#1d222e] text-zinc-200 shadow-panel'
                    }`}
                  >
                    {msg.thought && (
                      <div className="mb-3 rounded bg-zinc-950/80 border border-zinc-800/80 overflow-hidden">
                        <button
                          onClick={() => toggleThought(msg.id)}
                          className="w-full px-2.5 py-1.5 flex items-center justify-between text-[10px] font-mono text-zinc-400 hover:text-zinc-200 bg-zinc-900/50"
                        >
                          <div className="flex items-center space-x-1.5">
                            <Cpu className="w-3 h-3 text-cyan-400" />
                            <span>REASONING TRACE</span>
                          </div>
                          {expandedThoughts[msg.id] ? <ChevronDown className="w-3 h-3" /> : <ChevronRight className="w-3 h-3" />}
                        </button>
                        {expandedThoughts[msg.id] && (
                          <div className="p-2.5 text-[11px] font-mono text-zinc-400 border-t border-zinc-800/60 leading-relaxed bg-[#08090c] whitespace-pre-wrap">
                            {msg.thought}
                          </div>
                        )}
                      </div>
                    )}

                    {/* Main Text */}
                    <div className="whitespace-pre-wrap">{msg.content}</div>

                    {/* Tool Invocations with Live Diffs & Checkpoints */}
                    {msg.tools && msg.tools.length > 0 && (
                      <div className="mt-3 space-y-2">
                        {msg.tools.map(tool => (
                          <div
                            key={tool.id}
                            className="p-2 rounded bg-zinc-950 border border-zinc-800 text-[11px] font-mono space-y-1.5"
                          >
                            <div className="flex items-center justify-between text-zinc-300">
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
                                    onClick={() => void rollbackCheckpoint(tool.checkpointId!)}
                                    className="px-1.5 py-0.5 rounded bg-zinc-800 hover:bg-amber-950/70 text-amber-300 border border-zinc-700 text-[9px] flex items-center space-x-1"
                                    title={`Restore snapshot ${tool.checkpointId}`}
                                  >
                                    <RotateCcw className="w-2.5 h-2.5" />
                                    <span>Undo</span>
                                  </button>
                                )}
                                <span
                                  className={`text-[9px] px-1 py-0.2 rounded uppercase ${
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

                            {tool.diffText && (
                              <pre className="p-2 bg-[#07080b] border border-zinc-800/80 rounded text-[10px] overflow-x-auto leading-snug">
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
                              <pre className="p-1.5 bg-black/60 rounded text-[10px] text-zinc-400 overflow-x-auto whitespace-pre-wrap">
                                {tool.output}
                              </pre>
                            )}
                          </div>
                        ))}
                      </div>
                    )}

                    {/* Approval Card if supervised */}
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
                </div>
              ))}

              {isStreaming && (
                <div className="flex items-center justify-between text-xs text-cyan-400 font-mono py-2 px-2 rounded bg-cyan-950/20 border border-cyan-800/30">
                  <div className="flex items-center space-x-2">
                    <Sparkles className="w-3.5 h-3.5 animate-spin" />
                    <span>Executing agentic step on workspace...</span>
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

            {/* Prompt Input Form */}
            <form onSubmit={handleSend} className="p-3 border-t border-[#1f2430] bg-[#0d0f15]">
              <div className="flex items-center justify-between mb-2 px-0.5 flex-wrap gap-1">
                <div className="flex items-center space-x-1.5 text-[11px] font-mono">
                  <span className="text-zinc-500 text-[10px] uppercase font-bold tracking-wider">MODE:</span>
                  <div className="inline-flex p-0.5 rounded bg-zinc-950 border border-zinc-800">
                    <button
                      type="button"
                      onClick={() => setConversationMode('unrestricted')}
                      className={`flex items-center space-x-1 px-2 py-0.5 rounded text-[10px] font-medium transition-colors ${
                        conversationMode === 'unrestricted'
                          ? 'bg-amber-500/20 text-amber-300 border border-amber-500/40'
                          : 'text-zinc-500 hover:text-zinc-300'
                      }`}
                    >
                      <Zap className="w-2.5 h-2.5 text-amber-400" />
                      <span>UNRESTRICTED</span>
                    </button>

                    <button
                      type="button"
                      onClick={() => setConversationMode('autonomous')}
                      className={`flex items-center space-x-1 px-2 py-0.5 rounded text-[10px] font-medium transition-colors ${
                        conversationMode === 'autonomous'
                          ? 'bg-purple-500/20 text-purple-300 border border-purple-500/40'
                          : 'text-zinc-500 hover:text-zinc-300'
                      }`}
                    >
                      <Layers className="w-2.5 h-2.5 text-purple-400" />
                      <span>AUTONOMOUS</span>
                    </button>

                    <button
                      type="button"
                      onClick={() => setConversationMode('assisted')}
                      className={`flex items-center space-x-1 px-2 py-0.5 rounded text-[10px] font-medium transition-colors ${
                        conversationMode === 'assisted'
                          ? 'bg-cyan-500/20 text-cyan-300 border border-cyan-500/40'
                          : 'text-zinc-500 hover:text-zinc-300'
                      }`}
                    >
                      <Wrench className="w-2.5 h-2.5" />
                      <span>ASSISTED</span>
                    </button>

                    <button
                      type="button"
                      onClick={() => setConversationMode('chat')}
                      className={`flex items-center space-x-1 px-2 py-0.5 rounded text-[10px] font-medium transition-colors ${
                        conversationMode === 'chat'
                          ? 'bg-emerald-500/20 text-emerald-300 border border-emerald-500/40'
                          : 'text-zinc-500 hover:text-zinc-300'
                      }`}
                    >
                      <MessageSquare className="w-2.5 h-2.5" />
                      <span>CHAT</span>
                    </button>
                  </div>
                </div>
              </div>

              <div className="relative rounded-lg bg-[#13151b] border border-[#222735] focus-within:border-cyan-500/50 shadow-inner">
                <textarea
                  value={inputPrompt}
                  onChange={e => setInputPrompt(e.target.value)}
                  onKeyDown={e => {
                    if (e.key === 'Enter' && !e.shiftKey) {
                      e.preventDefault()
                      handleSend(e)
                    }
                  }}
                  placeholder={
                    conversationMode === 'chat'
                      ? 'Chat mode: ask direct questions (0 tools)...'
                      : 'Ask OMNIFORGE Agent to read, code, refactor, run tests, or fix bugs...'
                  }
                  rows={2}
                  className="w-full bg-transparent p-2.5 text-xs text-zinc-200 placeholder-zinc-500 resize-none outline-none font-sans"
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
                      className="px-3 py-1 rounded bg-red-500 hover:bg-red-400 text-black font-semibold text-xs flex items-center space-x-1"
                    >
                      <Square className="w-3 h-3 fill-current" />
                      <span>Stop</span>
                    </button>
                  ) : (
                    <button
                      type="submit"
                      disabled={!inputPrompt.trim()}
                      className="px-3 py-1 rounded bg-cyan-500 hover:bg-cyan-400 disabled:opacity-40 disabled:cursor-not-allowed text-black font-semibold text-xs flex items-center space-x-1 transition-all"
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
