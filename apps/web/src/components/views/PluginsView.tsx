import React, { useState } from 'react'
import {
  Puzzle,
  Plus,
  CheckCircle2,
  XCircle,
  Shield,
  ShieldAlert,
  ShieldCheck,
  Download,
  ExternalLink,
  Search,
  Sliders,
  Trash2,
  RefreshCw,
  GitBranch,
  Bot,
  Wrench,
  Cpu,
  Cable,
  Workflow,
  Layout,
  Lock,
  Code2,
  Info,
  Check,
  Upload
} from 'lucide-react'

export type PluginType = 'agent' | 'tool' | 'provider' | 'connector' | 'workflow' | 'ui_extension'

interface PluginItemUI {
  id: string
  name: string
  version: string
  author: string
  description: string
  pluginType: PluginType
  isInstalled: boolean
  isEnabled: boolean
  isVerified: boolean
  permissions: string[]
  availableUpdate?: string
  source: 'official' | 'community' | 'git' | 'custom'
  settings?: Record<string, any>
  tags: string[]
}

const MARKETPLACE_PLUGINS: PluginItemUI[] = [
  // 1. Agent Plugins
  {
    id: 'code-reviewer-pro',
    name: 'Code Reviewer Pro Agent',
    version: '1.2.0',
    author: 'OMNIFORGE Official',
    description: 'Autonomous code review agent that enforces clean architecture, identifies code smells, and checks performance regressions.',
    pluginType: 'agent',
    isInstalled: true,
    isEnabled: true,
    isVerified: true,
    permissions: ['filesystem:read'],
    source: 'official',
    tags: ['review', 'architecture', 'agent'],
    settings: { strictness: 'medium', max_file_lines: 800 },
  },
  {
    id: 'security-auditor-agent',
    name: 'Security Auditor Agent',
    version: '1.0.4',
    author: 'CyberSec Labs',
    description: 'Deep security scanner checking for OWASP Top 10 vulnerabilities, leaked secrets, and insecure dependencies.',
    pluginType: 'agent',
    isInstalled: true,
    isEnabled: true,
    isVerified: true,
    permissions: ['filesystem:read', 'network:outbound'],
    availableUpdate: '1.1.0',
    source: 'community',
    tags: ['security', 'audit', 'owasp'],
    settings: { scan_depth: 'deep', fail_on_high: true },
  },

  // 2. Tool Plugins
  {
    id: 'ast-refactor-tool',
    name: 'AST Refactor Engine',
    version: '2.1.0',
    author: 'RefactorTools Inc',
    description: 'Python and TypeScript syntax tree transformer for automated cross-file renames and dead code elimination.',
    pluginType: 'tool',
    isInstalled: true,
    isEnabled: true,
    isVerified: true,
    permissions: ['filesystem:read', 'filesystem:write'],
    source: 'community',
    tags: ['ast', 'refactoring', 'tools'],
  },
  {
    id: 'mermaid-diagram-generator',
    name: 'Mermaid Diagram Synthesizer',
    version: '1.0.1',
    author: 'Open Source Community',
    description: 'Generates architecture flowcharts, sequence diagrams, and class diagrams directly from repository code.',
    pluginType: 'tool',
    isInstalled: false,
    isEnabled: false,
    isVerified: false,
    permissions: ['filesystem:read'],
    source: 'community',
    tags: ['diagram', 'mermaid', 'visualization'],
  },

  // 3. Provider Plugins
  {
    id: 'anthropic-claude-enterprise',
    name: 'Claude Enterprise Gateway',
    version: '1.1.0',
    author: 'OMNIFORGE Official',
    description: 'Dedicated enterprise throughput gateway for Anthropic Claude 3.5 Sonnet and Opus models.',
    pluginType: 'provider',
    isInstalled: true,
    isEnabled: true,
    isVerified: true,
    permissions: ['network:outbound'],
    source: 'official',
    tags: ['anthropic', 'claude', 'enterprise'],
  },
  {
    id: 'deepseek-r1-gateway',
    name: 'DeepSeek R1 Reasoner Plugin',
    version: '1.0.0',
    author: 'DeepSeek Community',
    description: 'Adds specialized reasoning chain streaming and prompt wrappers for DeepSeek R1 models.',
    pluginType: 'provider',
    isInstalled: false,
    isEnabled: false,
    isVerified: true,
    permissions: ['network:outbound'],
    source: 'community',
    tags: ['deepseek', 'reasoning', 'r1'],
  },

  // 4. Connector Plugins
  {
    id: 'linear-issue-tracker',
    name: 'Linear Issue Tracker Sync',
    version: '1.3.0',
    author: 'Productivity Guild',
    description: 'Two-way synchronization between OMNIFORGE agent task DAGs and Linear issues and cycles.',
    pluginType: 'connector',
    isInstalled: true,
    isEnabled: true,
    isVerified: true,
    permissions: ['network:outbound'],
    source: 'community',
    tags: ['linear', 'issues', 'project-management'],
  },
  {
    id: 'sentry-error-sync',
    name: 'Sentry Error Monitoring Sync',
    version: '1.0.0',
    author: 'Observability Team',
    description: 'Pulls runtime exceptions from Sentry directly into the OMNIFORGE Autonomous Debugger.',
    pluginType: 'connector',
    isInstalled: false,
    isEnabled: false,
    isVerified: false,
    permissions: ['network:outbound'],
    source: 'community',
    tags: ['sentry', 'errors', 'debugger'],
  },

  // 5. Workflow Plugins
  {
    id: 'cicd-github-actions-builder',
    name: 'GitHub Actions CI/CD Builder',
    version: '1.0.2',
    author: 'DevOps Experts',
    description: 'Pre-configured autonomous workflow for generating multi-stage build, test, and release YAML pipelines.',
    pluginType: 'workflow',
    isInstalled: false,
    isEnabled: false,
    isVerified: true,
    permissions: ['filesystem:read', 'filesystem:write'],
    source: 'community',
    tags: ['ci/cd', 'github-actions', 'devops'],
  },

  // 6. UI Extensions
  {
    id: 'git-graph-visualizer',
    name: 'Git Graph Visualizer',
    version: '1.5.0',
    author: 'UI Innovators',
    description: 'Interactive visual commit graph with branch topology, tags, and stash inspectors in the workspace.',
    pluginType: 'ui_extension',
    isInstalled: true,
    isEnabled: true,
    isVerified: true,
    permissions: ['filesystem:read', 'terminal:execute'],
    source: 'community',
    tags: ['git', 'ui', 'graph'],
  },
]

