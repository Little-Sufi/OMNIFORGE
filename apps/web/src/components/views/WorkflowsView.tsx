import React, { useState } from 'react'
import {
  GitMerge,
  Play,
  Plus,
  Clock,
  CheckCircle2,
  Bot,
  Cpu,
  Server,
  Globe,
  FileText,
  Terminal,
  Compass,
  GitBranch,
  Repeat,
  ShieldAlert,
  Bell,
  X,
  Save,
  Share2,
  Download,
  Trash2,
  ArrowRight,
  Check,
  AlertCircle,
  RefreshCw,
  Layers,
  Sparkles,
  Sliders
} from 'lucide-react'

export type WorkflowNodeTypeUI =
  | 'ai_agent'
  | 'model_selection'
  | 'mcp_tool'
  | 'api_request'
  | 'file_operation'
  | 'terminal_command'
  | 'browser_action'
  | 'condition'
  | 'loop'
  | 'delay'
  | 'human_approval'
  | 'testing'
  | 'git_operation'
  | 'notification'

interface NodeUI {
  id: string
  type: WorkflowNodeTypeUI
  name: string
  subtitle: string
  x: number
  y: number
  status: 'pending' | 'running' | 'success' | 'failed' | 'waiting_approval'
  config: Record<string, any>
}

interface EdgeUI {
  id: string
  from: string
  to: string
  conditionBranch?: boolean
}

