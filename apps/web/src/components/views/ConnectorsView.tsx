import React from 'react'
import { Cable, CheckCircle2, ShieldCheck, Terminal, Layers } from 'lucide-react'
import { useApp } from '../../context/AppContext'

export const ConnectorsView: React.FC = () => {
  const { connectors } = useApp()

  return (
    <div className="flex-1 h-full overflow-y-auto p-6 bg-[#090a0d] space-y-6 text-zinc-200">
      <div className="flex items-center justify-between border-b border-[#1f2430] pb-4">
        <div>
          <h1 className="text-xl font-bold text-zinc-100 flex items-center space-x-2">
            <Cable className="w-5 h-5 text-cyan-400" />
            <span>Universal Tool Connectors</span>
          </h1>
          <p className="text-xs text-zinc-400 mt-1">
            First-party infrastructure adapters bridging Git, Docker, Playwright, and Language Server Protocols (LSP).
          </p>
        </div>
      </div>

      <div className="grid grid-cols-2 gap-4">
        {connectors.map(conn => (
          <div
            key={conn.id}
            className="p-4 rounded-lg bg-[#0e1015] border border-[#1f2430] space-y-3"
          >
            <div className="flex items-center justify-between">
              <span className="font-bold text-sm text-zinc-100 font-mono">{conn.name}</span>
              <span className="text-[10px] px-2 py-0.5 rounded bg-emerald-950 text-emerald-400 border border-emerald-800 font-mono uppercase">
                {conn.status}
              </span>
            </div>

            <p className="text-xs text-zinc-400 font-mono">{conn.details}</p>

            <div className="pt-2 border-t border-zinc-800/80 flex items-center justify-between text-xs text-zinc-500 font-mono">
              <span>Type: {conn.type.toUpperCase()}</span>
              <span className="text-emerald-400">Jailed Execution Ready</span>
            </div>
          </div>
        ))}
      </div>
    </div>
  )
}
