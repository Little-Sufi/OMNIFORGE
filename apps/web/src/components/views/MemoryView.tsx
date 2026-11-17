import React from 'react'
import { Database, Search, RefreshCw, Layers, CheckCircle2 } from 'lucide-react'

export const MemoryView: React.FC = () => {
  return (
    <div className="flex-1 h-full overflow-y-auto p-6 bg-[#090a0d] space-y-6 text-zinc-200">
      <div className="flex items-center justify-between border-b border-[#1f2430] pb-4">
        <div>
          <h1 className="text-xl font-bold text-zinc-100 flex items-center space-x-2">
            <Database className="w-5 h-5 text-cyan-400" />
            <span>Semantic Memory & Vector Index</span>
          </h1>
          <p className="text-xs text-zinc-400 mt-1">
            Local vector embeddings store (sqlite-vss) indexing project files, AST definitions, and architectural decisions.
          </p>
        </div>

        <button className="px-3 py-1.5 rounded-lg bg-cyan-500 hover:bg-cyan-400 text-black font-semibold text-xs flex items-center space-x-1.5 shadow-glow-cyan">
          <RefreshCw className="w-3.5 h-3.5" />
          <span>Re-index Repository</span>
        </button>
      </div>

      <div className="grid grid-cols-3 gap-4">
        <div className="p-4 rounded-lg bg-[#0e1015] border border-[#1f2430] space-y-1 font-mono">
          <span className="text-zinc-500 text-xs">TOTAL EMBEDDINGS</span>
          <div className="text-2xl font-bold text-zinc-100">1,420</div>
          <span className="text-[11px] text-emerald-400">Up to date</span>
        </div>

        <div className="p-4 rounded-lg bg-[#0e1015] border border-[#1f2430] space-y-1 font-mono">
          <span className="text-zinc-500 text-xs">EMBEDDING MODEL</span>
          <div className="text-lg font-bold text-zinc-100">all-MiniLM-L6-v2</div>
          <span className="text-[11px] text-zinc-400">384 dimensions (Local ONNX)</span>
        </div>

        <div className="p-4 rounded-lg bg-[#0e1015] border border-[#1f2430] space-y-1 font-mono">
          <span className="text-zinc-500 text-xs">INDEX STORAGE</span>
          <div className="text-2xl font-bold text-zinc-100">4.8 MB</div>
          <span className="text-[11px] text-zinc-400">Embedded in SQLite WAL</span>
        </div>
      </div>
    </div>
  )
}
