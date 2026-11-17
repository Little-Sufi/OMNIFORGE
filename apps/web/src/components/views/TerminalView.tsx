import React, { useState } from 'react'
import { Terminal as TerminalIcon, Plus, X, Maximize2, Trash2 } from 'lucide-react'
import { useApp } from '../../context/AppContext'

export const TerminalView: React.FC = () => {
  const { terminalTabs, activeTerminalId, setActiveTerminalId, terminalOutput, addTerminalLine, clearTerminal } = useApp()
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
      {/* Top Header */}
      <div className="h-10 bg-[#0c0e14] border-b border-[#1f2430] flex items-center justify-between px-3">
        <div className="flex items-center space-x-1">
          {terminalTabs.map(tab => (
            <button
              key={tab.id}
              onClick={() => setActiveTerminalId(tab.id)}
              className={`px-3 py-1 rounded text-xs font-mono font-medium transition-colors ${
                activeTerminalId === tab.id
                  ? 'bg-zinc-800 text-cyan-400 border border-cyan-800/50'
                  : 'text-zinc-500 hover:text-zinc-300'
              }`}
            >
              {tab.title}
            </button>
          ))}
        </div>

        <div className="flex items-center space-x-2 text-zinc-500">
          <button onClick={() => clearTerminal(activeTerminalId)} className="p-1 hover:text-zinc-300">
            <Trash2 className="w-3.5 h-3.5" />
          </button>
        </div>
      </div>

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
    </div>
  )
}
