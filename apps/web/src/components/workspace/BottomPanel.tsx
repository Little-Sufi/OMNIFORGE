import React, { useState } from 'react'
import {
  AlertCircle,
  CheckCircle2,
  FileCode,
  GitBranch,
  Play,
  Terminal as TerminalIcon,
  Trash2,
  Wrench
} from 'lucide-react'
import { useApp } from '../../context/AppContext'
import { AutonomousRepairView } from '../views/AutonomousRepairView'

export const BottomPanel: React.FC = () => {
  const {
    bottomPanelTab,
    setBottomPanelTab,
    terminalTabs,
    activeTerminalId,
    setActiveTerminalId,
    terminalOutput,
    addTerminalLine,
    clearTerminal,
    runTerminalCommand,
    currentProject,
    gitStatus,
    gitDiff,
    sidecarOnline
  } = useApp()

  const [cliInput, setCliInput] = useState('')
  const [isRunningCmd, setIsRunningCmd] = useState(false)

  const handleCliSubmit = async (e: React.FormEvent) => {
    e.preventDefault()
    if (!cliInput.trim() || isRunningCmd) return

    const cmd = cliInput.trim()
    addTerminalLine(activeTerminalId, `$ ${cmd}`)
    setCliInput('')
    setIsRunningCmd(true)
    await runTerminalCommand(cmd, currentProject.rootPath, activeTerminalId)
    setIsRunningCmd(false)
  }

  const handleQuickRunTests = async () => {
    setBottomPanelTab('terminal')
    addTerminalLine(activeTerminalId, `$ pytest -q`)
    setIsRunningCmd(true)
    await runTerminalCommand('pytest -q', currentProject.rootPath, activeTerminalId)
    setIsRunningCmd(false)
  }

  const currentLines = terminalOutput[activeTerminalId] || []
  const changedLines = gitStatus
    .split('\n')
    .map(l => l.trim())
    .filter(Boolean)

  return (
    <div className="h-56 bg-[#090a0d] border-t border-[#1f2430] flex flex-col select-none text-xs z-20">
      {/* Top Header Tabs */}
      <div className="h-7 bg-[#0b0c10] border-b border-[#1f2430] flex items-center justify-between px-2">
        <div className="flex items-center space-x-1 h-full">
          <button
            onClick={() => setBottomPanelTab('terminal')}
            className={`h-full flex items-center space-x-1 px-2.5 text-[11px] font-medium border-t-2 transition-colors ${
              bottomPanelTab === 'terminal'
                ? 'border-t-cyan-400 text-cyan-300 bg-[#13151b]'
                : 'border-t-transparent text-zinc-500 hover:text-zinc-300'
            }`}
          >
            <TerminalIcon className="w-3 h-3" />
            <span>Terminal</span>
          </button>

          <button
            onClick={() => setBottomPanelTab('problems')}
            className={`h-full flex items-center space-x-1 px-2.5 text-[11px] font-medium border-t-2 transition-colors ${
              bottomPanelTab === 'problems'
                ? 'border-t-cyan-400 text-cyan-300 bg-[#13151b]'
                : 'border-t-transparent text-zinc-500 hover:text-zinc-300'
            }`}
          >
            <AlertCircle className={`w-3 h-3 ${sidecarOnline ? 'text-emerald-400' : 'text-amber-400'}`} />
            <span>Diagnostics</span>
          </button>

          <button
            onClick={() => setBottomPanelTab('output')}
            className={`h-full flex items-center space-x-1 px-2.5 text-[11px] font-medium border-t-2 transition-colors ${
              bottomPanelTab === 'output'
                ? 'border-t-cyan-400 text-cyan-300 bg-[#13151b]'
                : 'border-t-transparent text-zinc-500 hover:text-zinc-300'
            }`}
          >
            <FileCode className="w-3 h-3" />
            <span>Agent Log</span>
          </button>

          <button
            onClick={() => setBottomPanelTab('tests')}
            className={`h-full flex items-center space-x-1 px-2.5 text-[11px] font-medium border-t-2 transition-colors ${
              bottomPanelTab === 'tests'
                ? 'border-t-cyan-400 text-cyan-300 bg-[#13151b]'
                : 'border-t-transparent text-zinc-500 hover:text-zinc-300'
            }`}
          >
            <CheckCircle2 className="w-3 h-3 text-cyan-400" />
            <span>Test Runner</span>
          </button>

          <button
            onClick={() => setBottomPanelTab('git')}
            className={`h-full flex items-center space-x-1 px-2.5 text-[11px] font-medium border-t-2 transition-colors ${
              bottomPanelTab === 'git'
                ? 'border-t-cyan-400 text-cyan-300 bg-[#13151b]'
                : 'border-t-transparent text-zinc-500 hover:text-zinc-300'
            }`}
          >
            <GitBranch className="w-3 h-3 text-cyan-400" />
            <span>Git ({changedLines.length})</span>
          </button>

          <button
            onClick={() => setBottomPanelTab('repair')}
            className={`h-full flex items-center space-x-1 px-2.5 text-[11px] font-medium border-t-2 transition-colors ${
              bottomPanelTab === 'repair'
                ? 'border-t-purple-400 text-purple-300 bg-[#13151b]'
                : 'border-t-transparent text-zinc-500 hover:text-zinc-300'
            }`}
          >
            <Wrench className="w-3 h-3 text-purple-400" />
            <span>Autonomous Repair</span>
          </button>
        </div>

        <div className="flex items-center space-x-1 text-zinc-500">
          <button
            onClick={() => clearTerminal(activeTerminalId)}
            className="p-1 hover:text-zinc-300 rounded"
            title="Clear Active Terminal"
          >
            <Trash2 className="w-3 h-3" />
          </button>
        </div>
      </div>

      {/* Panel Body */}
      <div className="flex-1 overflow-hidden flex flex-col font-mono text-[11px] select-text">
        {bottomPanelTab === 'terminal' && (
          <div className="flex-1 flex flex-col p-2 bg-[#08090c] overflow-hidden">
            <div className="flex items-center justify-between pb-1 mb-1 border-b border-zinc-800/60 select-none">
              <div className="flex items-center space-x-1">
                {terminalTabs.map(tab => (
                  <button
                    key={tab.id}
                    onClick={() => setActiveTerminalId(tab.id)}
                    className={`px-2 py-0.5 rounded text-[10px] transition-colors ${
                      activeTerminalId === tab.id ? 'bg-zinc-800 text-cyan-400 font-semibold' : 'text-zinc-500 hover:text-zinc-300'
                    }`}
                  >
                    {tab.title}
                  </button>
                ))}
              </div>
              <span className="text-[10px] text-zinc-500 truncate max-w-xs">{currentProject.rootPath}</span>
            </div>

            <div className="flex-1 overflow-y-auto space-y-0.5 text-zinc-300 leading-tight">
              {currentLines.map((line, idx) => (
                <div key={idx} className="whitespace-pre-wrap">
                  {line}
                </div>
              ))}
            </div>

            <form onSubmit={handleCliSubmit} className="flex items-center space-x-2 pt-1 border-t border-zinc-800/60 mt-1">
              <span className="text-cyan-400 font-bold">$</span>
              <input
                type="text"
                value={cliInput}
                onChange={e => setCliInput(e.target.value)}
                placeholder={isRunningCmd ? 'Executing command...' : 'Run live shell command in active workspace...'}
                disabled={isRunningCmd}
                className="flex-1 bg-transparent text-zinc-200 outline-none text-[11px]"
              />
            </form>
          </div>
        )}

        {bottomPanelTab === 'problems' && (
          <div className="flex-1 p-3 bg-[#08090c] text-zinc-400 space-y-2 overflow-y-auto">
            <div className="flex items-center justify-between">
              <div className="flex items-center space-x-2 text-zinc-200">
                <CheckCircle2 className={`w-4 h-4 ${sidecarOnline ? 'text-emerald-400' : 'text-amber-400'}`} />
                <span>
                  {sidecarOnline
                    ? 'Sidecar workspace runtime is connected. Run `tsc --noEmit` or `pytest` to inspect live build/type diagnostics.'
                    : 'Sidecar runtime is currently offline.'}
                </span>
              </div>
              <button
                onClick={() => setBottomPanelTab('repair')}
                className="px-2.5 py-1 rounded bg-purple-950/80 hover:bg-purple-900 text-purple-300 border border-purple-800 text-[11px] font-medium flex items-center space-x-1.5"
              >
                <Wrench className="w-3 h-3 text-purple-400" />
                <span>Autonomous Repair</span>
              </button>
            </div>
          </div>
        )}

        {bottomPanelTab === 'repair' && (
          <div className="flex-1 overflow-y-auto bg-[#08090c]">
            <AutonomousRepairView />
          </div>
        )}

        {bottomPanelTab === 'output' && (
          <div className="flex-1 p-2 bg-[#08090c] text-zinc-300 space-y-1 overflow-y-auto leading-relaxed">
            {(terminalOutput['term_build'] || []).map((line, i) => (
              <div key={i} className="whitespace-pre-wrap text-[11px] text-zinc-300">
                {line}
              </div>
            ))}
          </div>
        )}

        {bottomPanelTab === 'tests' && (
          <div className="flex-1 p-3 bg-[#08090c] space-y-3 overflow-y-auto">
            <div className="flex items-center justify-between">
              <span className="text-zinc-300 font-sans text-xs">
                Execute workspace test suites directly via OMNIFORGE host shell.
              </span>
              <button
                onClick={() => void handleQuickRunTests()}
                disabled={isRunningCmd}
                className="px-2.5 py-1 rounded bg-cyan-500 hover:bg-cyan-400 text-black font-semibold text-[11px] flex items-center space-x-1"
              >
                <Play className="w-3 h-3" />
                <span>Run pytest -q</span>
              </button>
            </div>
            <p className="text-zinc-500 text-[10px]">
              Output streams live into the Workspace Terminal tab with exact exit codes.
            </p>
          </div>
        )}

        {bottomPanelTab === 'git' && (
          <div className="flex-1 p-3 bg-[#08090c] space-y-2 overflow-y-auto">
            <div className="flex items-center justify-between text-zinc-300 font-medium text-xs">
              <div className="flex items-center space-x-1.5">
                <GitBranch className="w-3.5 h-3.5 text-cyan-400" />
                <span>Branch: {currentProject.gitBranch}</span>
              </div>
              <span className="text-[10px] text-zinc-500 font-mono">{changedLines.length} modified paths</span>
            </div>
            {changedLines.length === 0 ? (
              <div className="text-zinc-500 text-[11px]">Working tree clean or not a git repository.</div>
            ) : (
              <div className="space-y-1 text-zinc-300 text-[11px]">
                {changedLines.map((line, i) => (
                  <div key={i}>{line}</div>
                ))}
              </div>
            )}
            {gitDiff && (
              <pre className="p-2 rounded bg-black/70 border border-zinc-800 text-[10px] text-zinc-400 overflow-x-auto">
                {gitDiff.slice(0, 3000)}
              </pre>
            )}
          </div>
        )}
      </div>
    </div>
  )
}
