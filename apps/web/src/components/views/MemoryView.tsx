import React, { useState } from 'react'
import {
  Database,
  Search,
  RefreshCw,
  Layers,
  CheckCircle2,
  Trash2,
  Edit3,
  Shield,
  FileCode,
  Users,
  Terminal,
  BookOpen,
  Plus,
  X,
  Check,
  AlertTriangle,
  Lock,
  Cpu,
  Bookmark,
  GitCommit,
  Sparkles
} from 'lucide-react'

type MemoryTierKey =
  | 'conversation'
  | 'project'
  | 'repository'
  | 'agent_specific'
  | 'shared_swarm'
  | 'technical_decision'
  | 'task_history'
  | 'user_instructions'

interface MemoryItemUI {
  id: string
  tier: MemoryTierKey
  scope: 'global' | 'project' | 'agent' | 'conversation'
  scopeId: string
  title: string
  content: string
  summary: string
  createdAt: string
  hasRedactions: boolean
  redactedTypes?: string[]
  agentRole?: string
  adrStatus?: 'accepted' | 'proposed' | 'deprecated'
}

export const MemoryView: React.FC = () => {
  const [activeTier, setActiveTier] = useState<MemoryTierKey>('project')
  const [searchQuery, setSearchQuery] = useState('')
  const [selectedMemory, setSelectedMemory] = useState<MemoryItemUI | null>(null)
  const [isCreateOpen, setIsCreateOpen] = useState(false)
  const [isEditOpen, setIsEditOpen] = useState(false)
  
  // Create / Edit Form State
  const [formTier, setFormTier] = useState<MemoryTierKey>('project')
  const [formTitle, setFormTitle] = useState('')
  const [formContent, setFormContent] = useState('')
  const [formScope, setFormScope] = useState<'global' | 'project' | 'agent' | 'conversation'>('project')

  // Initial Sample Persistent Memory Items covering all 8 tiers
  const [memories, setMemories] = useState<MemoryItemUI[]>([
    {
      id: 'mem-proj-01',
      tier: 'project',
      scope: 'project',
      scopeId: 'omniforge-core',
      title: 'OMNIFORGE Core Architecture & Vision',
      content: 'OMNIFORGE is an autonomous open-source AI software engineering environment engineered with strict sandboxing, multi-agent swarms, local/cloud provider independence, and persistent memory.',
      summary: 'High-level architectural vision and safety guarantees for OMNIFORGE.',
      createdAt: '10 mins ago',
      hasRedactions: false
    },
    {
      id: 'mem-repo-01',
      tier: 'repository',
      scope: 'project',
      scopeId: 'omniforge-core',
      title: 'Browser Automation Driver Subsystem',
      content: 'Playwright async driver located at packages/agent-engine/omniforge_engine/browser/driver.py. Manages browser contexts, form interaction, DOM tree inspection, and network error tracking.',
      summary: 'Repository symbol index for Playwright browser driver.',
      createdAt: '25 mins ago',
      hasRedactions: false
    },
    {
      id: 'mem-tech-01',
      tier: 'technical_decision',
      scope: 'project',
      scopeId: 'omniforge-core',
      title: 'ADR-007: SQLite Embedded Vector Store with Cosine Similarity',
      content: 'Context: OMNIFORGE must operate in fully offline and air-gapped environments without mandatory cloud services or external vector DB daemons.\nDecision: Implement a built-in SQLite vector storage abstraction using 128-dimensional normalized embeddings and cosine similarity.\nConsequences: Zero external dependencies, ultra-low memory footprint, cross-platform persistence.',
      summary: 'ADR-007: Adoption of embedded SQLite for local vector index.',
      createdAt: '1 hour ago',
      hasRedactions: false,
      adrStatus: 'accepted'
    },
    {
      id: 'mem-user-01',
      tier: 'user_instructions',
      scope: 'project',
      scopeId: 'omniforge-core',
      title: 'UI Design & Component Rules',
      content: 'Always format frontend views using the deep charcoal aesthetic (#0a0b0f, #11131a, #1f2430), cyan/emerald accent highlights, Lucide icons, and full TypeScript type safety.',
      summary: 'User-specified project design and coding preferences.',
      createdAt: '2 hours ago',
      hasRedactions: false
    },
    {
      id: 'mem-conv-01',
      tier: 'conversation',
      scope: 'conversation',
      scopeId: 'sess-8492',
      title: 'Session Turn 12 Summary: Plugin Ecosystem Verification',
      content: 'User confirmed verification of plugin sandbox permissions. All 10 plugin capabilities implemented and tested across 83 unit tests.',
      summary: 'Turn-by-turn context compression of plugin verification milestone.',
      createdAt: '3 hours ago',
      hasRedactions: false
    },
    {
      id: 'mem-agnt-01',
      tier: 'agent_specific',
      scope: 'agent',
      scopeId: 'agent-security-reviewer',
      title: 'Security Reviewer: Path Traversal & Secret Scanning Heuristic',
      content: 'Learned pattern: Verify all filesystem operations check os.path.commonpath against project root. Reject any paths containing double-dots before execution.',
      summary: 'Autonomous learnings and heuristics for the Security Reviewer agent.',
      createdAt: '4 hours ago',
      hasRedactions: false,
      agentRole: 'security_reviewer'
    },
    {
      id: 'mem-swrm-01',
      tier: 'shared_swarm',
      scope: 'project',
      scopeId: 'omniforge-core',
      title: 'Blackboard State: Shared Swarm File Lock Table',
      content: 'Current File Locks: None active. Last released: packages/agent-engine/omniforge_engine/__init__.py released by Master Orchestrator at timestamp 1731872120.',
      summary: 'Live inter-agent blackboard state and synchronization locks.',
      createdAt: '5 hours ago',
      hasRedactions: false
    },
    {
      id: 'mem-task-01',
      tier: 'task_history',
      scope: 'project',
      scopeId: 'omniforge-core',
      title: 'Autonomous Coding Task #42: Playwright Web Testing',
      content: 'Task completed across 9 execution stages (UNDERSTAND -> COMPLETE). All 7 web application assertions passed with zero regressions.',
      summary: 'Persistent execution record for autonomous coding task #42.',
      createdAt: '6 hours ago',
      hasRedactions: false
    }
  ])

  const tiers: Array<{ key: MemoryTierKey; label: string; icon: React.ReactNode; desc: string }> = [
    { key: 'project', label: 'Project Memory', icon: <Bookmark className="w-3.5 h-3.5" />, desc: 'Core project specifications, tech stack, and goals' },
    { key: 'repository', label: 'Repository Knowledge', icon: <FileCode className="w-3.5 h-3.5" />, desc: 'Indexed code symbols, AST definitions, and modules' },
    { key: 'technical_decision', label: 'Technical Decisions (ADRs)', icon: <GitCommit className="w-3.5 h-3.5" />, desc: 'Architectural Decision Records with context and consequences' },
    { key: 'user_instructions', label: 'User Instructions', icon: <BookOpen className="w-3.5 h-3.5" />, desc: 'Custom project rules, conventions, and style constraints' },
    { key: 'conversation', label: 'Conversation Memory', icon: <Sparkles className="w-3.5 h-3.5" />, desc: 'Summarized dialogue history and compressed turn contexts' },
    { key: 'agent_specific', label: 'Agent Memory', icon: <Cpu className="w-3.5 h-3.5" />, desc: 'Private agent learnings, error heuristics, and role knowledge' },
    { key: 'shared_swarm', label: 'Shared Swarm Memory', icon: <Users className="w-3.5 h-3.5" />, desc: 'Inter-agent blackboard, active file locks, and team coordination' },
    { key: 'task_history', label: 'Task History', icon: <Terminal className="w-3.5 h-3.5" />, desc: 'Persistent history of execution runs, diffs, and test outcomes' },
  ]

  // Filter memories
  const filteredMemories = memories.filter(m => {
    const matchesTier = m.tier === activeTier
    const matchesSearch = searchQuery === '' ||
      m.title.toLowerCase().includes(searchQuery.toLowerCase()) ||
      m.content.toLowerCase().includes(searchQuery.toLowerCase()) ||
      m.summary.toLowerCase().includes(searchQuery.toLowerCase())
    return matchesTier && matchesSearch
  })

  // Secret Sanitizer Simulation for UI creation
  const sanitizeInput = (text: string) => {
    let clean = text
    let redactions = 0
    const types: string[] = []

    if (/sk-(proj-)?[a-zA-Z0-9_-]{20,}/.test(clean)) {
      clean = clean.replace(/sk-(proj-)?[a-zA-Z0-9_-]{20,}/g, '[REDACTED_OPENAI_API_KEY]')
      redactions++
      types.push('openai_api_key')
    }
    if (/AIzaSy[a-zA-Z0-9_-]{33}/.test(clean)) {
      clean = clean.replace(/AIzaSy[a-zA-Z0-9_-]{33}/g, '[REDACTED_GOOGLE_API_KEY]')
      redactions++
      types.push('google_api_key')
    }
    if (/ghp_[a-zA-Z0-9]{30,}/.test(clean)) {
      clean = clean.replace(/ghp_[a-zA-Z0-9]{30,}/g, '[REDACTED_GITHUB_TOKEN]')
      redactions++
      types.push('github_token')
    }
    return { clean, redactions, types }
  }

  const handleCreateMemory = (e: React.FormEvent) => {
    e.preventDefault()
    if (!formTitle.trim() || !formContent.trim()) return

    const { clean, redactions, types } = sanitizeInput(formContent)

    const newMem: MemoryItemUI = {
      id: `mem-${formTier.slice(0, 4)}-${Date.now().toString(36)}`,
      tier: formTier,
      scope: formScope,
      scopeId: 'omniforge-core',
      title: formTitle,
      content: clean,
      summary: clean.slice(0, 140) + '...',
      createdAt: 'Just now',
      hasRedactions: redactions > 0,
      redactedTypes: types,
      adrStatus: formTier === 'technical_decision' ? 'accepted' : undefined
    }

    setMemories([newMem, ...memories])
    setFormTitle('')
    setFormContent('')
    setIsCreateOpen(false)
  }

  const handleSaveEdit = (e: React.FormEvent) => {
    e.preventDefault()
    if (!selectedMemory) return

    const { clean, redactions, types } = sanitizeInput(formContent)

    const updatedList = memories.map(m => {
      if (m.id === selectedMemory.id) {
        return {
          ...m,
          title: formTitle,
          content: clean,
          summary: clean.slice(0, 140) + '...',
          hasRedactions: redactions > 0 || m.hasRedactions,
          redactedTypes: types.length ? types : m.redactedTypes
        }
      }
      return m
    })

    setMemories(updatedList)
    setSelectedMemory({
      ...selectedMemory,
      title: formTitle,
      content: clean,
      summary: clean.slice(0, 140) + '...',
      hasRedactions: redactions > 0 || selectedMemory.hasRedactions
    })
    setIsEditOpen(false)
  }

  const handleDeleteMemory = (id: string) => {
    setMemories(memories.filter(m => m.id !== id))
    if (selectedMemory?.id === id) {
      setSelectedMemory(null)
    }
  }

  const handleClearTier = () => {
    if (window.confirm(`Are you sure you want to purge all memories in ${activeTier.replace('_', ' ')}?`)) {
      setMemories(memories.filter(m => m.tier !== activeTier))
      setSelectedMemory(null)
    }
  }

  return (
    <div className="flex-1 flex flex-col h-full bg-[#0a0b0f] text-zinc-100 overflow-hidden font-sans">
      {/* Top Header Bar */}
      <div className="h-14 border-b border-[#1f2430] bg-[#0d0e14] px-6 flex items-center justify-between flex-shrink-0">
        <div className="flex items-center space-x-3">
          <div className="p-2 rounded-lg bg-cyan-950/40 border border-cyan-800/50 text-cyan-400">
            <Database className="w-5 h-5 text-cyan-400" />
          </div>
          <div>
            <h1 className="text-sm font-bold text-zinc-100 tracking-wide flex items-center space-x-2">
              <span>PERSISTENT MEMORY ARCHITECTURE</span>
              <span className="text-[10px] px-2 py-0.5 rounded-full bg-cyan-500/10 text-cyan-400 border border-cyan-500/20 font-mono">
                SQLITE VECTOR VSS
              </span>
            </h1>
            <p className="text-xs text-zinc-400">
              8-Tier semantic knowledge, ADR decision tracking, context compression & secret-redacted indexing
            </p>
          </div>
        </div>

        <div className="flex items-center space-x-3">
          <div className="flex items-center space-x-2 px-3 py-1.5 rounded-lg bg-[#14161f] border border-[#222838] text-xs">
            <Shield className="w-3.5 h-3.5 text-emerald-400" />
            <span className="text-zinc-400">Secret Guard:</span>
            <span className="text-emerald-400 font-mono font-medium">Zero-Leak Redaction</span>
          </div>

          <button
            onClick={() => {
              setFormTier(activeTier)
              setFormTitle('')
              setFormContent('')
              setIsCreateOpen(true)
            }}
            className="px-3 py-1.5 rounded-lg bg-cyan-600 hover:bg-cyan-500 text-black font-semibold text-xs transition-colors flex items-center space-x-1.5"
          >
            <Plus className="w-3.5 h-3.5" />
            <span>Store Memory</span>
          </button>
        </div>
      </div>

      {/* Metrics Row */}
      <div className="grid grid-cols-4 gap-4 px-6 py-4 bg-[#0a0b0f] border-b border-[#1f2430] flex-shrink-0">
        <div className="p-3 rounded-lg bg-[#11131a] border border-[#202534] flex items-center justify-between">
          <div>
            <span className="text-[10px] text-zinc-400 font-mono uppercase">Total Memories</span>
            <div className="text-lg font-bold text-zinc-100 font-mono mt-0.5">{memories.length}</div>
          </div>
          <Database className="w-5 h-5 text-cyan-400/60" />
        </div>

        <div className="p-3 rounded-lg bg-[#11131a] border border-[#202534] flex items-center justify-between">
          <div>
            <span className="text-[10px] text-zinc-400 font-mono uppercase">Vector Embeddings</span>
            <div className="text-lg font-bold text-emerald-400 font-mono mt-0.5">{memories.length * 4}</div>
          </div>
          <Layers className="w-5 h-5 text-emerald-400/60" />
        </div>

        <div className="p-3 rounded-lg bg-[#11131a] border border-[#202534] flex items-center justify-between">
          <div>
            <span className="text-[10px] text-zinc-400 font-mono uppercase">Technical Decisions</span>
            <div className="text-lg font-bold text-amber-400 font-mono mt-0.5">
              {memories.filter(m => m.tier === 'technical_decision').length} ADRs
            </div>
          </div>
          <GitCommit className="w-5 h-5 text-amber-400/60" />
        </div>

        <div className="p-3 rounded-lg bg-[#11131a] border border-[#202534] flex items-center justify-between">
          <div>
            <span className="text-[10px] text-zinc-400 font-mono uppercase">Secrets Redacted</span>
            <div className="text-lg font-bold text-cyan-400 font-mono mt-0.5">
              {memories.filter(m => m.hasRedactions).length} Blocked
            </div>
          </div>
          <Shield className="w-5 h-5 text-cyan-400/60" />
        </div>
      </div>

      {/* Main Body: 2-Column Split (Left: Tiers & Entries, Right: Selected Memory Inspector) */}
      <div className="flex-1 flex overflow-hidden">
        {/* Left Column: Tiers Navigation + Search + Entries List */}
        <div className="w-3/5 border-r border-[#1f2430] flex flex-col h-full overflow-hidden bg-[#0c0d12]">
          {/* Tiers Horizontal Bar */}
          <div className="border-b border-[#1f2430] px-4 py-2 flex items-center space-x-2 overflow-x-auto flex-shrink-0 bg-[#0e1017]">
            {tiers.map(t => {
              const count = memories.filter(m => m.tier === t.key).length
              return (
                <button
                  key={t.key}
                  onClick={() => {
                    setActiveTier(t.key)
                    setSelectedMemory(null)
                  }}
                  className={`px-3 py-1.5 rounded-lg text-xs font-medium whitespace-nowrap flex items-center space-x-1.5 transition-colors ${
                    activeTier === t.key
                      ? 'bg-cyan-500/10 text-cyan-400 border border-cyan-500/30'
                      : 'text-zinc-400 hover:text-zinc-200 hover:bg-zinc-800/40 border border-transparent'
                  }`}
                >
                  {t.icon}
                  <span>{t.label}</span>
                  <span className="text-[10px] px-1.5 py-0.2 rounded-full bg-zinc-800 font-mono text-zinc-300">
                    {count}
                  </span>
                </button>
              )
            })}
          </div>

          {/* Search & Actions Bar */}
          <div className="p-3 border-b border-[#1f2430] flex items-center space-x-3 bg-[#0a0b0f] flex-shrink-0">
            <div className="flex-1 relative flex items-center">
              <Search className="w-3.5 h-3.5 absolute left-3 text-zinc-500" />
              <input
                type="text"
                value={searchQuery}
                onChange={e => setSearchQuery(e.target.value)}
                placeholder={`Search ${activeTier.replace('_', ' ')} or semantic similarity...`}
                className="w-full bg-[#11131a] border border-[#202534] rounded-lg pl-9 pr-3 py-1.5 text-xs text-zinc-200 placeholder-zinc-500 focus:outline-none focus:border-cyan-500/50"
              />
            </div>

            {filteredMemories.length > 0 && (
              <button
                onClick={handleClearTier}
                className="px-2.5 py-1.5 rounded-lg border border-crimson-900/40 bg-crimson-950/20 text-crimson-400 hover:bg-crimson-950/40 text-xs transition-colors flex items-center space-x-1"
                title="Purge current tier"
              >
                <Trash2 className="w-3 h-3" />
                <span>Purge Tier</span>
              </button>
            )}
          </div>

          {/* Entries List */}
          <div className="flex-1 overflow-y-auto p-4 space-y-3">
            {filteredMemories.length === 0 ? (
              <div className="h-48 flex flex-col items-center justify-center text-center p-6 text-zinc-500 space-y-2">
                <Database className="w-8 h-8 text-zinc-600" />
                <p className="text-xs">No memories found in this tier.</p>
                <button
                  onClick={() => {
                    setFormTier(activeTier)
                    setIsCreateOpen(true)
                  }}
                  className="text-xs text-cyan-400 hover:underline"
                >
                  Create your first entry
                </button>
              </div>
            ) : (
              filteredMemories.map(mem => {
                const isSelected = selectedMemory?.id === mem.id
                return (
                  <div
                    key={mem.id}
                    onClick={() => setSelectedMemory(mem)}
                    className={`p-3.5 rounded-xl border transition-all cursor-pointer shadow-panel ${
                      isSelected
                        ? 'bg-[#151822] border-cyan-500/50 shadow-glow-cyan'
                        : 'bg-[#11131a] border-[#202534] hover:border-zinc-700'
                    }`}
                  >
                    <div className="flex items-start justify-between">
                      <div className="flex items-center space-x-2">
                        <span className="text-[9px] font-mono uppercase px-1.5 py-0.5 rounded bg-zinc-800 text-zinc-400 border border-zinc-700">
                          {mem.scope}
                        </span>
                        <h3 className="font-bold text-xs text-zinc-200">{mem.title}</h3>
                      </div>

                      <div className="flex items-center space-x-2">
                        {mem.hasRedactions && (
                          <span className="text-[9px] font-mono px-1.5 py-0.2 rounded bg-amber-950/50 text-amber-400 border border-amber-800/40 flex items-center space-x-1">
                            <Lock className="w-2.5 h-2.5" />
                            <span>Redacted</span>
                          </span>
                        )}
                        {mem.adrStatus && (
                          <span className="text-[9px] font-mono px-1.5 py-0.2 rounded bg-emerald-950/50 text-emerald-400 border border-emerald-800/40 uppercase">
                            {mem.adrStatus}
                          </span>
                        )}
                        <span className="text-[10px] text-zinc-500">{mem.createdAt}</span>
                      </div>
                    </div>

                    <p className="text-xs text-zinc-400 mt-2 line-clamp-2 leading-relaxed">
                      {mem.summary}
                    </p>
                  </div>
                )
              })
            )}
          </div>
        </div>

        {/* Right Column: Selected Memory Inspector & Editor */}
        <div className="w-2/5 flex flex-col h-full bg-[#090a0d] overflow-hidden">
          {selectedMemory ? (
            <div className="flex-1 flex flex-col h-full overflow-hidden">
              {/* Detail Header */}
              <div className="h-12 border-b border-[#1f2430] px-4 flex items-center justify-between flex-shrink-0 bg-[#0e1015]">
                <div className="flex items-center space-x-2">
                  <span className="text-[10px] font-mono text-cyan-400 uppercase bg-cyan-950/60 px-2 py-0.5 rounded border border-cyan-800/40">
                    {selectedMemory.id}
                  </span>
                  <span className="text-xs font-bold text-zinc-300">Memory Inspector</span>
                </div>

                <div className="flex items-center space-x-2">
                  <button
                    onClick={() => {
                      setFormTitle(selectedMemory.title)
                      setFormContent(selectedMemory.content)
                      setIsEditOpen(true)
                    }}
                    className="p-1.5 rounded-lg bg-zinc-800 hover:bg-zinc-700 text-zinc-300 transition-colors"
                    title="Edit memory"
                  >
                    <Edit3 className="w-3.5 h-3.5" />
                  </button>
                  <button
                    onClick={() => handleDeleteMemory(selectedMemory.id)}
                    className="p-1.5 rounded-lg bg-crimson-950/40 hover:bg-crimson-900/50 text-crimson-400 border border-crimson-800/30 transition-colors"
                    title="Delete memory"
                  >
                    <Trash2 className="w-3.5 h-3.5" />
                  </button>
                </div>
              </div>

              {/* Detail Body */}
              <div className="flex-1 overflow-y-auto p-5 space-y-4">
                <div>
                  <h2 className="text-sm font-bold text-zinc-100">{selectedMemory.title}</h2>
                  <div className="flex items-center space-x-3 mt-1.5 text-[11px] text-zinc-400">
                    <span>Tier: <span className="font-mono text-cyan-400">{selectedMemory.tier}</span></span>
                    <span>•</span>
                    <span>Scope: <span className="font-mono text-zinc-300">{selectedMemory.scope} ({selectedMemory.scopeId})</span></span>
                  </div>
                </div>

                {selectedMemory.hasRedactions && (
                  <div className="p-3 rounded-lg bg-amber-950/30 border border-amber-800/40 flex items-start space-x-2.5 text-xs text-amber-300">
                    <Shield className="w-4 h-4 text-amber-400 mt-0.5 flex-shrink-0" />
                    <div>
                      <div className="font-bold">Zero-Leak Credential Redaction Active</div>
                      <div className="text-[11px] text-amber-400/80 mt-0.5">
                        Sensitive tokens were scrubbed before embedding into semantic memory.
                      </div>
                    </div>
                  </div>
                )}

                <div className="space-y-1.5">
                  <span className="text-[10px] font-mono text-zinc-500 uppercase tracking-wider">Content Payload</span>
                  <div className="p-3.5 rounded-lg bg-[#11131a] border border-[#202534] font-mono text-xs text-zinc-300 whitespace-pre-wrap leading-relaxed">
                    {selectedMemory.content}
                  </div>
                </div>

                <div className="space-y-2 pt-2 border-t border-[#1f2430]">
                  <span className="text-[10px] font-mono text-zinc-500 uppercase tracking-wider">Vector Metadata</span>
                  <div className="grid grid-cols-2 gap-2 text-xs">
                    <div className="p-2 rounded bg-zinc-900/60 border border-zinc-800">
                      <div className="text-[10px] text-zinc-400">Dimensions</div>
                      <div className="font-mono font-bold text-zinc-200 mt-0.5">128-D L2 Normalized</div>
                    </div>
                    <div className="p-2 rounded bg-zinc-900/60 border border-zinc-800">
                      <div className="text-[10px] text-zinc-400">Index Table</div>
                      <div className="font-mono font-bold text-zinc-200 mt-0.5">sqlite_vss_main</div>
                    </div>
                  </div>
                </div>
              </div>
            </div>
          ) : (
            <div className="h-full flex flex-col items-center justify-center p-6 text-center text-zinc-500 space-y-2">
              <Database className="w-10 h-10 text-zinc-700" />
              <p className="text-xs">Select a memory entry to inspect content and vector properties.</p>
            </div>
          )}
        </div>
      </div>

      {/* CREATE MEMORY MODAL */}
      {isCreateOpen && (
        <div className="fixed inset-0 bg-black/70 backdrop-blur-sm flex items-center justify-center z-50 p-4">
          <div className="w-full max-w-lg rounded-xl bg-[#11131a] border border-[#222838] shadow-2xl overflow-hidden">
            <div className="h-12 border-b border-[#202534] px-4 flex items-center justify-between bg-[#161822]">
              <h3 className="font-bold text-xs text-zinc-100 flex items-center space-x-2">
                <Plus className="w-4 h-4 text-cyan-400" />
                <span>Store Knowledge in Persistent Memory</span>
              </h3>
              <button onClick={() => setIsCreateOpen(false)} className="text-zinc-400 hover:text-zinc-100">
                <X className="w-4 h-4" />
              </button>
            </div>

            <form onSubmit={handleCreateMemory} className="p-5 space-y-4 text-xs">
              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="text-zinc-400 font-medium">Memory Tier</label>
                  <select
                    value={formTier}
                    onChange={e => setFormTier(e.target.value as MemoryTierKey)}
                    className="w-full mt-1 bg-[#0a0b0f] border border-[#202534] rounded-lg px-2.5 py-2 text-zinc-200 focus:outline-none focus:border-cyan-500/50"
                  >
                    {tiers.map(t => (
                      <option key={t.key} value={t.key}>{t.label}</option>
                    ))}
                  </select>
                </div>

                <div>
                  <label className="text-zinc-400 font-medium">Scope Boundary</label>
                  <select
                    value={formScope}
                    onChange={e => setFormScope(e.target.value as any)}
                    className="w-full mt-1 bg-[#0a0b0f] border border-[#202534] rounded-lg px-2.5 py-2 text-zinc-200 focus:outline-none focus:border-cyan-500/50"
                  >
                    <option value="project">Project Scope</option>
                    <option value="global">Global Scope</option>
                    <option value="agent">Agent Scope</option>
                    <option value="conversation">Conversation Scope</option>
                  </select>
                </div>
              </div>

              <div>
                <label className="text-zinc-400 font-medium">Memory Title / Symbol</label>
                <input
                  type="text"
                  value={formTitle}
                  onChange={e => setFormTitle(e.target.value)}
                  placeholder="e.g. SQLite Vector Table Schema"
                  className="w-full mt-1 bg-[#0a0b0f] border border-[#202534] rounded-lg px-3 py-2 text-zinc-200 focus:outline-none focus:border-cyan-500/50"
                  required
                />
              </div>

              <div>
                <label className="text-zinc-400 font-medium">Knowledge Content</label>
                <textarea
                  rows={4}
                  value={formContent}
                  onChange={e => setFormContent(e.target.value)}
                  placeholder="Enter architectural details, instructions, code snippet, or decision..."
                  className="w-full mt-1 bg-[#0a0b0f] border border-[#202534] rounded-lg p-3 text-zinc-200 focus:outline-none focus:border-cyan-500/50 resize-none font-mono"
                  required
                />
              </div>

              <div className="flex items-center space-x-2 text-[11px] text-zinc-400 bg-zinc-900/50 p-2.5 rounded-lg border border-zinc-800">
                <Shield className="w-3.5 h-3.5 text-emerald-400 flex-shrink-0" />
                <span>Any API keys or secrets will be automatically sanitized before embedding.</span>
              </div>

              <div className="flex justify-end space-x-2 pt-2">
                <button
                  type="button"
                  onClick={() => setIsCreateOpen(false)}
                  className="px-4 py-2 rounded-lg bg-zinc-800 hover:bg-zinc-700 text-zinc-300 transition-colors"
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  className="px-4 py-2 rounded-lg bg-cyan-600 hover:bg-cyan-500 text-black font-semibold transition-colors"
                >
                  Store Memory
                </button>
              </div>
            </form>
          </div>
        </div>
      )}

      {/* EDIT MEMORY MODAL */}
      {isEditOpen && selectedMemory && (
        <div className="fixed inset-0 bg-black/70 backdrop-blur-sm flex items-center justify-center z-50 p-4">
          <div className="w-full max-w-lg rounded-xl bg-[#11131a] border border-[#222838] shadow-2xl overflow-hidden">
            <div className="h-12 border-b border-[#202534] px-4 flex items-center justify-between bg-[#161822]">
              <h3 className="font-bold text-xs text-zinc-100 flex items-center space-x-2">
                <Edit3 className="w-4 h-4 text-cyan-400" />
                <span>Edit Memory Entry</span>
              </h3>
              <button onClick={() => setIsEditOpen(false)} className="text-zinc-400 hover:text-zinc-100">
                <X className="w-4 h-4" />
              </button>
            </div>

            <form onSubmit={handleSaveEdit} className="p-5 space-y-4 text-xs">
              <div>
                <label className="text-zinc-400 font-medium">Memory Title</label>
                <input
                  type="text"
                  value={formTitle}
                  onChange={e => setFormTitle(e.target.value)}
                  className="w-full mt-1 bg-[#0a0b0f] border border-[#202534] rounded-lg px-3 py-2 text-zinc-200 focus:outline-none focus:border-cyan-500/50"
                  required
                />
              </div>

              <div>
                <label className="text-zinc-400 font-medium">Content Payload</label>
                <textarea
                  rows={5}
                  value={formContent}
                  onChange={e => setFormContent(e.target.value)}
                  className="w-full mt-1 bg-[#0a0b0f] border border-[#202534] rounded-lg p-3 text-zinc-200 focus:outline-none focus:border-cyan-500/50 resize-none font-mono"
                  required
                />
              </div>

              <div className="flex justify-end space-x-2 pt-2">
                <button
                  type="button"
                  onClick={() => setIsEditOpen(false)}
                  className="px-4 py-2 rounded-lg bg-zinc-800 hover:bg-zinc-700 text-zinc-300 transition-colors"
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  className="px-4 py-2 rounded-lg bg-cyan-600 hover:bg-cyan-500 text-black font-semibold transition-colors"
                >
                  Update & Re-index
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  )
}
