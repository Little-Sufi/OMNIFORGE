import React, { useEffect, useState } from 'react'
import { Database, Edit3, Plus, RefreshCw, Search, Trash2, X } from 'lucide-react'
import { DesktopBridge } from '../../services/desktopBridge'

interface MemoryItem {
  id: string
  tier: string
  scope: string
  title: string
  content: string
  created_at?: string
  updated_at?: string
  relevance?: number
}

const TIERS = ['project', 'repository', 'technical_decision', 'conversation', 'agent_specific', 'shared_swarm', 'task_history', 'user_instructions']

export const MemoryView: React.FC = () => {
  const [items, setItems] = useState<MemoryItem[]>([])
  const [memDir, setMemDir] = useState('')
  const [searchQuery, setSearchQuery] = useState('')
  const [activeTier, setActiveTier] = useState<string>('all')
  const [loading, setLoading] = useState(false)

  const [isModalOpen, setIsModalOpen] = useState(false)
  const [editingId, setEditingId] = useState<string | null>(null)
  const [formTitle, setFormTitle] = useState('')
  const [formContent, setFormContent] = useState('')
  const [formTier, setFormTier] = useState('project')
  const [formScope, setFormScope] = useState('project')

  const loadMemories = async (q = searchQuery) => {
    setLoading(true)
    try {
      const res = await DesktopBridge.sidecarFetch(`/api/memory?q=${encodeURIComponent(q)}`)
      if (res.ok) {
        const data = await res.json()
        setMemDir(data.workspace_memory_dir || '')
        setItems(Array.isArray(data.items) ? data.items : [])
      }
    } catch {
      // ignore
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    void loadMemories('')
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [])

  const openCreate = () => {
    setEditingId(null)
    setFormTitle('')
    setFormContent('')
    setFormTier('project')
    setFormScope('project')
    setIsModalOpen(true)
  }

  const openEdit = (it: MemoryItem) => {
    setEditingId(it.id)
    setFormTitle(it.title)
    setFormContent(it.content)
    setFormTier(it.tier)
    setFormScope(it.scope)
    setIsModalOpen(true)
  }

  const handleSave = async (e: React.FormEvent) => {
    e.preventDefault()
    if (!formTitle.trim() || !formContent.trim()) return
    const payload = editingId
      ? { action: 'update', id: editingId, title: formTitle, content: formContent, tier: formTier, scope: formScope }
      : { action: 'create', title: formTitle, content: formContent, tier: formTier, scope: formScope }
    const res = await DesktopBridge.sidecarFetch('/api/memory', {
      method: 'POST',
      body: JSON.stringify(payload)
    })
    if (res.ok) {
      const data = await res.json()
      if (Array.isArray(data.items)) setItems(data.items)
      setIsModalOpen(false)
    }
  }

  const handleDelete = async (id: string) => {
    const res = await DesktopBridge.sidecarFetch('/api/memory', {
      method: 'POST',
      body: JSON.stringify({ action: 'delete', id })
    })
    if (res.ok) {
      const data = await res.json()
      if (Array.isArray(data.items)) setItems(data.items)
    }
  }

  const filtered = activeTier === 'all' ? items : items.filter(i => i.tier === activeTier)

  return (
    <div className="flex-1 h-full overflow-y-auto p-6 bg-[#090a0d] space-y-5 text-zinc-200">
      <div className="flex flex-wrap items-center justify-between gap-3 border-b border-[#1f2430] pb-4">
        <div>
          <h1 className="text-xl font-bold text-zinc-100 flex items-center space-x-2">
            <Database className="w-5 h-5 text-cyan-400" />
            <span>Persistent Workspace Memory</span>
            <span className="text-[10px] px-2 py-0.5 rounded bg-cyan-950 text-cyan-300 border border-cyan-800 font-mono">
              {items.length} ENTRIES
            </span>
          </h1>
          <p className="text-xs text-zinc-400 mt-1 font-mono truncate">
            Storage: {memDir ? `${memDir}/memory.json` : '.omniforge/memory.json'}
          </p>
        </div>

        <div className="flex items-center space-x-2">
          <button
            onClick={() => void loadMemories()}
            disabled={loading}
            className="px-3 py-1.5 rounded-lg bg-zinc-900 hover:bg-zinc-800 border border-zinc-700 text-xs font-mono flex items-center space-x-1.5"
          >
            <RefreshCw className={`w-3.5 h-3.5 ${loading ? 'animate-spin text-cyan-400' : ''}`} />
            <span>Reload</span>
          </button>
          <button
            onClick={openCreate}
            className="px-3 py-1.5 rounded-lg bg-cyan-500 hover:bg-cyan-400 text-black font-semibold text-xs flex items-center space-x-1.5"
          >
            <Plus className="w-3.5 h-3.5" />
            <span>Store Memory</span>
          </button>
        </div>
      </div>

      {/* Search & Tier filter */}
      <div className="flex flex-wrap items-center justify-between gap-3 bg-[#0e1015] p-3 rounded-xl border border-[#1f2430]">
        <div className="flex items-center space-x-2 flex-1 max-w-md">
          <Search className="w-4 h-4 text-zinc-500" />
          <input
            type="text"
            value={searchQuery}
            onChange={e => setSearchQuery(e.target.value)}
            onKeyDown={e => e.key === 'Enter' && void loadMemories(searchQuery)}
            placeholder="Search indexed memory entries (Enter to query)..."
            className="w-full bg-transparent text-xs text-zinc-200 outline-none font-mono"
          />
          <button
            onClick={() => void loadMemories(searchQuery)}
            className="px-2.5 py-1 rounded bg-zinc-800 hover:bg-zinc-700 text-[11px] font-mono text-cyan-300"
          >
            Query
          </button>
        </div>

        <select
          value={activeTier}
          onChange={e => setActiveTier(e.target.value)}
          className="px-2.5 py-1.5 rounded bg-zinc-900 border border-zinc-800 text-xs font-mono text-zinc-300 outline-none"
        >
          <option value="all">All Tiers</option>
          {TIERS.map(t => (
            <option key={t} value={t}>
              {t}
            </option>
          ))}
        </select>
      </div>

      {/* Entries */}
      {filtered.length === 0 ? (
        <div className="p-8 rounded-xl bg-[#0e1015] border border-[#1f2430] text-center space-y-2 text-xs text-zinc-400">
          <div>No persisted workspace memory entries found yet in `.omniforge/memory.json`.</div>
          <button onClick={openCreate} className="px-3 py-1.5 rounded-lg bg-cyan-500 text-black font-semibold">
            Create First Memory Entry
          </button>
        </div>
      ) : (
        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
          {filtered.map(it => (
            <div key={it.id} className="p-4 rounded-xl bg-[#0e1015] border border-[#1f2430] space-y-2">
              <div className="flex items-center justify-between gap-2">
                <span className="font-semibold text-sm text-zinc-100 truncate">{it.title}</span>
                <div className="flex items-center space-x-1 shrink-0">
                  <span className="text-[10px] px-2 py-0.5 rounded bg-zinc-900 border border-zinc-700 font-mono text-cyan-300">
                    {it.tier}
                  </span>
                  <button onClick={() => openEdit(it)} className="p-1 text-zinc-400 hover:text-cyan-300" title="Edit">
                    <Edit3 className="w-3.5 h-3.5" />
                  </button>
                  <button onClick={() => void handleDelete(it.id)} className="p-1 text-zinc-400 hover:text-red-400" title="Delete">
                    <Trash2 className="w-3.5 h-3.5" />
                  </button>
                </div>
              </div>
              <pre className="text-xs text-zinc-300 whitespace-pre-wrap font-sans leading-relaxed max-h-40 overflow-y-auto">
                {it.content}
              </pre>
              <div className="text-[10px] font-mono text-zinc-500 flex items-center justify-between pt-2 border-t border-zinc-800/80">
                <span>id: {it.id} · scope: {it.scope}</span>
                <span>{it.updated_at || it.created_at || ''}</span>
              </div>
            </div>
          ))}
        </div>
      )}

      {isModalOpen && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/75 p-4">
          <form onSubmit={e => void handleSave(e)} className="w-full max-w-lg rounded-xl bg-[#0e1118] border border-zinc-700 p-5 space-y-4">
            <div className="flex items-center justify-between">
              <h2 className="text-sm font-bold text-white">{editingId ? 'Edit Memory Entry' : 'Store Workspace Memory'}</h2>
              <button type="button" onClick={() => setIsModalOpen(false)} className="text-zinc-400 hover:text-white">
                <X className="w-4 h-4" />
              </button>
            </div>
            <input
              type="text"
              required
              value={formTitle}
              onChange={e => setFormTitle(e.target.value)}
              placeholder="Entry title (e.g., Build & Release Architecture)"
              className="w-full p-2 rounded bg-zinc-900 border border-zinc-800 text-xs text-zinc-100 outline-none"
            />
            <div className="grid grid-cols-2 gap-2">
              <select value={formTier} onChange={e => setFormTier(e.target.value)} className="p-2 rounded bg-zinc-900 border border-zinc-800 text-xs font-mono text-zinc-200">
                {TIERS.map(t => (
                  <option key={t} value={t}>
                    {t}
                  </option>
                ))}
              </select>
              <select value={formScope} onChange={e => setFormScope(e.target.value)} className="p-2 rounded bg-zinc-900 border border-zinc-800 text-xs font-mono text-zinc-200">
                <option value="project">project</option>
                <option value="global">global</option>
                <option value="agent">agent</option>
                <option value="conversation">conversation</option>
              </select>
            </div>
            <textarea
              required
              rows={5}
              value={formContent}
              onChange={e => setFormContent(e.target.value)}
              placeholder="Verified architectural decision, convention, or technical fact..."
              className="w-full p-2.5 rounded bg-zinc-900 border border-zinc-800 text-xs text-zinc-100 outline-none"
            />
            <div className="flex justify-end space-x-2">
              <button type="button" onClick={() => setIsModalOpen(false)} className="px-3 py-1.5 rounded bg-zinc-800 text-xs">
                Cancel
              </button>
              <button type="submit" className="px-4 py-1.5 rounded bg-cyan-500 text-black font-semibold text-xs">
                Save to Disk
              </button>
            </div>
          </form>
        </div>
      )}
    </div>
  )
}
