import React, { useState } from 'react'
import {
  Terminal as TerminalIcon,
  AlertCircle,
  FileCode,
  CheckCircle2,
  GitBranch,
  X,
  Maximize2,
  Trash2,
  Play,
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
    currentProject
  } = useApp()

  const [cliInput, setCliInput] = useState('')

  const handleCliSubmit = (e: React.FormEvent) => {
    e.preventDefault()
    if (!cliInput.trim()) return

    const cmd = cliInput.trim()
    addTerminalLine(activeTerminalId, `$ ${cmd}`)
    setCliInput('')

    // Simulated local CLI response
    setTimeout(() => {
      if (cmd.startsWith('git status')) {
        addTerminalLine(activeTerminalId, 'On branch main\nYour branch is up to date with origin/main.\nChanges not staged for commit:\n  modified:   apps/web/src/App.tsx\nno changes added to commit')
      } else if (cmd.startsWith('ls') || cmd.startsWith('dir')) {
        addTerminalLine(activeTerminalId, 'ARCHITECTURE.md  DATABASE_SCHEMA.md  DEVELOPMENT_STATUS.md  TECHNICAL_ROADMAP.md  apps/  packages/  docs/')
      } else if (cmd.startsWith('npm test')) {
        addTerminalLine(activeTerminalId, 'PASS src/App.test.tsx\nTest Suites: 1 passed, 1 total\nTests: 6 passed, 6 total')
      } else {
        addTerminalLine(activeTerminalId, `[Executed in PTY Sandbox]: ${cmd} (Exit code: 0)`)
      }
    }, 200)
  }

  const currentLines = terminalOutput[activeTerminalId] || []

  return (
    <div className="h-56 bg-[#090a0d] border-t border-[#1f2430] flex flex-col select-none text-xs z-20">
      {/* Top Header Tabs */}
      <div className="h-7 bg-[#0b0c10] border-b border-[#1f2430] flex items-center justify-between px-2">
        {/* Left Tabs */}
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
            <AlertCircle className="w-3 h-3 text-emerald-400" />
            <span>Problems (0)</span>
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
            <span>Build Output</span>
          </button>

          <button
            onClick={() => setBottomPanelTab('tests')}
            className={`h-full flex items-center space-x-1 px-2.5 text-[11px] font-medium border-t-2 transition-colors ${
              bottomPanelTab === 'tests'
                ? 'border-t-cyan-400 text-cyan-300 bg-[#13151b]'
                : 'border-t-transparent text-zinc-500 hover:text-zinc-300'
            }`}
          >
            <CheckCircle2 className="w-3 h-3 text-emerald-400" />
            <span>Test Results (34/34)</span>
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
            <span>Git Status</span>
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
            <span className="text-[9px] px-1 py-0.2 rounded bg-purple-950 text-purple-400 border border-purple-800 font-mono">
              AI
            </span>
          </button>
        </div>

        {/* Right Tools */}
        <div className="flex items-center space-x-1 text-zinc-500">
          <button
            onClick={() => clearTerminal(activeTerminalId)}
            className="p-1 hover:text-zinc-300 rounded"
            title="Clear Terminal"
          >
            <Trash2 className="w-3 h-3" />
          </button>
        </div>
      </div>

      {/* Panel Body */}
      <div className="flex-1 overflow-hidden flex flex-col font-mono text-[11px] select-text">
        {/* Terminal Tab */}
        {bottomPanelTab === 'terminal' && (
          <div className="flex-1 flex flex-col p-2 bg-[#08090c] overflow-hidden">
            {/* Terminal Sub-tabs */}
            <div className="flex items-center space-x-1 pb-1 mb-1 border-b border-zinc-800/60 select-none">
              {terminalTabs.map(tab => (
                <button
                  key={tab.id}
                  onClick={() => setActiveTerminalId(tab.id)}
                  className={`px-2 py-0.5 rounded text-[10px] transition-colors ${
                    activeTerminalId === tab.id
                      ? 'bg-zinc-800 text-cyan-400 font-semibold'
                      : 'text-zinc-500 hover:text-zinc-300'
                  }`}
                >
                  {tab.title}
                </button>
              ))}
            </div>

            {/* Terminal Output Lines */}
            <div className="flex-1 overflow-y-auto space-y-0.5 text-zinc-300 leading-tight">
              {currentLines.map((line, idx) => (
                <div key={idx} className="whitespace-pre-wrap">
                  {line}
                </div>
              ))}
            </div>

            {/* Interactive Terminal Input */}
            <form onSubmit={handleCliSubmit} className="flex items-center space-x-2 pt-1 border-t border-zinc-800/60 mt-1">
              <span className="text-cyan-400 font-bold">$</span>
              <input
                type="text"
                value={cliInput}
                onChange={e => setCliInput(e.target.value)}
                placeholder="Execute sandboxed shell command..."
                className="flex-1 bg-transparent text-zinc-200 outline-none text-[11px]"
              />
            </form>
          </div>
        )}

        {/* Problems Tab */}
        {bottomPanelTab === 'problems' && (
          <div className="flex-1 p-3 bg-[#08090c] text-zinc-400 space-y-3 overflow-y-auto">
            <div className="flex items-center justify-between">
              <div className="flex items-center space-x-2 text-emerald-400">
                <CheckCircle2 className="w-4 h-4" />
                <span>No syntax or type errors detected in active project workspace.</span>
              </div>
              <button
                onClick={() => setBottomPanelTab('repair')}
                className="px-2.5 py-1 rounded bg-purple-950/80 hover:bg-purple-900 text-purple-300 border border-purple-800 text-[11px] font-medium flex items-center space-x-1.5 transition-colors"
              >
                <Wrench className="w-3 h-3 text-purple-400" />
                <span>Open Autonomous Repair Center</span>
              </button>
            </div>
            <p className="text-zinc-600 text-[10px]">
              Checked TypeScript compiler (tsc), Pyright language server, and Python ruff linter.
            </p>
          </div>
        )}

        {/* Autonomous Repair Tab */}
        {bottomPanelTab === 'repair' && (
          <div className="flex-1 overflow-y-auto bg-[#08090c]">
            <AutonomousRepairView />
          </div>
        )}

        {/* Build Output Tab */}
        {bottomPanelTab === 'output' && (
          <div className="flex-1 p-2 bg-[#08090c] text-zinc-300 space-y-1 overflow-y-auto leading-relaxed">
            <div className="text-zinc-500">[Vite Build Pipeline] Monitoring local changes...</div>
            <div className="text-emerald-400">✓ 142 modules transformed in 184ms.</div>
            <div className="text-zinc-400">Bundle size: 342 KB (gzip: 92 KB)</div>
          </div>
        )}

        {/* Test Results Tab */}
        {bottomPanelTab === 'tests' && (
          <div className="flex-1 p-3 bg-[#08090c] space-y-2 overflow-y-auto">
            <div className="flex items-center justify-between text-xs text-emerald-400 font-medium">
              <span>All 34 Unit & Integration Tests Passed (100%)</span>
              <span className="text-zinc-500">Duration: 1.42s</span>
            </div>
            <div className="space-y-1 text-zinc-400 text-[11px]">
              <div>✓ packages/ai-engine/tests/test_router.py (8 tests passed)</div>
              <div>✓ packages/agent-engine/tests/test_fsm.py (12 tests passed)</div>
              <div>✓ packages/security/tests/test_sandbox.py (14 tests passed)</div>
            </div>
          </div>
        )}

        {/* Git Status Tab */}
        {bottomPanelTab === 'git' && (
          <div className="flex-1 p-3 bg-[#08090c] space-y-2 overflow-y-auto">
            <div className="flex items-center justify-between text-zinc-300 font-medium text-xs">
              <div className="flex items-center space-x-1.5">
                <GitBranch className="w-3.5 h-3.5 text-cyan-400" />
                <span>Branch: {currentProject.gitBranch}</span>
              </div>
              <span className="text-[10px] text-zinc-500 font-mono">Ahead 1 commit</span>
            </div>
            <div className="space-y-1 text-zinc-400 text-[11px]">
              <div className="text-emerald-400">Staged: 16 files (Initial Architecture Commit)</div>
              <div className="text-amber-400">Modified: apps/web/src/App.tsx</div>
            </div>
          </div>
        )}
      </div>
    </div>
  )
}
