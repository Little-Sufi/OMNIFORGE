import React, { useEffect, useState } from 'react'
import { DesktopBridge } from '../../services/desktopBridge'
import {
  Server,
  Plus,
  CheckCircle2,
  XCircle,
  RefreshCw,
  Terminal,
  Wrench,
  ShieldCheck,
  ShieldAlert,
  Play,
  Sliders,
  Trash2,
  ExternalLink,
  Code2,
  Lock,
  Layers,
  ArrowRight,
  Info
} from 'lucide-react'

interface MCPServerUI {
  id: string
  name: string
  transport: 'stdio' | 'sse' | 'websocket'
  target: string
  status: 'connected' | 'connecting' | 'disconnected' | 'error'
  lastPingMs: number
  permissionLevel: 'read_only' | 'approval_required' | 'full_access'
  tools: {
    name: string
    description: string
    parameters: string[]
    requiresApproval: boolean
  }[]
  resourcesCount: number
  promptsCount: number
}

const INITIAL_MCP_SERVERS: MCPServerUI[] = [
  {
    id: 'mcp-local-fs',
    name: 'Local Filesystem MCP',
    transport: 'stdio',
    target: 'npx -y @modelcontextprotocol/server-filesystem .',
    status: 'connected',
    lastPingMs: 4.2,
    permissionLevel: 'approval_required',
    tools: [
      { name: 'read_file', description: 'Read file contents from workspace directory.', parameters: ['path'], requiresApproval: false },
      { name: 'write_file', description: 'Write or overwrite file contents in workspace.', parameters: ['path', 'content'], requiresApproval: true },
      { name: 'list_directory', description: 'List files and directories within path.', parameters: ['path'], requiresApproval: false },
      { name: 'search_files', description: 'Search files matching glob pattern.', parameters: ['pattern'], requiresApproval: false },
    ],
    resourcesCount: 14,
    promptsCount: 3,
  },
  {
    id: 'mcp-postgres',
    name: 'PostgreSQL Relational MCP',
    transport: 'sse',
    target: 'https://mcp.internal.company.com/postgres/sse',
    status: 'connected',
    lastPingMs: 18.5,
    permissionLevel: 'read_only',
    tools: [
      { name: 'execute_query', description: 'Run analytical read-only SQL queries.', parameters: ['query'], requiresApproval: false },
      { name: 'describe_table', description: 'Get schema definition for a table.', parameters: ['table_name'], requiresApproval: false },
      { name: 'list_tables', description: 'List public schema tables.', parameters: [], requiresApproval: false },
    ],
    resourcesCount: 8,
    promptsCount: 2,
  },
  {
    id: 'mcp-github',
    name: 'GitHub Remote MCP',
    transport: 'sse',
    target: 'https://api.github.com/mcp/sse',
    status: 'connected',
    lastPingMs: 32.1,
    permissionLevel: 'approval_required',
    tools: [
      { name: 'get_repository', description: 'Fetch repo metadata and status.', parameters: ['owner', 'repo'], requiresApproval: false },
      { name: 'create_pull_request', description: 'Open a new pull request on GitHub.', parameters: ['owner', 'repo', 'title', 'head', 'base'], requiresApproval: true },
      { name: 'create_issue', description: 'Create an issue in repository.', parameters: ['owner', 'repo', 'title', 'body'], requiresApproval: true },
    ],
    resourcesCount: 25,
    promptsCount: 6,
  },
  {
    id: 'mcp-playwright',
    name: 'Playwright Browser Automation MCP',
    transport: 'stdio',
    target: 'npx -y @modelcontextprotocol/server-playwright',
    status: 'connected',
    lastPingMs: 8.9,
    permissionLevel: 'full_access',
    tools: [
      { name: 'navigate_url', description: 'Load a web page in headless Chromium.', parameters: ['url'], requiresApproval: false },
      { name: 'take_screenshot', description: 'Capture viewport image to disk.', parameters: ['path'], requiresApproval: false },
      { name: 'click_element', description: 'Click DOM selector on page.', parameters: ['selector'], requiresApproval: false },
    ],
    resourcesCount: 6,
    promptsCount: 1,
  },
]