export const PluginsView: React.FC = () => {
  const [plugins, setPlugins] = useState<PluginItemUI[]>(MARKETPLACE_PLUGINS)
  const [activeTab, setActiveTab] = useState<'marketplace' | 'installed' | 'audit' | 'scaffold'>('marketplace')
  const [selectedType, setSelectedType] = useState<string>('all')
  const [searchQuery, setSearchQuery] = useState('')
  const [inspectingPlugin, setInspectingPlugin] = useState<PluginItemUI | null>(null)

  // Scaffold Form State
  const [scaffoldId, setScaffoldId] = useState('')
  const [scaffoldName, setScaffoldName] = useState('')
  const [scaffoldType, setScaffoldType] = useState<PluginType>('tool')
  const [scaffoldAuthor, setScaffoldAuthor] = useState('')
  const [scaffoldDesc, setScaffoldDesc] = useState('')
  const [scaffoldCreated, setScaffoldCreated] = useState<boolean>(false)

  // Git Import State
  const [gitRepoUrl, setGitRepoUrl] = useState('')
  const [isImporting, setIsImporting] = useState(false)

  const handleInstallToggle = (id: string) => {
    setPlugins(prev =>
      prev.map(p => {
        if (p.id === id) {
          const nextState = !p.isInstalled
          return {
            ...p,
            isInstalled: nextState,
            isEnabled: nextState ? true : false,
          }
        }
        return p
      })
    )
  }

  const handleEnableToggle = (id: string) => {
    setPlugins(prev =>
      prev.map(p => (p.id === id ? { ...p, isEnabled: !p.isEnabled } : p))
    )
  }

  const handleUpdate = (id: string) => {
    setPlugins(prev =>
      prev.map(p => {
        if (p.id === id && p.availableUpdate) {
          return {
            ...p,
            version: p.availableUpdate,
            availableUpdate: undefined,
          }
        }
        return p
      })
    )
  }

  const handleScaffoldSubmit = (e: React.FormEvent) => {
    e.preventDefault()
    if (!scaffoldId.trim() || !scaffoldName.trim()) return

    const newPlugin: PluginItemUI = {
      id: scaffoldId.toLowerCase().replace(/\s+/g, '-'),
      name: scaffoldName,
      version: '0.1.0',
      author: scaffoldAuthor || 'Developer',
      description: scaffoldDesc || 'Custom OMNIFORGE plugin.',
      pluginType: scaffoldType,
      isInstalled: true,
      isEnabled: true,
      isVerified: false,
      permissions: ['filesystem:read'],
      source: 'custom',
      tags: ['custom', scaffoldType],
    }

    setPlugins([newPlugin, ...plugins])
    setScaffoldCreated(true)
    setTimeout(() => {
      setScaffoldCreated(false)
      setActiveTab('installed')
      setScaffoldId('')
      setScaffoldName('')
      setScaffoldDesc('')
    }, 1200)
  }

  const handleImportGit = async (e: React.FormEvent) => {
    e.preventDefault()
    if (!gitRepoUrl.trim()) return
    setIsImporting(true)
    await new Promise(r => setTimeout(r, 800))

    const cleanUrl = gitRepoUrl.replace(/\/$/, '')
    const repoSlug = cleanUrl.split('/').pop()?.replace('.git', '') || 'community-tool'

    const imported: PluginItemUI = {
      id: `imported-${repoSlug.toLowerCase()}`,
      name: repoSlug.replace(/-/g, ' ').toUpperCase(),
      version: '1.0.0',
      author: 'Git Community',
      description: `Imported repository extension from ${gitRepoUrl}`,
      pluginType: 'tool',
      isInstalled: true,
      isEnabled: true,
      isVerified: false,
      permissions: ['filesystem:read'],
      source: 'git',
      tags: ['imported', 'git'],
    }

    setPlugins([imported, ...plugins])
    setIsImporting(false)
    setGitRepoUrl('')
    setActiveTab('installed')
  }

  const filteredPlugins = plugins.filter(p => {
    if (activeTab === 'installed' && !p.isInstalled) return false
    if (selectedType !== 'all' && p.pluginType !== selectedType) return false
    if (searchQuery) {
      const q = searchQuery.toLowerCase()
      return (
        p.name.toLowerCase().includes(q) ||
        p.description.toLowerCase().includes(q) ||
        p.tags.some(t => t.toLowerCase().includes(q))
      )
    }
    return true
  })

  const getCategoryIcon = (type: PluginType) => {
    switch (type) {
      case 'agent': return Bot
      case 'tool': return Wrench
      case 'provider': return Cpu
      case 'connector': return Cable
      case 'workflow': return Workflow
      case 'ui_extension': return Layout
    }
  }

  return (
    <div className="flex-1 h-full overflow-y-auto p-6 bg-[#090a0d] space-y-6 text-zinc-200">
      {/* Header Banner */}
      <div className="flex items-center justify-between border-b border-[#1f2430] pb-4">
        <div>
          <h1 className="text-xl font-bold text-zinc-100 flex items-center space-x-2">
            <Puzzle className="w-5 h-5 text-cyan-400" />
            <span>Plugin Ecosystem & Marketplace</span>
            <span className="text-[10px] px-2 py-0.5 rounded bg-cyan-950 text-cyan-400 border border-cyan-800 font-mono">
              EXTENSIBLE ARCHITECTURE
            </span>
          </h1>
          <p className="text-xs text-zinc-400 mt-1">
            Discover, install, configure, and isolate community plugins across Agents, Tools, Providers, Connectors, Workflows, and UI Extensions.
          </p>
        </div>

        <div className="flex items-center space-x-2 text-xs font-mono">
          <span className="text-zinc-400">Sandbox Isolation:</span>
          <span className="text-emerald-400 font-semibold flex items-center space-x-1">
            <ShieldCheck className="w-3.5 h-3.5" />
            <span>ENFORCED</span>
          </span>
        </div>
      </div>

      {/* Main Tab Navigation */}
      <div className="flex items-center space-x-2 border-b border-[#1f2430] pb-3">
        <button
          onClick={() => setActiveTab('marketplace')}
          className={`px-3 py-1.5 rounded-lg text-xs font-medium flex items-center space-x-2 transition-all ${
            activeTab === 'marketplace'
              ? 'bg-zinc-800 text-cyan-400 border border-zinc-700 shadow-sm'
              : 'text-zinc-400 hover:text-zinc-200 hover:bg-zinc-900/60'
          }`}
        >
          <Puzzle className="w-3.5 h-3.5" />
          <span>Marketplace Catalog ({plugins.length})</span>
        </button>

        <button
          onClick={() => setActiveTab('installed')}
          className={`px-3 py-1.5 rounded-lg text-xs font-medium flex items-center space-x-2 transition-all ${
            activeTab === 'installed'
              ? 'bg-zinc-800 text-emerald-400 border border-zinc-700 shadow-sm'
              : 'text-zinc-400 hover:text-zinc-200 hover:bg-zinc-900/60'
          }`}
        >
          <CheckCircle2 className="w-3.5 h-3.5" />
          <span>Installed Plugins ({plugins.filter(p => p.isInstalled).length})</span>
        </button>

        <button
          onClick={() => setActiveTab('audit')}
          className={`px-3 py-1.5 rounded-lg text-xs font-medium flex items-center space-x-2 transition-all ${
            activeTab === 'audit'
              ? 'bg-zinc-800 text-amber-400 border border-zinc-700 shadow-sm'
              : 'text-zinc-400 hover:text-zinc-200 hover:bg-zinc-900/60'
          }`}
        >
          <Shield className="w-3.5 h-3.5" />
          <span>Permissions Auditor</span>
        </button>

        <button
          onClick={() => setActiveTab('scaffold')}
          className={`px-3 py-1.5 rounded-lg text-xs font-medium flex items-center space-x-2 transition-all ${
            activeTab === 'scaffold'
              ? 'bg-zinc-800 text-purple-400 border border-zinc-700 shadow-sm'
              : 'text-zinc-400 hover:text-zinc-200 hover:bg-zinc-900/60'
          }`}
        >
          <Code2 className="w-3.5 h-3.5" />
          <span>Custom Plugin Creator & Git Import</span>
        </button>
      </div>

      {/* Sub-Views */}
      {(activeTab === 'marketplace' || activeTab === 'installed') && (
        <div className="space-y-4">
          {/* Filters & Search Strip */}
          <div className="flex flex-col sm:flex-row items-center justify-between gap-3">
            <div className="flex items-center space-x-1.5 overflow-x-auto w-full sm:w-auto pb-1">
              {[
                { id: 'all', label: 'All Categories' },
                { id: 'agent', label: 'Agents' },
                { id: 'tool', label: 'Tools' },
                { id: 'provider', label: 'Providers' },
                { id: 'connector', label: 'Connectors' },
                { id: 'workflow', label: 'Workflows' },
                { id: 'ui_extension', label: 'UI Extensions' },
              ].map(typeTab => (
                <button
                  key={typeTab.id}
                  onClick={() => setSelectedType(typeTab.id)}
                  className={`px-3 py-1 rounded-lg text-xs font-medium transition-all ${
                    selectedType === typeTab.id
                      ? 'bg-cyan-950 text-cyan-300 border border-cyan-800 shadow-sm'
                      : 'bg-[#0e1015] border border-[#1f2430] text-zinc-400 hover:text-zinc-200'
                  }`}
                >
                  {typeTab.label}
                </button>
              ))}
            </div>

            <div className="relative w-full sm:w-72">
              <Search className="w-3.5 h-3.5 absolute left-3 top-2.5 text-zinc-500" />
              <input
                type="text"
                placeholder="Search plugins and keywords..."
                value={searchQuery}
                onChange={e => setSearchQuery(e.target.value)}
                className="w-full bg-[#0e1015] border border-[#1f2430] rounded-lg pl-9 pr-3 py-1.5 text-xs text-zinc-200 placeholder-zinc-600 focus:outline-none focus:border-cyan-500 font-mono"
              />
            </div>
          </div>

          {/* Plugins Grid */}
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
            {filteredPlugins.map(plugin => {
              const Icon = getCategoryIcon(plugin.pluginType)
              return (
                <div
                  key={plugin.id}
                  className="p-4 rounded-xl bg-[#0e1015] border border-[#1f2430] space-y-3 hover:border-zinc-700 transition-all flex flex-col justify-between"
                >
                  <div>
                    <div className="flex items-center justify-between">
                      <div className="flex items-center space-x-2.5">
                        <div className="p-2 rounded-lg bg-zinc-900 border border-zinc-800 text-cyan-400">
                          <Icon className="w-4 h-4" />
                        </div>
                        <div>
                          <div className="flex items-center space-x-1.5">
                            <h3 className="font-bold text-xs text-zinc-100">{plugin.name}</h3>
                            {plugin.isVerified && (
                              <span title="Verified by OMNIFORGE">
                                <CheckCircle2 className="w-3 h-3 text-cyan-400" />
                              </span>
                            )}
                          </div>
                          <div className="flex items-center space-x-1.5 mt-0.5">
                            <span className="text-[10px] text-zinc-500 font-mono">v{plugin.version}</span>
                            <span className="text-[9px] px-1.5 py-0.2 rounded bg-zinc-800 text-zinc-400 font-mono uppercase">
                              {plugin.pluginType.replace('_', ' ')}
                            </span>
                          </div>
                        </div>
                      </div>

                      {plugin.availableUpdate && (
                        <button
                          onClick={() => handleUpdate(plugin.id)}
                          className="px-2 py-0.5 rounded bg-emerald-950 text-emerald-300 border border-emerald-800 text-[10px] font-mono flex items-center space-x-1 hover:bg-emerald-900"
                        >
                          <RefreshCw className="w-2.5 h-2.5" />
                          <span>Update ({plugin.availableUpdate})</span>
                        </button>
                      )}
                    </div>

                    <p className="text-[11px] text-zinc-400 mt-2.5 leading-relaxed">
                      {plugin.description}
                    </p>

                    <div className="flex flex-wrap gap-1 mt-3">
                      {plugin.tags.map(t => (
                        <span key={t} className="text-[9px] px-1.5 py-0.2 rounded bg-black/60 text-zinc-400 border border-zinc-800/80 font-mono">
                          #{t}
                        </span>
                      ))}
                    </div>
                  </div>

                  <div className="pt-3 border-t border-zinc-800/60 flex items-center justify-between">
                    <span className="text-[10px] text-zinc-500">By {plugin.author}</span>

                    <div className="flex items-center space-x-2">
                      <button
                        onClick={() => setInspectingPlugin(plugin)}
                        className="p-1.5 rounded hover:bg-zinc-800 text-zinc-400 hover:text-zinc-200 transition-colors"
                        title="Configure Settings & Permissions"
                      >
                        <Sliders className="w-3.5 h-3.5" />
                      </button>

                      {plugin.isInstalled ? (
                        <div className="flex items-center space-x-2">
                          <label className="flex items-center space-x-1.5 cursor-pointer">
                            <span className="text-[10px] font-mono text-zinc-400">
                              {plugin.isEnabled ? 'ON' : 'OFF'}
                            </span>
                            <input
                              type="checkbox"
                              checked={plugin.isEnabled}
                              onChange={() => handleEnableToggle(plugin.id)}
                              className="rounded bg-zinc-800 border-zinc-700 text-cyan-400 focus:ring-0"
                            />
                          </label>

                          <button
                            onClick={() => handleInstallToggle(plugin.id)}
                            className="px-2 py-1 rounded bg-zinc-900 hover:bg-rose-950/60 text-zinc-400 hover:text-rose-400 border border-zinc-800 text-[10px] font-mono transition-colors"
                          >
                            Uninstall
                          </button>
                        </div>
                      ) : (
                        <button
                          onClick={() => handleInstallToggle(plugin.id)}
                          className="px-3 py-1 rounded-lg bg-cyan-500 hover:bg-cyan-400 text-black font-semibold text-xs flex items-center space-x-1 shadow-glow-cyan transition-all"
                        >
                          <Download className="w-3 h-3" />
                          <span>Install</span>
                        </button>
                      )}
                    </div>
                  </div>
                </div>
              )
            })}
          </div>
        </div>
      )}

      {/* Permissions Auditor View */}
      {activeTab === 'audit' && (
        <div className="space-y-4">
          <div className="p-4 rounded-xl bg-gradient-to-r from-amber-950/30 via-zinc-900 to-zinc-900 border border-amber-800/40 flex items-start space-x-3.5">
            <ShieldAlert className="w-5 h-5 text-amber-400 mt-0.5 shrink-0" />
            <div className="space-y-1 text-xs">
              <div className="font-semibold text-zinc-100 flex items-center space-x-2">
                <span>Plugin Capability Isolation & Risk Assessment</span>
                <span className="text-[9px] px-1.5 py-0.2 rounded bg-amber-900/60 text-amber-300 font-mono">
                  SECURITY POLICY
                </span>
              </div>
              <p className="text-zinc-300 leading-relaxed">
                Untrusted plugins run in a restricted sandbox context. They cannot execute filesystem writes, outbound network calls, or terminal processes unless explicitly declared in their manifest and granted by the user.
              </p>
            </div>
          </div>

          <div className="border border-[#1f2430] rounded-xl overflow-hidden bg-[#0c0e12]">
            <table className="w-full text-left text-xs text-zinc-300">
              <thead className="bg-[#12151b] border-b border-[#1f2430] text-[11px] font-semibold text-zinc-400 uppercase tracking-wider">
                <tr>
                  <th className="py-3 px-4">Plugin</th>
                  <th className="py-3 px-4">Type</th>
                  <th className="py-3 px-4">Filesystem Read</th>
                  <th className="py-3 px-4">Filesystem Write</th>
                  <th className="py-3 px-4">Outbound Network</th>
                  <th className="py-3 px-4">Terminal Execution</th>
                  <th className="py-3 px-4 text-right">Risk Level</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-[#181c24]">
                {plugins.filter(p => p.isInstalled).map(p => {
                  const hasFsWrite = p.permissions.includes('filesystem:write')
                  const hasNet = p.permissions.includes('network:outbound')
                  const hasTerminal = p.permissions.includes('terminal:execute')
                  const isElevated = hasFsWrite || hasTerminal
                  return (
                    <tr key={p.id} className="hover:bg-zinc-900/40 transition-colors">
                      <td className="py-3 px-4 font-semibold text-zinc-100">{p.name}</td>
                      <td className="py-3 px-4 text-[10px] font-mono uppercase text-zinc-400">{p.pluginType}</td>
                      <td className="py-3 px-4">
                        {p.permissions.includes('filesystem:read') ? (
                          <span className="text-emerald-400 font-mono text-[11px]">✓ GRANTED</span>
                        ) : (
                          <span className="text-zinc-600 font-mono text-[11px]">—</span>
                        )}
                      </td>
                      <td className="py-3 px-4">
                        {hasFsWrite ? (
                          <span className="text-amber-400 font-mono text-[11px]">⚠ ELEVATED</span>
                        ) : (
                          <span className="text-zinc-600 font-mono text-[11px]">—</span>
                        )}
                      </td>
                      <td className="py-3 px-4">
                        {hasNet ? (
                          <span className="text-cyan-400 font-mono text-[11px]">✓ ALLOWED</span>
                        ) : (
                          <span className="text-zinc-600 font-mono text-[11px]">—</span>
                        )}
                      </td>
                      <td className="py-3 px-4">
                        {hasTerminal ? (
                          <span className="text-rose-400 font-mono text-[11px]">⚡ HIGH RISK</span>
                        ) : (
                          <span className="text-zinc-600 font-mono text-[11px]">—</span>
                        )}
                      </td>
                      <td className="py-3 px-4 text-right">
                        <span
                          className={`px-2 py-0.5 rounded text-[10px] font-mono ${
                            isElevated
                              ? 'bg-amber-950 text-amber-300 border border-amber-800'
                              : 'bg-emerald-950 text-emerald-300 border border-emerald-800'
                          }`}
                        >
                          {isElevated ? 'ELEVATED' : 'STANDARD'}
                        </span>
                      </td>
                    </tr>
                  )
                })}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {/* Custom Plugin Creator & Git Importer */}
      {activeTab === 'scaffold' && (
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
          {/* Scaffold Form */}
          <div className="p-5 rounded-xl bg-[#0e1015] border border-[#1f2430] space-y-4">
            <h3 className="text-sm font-bold text-zinc-100 flex items-center space-x-2 border-b border-[#1f2430] pb-3">
              <Code2 className="w-4 h-4 text-cyan-400" />
              <span>Create Custom Plugin Scaffold</span>
            </h3>

            <form onSubmit={handleScaffoldSubmit} className="space-y-4 text-xs">
              <div className="space-y-1">
                <label className="text-zinc-300 font-medium">Plugin Identifier (Slug)</label>
                <input
                  type="text"
                  placeholder="e.g. custom-linter-tool"
                  value={scaffoldId}
                  onChange={e => setScaffoldId(e.target.value)}
                  required
                  className="w-full bg-[#141720] border border-zinc-800 rounded-lg px-3 py-2 text-zinc-200 placeholder-zinc-600 focus:outline-none focus:border-cyan-500 font-mono"
                />
              </div>

              <div className="space-y-1">
                <label className="text-zinc-300 font-medium">Display Name</label>
                <input
                  type="text"
                  placeholder="e.g. Custom Linter Tool"
                  value={scaffoldName}
                  onChange={e => setScaffoldName(e.target.value)}
                  required
                  className="w-full bg-[#141720] border border-zinc-800 rounded-lg px-3 py-2 text-zinc-200 placeholder-zinc-600 focus:outline-none focus:border-cyan-500 font-mono"
                />
              </div>

              <div className="grid grid-cols-2 gap-3">
                <div className="space-y-1">
                  <label className="text-zinc-300 font-medium">Plugin Type</label>
                  <select
                    value={scaffoldType}
                    onChange={e => setScaffoldType(e.target.value as any)}
                    className="w-full bg-[#141720] border border-zinc-800 rounded-lg px-3 py-2 text-zinc-200 focus:outline-none focus:border-cyan-500 font-mono"
                  >
                    <option value="agent">Agent Plugin</option>
                    <option value="tool">Tool Plugin</option>
                    <option value="provider">Provider Plugin</option>
                    <option value="connector">Connector Plugin</option>
                    <option value="workflow">Workflow Plugin</option>
                    <option value="ui_extension">UI Extension</option>
                  </select>
                </div>

                <div className="space-y-1">
                  <label className="text-zinc-300 font-medium">Author</label>
                  <input
                    type="text"
                    placeholder="Your Name or Org"
                    value={scaffoldAuthor}
                    onChange={e => setScaffoldAuthor(e.target.value)}
                    className="w-full bg-[#141720] border border-zinc-800 rounded-lg px-3 py-2 text-zinc-200 placeholder-zinc-600 focus:outline-none focus:border-cyan-500 font-mono"
                  />
                </div>
              </div>

              <div className="space-y-1">
                <label className="text-zinc-300 font-medium">Description</label>
                <textarea
                  rows={2}
                  placeholder="Briefly describe what this plugin does..."
                  value={scaffoldDesc}
                  onChange={e => setScaffoldDesc(e.target.value)}
                  className="w-full bg-[#141720] border border-zinc-800 rounded-lg px-3 py-2 text-zinc-200 placeholder-zinc-600 focus:outline-none focus:border-cyan-500 font-mono"
                />
              </div>

              {scaffoldCreated && (
                <div className="p-2.5 rounded bg-emerald-950 border border-emerald-800 text-emerald-300 flex items-center space-x-2">
                  <CheckCircle2 className="w-4 h-4 text-emerald-400" />
                  <span>Custom plugin scaffold created successfully in `.omniforge/plugins/`!</span>
                </div>
              )}

              <button
                type="submit"
                className="w-full py-2 rounded-lg bg-cyan-500 hover:bg-cyan-400 text-black font-semibold text-xs flex items-center justify-center space-x-1.5 shadow-glow-cyan transition-all"
              >
                <Code2 className="w-3.5 h-3.5" />
                <span>Generate Plugin Scaffold</span>
              </button>
            </form>
          </div>

          {/* Git Importer */}
          <div className="p-5 rounded-xl bg-[#0e1015] border border-[#1f2430] space-y-4 flex flex-col justify-between">
            <div className="space-y-4">
              <h3 className="text-sm font-bold text-zinc-100 flex items-center space-x-2 border-b border-[#1f2430] pb-3">
                <GitBranch className="w-4 h-4 text-purple-400" />
                <span>Import Plugin from Git Repository</span>
              </h3>

              <p className="text-xs text-zinc-400 leading-relaxed">
                Clone and register open-source community plugins directly from GitHub, GitLab, or any remote Git URL containing an OMNIFORGE <code className="text-cyan-300 font-mono">manifest.json</code>.
              </p>

              <form onSubmit={handleImportGit} className="space-y-4 text-xs">
                <div className="space-y-1">
                  <label className="text-zinc-300 font-medium">Repository URL</label>
                  <input
                    type="url"
                    placeholder="https://github.com/organization/omniforge-plugin.git"
                    value={gitRepoUrl}
                    onChange={e => setGitRepoUrl(e.target.value)}
                    required
                    className="w-full bg-[#141720] border border-zinc-800 rounded-lg px-3 py-2 text-zinc-200 placeholder-zinc-600 focus:outline-none focus:border-purple-500 font-mono"
                  />
                </div>

                <div className="p-2.5 rounded bg-zinc-950/70 border border-zinc-800 text-[10px] text-zinc-400 flex items-start space-x-2">
                  <Info className="w-3.5 h-3.5 text-purple-400 mt-0.5 shrink-0" />
                  <span>
                    The repository's manifest will be inspected and validated against OMNIFORGE SemVer contracts before granting execution rights.
                  </span>
                </div>

                <button
                  type="submit"
                  disabled={isImporting}
                  className="w-full py-2 rounded-lg bg-purple-600 hover:bg-purple-500 text-white font-semibold text-xs flex items-center justify-center space-x-1.5 transition-all disabled:opacity-50"
                >
                  <Upload className={`w-3.5 h-3.5 ${isImporting ? 'animate-spin' : ''}`} />
                  <span>{isImporting ? 'Cloning & Validating...' : 'Import & Install from Git'}</span>
                </button>
              </form>
            </div>
          </div>
        </div>
      )}

      {/* Plugin Settings & Inspector Modal */}
      {inspectingPlugin && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/75 backdrop-blur-sm p-4">
          <div className="w-full max-w-lg rounded-xl bg-[#0e1015] border border-[#1f2430] shadow-2xl p-6 space-y-4 text-xs">
            <div className="flex items-center justify-between border-b border-[#1f2430] pb-3">
              <div>
                <h3 className="text-sm font-bold text-zinc-100 flex items-center space-x-2">
                  <Sliders className="w-4 h-4 text-cyan-400" />
                  <span>{inspectingPlugin.name} Settings</span>
                </h3>
                <p className="text-[10px] text-zinc-500 font-mono mt-0.5">
                  ID: {inspectingPlugin.id} | v{inspectingPlugin.version}
                </p>
              </div>
              <button onClick={() => setInspectingPlugin(null)} className="text-zinc-500 hover:text-zinc-300">✕</button>
            </div>

            <div className="space-y-3">
              <div className="text-xs font-semibold text-zinc-300">Permissions Requested:</div>
              <div className="flex flex-wrap gap-1.5">
                {inspectingPlugin.permissions.map(perm => (
                  <span key={perm} className="px-2 py-0.5 rounded bg-zinc-900 border border-zinc-800 font-mono text-[10px] text-cyan-300">
                    {perm}
                  </span>
                ))}
              </div>
            </div>

            {inspectingPlugin.settings && (
              <div className="space-y-2 pt-2 border-t border-[#1f2430]">
                <div className="text-xs font-semibold text-zinc-300">Configuration Properties:</div>
                <pre className="p-3 rounded-lg bg-black/60 border border-zinc-800 font-mono text-[11px] text-zinc-300 overflow-x-auto">
                  {JSON.stringify(inspectingPlugin.settings, null, 2)}
                </pre>
              </div>
            )}

            <div className="flex items-center justify-end space-x-2 pt-2 border-t border-[#1f2430]">
              <button
                onClick={() => setInspectingPlugin(null)}
                className="px-4 py-1.5 rounded-lg bg-cyan-500 hover:bg-cyan-400 text-black font-semibold transition-colors"
              >
                Save & Close
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  )
}
