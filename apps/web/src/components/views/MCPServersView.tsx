import React from 'react'
import { Server, Plus, CheckCircle2, XCircle, RefreshCw, Terminal, Wrench, ShieldCheck } from 'lucide-react'
import { useApp } from '../../context/AppContext'

export const MCPServersView: React.FC = () => {
  const { mcpServers } = useApp()

  return (
    <div className="flex-1 h-full overflow-y-auto p-6 bg-[#090a0d] space-y-6 text-zinc-200">
      <div className="flex items-center justify-between border-b border-[#1f2430] pb-4">
        <div>
          <h1 className="text-xl font-bold text-zinc-100 flex items-center space-x-2">
            <Server className="w-5 h-5 text-cyan-400" />
            <span>Model Context Protocol (MCP) Servers</span>
          </h1>
          <p className="text-xs text-zinc-400 mt-1">
            Connect external tool, database, and filesystem servers via the open Anthropic MCP standard.
          </p>
        </div>

        <button className="px-3 py-1.5 rounded-lg bg-cyan-500 hover:bg-cyan-400 text-black font-semibold text-xs flex items-center space-x-1.5 shadow-glow-cyan">
          <Plus className="w-3.5 h-3.5" />
          <span>Connect MCP Server</span>
        </button>
      </div>

      <div className="space-y-3">
        {mcpServers.map(server => (
          <div
            key={server.id}
            className="p-4 rounded-lg bg-[#0e1015] border border-[#1f2430] space-y-2 hover:border-zinc-700 transition-colors"
          >
            <div className="flex items-center justify-between">
              <div className="flex items-center space-x-2">
                <span className="font-bold text-sm text-zinc-100 font-mono">{server.name}</span>
                <span className="text-[10px] px-2 py-0.5 rounded bg-zinc-800 text-zinc-400 font-mono uppercase">
                  {server.transport}
                </span>
              </div>

              {server.status === 'connected' ? (
                <div className="flex items-center space-x-1 text-emerald-400 text-xs font-mono">
                  <CheckCircle2 className="w-3.5 h-3.5" />
                  <span>CONNECTED ({server.lastPingMs}ms)</span>
                </div>
              ) : (
                <div className="flex items-center space-x-1 text-crimson-400 text-xs font-mono">
                  <XCircle className="w-3.5 h-3.5" />
                  <span>DISCONNECTED</span>
                </div>
              )}
            </div>

            <div className="p-2 rounded bg-black/60 font-mono text-[11px] text-zinc-400 overflow-x-auto">
              Target: {server.target}
            </div>

            <div className="flex items-center space-x-4 text-xs font-mono text-zinc-500 pt-1">
              <span>Tools: {server.toolsCount} registered</span>
              <span>Resources: {server.resourcesCount} exposed</span>
              <span>Prompts: {server.promptsCount} templates</span>
            </div>
          </div>
        ))}
      </div>
    </div>
  )
}
