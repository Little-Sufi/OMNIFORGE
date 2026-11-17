import React, { useState } from 'react'
import { Terminal as TerminalIcon, Plus, X, Maximize2, Trash2, Wrench } from 'lucide-react'
import { useApp } from '../../context/AppContext'
import { AutonomousRepairView } from './AutonomousRepairView'

export const TerminalView: React.FC = () => {
  const { terminalTabs, activeTerminalId, setActiveTerminalId, terminalOutput, addTerminalLine, clearTerminal } = useApp()
  const [activeTab, setActiveTab] = useState<'terminal' | 'repair'>('terminal')
  const [cmd, setCmd] = useState('')

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault()
    if (!cmd.trim()) return
    addTerminalLine(activeTerminalId, `$ ${cmd}`)
    const submitted = cmd
    setCmd('')

    setTimeout(() => {
      addTerminalLine(activeTerminalId, `[PTY Process 4928] Completed: ${submitted}`)
    }, 150)
  }

  const lines = terminalOutput[activeTerminalId] || []

  return (
    <div className="flex-1 h-full flex flex-col bg-[#090a0d] text-zinc-200">
      {/* Mode Switcher */}
      <div className="h-10 bg-[#0c0e14] border-b border-[#1f2430] flex items-center justify-between px-3">
        <div className="flex items-center space-x-2">
          <button
            onClick={() => setActiveTab('terminal')}
            className={`px-3 py-1 rounded-lg text-xs font-medium flex items-center space-x-1.5 transition-colors ${
              activeTab === 'terminal'
                ? 'bg-zinc-800 text-cyan-400 border border-cyan-800/50'
                : 'text-zinc-500 hover:text-zinc-300'
            }`}
          >
            <TerminalIcon className="w-3.5 h-3.5" />
            <span>Integrated PTY Terminal</span>
          </button>

          <button
            onClick={() => setActiveTab('repair')}
            className={`px-3 py-1 rounded-lg text-xs font-medium flex items-center space-x-1.5 transition-colors ${
              activeTab === 'repair'
                ? 'bg-purple-950/80 text-purple-300 border border-purple-800'
                : 'text-zinc-500 hover:text-zinc-300'
            }`}
          >
            <Wrench className="w-3.5 h-3.5 text-purple-400" />
            <span>Autonomous Debugger & Repair</span>
            <span className="text-[9px] px-1 py-0.2 rounded bg-purple-900 text-purple-200 font-mono">
              AI
            </span>
          </button>
        </div>

        {activeTab === 'terminal' && (
          <div className="flex items-center space-x-1">
            {terminalTabs.map(tab => (
              <button
                key={tab.id}
                onClick={() => setActiveTerminalId(tab.id)}
                className={`px-2.5 py-0.5 rounded text-[11px] font-mono transition-colors ${
                  activeTerminalId === tab.id
                    ? 'bg-zinc-800 text-cyan-300 border border-zinc-700'
                    : 'text-zinc-500 hover:text-zinc-300'
                }`}
              >
                {tab.title}
              </button>
            ))}
            <button onClick={() => clearTerminal(activeTerminalId)} className="p-1 hover:text-zinc-300 text-zinc-500 ml-2" title="Clear">
              <Trash2 className="w-3.5 h-3.5" />
            </button>
          </div>
        )}
      </div>

      {/* Main Content */}
      {activeTab === 'repair' ? (
        <AutonomousRepairView />
      ) : (
        <>
          {/* Terminal View Body */}
          <div className="flex-1 p-4 overflow-y-auto font-mono text-xs space-y-1 bg-[#08090c] text-zinc-300">
            {lines.map((l, idx) => (
              <div key={idx} className="whitespace-pre-wrap">{l}</div>
            ))}
          </div>

          {/* Input */}
          <form onSubmit={handleSubmit} className="p-3 border-t border-[#1f2430] bg-[#0c0e14] flex items-center space-x-2 font-mono text-xs">
            <span className="text-cyan-400 font-bold">$</span>
            <input
              type="text"
              value={cmd}
              onChange={e => setCmd(e.target.value)}
              placeholder="Execute shell commands in jailed workspace..."
              className="flex-1 bg-transparent text-zinc-200 outline-none"
            />
          </form>
        </>
      )}
    </div>
  )
}
