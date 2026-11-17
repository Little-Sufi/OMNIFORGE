import React from 'react'
import { Puzzle, Plus, CheckCircle2, Shield, Download, ExternalLink } from 'lucide-react'
import { useApp } from '../../context/AppContext'

export const PluginsView: React.FC = () => {
  const { plugins } = useApp()

  return (
    <div className="flex-1 h-full overflow-y-auto p-6 bg-[#090a0d] space-y-6 text-zinc-200">
      <div className="flex items-center justify-between border-b border-[#1f2430] pb-4">
        <div>
          <h1 className="text-xl font-bold text-zinc-100 flex items-center space-x-2">
            <Puzzle className="w-5 h-5 text-cyan-400" />
            <span>Plugin Ecosystem & Extensions</span>
          </h1>
          <p className="text-xs text-zinc-400 mt-1">
            Extend OMNIFORGE with sandboxed lifecycle hooks, custom agent archetypes, and tool suites.
          </p>
        </div>

        <button className="px-3 py-1.5 rounded-lg bg-cyan-500 hover:bg-cyan-400 text-black font-semibold text-xs flex items-center space-x-1.5 shadow-glow-cyan">
          <Plus className="w-3.5 h-3.5" />
          <span>Install from Folder / Git</span>
        </button>
      </div>

      <div className="grid grid-cols-2 gap-4">
        {plugins.map(plugin => (
          <div
            key={plugin.id}
            className="p-4 rounded-lg bg-[#0e1015] border border-[#1f2430] space-y-3 hover:border-zinc-700 transition-colors"
          >
            <div className="flex items-center justify-between">
              <div>
                <span className="font-bold text-sm text-zinc-100">{plugin.name}</span>
                <span className="text-[10px] text-zinc-500 font-mono ml-2">v{plugin.version}</span>
              </div>
              {plugin.isOfficial && (
                <span className="text-[10px] px-2 py-0.5 rounded bg-cyan-950 text-cyan-300 border border-cyan-800 font-mono">
                  OFFICIAL
                </span>
              )}
            </div>

            <p className="text-xs text-zinc-400 leading-relaxed">{plugin.description}</p>

            <div className="flex flex-wrap gap-1 text-[10px] font-mono">
              {plugin.capabilities.map(cap => (
                <span key={cap} className="px-1.5 py-0.5 rounded bg-zinc-900 border border-zinc-800 text-zinc-400">
                  {cap}
                </span>
              ))}
            </div>

            <div className="pt-2 border-t border-zinc-800/80 flex items-center justify-between text-xs">
              <span className="text-[11px] text-zinc-500">By {plugin.author}</span>
              <label className="flex items-center space-x-2 cursor-pointer">
                <span className="text-[11px] font-mono text-zinc-400">
                  {plugin.isEnabled ? 'ENABLED' : 'DISABLED'}
                </span>
                <input
                  type="checkbox"
                  checked={plugin.isEnabled}
                  onChange={() => {}}
                  className="rounded bg-zinc-800 border-zinc-700 text-cyan-400 focus:ring-0"
                />
              </label>
            </div>
          </div>
        ))}
      </div>
    </div>
  )
}
