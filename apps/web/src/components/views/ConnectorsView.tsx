import React, { useEffect, useState } from 'react'
import { Cable, CheckCircle2, Play, RefreshCw, Search, Terminal, XCircle } from 'lucide-react'
import { DesktopBridge } from '../../services/desktopBridge'

interface LiveConnector {
  id: string
  name: string
  category: string
  description: string
  status: 'connected' | 'configured' | 'unconfigured'
  executable: string
  detail: string
  latency_ms: number
}

export const ConnectorsView: React.FC = () => {
  const [connectors, setConnectors] = useState<LiveConnector[]>([])
  const [filterCat, setFilterCat] = useState<string>('all')
  const [search, setSearch] = useState('')
  const [loading, setLoading] = useState(false)
  const [probingId, setProbingId] = useState<string | null>(null)

  const loadAll = async () => {
    setLoading(true)
    try {
      const res = await DesktopBridge.sidecarFetch('/api/connectors')
      if (res.ok) {
        const data = await res.json()
        setConnectors(Array.isArray(data.connectors) ? data.connectors : [])
      }
    } catch {
      // ignore if disconnected
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    void loadAll()
  }, [])

  const probeOne = async (id: string) => {
    setProbingId(id)
    try {
      const res = await DesktopBridge.sidecarFetch('/api/connectors/probe', {
        method: 'POST',
        body: JSON.stringify({ connector_id: id })
      })
      if (res.ok) {
        const data = await res.json()
        const updated = (data.connectors || [])[0]
        if (updated) {
          setConnectors(prev => prev.map(c => (c.id === id ? updated : c)))
        }
      }
    } finally {
      setProbingId(null)
    }
  }

  const filtered = connectors.filter(c => {
    if (filterCat !== 'all' && c.category !== filterCat) return false
    if (search.trim()) {
      const q = search.toLowerCase()
      return c.name.toLowerCase().includes(q) || c.description.toLowerCase().includes(q) || c.detail.toLowerCase().includes(q)
    }
    return true
  })

  const connectedCount = connectors.filter(c => c.status === 'connected').length

  return (
    <div className="flex-1 h-full overflow-y-auto p-6 bg-[#090a0d] space-y-6 text-zinc-200">
      <div className="flex flex-wrap items-center justify-between gap-3 border-b border-[#1f2430] pb-4">
        <div>
          <h1 className="text-xl font-bold text-zinc-100 flex items-center space-x-2">
            <Cable className="w-5 h-5 text-cyan-400" />
            <span>Live System & Cloud Connectors</span>
            <span className="text-[10px] px-2 py-0.5 rounded bg-emerald-950 text-emerald-300 border border-emerald-800 font-mono">
              {connectedCount}/{connectors.length} ACTIVE ON HOST
            </span>
          </h1>
          <p className="text-xs text-zinc-400 mt-1">
            Real OS binary, container, AI daemon, database, and VPN interface probing directly on your machine or cloud runtime.
          </p>
        </div>

        <button
          onClick={() => void loadAll()}
          disabled={loading}
          className="px-3 py-1.5 rounded-lg bg-cyan-500 hover:bg-cyan-400 text-black font-semibold text-xs flex items-center space-x-1.5"
        >
          <RefreshCw className={`w-3.5 h-3.5 ${loading ? 'animate-spin' : ''}`} />
          <span>Probe All Connectors</span>
        </button>
      </div>

      {/* Filters */}
      <div className="flex flex-wrap items-center justify-between gap-3 bg-[#0e1015] p-3 rounded-xl border border-[#1f2430]">
        <div className="flex items-center space-x-2 flex-1 max-w-sm">
          <Search className="w-4 h-4 text-zinc-500" />
          <input
            type="text"
            value={search}
            onChange={e => setSearch(e.target.value)}
            placeholder="Filter by connector name or binary..."
            className="w-full bg-transparent text-xs text-zinc-200 outline-none font-mono"
          />
        </div>
        <div className="flex flex-wrap gap-1.5 text-[11px] font-mono">
          {['all', 'development', 'ai', 'cloud', 'database', 'security'].map(cat => (
            <button
              key={cat}
              onClick={() => setFilterCat(cat)}
              className={`px-2.5 py-1 rounded-lg capitalize ${
                filterCat === cat
                  ? 'bg-cyan-950 text-cyan-300 border border-cyan-700/60'
                  : 'bg-zinc-900 text-zinc-400 border border-zinc-800 hover:text-zinc-200'
              }`}
            >
              {cat}
            </button>
          ))}
        </div>
      </div>

      {/* Cards */}
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
        {filtered.map(c => (
          <div key={c.id} className="p-4 rounded-xl bg-[#0e1015] border border-[#1f2430] hover:border-zinc-700 flex flex-col justify-between space-y-3">
            <div className="space-y-2">
              <div className="flex items-center justify-between">
                <span className="font-semibold text-sm text-zinc-100">{c.name}</span>
                {c.status === 'connected' ? (
                  <span className="text-[10px] px-2 py-0.5 rounded bg-emerald-950 text-emerald-300 border border-emerald-800 font-mono flex items-center space-x-1">
                    <CheckCircle2 className="w-3 h-3" />
                    <span>CONNECTED</span>
                  </span>
                ) : (
                  <span className="text-[10px] px-2 py-0.5 rounded bg-zinc-900 text-zinc-400 border border-zinc-700 font-mono flex items-center space-x-1">
                    <XCircle className="w-3 h-3 text-amber-400" />
                    <span>NOT FOUND</span>
                  </span>
                )}
              </div>

              <div className="text-[10px] font-mono uppercase text-cyan-400">{c.category}</div>
              <p className="text-xs text-zinc-400">{c.description}</p>

              <div className="p-2 rounded bg-black/50 border border-zinc-800/80 font-mono text-[10px] text-zinc-300 space-y-1">
                <div className="flex items-center space-x-1 text-zinc-500">
                  <Terminal className="w-3 h-3" />
                  <span className="truncate">{c.executable || 'Not in PATH'}</span>
                </div>
                <div className="text-emerald-300/90 truncate" title={c.detail}>
                  {c.detail}
                </div>
              </div>
            </div>

            <div className="flex items-center justify-between pt-2 border-t border-zinc-800/80 text-[10px] font-mono text-zinc-500">
              <span>Probe: {c.latency_ms} ms</span>
              <button
                onClick={() => void probeOne(c.id)}
                disabled={probingId === c.id}
                className="px-2.5 py-1 rounded bg-zinc-900 hover:bg-zinc-800 border border-zinc-700 text-zinc-200 flex items-center space-x-1"
              >
                <Play className="w-3 h-3 text-cyan-400" />
                <span>{probingId === c.id ? 'Probing...' : 'Re-Probe'}</span>
              </button>
            </div>
          </div>
        ))}
      </div>
    </div>
  )
}
