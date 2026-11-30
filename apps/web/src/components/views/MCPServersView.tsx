import React, { useCallback, useEffect, useState } from 'react'
import {
  CheckCircle2,
  Play,
  Plus,
  RefreshCw,
  Server,
  Terminal,
  Trash2,
  Wrench,
  X,
  XCircle
} from 'lucide-react'
import { useApp } from '../../context/AppContext'
import { DesktopBridge } from '../../services/desktopBridge'

interface MCPToolSchema {
  name: string
  description: string
  inputSchema?: Record<string, any>
}

interface MCPServerRecord {
  id: string
  name: string
  transport: 'stdio' | 'sse' | 'http'
  command: string
  args: string[]
  url: string
  description: string
  status: string
  tools: MCPToolSchema[]
  last_ping_ms: number
  last_error?: string | null
}

export const MCPServersView: React.FC = () => {
  const { refreshEcosystem } = useApp()
  const [servers, setServers] = useState<MCPServerRecord[]>([])
  const [selectedId, setSelectedId] = useState<string>('')
  const [probingId, setProbingId] = useState<string | null>(null)
  const [callingTool, setCallingTool] = useState<string | null>(null)
  const [toolArgsInput, setToolArgsInput] = useState('{}')
  const [toolResult, setToolResult] = useState<string | null>(null)
  const [showAddModal, setShowAddModal] = useState(false)

  const [newForm, setNewForm] = useState({
    name: '',
    transport: 'stdio' as 'stdio' | 'http',
    command: 'npx',
    args: '-y @modelcontextprotocol/server-filesystem .',
    url: '',
    description: ''
  })

  const loadServers = useCallback(async () => {
    const res = await DesktopBridge.sidecarFetch('/api/mcp/servers')
    if (res.ok) {
      const data = await res.json()
      const list: MCPServerRecord[] = Array.isArray(data.servers) ? data.servers : []
      setServers(list)
      if (!selectedId && list.length > 0) setSelectedId(list[0].id)
    }
  }, [selectedId])

  useEffect(() => {
    void loadServers()
  }, [loadServers])

  const handleProbe = async (serverId: string) => {
    setProbingId(serverId)
    setToolResult(null)
    try {
      const res = await DesktopBridge.sidecarFetch('/api/mcp/probe', {
        method: 'POST',
        body: JSON.stringify({ server_id: serverId })
      })
      const data = await res.json()
      await Promise.all([loadServers(), refreshEcosystem()])
      if (!data.success && data.error) {
        setToolResult(`Probe Error: ${data.error}`)
      }
    } finally {
      setProbingId(null)
    }
  }

  const handleCallTool = async (serverId: string, toolName: string) => {
    setCallingTool(toolName)
    try {
      let parsedArgs: Record<string, any> = {}
      try {
        parsedArgs = JSON.parse(toolArgsInput || '{}')
      } catch {
        setToolResult('Invalid JSON arguments.')
        return
      }
      const res = await DesktopBridge.sidecarFetch('/api/mcp/call', {
        method: 'POST',
        body: JSON.stringify({ server_id: serverId, tool_name: toolName, arguments: parsedArgs })
      })
      const data = await res.json()
      setToolResult(JSON.stringify(data, null, 2))
    } finally {
      setCallingTool(null)
    }
  }

  const handleAddServer = async (e: React.FormEvent) => {
    e.preventDefault()
    if (!newForm.name.trim()) return
    await DesktopBridge.sidecarFetch('/api/mcp/servers', {
      method: 'POST',
      body: JSON.stringify({
        action: 'upsert',
        name: newForm.name.trim(),
        transport: newForm.transport,
        command: newForm.command.trim(),
        args: newForm.args.trim() ? newForm.args.trim().split(/\s+/) : [],
        url: newForm.url.trim(),
        description: newForm.description.trim() || 'Custom MCP Server'
      })
    })
    setShowAddModal(false)
    await Promise.all([loadServers(), refreshEcosystem()])
  }

  const handleDelete = async (serverId: string) => {
    await DesktopBridge.sidecarFetch('/api/mcp/servers', {
      method: 'POST',
      body: JSON.stringify({ action: 'delete', id: serverId })
    })
    await Promise.all([loadServers(), refreshEcosystem()])
  }

  const selected = servers.find(s => s.id === selectedId) || servers[0] || null

  return (
    <div className="flex-1 overflow-y-auto p-6 bg-canvas space-y-6">
      <div className="max-w-7xl mx-auto space-y-6">
        <div className="rounded-2xl border border-border-default bg-surface/80 p-5 shadow-panel flex flex-col lg:flex-row lg:items-center justify-between gap-4">
          <div className="flex items-center gap-3.5">
            <div className="w-11 h-11 rounded-xl bg-accent-cyan/15 border border-accent-cyan/30 flex items-center justify-center">
              <Server className="w-5 h-5 text-accent-cyan" />
            </div>
            <div>
              <h1 className="text-lg font-bold text-text-primary">
                MCP (Model Context Protocol) Integrations
              </h1>
              <p className="text-xs text-text-secondary mt-0.5">
                Real JSON-RPC 2.0 stdio & HTTP/SSE client persisted in <code className="text-accent-cyan">~/.omniforge/mcp_servers.json</code> — probe tools live and invoke directly or via agent.
              </p>
            </div>
          </div>

          <button
            onClick={() => setShowAddModal(true)}
            className="px-4 py-2 rounded-lg bg-accent-cyan/20 hover:bg-accent-cyan/30 border border-accent-cyan/40 text-accent-cyan text-xs font-semibold flex items-center gap-2 self-start lg:self-auto"
          >
            <Plus className="w-3.5 h-3.5" />
            Add Custom MCP Server
          </button>
        </div>

        <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
          {/* Left: Server List */}
          <div className="space-y-2.5">
            {servers.map(srv => {
              const isSel = selected?.id === srv.id
              return (
                <div
                  key={srv.id}
                  onClick={() => setSelectedId(srv.id)}
                  className={`p-4 rounded-xl border cursor-pointer transition-all space-y-2 card-interactive ${
                    isSel ? 'bg-accent-cyan/10 border-accent-cyan/50 shadow-glow-cyan' : 'bg-surface/80 border-border-default'
                  }`}
                >
                  <div className="flex items-center justify-between gap-2">
                    <span className="text-xs font-semibold text-text-primary truncate">{srv.name}</span>
                    <span
                      className={`text-[10px] font-mono px-2 py-0.5 rounded shrink-0 ${
                        srv.status === 'connected'
                          ? 'bg-accent-emerald/20 text-accent-emerald'
                          : srv.status === 'error'
                          ? 'bg-rose-500/20 text-rose-300'
                          : 'bg-elevated text-text-secondary'
                      }`}
                    >
                      {srv.status}
                    </span>
                  </div>
                  <div className="text-[11px] font-mono text-text-muted truncate">
                    {srv.transport === 'stdio' ? `${srv.command} ${(srv.args || []).join(' ')}` : srv.url}
                  </div>
                  <div className="flex items-center justify-between text-[10px] font-mono text-text-muted">
                    <span>{srv.tools?.length || 0} tools</span>
                    <span>{srv.last_ping_ms > 0 ? `${srv.last_ping_ms} ms` : srv.transport.toUpperCase()}</span>
                  </div>
                </div>
              )
            })}
          </div>

          {/* Right: Selected Server Details & Tool Invocation */}
          <div className="lg:col-span-2 space-y-4">
            {selected ? (
              <div className="rounded-xl border border-border-default bg-surface/80 p-5 space-y-4">
                <div className="flex flex-wrap items-center justify-between gap-3 border-b border-border-subtle pb-4">
                  <div>
                    <h2 className="text-sm font-bold text-text-primary">{selected.name}</h2>
                    <p className="text-xs text-text-secondary mt-0.5">{selected.description}</p>
                  </div>
                  <div className="flex items-center gap-2">
                    <button
                      onClick={() => void handleProbe(selected.id)}
                      disabled={probingId === selected.id}
                      className="px-3.5 py-1.5 rounded-lg bg-accent-cyan/20 hover:bg-accent-cyan/30 border border-accent-cyan/40 text-accent-cyan text-xs font-semibold flex items-center gap-1.5 disabled:opacity-50"
                    >
                      <RefreshCw className={`w-3.5 h-3.5 ${probingId === selected.id ? 'animate-spin' : ''}`} />
                      {probingId === selected.id ? 'Probing JSON-RPC...' : 'Connect & Probe Tools'}
                    </button>
                    <button
                      onClick={() => void handleDelete(selected.id)}
                      className="p-1.5 rounded-lg bg-elevated hover:bg-rose-950/60 border border-border-default text-text-muted hover:text-rose-300"
                      title="Remove server"
                    >
                      <Trash2 className="w-3.5 h-3.5" />
                    </button>
                  </div>
                </div>

                {selected.last_error && (
                  <div className="p-3 rounded-lg bg-rose-950/30 border border-rose-500/30 text-xs text-rose-200 flex items-center gap-2">
                    <XCircle className="w-4 h-4 text-rose-400 shrink-0" />
                    <span>{selected.last_error}</span>
                  </div>
                )}

                <div>
                  <label className="block text-[11px] font-mono text-text-muted mb-1">
                    JSON Arguments for Tool Call
                  </label>
                  <input
                    value={toolArgsInput}
                    onChange={e => setToolArgsInput(e.target.value)}
                    className="w-full px-3 py-2 rounded-lg bg-elevated border border-border-default text-xs font-mono text-text-primary focus:border-accent-cyan focus:outline-none"
                    placeholder='{"path": "."}'
                  />
                </div>

                <div className="space-y-2">
                  <div className="text-xs font-semibold text-text-primary flex items-center gap-1.5">
                    <Wrench className="w-3.5 h-3.5 text-accent-cyan" />
                    Discovered MCP Tools ({selected.tools?.length || 0})
                  </div>

                  {selected.tools && selected.tools.length > 0 ? (
                    selected.tools.map(t => (
                      <div
                        key={t.name}
                        className="p-3 rounded-lg bg-elevated/55 border border-border-subtle flex items-center justify-between gap-3"
                      >
                        <div className="min-w-0">
                          <div className="text-xs font-mono font-semibold text-text-primary">{t.name}</div>
                          <div className="text-[11px] text-text-muted truncate">{t.description}</div>
                        </div>
                        <button
                          onClick={() => void handleCallTool(selected.id, t.name)}
                          disabled={callingTool === t.name}
                          className="px-3 py-1 rounded bg-accent-emerald/15 hover:bg-accent-emerald/25 border border-accent-emerald/30 text-accent-emerald text-[11px] font-mono flex items-center gap-1 shrink-0"
                        >
                          <Play className="w-3 h-3" />
                          {callingTool === t.name ? 'Running...' : 'Invoke'}
                        </button>
                      </div>
                    ))
                  ) : (
                    <div className="text-xs text-text-muted py-4 bg-elevated/35 rounded-lg px-4 border border-border-subtle">
                      Click <strong>Connect & Probe Tools</strong> above to execute real JSON-RPC handshake (<code className="text-accent-cyan">initialize</code> + <code className="text-accent-cyan">tools/list</code>).
                    </div>
                  )}
                </div>

                {toolResult && (
                  <pre className="rounded-xl bg-[#090a0d] border border-border-default p-4 text-xs font-mono text-text-secondary overflow-x-auto max-h-72">
                    {toolResult}
                  </pre>
                )}
              </div>
            ) : (
              <div className="text-xs text-text-muted p-6">Select an MCP server to inspect tools.</div>
            )}
          </div>
        </div>
      </div>

      {/* Add Server Modal */}
      {showAddModal && (
        <div className="fixed inset-0 z-50 bg-black/70 flex items-center justify-center p-4">
          <form
            onSubmit={handleAddServer}
            className="w-full max-w-lg rounded-2xl bg-surface border border-border-default p-6 space-y-4 shadow-2xl"
          >
            <div className="flex items-center justify-between">
              <h3 className="text-sm font-bold text-text-primary">Register Custom MCP Server</h3>
              <button type="button" onClick={() => setShowAddModal(false)} className="text-text-muted hover:text-text-primary">
                <X className="w-4 h-4" />
              </button>
            </div>
            <div className="space-y-3 text-xs">
              <input
                value={newForm.name}
                onChange={e => setNewForm(f => ({ ...f, name: e.target.value }))}
                placeholder="Server Name (e.g. GitHub MCP)"
                className="w-full px-3 py-2 rounded-lg bg-elevated border border-border-default text-text-primary"
                required
              />
              <select
                value={newForm.transport}
                onChange={e => setNewForm(f => ({ ...f, transport: e.target.value as any }))}
                className="w-full px-3 py-2 rounded-lg bg-elevated border border-border-default text-text-primary"
              >
                <option value="stdio">stdio (local command)</option>
                <option value="http">HTTP / JSON-RPC URL</option>
              </select>
              {newForm.transport === 'stdio' ? (
                <>
                  <input
                    value={newForm.command}
                    onChange={e => setNewForm(f => ({ ...f, command: e.target.value }))}
                    placeholder="Executable (npx, uvx, python3, node)"
                    className="w-full px-3 py-2 rounded-lg bg-elevated border border-border-default font-mono text-text-primary"
                  />
                  <input
                    value={newForm.args}
                    onChange={e => setNewForm(f => ({ ...f, args: e.target.value }))}
                    placeholder="Arguments (-y @modelcontextprotocol/server-github)"
                    className="w-full px-3 py-2 rounded-lg bg-elevated border border-border-default font-mono text-text-primary"
                  />
                </>
              ) : (
                <input
                  value={newForm.url}
                  onChange={e => setNewForm(f => ({ ...f, url: e.target.value }))}
                  placeholder="https://..."
                  className="w-full px-3 py-2 rounded-lg bg-elevated border border-border-default font-mono text-text-primary"
                />
              )}
              <input
                value={newForm.description}
                onChange={e => setNewForm(f => ({ ...f, description: e.target.value }))}
                placeholder="Short description"
                className="w-full px-3 py-2 rounded-lg bg-elevated border border-border-default text-text-primary"
              />
            </div>
            <div className="flex justify-end gap-2">
              <button type="button" onClick={() => setShowAddModal(false)} className="px-3 py-1.5 rounded-lg bg-elevated text-xs text-text-secondary">
                Cancel
              </button>
              <button type="submit" className="px-4 py-1.5 rounded-lg bg-accent-cyan/20 border border-accent-cyan/40 text-accent-cyan text-xs font-semibold">
                Save MCP Server
              </button>
            </div>
          </form>
        </div>
      )}
    </div>
  )
}