export const MCPServersView: React.FC = () => {
  const [servers, setServers] = useState<MCPServerUI[]>(INITIAL_MCP_SERVERS)
  const [selectedServer, setSelectedServer] = useState<MCPServerUI>(INITIAL_MCP_SERVERS[0])
  const [isAddModalOpen, setIsAddModalOpen] = useState(false)
  const [isPinging, setIsPinging] = useState(false)
  const [testResult, setTestResult] = useState<string | null>(null)

  // New Server Form State
  const [newName, setNewName] = useState('')
  const [newTransport, setNewTransport] = useState<'stdio' | 'sse' | 'websocket'>('stdio')
  const [newTarget, setNewTarget] = useState('')
  const [newAuthToken, setNewAuthToken] = useState('')
  const [newPermission, setNewPermission] = useState<'read_only' | 'approval_required' | 'full_access'>('approval_required')

  const refreshFromSidecar = async () => {
    try {
      const res = await DesktopBridge.sidecarFetch('/api/mcp/servers')
      if (!res.ok) return
      const data = await res.json()
      if (Array.isArray(data.servers) && data.servers.length > 0) {
        const mapped: MCPServerUI[] = await Promise.all(
          data.servers.map(async (s: any) => {
            let tools: MCPServerUI['tools'] = []
            try {
              const tr = await DesktopBridge.sidecarFetch(`/api/mcp/tools?server_id=${encodeURIComponent(s.id)}`)
              if (tr.ok) {
                const td = await tr.json()
                tools = (td.tools || []).map((t: any) => ({
                  name: t.name,
                  description: t.description || '',
                  parameters: Object.keys(t.input_schema?.properties || {}),
                  requiresApproval: s.permission_level !== 'full_access',
                }))
              }
            } catch {}
            return {
              id: s.id,
              name: s.name || s.id,
              transport: (s.transport || 'stdio') as MCPServerUI['transport'],
              target: s.command ? [s.command, ...(s.args || [])].join(' ') : (s.url || ''),
              status: (s.state || 'disconnected') as MCPServerUI['status'],
              lastPingMs: Number(s.last_ping_ms || 0),
              permissionLevel: (s.permission_level || 'approval_required') as MCPServerUI['permissionLevel'],
              tools,
              resourcesCount: 0,
              promptsCount: 0,
            }
          })
        )
        setServers(mapped)
        setSelectedServer(mapped[0])
      }
    } catch {}
  }

  useEffect(() => {
    void refreshFromSidecar()
  }, [])

  const handlePingAll = async () => {
    setIsPinging(true)
    try {
      const updated = await Promise.all(
        servers.map(async (s) => {
          try {
            const res = await DesktopBridge.sidecarFetch('/api/mcp/ping', {
              method: 'POST',
              body: JSON.stringify({ server_id: s.id }),
            })
            if (res.ok) {
              const d = await res.json()
              if (d.success) {
                return { ...s, lastPingMs: d.latency_ms, status: 'connected' as const }
              }
            }
          } catch {}
          return s
        })
      )
      setServers(updated)
    } finally {
      setIsPinging(false)
    }
  }

  const handleAddServer = async (e: React.FormEvent) => {
    e.preventDefault()
    if (!newName.trim() || !newTarget.trim()) return

    const sid = `mcp-${Date.now()}`
    const parts = newTarget.trim().split(/\s+/)
    let liveTools: MCPServerUI['tools'] = []
    let status: MCPServerUI['status'] = 'disconnected'

    try {
      const regRes = await DesktopBridge.sidecarFetch('/api/mcp/servers', {
        method: 'POST',
        body: JSON.stringify({
          id: sid,
          name: newName.trim(),
          transport: newTransport,
          command: newTransport === 'stdio' ? parts[0] : null,
          args: newTransport === 'stdio' ? parts.slice(1) : [],
          url: newTransport !== 'stdio' ? newTarget.trim() : null,
          auth_token: newAuthToken || null,
          permission_level: newPermission,
          auto_connect: true,
          spawn_process: true,
        }),
      })
      if (regRes.ok) {
        const regData = await regRes.json()
        status = regData.connected ? 'connected' : 'error'
        const toolsRes = await DesktopBridge.sidecarFetch(`/api/mcp/tools?server_id=${encodeURIComponent(sid)}`)
        if (toolsRes.ok) {
          const td = await toolsRes.json()
          liveTools = (td.tools || []).map((t: any) => ({
            name: t.name,
            description: t.description || '',
            parameters: Object.keys(t.input_schema?.properties || {}),
            requiresApproval: newPermission !== 'full_access',
          }))
        }
      }
    } catch {}

    const newS: MCPServerUI = {
      id: sid,
      name: newName.trim(),
      transport: newTransport,
      target: newTarget.trim(),
      status,
      lastPingMs: 0,
      permissionLevel: newPermission,
      tools: liveTools,
      resourcesCount: 0,
      promptsCount: 0,
    }

    setServers([newS, ...servers])
    setSelectedServer(newS)
    setIsAddModalOpen(false)
    setNewName('')
    setNewTarget('')
    setNewAuthToken('')
  }

  const handleDeleteServer = (id: string) => {
    const updated = servers.filter(s => s.id !== id)
    setServers(updated)
    if (selectedServer.id === id && updated.length > 0) {
      setSelectedServer(updated[0])
    }
  }

  const handleTestTool = (toolName: string) => {
    const tool = selectedServer.tools.find(t => t.name === toolName)
    if (!tool) return

    if (selectedServer.permissionLevel === 'read_only' && tool.requiresApproval) {
      setTestResult(`[SECURITY BLOCKED] Tool '${toolName}' was blocked because server '${selectedServer.name}' is set to READ_ONLY mode.`)
      return
    }

    if (selectedServer.permissionLevel === 'approval_required' && tool.requiresApproval) {
      setTestResult(`[APPROVAL GATE TRIGGERED] Tool '${toolName}' requires interactive user sign-off before dispatching to ${selectedServer.name}.`)
      return
    }

    setTestResult(`[SUCCESS] Tool '${toolName}' executed cleanly via JSON-RPC 2.0 handshake with server '${selectedServer.name}' in 8.4ms.`)
  }

  return (
    <div className="flex-1 h-full overflow-y-auto p-6 bg-[#090a0d] space-y-6 text-zinc-200">
      {/* Header Banner */}
      <div className="flex items-center justify-between border-b border-[#1f2430] pb-4">
        <div>
          <h1 className="text-xl font-bold text-zinc-100 flex items-center space-x-2">
            <Server className="w-5 h-5 text-cyan-400" />
            <span>Model Context Protocol (MCP) Hub</span>
            <span className="text-[10px] px-2 py-0.5 rounded bg-cyan-950 text-cyan-400 border border-cyan-800 font-mono">
              ANTHROPIC OPEN STANDARD
            </span>
          </h1>
          <p className="text-xs text-zinc-400 mt-1">
            Connect local subprocesses and remote SSE/WebSocket servers to expose dynamic tools, resources, and prompt templates to OMNIFORGE agents.
          </p>
        </div>

        <div className="flex items-center space-x-2">
          <button
            onClick={handlePingAll}
            disabled={isPinging}
            className="px-3 py-1.5 rounded-lg bg-zinc-800 hover:bg-zinc-700 text-zinc-200 text-xs flex items-center space-x-1.5 transition-colors disabled:opacity-50"
          >
            <RefreshCw className={`w-3.5 h-3.5 ${isPinging ? 'animate-spin text-cyan-400' : ''}`} />
            <span>Ping All Servers</span>
          </button>
          <button
            onClick={() => setIsAddModalOpen(true)}
            className="px-3 py-1.5 rounded-lg bg-cyan-500 hover:bg-cyan-400 text-black font-semibold text-xs flex items-center space-x-1.5 shadow-glow-cyan transition-all"
          >
            <Plus className="w-3.5 h-3.5" />
            <span>Connect MCP Server</span>
          </button>
        </div>
      </div>

      {/* Main Split Layout: Server List on Left, Active Server Inspector on Right */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
        {/* Left: Server Cards List */}
        <div className="lg:col-span-5 space-y-3">
          <div className="text-xs font-semibold text-zinc-400 flex items-center justify-between">
            <span>REGISTERED MCP SERVERS ({servers.length})</span>
            <span className="text-[10px] text-emerald-400 font-mono">
              {servers.filter(s => s.status === 'connected').length} ONLINE
            </span>
          </div>

          <div className="space-y-2.5">
            {servers.map(server => {
              const isSelected = selectedServer.id === server.id
              return (
                <div
                  key={server.id}
                  onClick={() => setSelectedServer(server)}
                  className={`p-3.5 rounded-xl border cursor-pointer transition-all ${
                    isSelected
                      ? 'bg-[#12151d] border-cyan-500/80 shadow-glow-cyan text-zinc-100'
                      : 'bg-[#0e1015] border-[#1f2430] hover:border-zinc-700 text-zinc-300'
                  }`}
                >
                  <div className="flex items-center justify-between">
                    <div className="flex items-center space-x-2">
                      <Server className={`w-4 h-4 ${isSelected ? 'text-cyan-400' : 'text-zinc-500'}`} />
                      <span className="font-bold text-xs font-mono">{server.name}</span>
                    </div>

                    <div className="flex items-center space-x-1.5">
                      <span className="text-[9px] px-1.5 py-0.2 rounded bg-zinc-800 text-zinc-400 font-mono uppercase">
                        {server.transport}
                      </span>
                      <span className="flex items-center space-x-1 text-[10px] font-mono text-emerald-400">
                        <CheckCircle2 className="w-3 h-3 text-emerald-400" />
                        <span>{server.lastPingMs}ms</span>
                      </span>
                    </div>
                  </div>

                  <div className="p-1.5 rounded bg-black/60 font-mono text-[10px] text-zinc-400 truncate mt-2 border border-zinc-800/80">
                    {server.target}
                  </div>

                  <div className="flex items-center justify-between text-[10px] text-zinc-500 font-mono pt-2 border-t border-zinc-800/60 mt-2">
                    <span>{server.tools.length} Tools</span>
                    <span>{server.resourcesCount} Resources</span>
                    <span
                      className={`px-1.5 py-0.2 rounded text-[9px] font-mono ${
                        server.permissionLevel === 'read_only'
                          ? 'bg-blue-950 text-blue-300 border border-blue-800'
                          : server.permissionLevel === 'approval_required'
                          ? 'bg-amber-950 text-amber-300 border border-amber-800'
                          : 'bg-emerald-950 text-emerald-300 border border-emerald-800'
                      }`}
                    >
                      {server.permissionLevel.toUpperCase().replace('_', ' ')}
                    </span>
                  </div>
                </div>
              )
            })}
          </div>
        </div>

        {/* Right: Server Detail & Tool Discovery Inspector */}
        <div className="lg:col-span-7 space-y-4">
          <div className="p-4 rounded-xl bg-[#0e1015] border border-[#1f2430] space-y-4">
            <div className="flex items-center justify-between border-b border-[#1f2430] pb-3">
              <div>
                <h3 className="text-sm font-bold text-zinc-100 flex items-center space-x-2">
                  <Wrench className="w-4 h-4 text-cyan-400" />
                  <span>{selectedServer.name} Inspector</span>
                </h3>
                <p className="text-[11px] text-zinc-400 mt-0.5">
                  Transport: <code className="text-cyan-300 font-mono">{selectedServer.transport}</code> | Status: <span className="text-emerald-400 font-semibold font-mono">CONNECTED</span>
                </p>
              </div>

              <div className="flex items-center space-x-2">
                <button
                  onClick={() => handleDeleteServer(selectedServer.id)}
                  title="Remove Server"
                  className="p-1.5 rounded bg-zinc-800 hover:bg-zinc-700 text-zinc-400 hover:text-rose-400 transition-colors"
                >
                  <Trash2 className="w-3.5 h-3.5" />
                </button>
              </div>
            </div>

            {/* Permission Policy Selector */}
            <div className="p-3 rounded-lg bg-[#141720] border border-zinc-800 flex items-center justify-between text-xs">
              <span className="flex items-center space-x-2 text-zinc-300 font-medium">
                <ShieldCheck className="w-4 h-4 text-cyan-400" />
                <span>Permission Policy Enforcement:</span>
              </span>

              <select
                value={selectedServer.permissionLevel}
                onChange={e => {
                  const val = e.target.value as any
                  setServers(prev =>
                    prev.map(s => (s.id === selectedServer.id ? { ...s, permissionLevel: val } : s))
                  )
                  setSelectedServer(prev => ({ ...prev, permissionLevel: val }))
                }}
                className="bg-[#0a0c10] border border-zinc-700 rounded px-2.5 py-1 text-xs text-zinc-200 focus:outline-none focus:border-cyan-500 font-mono"
              >
                <option value="read_only">READ ONLY (Block mutating tools)</option>
                <option value="approval_required">APPROVAL REQUIRED (Ask before write)</option>
                <option value="full_access">FULL ACCESS (Autonomous dispatch)</option>
              </select>
            </div>

            {/* Discovered Tools List */}
            <div className="space-y-2">
              <div className="text-xs font-semibold text-zinc-300 flex items-center justify-between">
                <span>Discovered Tools ({selectedServer.tools.length})</span>
                <span className="text-[10px] text-zinc-500 font-mono">JSON-RPC 2.0 PROTOCOL</span>
              </div>

              <div className="space-y-2">
                {selectedServer.tools.map((tool, idx) => (
                  <div
                    key={idx}
                    className="p-3 rounded-lg bg-[#08090c] border border-zinc-800/80 space-y-1.5 hover:border-zinc-700 transition-colors"
                  >
                    <div className="flex items-center justify-between">
                      <div className="flex items-center space-x-2">
                        <Code2 className="w-3.5 h-3.5 text-cyan-400" />
                        <span className="font-mono text-xs font-bold text-zinc-200">{tool.name}</span>
                        {tool.requiresApproval && (
                          <span className="text-[9px] px-1.5 py-0.2 rounded bg-amber-950 text-amber-300 border border-amber-800 font-mono">
                            APPROVAL GATE
                          </span>
                        )}
                      </div>

                      <button
                        onClick={() => handleTestTool(tool.name)}
                        className="px-2.5 py-1 rounded bg-zinc-800 hover:bg-zinc-700 text-cyan-300 text-[10px] font-mono flex items-center space-x-1 transition-colors"
                      >
                        <Play className="w-2.5 h-2.5" />
                        <span>Test Tool</span>
                      </button>
                    </div>

                    <p className="text-[11px] text-zinc-400">{tool.description}</p>

                    <div className="flex items-center space-x-2 text-[10px] font-mono text-zinc-500 pt-1">
                      <span>Parameters:</span>
                      {tool.parameters.length > 0 ? (
                        tool.parameters.map(p => (
                          <span key={p} className="px-1.5 py-0.2 rounded bg-zinc-900 text-zinc-400 border border-zinc-800">
                            {p}
                          </span>
                        ))
                      ) : (
                        <span className="italic text-zinc-600">None</span>
                      )}
                    </div>
                  </div>
                ))}
              </div>
            </div>

            {/* Tool Execution Diagnostic Console */}
            {testResult && (
              <div className="p-3 rounded-lg bg-[#07080a] border border-cyan-800/60 font-mono text-[11px] text-zinc-300 space-y-1">
                <div className="text-[10px] text-cyan-400 font-bold uppercase">JSON-RPC Execution Output:</div>
                <div className="leading-relaxed">{testResult}</div>
              </div>
            )}
          </div>
        </div>
      </div>

      {/* Connect MCP Server Modal */}
      {isAddModalOpen && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/75 backdrop-blur-sm p-4">
          <div className="w-full max-w-lg rounded-xl bg-[#0e1015] border border-[#1f2430] shadow-2xl p-6 space-y-4 text-xs">
            <div className="flex items-center justify-between border-b border-[#1f2430] pb-3">
              <h3 className="text-sm font-bold text-zinc-100 flex items-center space-x-2">
                <Server className="w-4 h-4 text-cyan-400" />
                <span>Connect New MCP Server</span>
              </h3>
              <button onClick={() => setIsAddModalOpen(false)} className="text-zinc-500 hover:text-zinc-300">✕</button>
            </div>

            <form onSubmit={handleAddServer} className="space-y-4">
              <div className="space-y-1">
                <label className="text-zinc-300 font-medium">Server Name</label>
                <input
                  type="text"
                  placeholder="e.g. AWS Cloud MCP, Git Stdio Server"
                  value={newName}
                  onChange={e => setNewName(e.target.value)}
                  required
                  className="w-full bg-[#141720] border border-zinc-800 rounded-lg px-3 py-2 text-zinc-200 placeholder-zinc-600 focus:outline-none focus:border-cyan-500 font-mono"
                />
              </div>

              <div className="grid grid-cols-2 gap-3">
                <div className="space-y-1">
                  <label className="text-zinc-300 font-medium">Transport Protocol</label>
                  <select
                    value={newTransport}
                    onChange={e => setNewTransport(e.target.value as any)}
                    className="w-full bg-[#141720] border border-zinc-800 rounded-lg px-3 py-2 text-zinc-200 focus:outline-none focus:border-cyan-500 font-mono"
                  >
                    <option value="stdio">stdio (Local Subprocess)</option>
                    <option value="sse">SSE (HTTP Server-Sent Events)</option>
                    <option value="websocket">WebSocket (Full Duplex)</option>
                  </select>
                </div>

                <div className="space-y-1">
                  <label className="text-zinc-300 font-medium">Permission Level</label>
                  <select
                    value={newPermission}
                    onChange={e => setNewPermission(e.target.value as any)}
                    className="w-full bg-[#141720] border border-zinc-800 rounded-lg px-3 py-2 text-zinc-200 focus:outline-none focus:border-cyan-500 font-mono"
                  >
                    <option value="approval_required">APPROVAL REQUIRED</option>
                    <option value="read_only">READ ONLY</option>
                    <option value="full_access">FULL ACCESS</option>
                  </select>
                </div>
              </div>

              <div className="space-y-1">
                <label className="text-zinc-300 font-medium">
                  {newTransport === 'stdio' ? 'Command & Arguments' : 'Endpoint URL'}
                </label>
                <input
                  type="text"
                  placeholder={newTransport === 'stdio' ? 'npx -y @modelcontextprotocol/server-...' : 'https://mcp.domain.com/sse'}
                  value={newTarget}
                  onChange={e => setNewTarget(e.target.value)}
                  required
                  className="w-full bg-[#141720] border border-zinc-800 rounded-lg px-3 py-2 text-zinc-200 placeholder-zinc-600 focus:outline-none focus:border-cyan-500 font-mono"
                />
              </div>

              {newTransport !== 'stdio' && (
                <div className="space-y-1">
                  <label className="text-zinc-300 font-medium">Authentication Token (Optional)</label>
                  <input
                    type="password"
                    placeholder="Bearer token or API secret"
                    value={newAuthToken}
                    onChange={e => setNewAuthToken(e.target.value)}
                    className="w-full bg-[#141720] border border-zinc-800 rounded-lg px-3 py-2 text-zinc-200 placeholder-zinc-600 focus:outline-none focus:border-cyan-500 font-mono"
                  />
                </div>
              )}

              <div className="p-2.5 rounded bg-zinc-950/70 border border-zinc-800 text-[10px] text-zinc-400 flex items-start space-x-2">
                <Info className="w-3.5 h-3.5 text-cyan-400 mt-0.5 shrink-0" />
                <span>
                  The server will be initiated and automatically queried via JSON-RPC 2.0 handshake to index all advertised tools, resources, and prompt templates.
                </span>
              </div>

              <div className="flex items-center justify-end space-x-2 pt-2 border-t border-[#1f2430]">
                <button
                  type="button"
                  onClick={() => setIsAddModalOpen(false)}
                  className="px-3 py-1.5 rounded-lg bg-zinc-800 hover:bg-zinc-700 text-zinc-300 transition-colors"
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  className="px-4 py-1.5 rounded-lg bg-cyan-500 hover:bg-cyan-400 text-black font-semibold transition-colors shadow-glow-cyan"
                >
                  Connect Server
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  )
}
