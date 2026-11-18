import React, { useState } from 'react'
import {
  X,
  Sparkles,
  Send,
  Terminal,
  ShieldAlert,
  Check,
  ChevronDown,
  ChevronRight,
  Code2,
  FileText,
  FileCheck2,
  Cpu,
  Layers,
  Paperclip,
  CheckCircle2,
  Circle,
  Clock,
  Play,
  MessageSquare,
  Wrench
} from 'lucide-react'
import Editor from '@monaco-editor/react'
import { useApp } from '../../context/AppContext'
import { ChatMessage, ToolInvocation } from '../../types'

export const CenterPanel: React.FC = () => {
  const {
    openFiles,
    activeFile,
    setActiveFile,
    closeFile,
    fileContents,
    updateFileContent,
    messages,
    sendMessage,
    approveTool,
    rejectTool,
    isStreaming,
    activeModel,
    conversationMode,
    setConversationMode
  } = useApp()

  const [inputPrompt, setInputPrompt] = useState('')
  const [activeTab, setActiveTab] = useState<'editor' | 'conversation' | 'split'>('split')
  const [expandedThoughts, setExpandedThoughts] = useState<Record<string, boolean>>({
    'msg_2': true
  })

  const toggleThought = (msgId: string) => {
    setExpandedThoughts(prev => ({
      ...prev,
      [msgId]: !prev[msgId]
    }))
  }

  const handleSend = (e: React.FormEvent) => {
    e.preventDefault()
    if (!inputPrompt.trim() || isStreaming) return
    sendMessage(inputPrompt)
    setInputPrompt('')
  }

  const currentContent = activeFile
    ? fileContents[activeFile.name] || `// ${activeFile.name}\n// File loaded in OMNIFORGE workspace.\n`
    : '// No file currently open in editor.\n// Select a file from the explorer on the left or prompt the AI agent.'

  return (
    <main className="flex-1 flex flex-col h-full bg-[#090a0d] min-w-0 select-text overflow-hidden">
      {/* Editor & View Tabs Bar */}
      <div className="h-8 bg-[#0b0c10] border-b border-[#1f2430] flex items-center justify-between px-2 text-xs select-none">
        {/* Open File Tabs */}
        <div className="flex items-center space-x-0.5 overflow-x-auto no-scrollbar flex-1 h-full">
          {openFiles.map(file => {
            const isActive = activeFile?.id === file.id
            return (
              <div
                key={file.id}
                onClick={() => setActiveFile(file)}
                className={`h-full flex items-center space-x-1.5 px-3 border-r border-[#1f2430] cursor-pointer transition-colors text-[11px] group ${
                  isActive
                    ? 'bg-[#13151b] text-cyan-300 border-t-2 border-t-cyan-400 font-medium'
                    : 'text-zinc-500 hover:text-zinc-300 hover:bg-[#101217]'
                }`}
              >
                <span className="font-mono">{file.name}</span>
                {file.isModified && <span className="w-1.5 h-1.5 rounded-full bg-amber-400" />}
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

        {/* View Mode Switcher (Editor / Split / Conversation) */}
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
            Chat Stream
          </button>
        </div>
      </div>

      {/* Main Workspace Body */}
      <div className="flex-1 flex overflow-hidden">
        {/* Monaco Editor Pane (Visible in 'editor' and 'split' mode) */}
        {(activeTab === 'editor' || activeTab === 'split') && (
          <div className={`h-full flex flex-col ${activeTab === 'split' ? 'w-1/2 border-r border-[#1f2430]' : 'w-full'}`}>
            <div className="flex-1 bg-[#090a0d] relative">
              <Editor
                height="100%"
                theme="vs-dark"
                path={activeFile?.path || 'workspace.ts'}
                defaultLanguage={activeFile?.language || 'markdown'}
                value={currentContent}
                onChange={val => {
                  if (activeFile && val !== undefined) {
                    updateFileContent(activeFile.name, val)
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

        {/* AI Conversation & Instruction Stream (Visible in 'conversation' and 'split' mode) */}
        {(activeTab === 'conversation' || activeTab === 'split') && (
          <div className={`h-full flex flex-col bg-[#0b0c10] ${activeTab === 'split' ? 'w-1/2' : 'w-full'}`}>
            {/* Messages Scroll Area */}
            <div className="flex-1 overflow-y-auto p-4 space-y-4">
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
                          <span>Fast Path (0 tools)</span>
                        </span>
                      )}
                    </div>
                    <span className="text-[10px]">{msg.timestamp}</span>
                  </div>

                  {/* Message Body Card */}
                  <div
                    className={`p-3 rounded-lg border text-xs leading-relaxed ${
                      msg.role === 'user'
                        ? 'bg-[#13151b] border-[#222735] text-zinc-200'
                        : 'bg-[#0f1117] border-[#1d222e] text-zinc-200 shadow-panel'
                    }`}
                  >
                    {/* Collapsible Agent Reasoning / Thought */}
                    {msg.thought && (
                      <div className="mb-3 rounded bg-zinc-950/80 border border-zinc-800/80 overflow-hidden">
                        <button
                          onClick={() => toggleThought(msg.id)}
                          className="w-full px-2.5 py-1.5 flex items-center justify-between text-[10px] font-mono text-zinc-400 hover:text-zinc-200 bg-zinc-900/50"
                        >
                          <div className="flex items-center space-x-1.5">
                            <Cpu className="w-3 h-3 text-cyan-400" />
                            <span>AGENT REASONING & CONTEXT EVALUATION</span>
                          </div>
                          {expandedThoughts[msg.id] ? (
                            <ChevronDown className="w-3 h-3" />
                          ) : (
                            <ChevronRight className="w-3 h-3" />
                          )}
                        </button>
                        {expandedThoughts[msg.id] && (
                          <div className="p-2.5 text-[11px] font-mono text-zinc-400 border-t border-zinc-800/60 leading-relaxed bg-[#08090c]">
                            {msg.thought}
                          </div>
                        )}
                      </div>
                    )}

                    {/* Implementation Plan Checklist */}
                    {msg.planSteps && msg.planSteps.length > 0 && (
                      <div className="mb-3 p-2.5 rounded bg-zinc-900/50 border border-zinc-800/60 space-y-1.5">
                        <div className="text-[10px] font-mono uppercase text-zinc-400 font-semibold tracking-wider flex items-center space-x-1.5">
                          <Layers className="w-3 h-3 text-cyan-400" />
                          <span>Implementation Plan ({msg.planSteps.filter(s => s.status === 'completed').length}/{msg.planSteps.length})</span>
                        </div>
                        <div className="space-y-1 mt-1">
                          {msg.planSteps.map(step => (
                            <div key={step.id} className="flex items-start space-x-2 text-[11px]">
                              {step.status === 'completed' && (
                                <CheckCircle2 className="w-3.5 h-3.5 text-emerald-400 mt-0.5" />
                              )}
                              {step.status === 'in_progress' && (
                                <Circle className="w-3.5 h-3.5 text-cyan-400 animate-pulse mt-0.5" />
                              )}
                              {step.status === 'pending' && (
                                <Circle className="w-3.5 h-3.5 text-zinc-600 mt-0.5" />
                              )}
                              <div>
                                <span className={step.status === 'completed' ? 'text-zinc-400 line-through' : 'text-zinc-200'}>
                                  {step.title}
                                </span>
                                {step.details && (
                                  <p className="text-[10px] text-zinc-500 font-mono mt-0.5">{step.details}</p>
                                )}
                              </div>
                            </div>
                          ))}
                        </div>
                      </div>
                    )}

                    {/* Text Content */}
                    <div className="whitespace-pre-wrap">{msg.content}</div>

                    {/* Tool Invocations Display */}
                    {msg.tools && msg.tools.length > 0 && (
                      <div className="mt-3 space-y-2">
                        {msg.tools.map(tool => (
                          <div
                            key={tool.id}
                            className="p-2 rounded bg-zinc-950 border border-zinc-800 text-[11px] font-mono space-y-1"
                          >
                            <div className="flex items-center justify-between text-zinc-300">
                              <div className="flex items-center space-x-1.5">
                                <Terminal className="w-3 h-3 text-cyan-400" />
                                <span className="font-semibold text-cyan-300">{tool.name}</span>
                                <span className="text-zinc-500">
                                  ({JSON.stringify(tool.arguments)})
                                </span>
                              </div>
                              <span className="text-[9px] px-1 py-0.2 rounded bg-emerald-950 text-emerald-400 uppercase">
                                {tool.status}
                              </span>
                            </div>
                            {tool.output && (
                              <div className="p-1.5 bg-black/60 rounded text-[10px] text-zinc-400 overflow-x-auto">
                                {tool.output}
                              </div>
                            )}
                          </div>
                        ))}
                      </div>
                    )}

                    {/* Interactive Approval Request Card */}
                    {msg.approvalRequest && (
                      <div className="mt-3 p-3 rounded bg-amber-950/20 border border-amber-800/50 space-y-2">
                        <div className="flex items-center space-x-2 text-amber-400 font-medium text-xs">
                          <ShieldAlert className="w-4 h-4" />
                          <span>Action Approval Required ({msg.approvalRequest.risk.toUpperCase()} Risk)</span>
                        </div>
                        <p className="text-zinc-300 text-xs">{msg.approvalRequest.details}</p>
                        <div className="p-1.5 rounded bg-black/80 font-mono text-[11px] text-amber-300">
                          {msg.approvalRequest.action}: {msg.approvalRequest.target}
                        </div>

                        {msg.approvalRequest.approved === undefined ? (
                          <div className="flex items-center space-x-2 pt-1">
                            <button
                              onClick={() => approveTool(msg.id, 't_approval')}
                              className="px-3 py-1 rounded bg-emerald-500 hover:bg-emerald-400 text-black font-semibold text-xs transition-colors flex items-center space-x-1"
                            >
                              <Check className="w-3.5 h-3.5" />
                              <span>Authorize & Run</span>
                            </button>
                            <button
                              onClick={() => rejectTool(msg.id, 't_approval')}
                              className="px-3 py-1 rounded bg-zinc-800 hover:bg-zinc-700 text-zinc-300 text-xs transition-colors"
                            >
                              Reject Action
                            </button>
                          </div>
                        ) : msg.approvalRequest.approved ? (
                          <div className="text-[11px] text-emerald-400 font-mono flex items-center space-x-1">
                            <CheckCircle2 className="w-3.5 h-3.5" />
                            <span>Authorized and dispatched to execution engine.</span>
                          </div>
                        ) : (
                          <div className="text-[11px] text-crimson-400 font-mono flex items-center space-x-1">
                            <X className="w-3.5 h-3.5" />
                            <span>Action denied by developer policy.</span>
                          </div>
                        )}
                      </div>
                    )}
                  </div>
                </div>
              ))}

              {isStreaming && (
                <div className="flex items-center space-x-2 text-xs text-cyan-400 font-mono py-2">
                  <Sparkles className="w-3.5 h-3.5 animate-spin" />
                  <span>Agent is synthesizing response and checking codebase...</span>
                </div>
              )}
            </div>

            {/* Prompt Input Form */}
            <form onSubmit={handleSend} className="p-3 border-t border-[#1f2430] bg-[#0d0f15]">
              {/* Execution Mode Switcher Controls */}
              <div className="flex items-center justify-between mb-2 px-0.5">
                <div className="flex items-center space-x-1.5 text-[11px] font-mono">
                  <span className="text-zinc-500 text-[10px] uppercase font-bold tracking-wider">MODE:</span>
                  <div className="inline-flex p-0.5 rounded bg-zinc-950 border border-zinc-800">
                    <button
                      type="button"
                      onClick={() => setConversationMode('chat')}
                      className={`flex items-center space-x-1 px-2.5 py-0.5 rounded text-[10px] font-medium transition-colors ${
                        conversationMode === 'chat'
                          ? 'bg-emerald-500/20 text-emerald-300 border border-emerald-500/40 shadow-sm'
                          : 'text-zinc-500 hover:text-zinc-300'
                      }`}
                      title="Chat Mode: Direct conversational responses only. Strictly 0 autonomous tools."
                    >
                      <MessageSquare className="w-2.5 h-2.5" />
                      <span>CHAT (0 tools)</span>
                    </button>

                    <button
                      type="button"
                      onClick={() => setConversationMode('assisted')}
                      className={`flex items-center space-x-1 px-2.5 py-0.5 rounded text-[10px] font-medium transition-colors ${
                        conversationMode === 'assisted'
                          ? 'bg-cyan-500/20 text-cyan-300 border border-cyan-500/40 shadow-sm'
                          : 'text-zinc-500 hover:text-zinc-300'
                      }`}
                      title="Assisted Mode: Inspects workspace context and uses targeted tools when requested."
                    >
                      <Wrench className="w-2.5 h-2.5" />
                      <span>ASSISTED (Targeted)</span>
                    </button>

                    <button
                      type="button"
                      onClick={() => setConversationMode('autonomous')}
                      className={`flex items-center space-x-1 px-2.5 py-0.5 rounded text-[10px] font-medium transition-colors ${
                        conversationMode === 'autonomous'
                          ? 'bg-purple-500/20 text-purple-300 border border-purple-500/40 shadow-sm'
                          : 'text-zinc-500 hover:text-zinc-300'
                      }`}
                      title="Autonomous Mode: Full 9-stage engineering pipeline plans, edits, and verifies multi-step tasks."
                    >
                      <Sparkles className="w-2.5 h-2.5 text-purple-400" />
                      <span>AUTONOMOUS (Full Loop)</span>
                    </button>
                  </div>
                </div>

                <div className="text-[10px] text-zinc-500 font-mono hidden sm:block">
                  {conversationMode === 'chat' && <span className="text-emerald-400/80">Dialogue only • 0 tools</span>}
                  {conversationMode === 'assisted' && <span className="text-cyan-400/80">Targeted tools on intent match</span>}
                  {conversationMode === 'autonomous' && <span className="text-purple-400/80">Full 9-stage engineering loop</span>}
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
                      ? "Chat mode active: Ask technical or general questions (0 autonomous tools executed)..."
                      : conversationMode === 'assisted'
                      ? "Assisted mode: Ask questions, analyze code, or run targeted commands..."
                      : "Direct autonomous agent (e.g. 'Build a React application', 'Refactor authentication')..."
                  }
                  rows={2}
                  className="w-full bg-transparent p-2.5 text-xs text-zinc-200 placeholder-zinc-500 resize-none outline-none font-sans"
                />

                {/* Bottom Input Controls */}
                <div className="flex items-center justify-between px-2.5 py-1.5 border-t border-zinc-800/40 text-xs">
                  <div className="flex items-center space-x-2 text-zinc-500 text-[10px]">
                    <span className="font-mono bg-zinc-800 px-1.5 py-0.5 rounded text-zinc-400">
                      Model: {activeModel.name}
                    </span>
                    <span>Press Enter to send, Shift+Enter for newline</span>
                  </div>

                  <button
                    type="submit"
                    disabled={!inputPrompt.trim() || isStreaming}
                    className="px-3 py-1 rounded bg-cyan-500 hover:bg-cyan-400 disabled:opacity-40 disabled:cursor-not-allowed text-black font-semibold text-xs flex items-center space-x-1 transition-all shadow-glow-cyan"
                  >
                    <span>Execute</span>
                    <Send className="w-3 h-3" />
                  </button>
                </div>
              </div>
            </form>
          </div>
        )}
      </div>
    </main>
  )
}