export const WorkflowsView: React.FC = () => {
  const [activeTab, setActiveTab] = useState<'editor' | 'runs' | 'templates'>('editor')
  const [workflowName, setWorkflowName] = useState('Autonomous Bug Reproduction & Fix')
  const [workflowDesc, setWorkflowDesc] = useState('5-stage pipeline: reproduces failure, synthesizes fix, tests regressions, and commits.')
  const [selectedNode, setSelectedNode] = useState<NodeUI | null>(null)
  const [isRunning, setIsRunning] = useState(false)
  const [runLogs, setRunLogs] = useState<string[]>([])
  const [needsApproval, setNeedsApproval] = useState<string | null>(null)
  const [copiedShare, setCopiedShare] = useState(false)

  // Current Nodes on Visual Canvas
  const [nodes, setNodes] = useState<NodeUI[]>([
    {
      id: 'step-1',
      type: 'terminal_command',
      name: 'Reproduce Failure',
      subtitle: 'python -m pytest tests/test_failing.py',
      x: 60,
      y: 120,
      status: 'pending',
      config: { command: 'python -m pytest tests/test_failing.py' }
    },
    {
      id: 'step-2',
      type: 'ai_agent',
      name: 'Diagnose & Patch',
      subtitle: 'Debugging Engineer Role',
      x: 320,
      y: 120,
      status: 'pending',
      config: { role: 'debugging_engineer', prompt: 'Diagnose stack trace and generate patch' }
    },
    {
      id: 'step-3',
      type: 'file_operation',
      name: 'Apply Code Fix',
      subtitle: 'Edit src/services/auth.py',
      x: 580,
      y: 120,
      status: 'pending',
      config: { operation: 'edit', path: 'src/services/auth.py' }
    },
    {
      id: 'step-4',
      type: 'testing',
      name: 'Regression Tests',
      subtitle: 'pytest full suite',
      x: 840,
      y: 120,
      status: 'pending',
      config: { test_suite: 'all' }
    },
    {
      id: 'step-5',
      type: 'git_operation',
      name: 'Git Commit',
      subtitle: 'feat: verified bugfix',
      x: 1100,
      y: 120,
      status: 'pending',
      config: { operation: 'commit', message: 'fix: resolve bug' }
    }
  ])

  // Canvas Edges
  const [edges, setEdges] = useState<EdgeUI[]>([
    { id: 'e1', from: 'step-1', to: 'step-2' },
    { id: 'e2', from: 'step-2', to: 'step-3' },
    { id: 'e3', from: 'step-3', to: 'step-4' },
    { id: 'e4', from: 'step-4', to: 'step-5' }
  ])

  // 14 Node Palette Definitions
  const paletteCategories: Array<{
    category: string
    items: Array<{ type: WorkflowNodeTypeUI; label: string; icon: React.ReactNode; color: string }>
  }> = [
    {
      category: 'Intelligence',
      items: [
        { type: 'ai_agent', label: 'AI Agent', icon: <Bot className="w-3.5 h-3.5" />, color: 'cyan' },
        { type: 'model_selection', label: 'Model Selection', icon: <Cpu className="w-3.5 h-3.5" />, color: 'purple' }
      ]
    },
    {
      category: 'Tooling & Ops',
      items: [
        { type: 'mcp_tool', label: 'MCP Tool', icon: <Server className="w-3.5 h-3.5" />, color: 'blue' },
        { type: 'api_request', label: 'API Request', icon: <Globe className="w-3.5 h-3.5" />, color: 'emerald' },
        { type: 'file_operation', label: 'File Operation', icon: <FileText className="w-3.5 h-3.5" />, color: 'amber' },
        { type: 'terminal_command', label: 'Terminal Command', icon: <Terminal className="w-3.5 h-3.5" />, color: 'zinc' },
        { type: 'browser_action', label: 'Browser Action', icon: <Compass className="w-3.5 h-3.5" />, color: 'indigo' }
      ]
    },
    {
      category: 'Control Flow',
      items: [
        { type: 'condition', label: 'Condition (Branch)', icon: <GitBranch className="w-3.5 h-3.5" />, color: 'amber' },
        { type: 'loop', label: 'Loop (Iterate)', icon: <Repeat className="w-3.5 h-3.5" />, color: 'cyan' },
        { type: 'delay', label: 'Delay (Wait)', icon: <Clock className="w-3.5 h-3.5" />, color: 'zinc' },
        { type: 'human_approval', label: 'Human Approval', icon: <ShieldAlert className="w-3.5 h-3.5" />, color: 'crimson' }
      ]
    },
    {
      category: 'Verification & Alerts',
      items: [
        { type: 'testing', label: 'Testing Suite', icon: <CheckCircle2 className="w-3.5 h-3.5" />, color: 'emerald' },
        { type: 'git_operation', label: 'Git Operation', icon: <GitMerge className="w-3.5 h-3.5" />, color: 'purple' },
        { type: 'notification', label: 'Notification', icon: <Bell className="w-3.5 h-3.5" />, color: 'cyan' }
      ]
    }
  ]

  // Add a node from palette
  const handleAddNode = (type: WorkflowNodeTypeUI, label: string) => {
    const newId = `node-${Date.now().toString(36)}`
    const lastNode = nodes[nodes.length - 1]
    const newX = lastNode ? lastNode.x + 220 : 100
    const newY = lastNode ? lastNode.y : 150

    const newNode: NodeUI = {
      id: newId,
      type,
      name: label,
      subtitle: `Configured ${type.replace('_', ' ')}`,
      x: newX,
      y: newY,
      status: 'pending',
      config: {}
    }

    setNodes([...nodes, newNode])
    if (lastNode) {
      setEdges([...edges, { id: `e-${Date.now().toString(36)}`, from: lastNode.id, to: newId }])
    }
    setSelectedNode(newNode)
  }

  // Delete selected node
  const handleDeleteNode = (id: string) => {
    setNodes(nodes.filter(n => n.id !== id))
    setEdges(edges.filter(e => e.from !== id && e.to !== id))
    if (selectedNode?.id === id) {
      setSelectedNode(null)
    }
  }

  // Execute Workflow Simulation
  const handleExecuteWorkflow = async () => {
    setIsRunning(true)
    setRunLogs([`[00:00.000] Initializing Workflow Run: '${workflowName}'`])
    setNeedsApproval(null)

    // Reset node statuses
    setNodes(nodes.map(n => ({ ...n, status: 'pending' })))

    for (let i = 0; i < nodes.length; i++) {
      const currentNode = nodes[i]

      // If node is Human Approval, pause execution
      if (currentNode.type === 'human_approval') {
        setNodes(prev => prev.map((n, idx) => idx === i ? { ...n, status: 'waiting_approval' } : n))
        setNeedsApproval(currentNode.id)
        setRunLogs(prev => [...prev, `[PAUSED] Step '${currentNode.name}' requires Human Approval to proceed.`])
        setIsRunning(false)
        return
      }

      // Mark running
      setNodes(prev => prev.map((n, idx) => idx === i ? { ...n, status: 'running' } : n))
      setRunLogs(prev => [...prev, `[RUNNING] Executing step ${i+1}/${nodes.length}: ${currentNode.name}...`])

      await new Promise(r => setTimeout(r, 650))

      // Mark success
      setNodes(prev => prev.map((n, idx) => idx === i ? { ...n, status: 'success' } : n))
      setRunLogs(prev => [...prev, `[SUCCESS] Step ${i+1}: ${currentNode.name} completed successfully.`])
    }

    setRunLogs(prev => [...prev, `[COMPLETED] Workflow run completed with 100% stage success.`])
    setIsRunning(false)
  }

  // Approve pending approval step
  const handleApproveStep = async () => {
    if (!needsApproval) return
    const appNodeId = needsApproval
    setNeedsApproval(null)
    setIsRunning(true)

    setNodes(prev => prev.map(n => n.id === appNodeId ? { ...n, status: 'success' } : n))
    setRunLogs(prev => [...prev, `[APPROVED] Human approval GRANTED for step '${appNodeId}'. Resuming execution...`])

    // Find remaining nodes
    const appIndex = nodes.findIndex(n => n.id === appNodeId)
    for (let i = appIndex + 1; i < nodes.length; i++) {
      const currentNode = nodes[i]
      setNodes(prev => prev.map((n, idx) => idx === i ? { ...n, status: 'running' } : n))
      setRunLogs(prev => [...prev, `[RUNNING] Executing step ${i+1}/${nodes.length}: ${currentNode.name}...`])
      await new Promise(r => setTimeout(r, 600))
      setNodes(prev => prev.map((n, idx) => idx === i ? { ...n, status: 'success' } : n))
      setRunLogs(prev => [...prev, `[SUCCESS] Step ${i+1}: ${currentNode.name} completed.`])
    }

    setRunLogs(prev => [...prev, `[COMPLETED] Resumed workflow reached final state COMPLETED.`])
    setIsRunning(false)
  }

  // Templates
  const handleLoadTemplate = (templateType: 'bugfix' | 'fullstack' | 'testing') => {
    if (templateType === 'bugfix') {
      setWorkflowName('Autonomous Bug Reproduction & Fix')
      setWorkflowDesc('5-stage pipeline: reproduces failure, synthesizes fix, tests regressions, and commits.')
      setNodes([
        { id: 's1', type: 'terminal_command', name: 'Reproduce Failure', subtitle: 'pytest tests/test_failing.py', x: 60, y: 120, status: 'pending', config: {} },
        { id: 's2', type: 'ai_agent', name: 'Diagnose & Patch', subtitle: 'Debugging Engineer', x: 300, y: 120, status: 'pending', config: {} },
        { id: 's3', type: 'file_operation', name: 'Apply Code Fix', subtitle: 'Edit src/services/auth.py', x: 540, y: 120, status: 'pending', config: {} },
        { id: 's4', type: 'testing', name: 'Regression Tests', subtitle: 'pytest full suite', x: 780, y: 120, status: 'pending', config: {} },
        { id: 's5', type: 'git_operation', name: 'Git Commit', subtitle: 'fix: resolved bug', x: 1020, y: 120, status: 'pending', config: {} },
      ])
      setEdges([
        { id: 'e1', from: 's1', to: 's2' },
        { id: 'e2', from: 's2', to: 's3' },
        { id: 'e3', from: 's3', to: 's4' },
        { id: 'e4', from: 's4', to: 's5' },
      ])
    } else if (templateType === 'fullstack') {
      setWorkflowName('Full-Stack Feature Parallel Implementation')
      setWorkflowDesc('Parallel development: architecture plan, concurrent backend & frontend, E2E test, and approval gate.')
      setNodes([
        { id: 'f1', type: 'ai_agent', name: 'Architect Blueprint', subtitle: 'Software Architect', x: 60, y: 160, status: 'pending', config: {} },
        { id: 'f2', type: 'ai_agent', name: 'Backend API', subtitle: 'FastAPI Routes', x: 300, y: 80, status: 'pending', config: {} },
        { id: 'f3', type: 'ai_agent', name: 'Frontend View', subtitle: 'React Component', x: 300, y: 240, status: 'pending', config: {} },
        { id: 'f4', type: 'testing', name: 'E2E Testing', subtitle: 'Playwright Tests', x: 540, y: 160, status: 'pending', config: {} },
        { id: 'f5', type: 'human_approval', name: 'Merge Approval', subtitle: 'Confirm deploy', x: 780, y: 160, status: 'pending', config: {} },
        { id: 'f6', type: 'git_operation', name: 'Merge Main', subtitle: 'Release tag v1.1', x: 1020, y: 160, status: 'pending', config: {} },
      ])
      setEdges([
        { id: 'fe1', from: 'f1', to: 'f2' },
        { id: 'fe2', from: 'f1', to: 'f3' },
        { id: 'fe3', from: 'f2', to: 'f4' },
        { id: 'fe4', from: 'f3', to: 'f4' },
        { id: 'fe5', from: 'f4', to: 'f5' },
        { id: 'fe6', from: 'f5', to: 'f6' },
      ])
    }
    setActiveTab('editor')
  }

  return (
    <div className="flex-1 flex flex-col h-full bg-[#0a0b0f] text-zinc-100 overflow-hidden font-sans">
      {/* Top Header Bar */}
      <div className="h-14 border-b border-[#1f2430] bg-[#0d0e14] px-6 flex items-center justify-between flex-shrink-0">
        <div className="flex items-center space-x-3">
          <div className="p-2 rounded-lg bg-cyan-950/40 border border-cyan-800/50 text-cyan-400">
            <GitMerge className="w-5 h-5 text-cyan-400" />
          </div>
          <div>
            <div className="flex items-center space-x-2">
              <input
                type="text"
                value={workflowName}
                onChange={e => setWorkflowName(e.target.value)}
                className="bg-transparent font-bold text-sm text-zinc-100 focus:outline-none focus:border-b border-cyan-400"
              />
              <span className="text-[10px] px-2 py-0.5 rounded-full bg-cyan-500/10 text-cyan-400 border border-cyan-500/20 font-mono">
                DAG ENGINE
              </span>
            </div>
            <p className="text-xs text-zinc-400 truncate max-w-xl">
              {workflowDesc}
            </p>
          </div>
        </div>

        <div className="flex items-center space-x-3">
          <button
            onClick={() => setActiveTab('templates')}
            className="px-3 py-1.5 rounded-lg bg-[#14161f] border border-[#222838] hover:bg-zinc-800 text-xs text-zinc-300 transition-colors flex items-center space-x-1.5"
          >
            <Sparkles className="w-3.5 h-3.5 text-amber-400" />
            <span>Templates</span>
          </button>

          <button
            onClick={() => {
              const jsonStr = JSON.stringify({ name: workflowName, nodes, edges }, null, 2)
              navigator.clipboard.writeText(jsonStr)
              setCopiedShare(true)
              setTimeout(() => setCopiedShare(false), 2000)
            }}
            className="px-3 py-1.5 rounded-lg bg-[#14161f] border border-[#222838] hover:bg-zinc-800 text-xs text-zinc-300 transition-colors flex items-center space-x-1.5"
            title="Copy Workflow JSON"
          >
            {copiedShare ? <Check className="w-3.5 h-3.5 text-emerald-400" /> : <Share2 className="w-3.5 h-3.5" />}
            <span>{copiedShare ? 'Copied!' : 'Share'}</span>
          </button>

          <button
            onClick={handleExecuteWorkflow}
            disabled={isRunning}
            className={`px-4 py-2 rounded-lg font-semibold text-xs transition-colors flex items-center space-x-1.5 ${
              isRunning
                ? 'bg-zinc-800 text-zinc-500 cursor-not-allowed'
                : 'bg-cyan-600 hover:bg-cyan-500 text-black shadow-glow-cyan'
            }`}
          >
            <Play className={`w-3.5 h-3.5 ${isRunning ? 'animate-spin' : ''}`} />
            <span>{isRunning ? 'Running DAG...' : 'Execute Workflow'}</span>
          </button>
        </div>
      </div>

      {/* Sub-Navigation Tabs */}
      <div className="h-10 border-b border-[#1f2430] bg-[#0a0b0f] px-6 flex items-center space-x-6 flex-shrink-0">
        <button
          onClick={() => setActiveTab('editor')}
          className={`h-full flex items-center space-x-2 text-xs font-medium border-b-2 transition-colors ${
            activeTab === 'editor'
              ? 'border-cyan-400 text-cyan-400'
              : 'border-transparent text-zinc-400 hover:text-zinc-200'
          }`}
        >
          <Layers className="w-3.5 h-3.5" />
          <span>Visual Canvas ({nodes.length} Nodes)</span>
        </button>

        <button
          onClick={() => setActiveTab('runs')}
          className={`h-full flex items-center space-x-2 text-xs font-medium border-b-2 transition-colors ${
            activeTab === 'runs'
              ? 'border-cyan-400 text-cyan-400'
              : 'border-transparent text-zinc-400 hover:text-zinc-200'
          }`}
        >
          <Terminal className="w-3.5 h-3.5" />
          <span>Execution Console & History</span>
        </button>

        <button
          onClick={() => setActiveTab('templates')}
          className={`h-full flex items-center space-x-2 text-xs font-medium border-b-2 transition-colors ${
            activeTab === 'templates'
              ? 'border-cyan-400 text-cyan-400'
              : 'border-transparent text-zinc-400 hover:text-zinc-200'
          }`}
        >
          <Sparkles className="w-3.5 h-3.5 text-amber-400" />
          <span>Pre-built Templates</span>
        </button>
      </div>

      {/* Main Studio Body */}
      <div className="flex-1 flex overflow-hidden">
        {/* TAB 1: VISUAL CANVAS */}
        {activeTab === 'editor' && (
          <div className="flex-1 flex overflow-hidden">
            {/* Left Column: 14-Node Palette Sidebar */}
            <div className="w-64 border-r border-[#1f2430] bg-[#0c0d12] flex flex-col h-full overflow-y-auto p-4 space-y-4 flex-shrink-0">
              <div className="flex items-center justify-between pb-2 border-b border-[#1f2430]">
                <h3 className="text-xs font-bold text-zinc-300 uppercase tracking-wider">Node Palette</h3>
                <span className="text-[10px] font-mono text-zinc-500">14 Nodes</span>
              </div>

              {paletteCategories.map(cat => (
                <div key={cat.category} className="space-y-1.5">
                  <span className="text-[10px] font-mono text-zinc-500 uppercase tracking-wide">
                    {cat.category}
                  </span>
                  <div className="space-y-1">
                    {cat.items.map(item => (
                      <button
                        key={item.type}
                        onClick={() => handleAddNode(item.type, item.label)}
                        className="w-full p-2 rounded-lg bg-[#11131a] hover:bg-[#181a24] border border-[#202534] hover:border-cyan-500/40 text-left transition-colors flex items-center justify-between text-xs group"
                      >
                        <div className="flex items-center space-x-2">
                          <div className="p-1 rounded bg-zinc-900 border border-zinc-800 text-cyan-400">
                            {item.icon}
                          </div>
                          <span className="text-zinc-200 font-medium group-hover:text-cyan-400 transition-colors">
                            {item.label}
                          </span>
                        </div>
                        <Plus className="w-3 h-3 text-zinc-500 group-hover:text-cyan-400" />
                      </button>
                    ))}
                  </div>
                </div>
              ))}
            </div>

            {/* Middle: Interactive Visual DAG Canvas */}
            <div className="flex-1 relative bg-[#090a0d] overflow-auto p-8 select-none">
              {/* Background Grid Pattern */}
              <div
                className="absolute inset-0 opacity-20 pointer-events-none"
                style={{
                  backgroundImage: 'radial-gradient(circle, #272d3b 1px, transparent 1px)',
                  backgroundSize: '24px 24px'
                }}
              />

              {/* Human Approval Alert Banner if paused */}
              {needsApproval && (
                <div className="absolute top-4 left-1/2 -translate-x-1/2 z-40 p-4 rounded-xl bg-crimson-950/90 border border-crimson-800/80 shadow-2xl flex items-center space-x-4 max-w-xl">
                  <ShieldAlert className="w-6 h-6 text-crimson-400 animate-pulse flex-shrink-0" />
                  <div>
                    <h4 className="font-bold text-xs text-zinc-100">Human Approval Required</h4>
                    <p className="text-[11px] text-zinc-300 mt-0.5">
                      Execution paused at step: <span className="font-mono text-cyan-300">{needsApproval}</span>. Confirm before proceeding to irreversible actions.
                    </p>
                  </div>
                  <div className="flex items-center space-x-2 flex-shrink-0">
                    <button
                      onClick={() => {
                        setNeedsApproval(null)
                        setIsRunning(false)
                        setRunLogs(prev => [...prev, `[CANCELLED] User rejected approval gate.`])
                      }}
                      className="px-3 py-1.5 rounded-lg bg-zinc-800 hover:bg-zinc-700 text-xs text-zinc-300"
                    >
                      Reject
                    </button>
                    <button
                      onClick={handleApproveStep}
                      className="px-3 py-1.5 rounded-lg bg-emerald-600 hover:bg-emerald-500 text-black font-semibold text-xs"
                    >
                      Approve & Resume
                    </button>
                  </div>
                </div>
              )}

              {/* Render SVG Edges connecting nodes */}
              <svg className="absolute inset-0 w-full h-full pointer-events-none" style={{ minWidth: '1400px', minHeight: '600px' }}>
                <defs>
                  <marker id="arrow" viewBox="0 0 10 10" refX="6" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse">
                    <path d="M 0 0 L 10 5 L 0 10 z" fill="#00d8f6" />
                  </marker>
                </defs>
                {edges.map(edge => {
                  const src = nodes.find(n => n.id === edge.from)
                  const tgt = nodes.find(n => n.id === edge.to)
                  if (!src || !tgt) return null

                  const x1 = src.x + 190
                  const y1 = src.y + 40
                  const x2 = tgt.x
                  const y2 = tgt.y + 40

                  const dx = (x2 - x1) * 0.5
                  const d = `M ${x1} ${y1} C ${x1 + dx} ${y1}, ${x2 - dx} ${y2}, ${x2} ${y2}`

                  return (
                    <path
                      key={edge.id}
                      d={d}
                      fill="none"
                      stroke="#1f2838"
                      strokeWidth="2.5"
                      markerEnd="url(#arrow)"
                      className="transition-all"
                    />
                  )
                })}
              </svg>

              {/* Render Interactive Nodes */}
              <div className="relative z-10" style={{ minWidth: '1400px', minHeight: '600px' }}>
                {nodes.map(node => {
                  const isSelected = selectedNode?.id === node.id
                  const isRunningNode = node.status === 'running'
                  const isSuccessNode = node.status === 'success'
                  const isWaitingApproval = node.status === 'waiting_approval'

                  return (
                    <div
                      key={node.id}
                      onClick={() => setSelectedNode(node)}
                      style={{ transform: `translate3d(${node.x}px, ${node.y}px, 0)` }}
                      className={`absolute w-52 p-3.5 rounded-xl border transition-all cursor-pointer shadow-panel ${
                        isSelected
                          ? 'bg-[#161a25] border-cyan-400 shadow-glow-cyan'
                          : isRunningNode
                          ? 'bg-[#131722] border-cyan-500 animate-pulse'
                          : isSuccessNode
                          ? 'bg-[#10151c] border-emerald-500/50'
                          : isWaitingApproval
                          ? 'bg-[#221014] border-crimson-500 animate-bounce-slow'
                          : 'bg-[#11131a] border-[#202534] hover:border-zinc-600'
                      }`}
                    >
                      <div className="flex items-center justify-between pb-2 border-b border-[#202534]">
                        <span className="text-[9px] font-mono uppercase text-zinc-400">
                          {node.type.replace('_', ' ')}
                        </span>
                        <div>
                          {isSuccessNode && <CheckCircle2 className="w-3.5 h-3.5 text-emerald-400" />}
                          {isRunningNode && <RefreshCw className="w-3.5 h-3.5 text-cyan-400 animate-spin" />}
                          {isWaitingApproval && <ShieldAlert className="w-3.5 h-3.5 text-crimson-400" />}
                          {node.status === 'pending' && <span className="w-2 h-2 rounded-full bg-zinc-600 inline-block" />}
                        </div>
                      </div>

                      <div className="pt-2">
                        <h4 className="font-bold text-xs text-zinc-100">{node.name}</h4>
                        <p className="text-[10px] text-zinc-400 mt-0.5 truncate font-mono">
                          {node.subtitle}
                        </p>
                      </div>

                      {/* Ports */}
                      <div className="absolute -left-1.5 top-1/2 -translate-y-1/2 w-3 h-3 rounded-full bg-[#1f2430] border-2 border-cyan-400" />
                      <div className="absolute -right-1.5 top-1/2 -translate-y-1/2 w-3 h-3 rounded-full bg-[#1f2430] border-2 border-cyan-400" />
                    </div>
                  )
                })}
              </div>
            </div>

            {/* Right Column: Node Property Inspector */}
            <div className="w-72 border-l border-[#1f2430] bg-[#0c0d12] flex flex-col h-full overflow-y-auto p-4 space-y-4 flex-shrink-0">
              <div className="flex items-center justify-between pb-2 border-b border-[#1f2430]">
                <h3 className="text-xs font-bold text-zinc-300 uppercase tracking-wider">Node Inspector</h3>
                <Sliders className="w-3.5 h-3.5 text-zinc-500" />
              </div>

              {selectedNode ? (
                <div className="space-y-4 text-xs">
                  <div>
                    <span className="text-[10px] text-zinc-500 font-mono uppercase">Node ID</span>
                    <div className="font-mono text-cyan-400 mt-0.5">{selectedNode.id}</div>
                  </div>

                  <div>
                    <label className="text-zinc-400 font-medium">Step Name</label>
                    <input
                      type="text"
                      value={selectedNode.name}
                      onChange={e => {
                        const updated = { ...selectedNode, name: e.target.value }
                        setSelectedNode(updated)
                        setNodes(nodes.map(n => n.id === updated.id ? updated : n))
                      }}
                      className="w-full mt-1 bg-[#11131a] border border-[#202534] rounded-lg px-2.5 py-1.5 text-zinc-200 focus:outline-none focus:border-cyan-500/50"
                    />
                  </div>

                  <div>
                    <label className="text-zinc-400 font-medium">Subtitle / Command</label>
                    <input
                      type="text"
                      value={selectedNode.subtitle}
                      onChange={e => {
                        const updated = { ...selectedNode, subtitle: e.target.value }
                        setSelectedNode(updated)
                        setNodes(nodes.map(n => n.id === updated.id ? updated : n))
                      }}
                      className="w-full mt-1 bg-[#11131a] border border-[#202534] rounded-lg px-2.5 py-1.5 text-zinc-200 focus:outline-none focus:border-cyan-500/50 font-mono text-[11px]"
                    />
                  </div>

                  <div className="p-3 rounded-lg bg-zinc-900/60 border border-zinc-800 space-y-1">
                    <span className="text-[10px] font-mono text-zinc-400 uppercase">Error Handling Strategy</span>
                    <select className="w-full mt-1 bg-[#11131a] border border-[#202534] rounded px-2 py-1 text-zinc-300">
                      <option value="fail_fast">Fail Fast (Abort Run)</option>
                      <option value="continue">Continue Downstream</option>
                      <option value="fallback">Execute Fallback Step</option>
                    </select>
                  </div>

                  <div className="pt-2">
                    <button
                      onClick={() => handleDeleteNode(selectedNode.id)}
                      className="w-full py-2 rounded-lg border border-crimson-900/50 bg-crimson-950/20 text-crimson-400 hover:bg-crimson-950/40 text-xs transition-colors flex items-center justify-center space-x-1.5"
                    >
                      <Trash2 className="w-3.5 h-3.5" />
                      <span>Delete Step</span>
                    </button>
                  </div>
                </div>
              ) : (
                <div className="h-48 flex flex-col items-center justify-center text-center p-4 text-zinc-500 space-y-2">
                  <Sliders className="w-6 h-6 text-zinc-700" />
                  <p className="text-xs">Click on any canvas node to configure parameters and retry rules.</p>
                </div>
              )}
            </div>
          </div>
        )}

        {/* TAB 2: EXECUTION RUNS & CONSOLE */}
        {activeTab === 'runs' && (
          <div className="flex-1 p-6 overflow-y-auto space-y-6 max-w-6xl mx-auto">
            <div className="flex items-center justify-between">
              <div>
                <h2 className="text-sm font-bold text-zinc-100 uppercase tracking-wide">
                  Live Execution Console & History
                </h2>
                <p className="text-xs text-zinc-400">
                  Real-time telemetry, stage outputs, and execution logs
                </p>
              </div>

              <div className="flex items-center space-x-2">
                <button
                  onClick={() => setRunLogs([])}
                  className="px-3 py-1.5 rounded-lg bg-zinc-800 hover:bg-zinc-700 text-xs text-zinc-300"
                >
                  Clear Logs
                </button>
              </div>
            </div>

            {/* Terminal Log Output Window */}
            <div className="rounded-xl bg-[#0a0b0f] border border-[#202534] overflow-hidden shadow-panel">
              <div className="h-8 bg-[#11131a] border-b border-[#202534] px-4 flex items-center justify-between">
                <span className="text-xs font-mono text-zinc-400 flex items-center space-x-1.5">
                  <Terminal className="w-3.5 h-3.5 text-cyan-400" />
                  <span>Workflow Execution Log Stream</span>
                </span>
                <span className="text-[10px] font-mono text-zinc-500">Auto-scroll Active</span>
              </div>

              <div className="p-4 font-mono text-xs text-zinc-300 h-96 overflow-y-auto space-y-1.5">
                {runLogs.length === 0 ? (
                  <div className="text-zinc-600 italic">No active runs. Click "Execute Workflow" to launch DAG execution.</div>
                ) : (
                  runLogs.map((log, idx) => (
                    <div
                      key={idx}
                      className={
                        log.includes('SUCCESS') || log.includes('COMPLETED')
                          ? 'text-emerald-400'
                          : log.includes('PAUSED')
                          ? 'text-amber-400'
                          : log.includes('FAILED')
                          ? 'text-crimson-400'
                          : 'text-zinc-300'
                      }
                    >
                      {log}
                    </div>
                  ))
                )}
              </div>
            </div>
          </div>
        )}

        {/* TAB 3: TEMPLATES */}
        {activeTab === 'templates' && (
          <div className="flex-1 p-6 overflow-y-auto space-y-6 max-w-6xl mx-auto">
            <div>
              <h2 className="text-sm font-bold text-zinc-100 uppercase tracking-wide">
                Industrial Workflow Recipes & Templates
              </h2>
              <p className="text-xs text-zinc-400">
                Pre-configured multi-agent pipelines for common autonomous engineering goals
              </p>
            </div>

            <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
              {/* Template 1 */}
              <div className="p-5 rounded-xl bg-[#11131a] border border-[#202534] hover:border-cyan-500/40 transition-colors shadow-panel space-y-4">
                <div className="flex items-start justify-between">
                  <div className="flex items-center space-x-2.5">
                    <div className="p-2 rounded-lg bg-cyan-950/50 border border-cyan-800/40 text-cyan-400">
                      <Terminal className="w-5 h-5" />
                    </div>
                    <div>
                      <h3 className="font-bold text-sm text-zinc-100">Autonomous Bug Reproduction & Fix</h3>
                      <span className="text-[10px] font-mono text-zinc-500">5-Stage Sequential Pipeline</span>
                    </div>
                  </div>
                </div>

                <p className="text-xs text-zinc-400 leading-relaxed">
                  Decomposes reported issue, runs test suite to reproduce failure, synthesizes code patch using the Debugging Engineer, verifies regression tests, and commits fix.
                </p>

                <div className="flex justify-end pt-2 border-t border-[#1f2430]">
                  <button
                    onClick={() => handleLoadTemplate('bugfix')}
                    className="px-4 py-2 rounded-lg bg-cyan-600 hover:bg-cyan-500 text-black font-semibold text-xs transition-colors flex items-center space-x-1.5"
                  >
                    <span>Load Recipe to Canvas</span>
                    <ArrowRight className="w-3.5 h-3.5" />
                  </button>
                </div>
              </div>

              {/* Template 2 */}
              <div className="p-5 rounded-xl bg-[#11131a] border border-[#202534] hover:border-cyan-500/40 transition-colors shadow-panel space-y-4">
                <div className="flex items-start justify-between">
                  <div className="flex items-center space-x-2.5">
                    <div className="p-2 rounded-lg bg-purple-950/50 border border-purple-800/40 text-purple-400">
                      <GitMerge className="w-5 h-5" />
                    </div>
                    <div>
                      <h3 className="font-bold text-sm text-zinc-100">Full-Stack Feature Parallel Implementation</h3>
                      <span className="text-[10px] font-mono text-zinc-500">6-Stage Parallel & Approval DAG</span>
                    </div>
                  </div>
                </div>

                <p className="text-xs text-zinc-400 leading-relaxed">
                  Orchestrates concurrent development: Architect drafts blueprint, Backend & Frontend developers code in parallel worktrees, E2E testing runs, and Human Approval gate gates release.
                </p>

                <div className="flex justify-end pt-2 border-t border-[#1f2430]">
                  <button
                    onClick={() => handleLoadTemplate('fullstack')}
                    className="px-4 py-2 rounded-lg bg-purple-600 hover:bg-purple-500 text-white font-semibold text-xs transition-colors flex items-center space-x-1.5"
                  >
                    <span>Load Recipe to Canvas</span>
                    <ArrowRight className="w-3.5 h-3.5" />
                  </button>
                </div>
              </div>
            </div>
          </div>
        )}
      </div>
    </div>
  )
}
