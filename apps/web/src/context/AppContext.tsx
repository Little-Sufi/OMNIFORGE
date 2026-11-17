import React, { createContext, useContext, useState, useEffect } from 'react'
import {
  NavItem,
  WorkspaceProject,
  ProjectFile,
  ChatMessage,
  AgentActivity,
  ModelConfig,
  MCPServer,
  PluginItem,
  ConnectorItem,
  TerminalTab
} from '../types'

interface AppContextType {
  activeNav: NavItem
  setActiveNav: (nav: NavItem) => void
  
  // Workspace Layout State
  leftPanelOpen: boolean
  setLeftPanelOpen: (open: boolean) => void
  rightPanelOpen: boolean
  setRightPanelOpen: (open: boolean) => void
  bottomPanelOpen: boolean
  setBottomPanelOpen: (open: boolean) => void
  
  leftPanelTab: 'explorer' | 'history' | 'workspaces'
  setLeftPanelTab: (tab: 'explorer' | 'history' | 'workspaces') => void
  
  rightPanelTab: 'activities' | 'tasks' | 'model' | 'modifications'
  setRightPanelTab: (tab: 'activities' | 'tasks' | 'model' | 'modifications') => void
  
  bottomPanelTab: 'terminal' | 'problems' | 'output' | 'tests' | 'git'
  setBottomPanelTab: (tab: 'problems' | 'terminal' | 'output' | 'tests' | 'git') => void

  // Projects & Files
  currentProject: WorkspaceProject
  setCurrentProject: (proj: WorkspaceProject) => void
  fileTree: ProjectFile[]
  activeFile: ProjectFile | null
  setActiveFile: (file: ProjectFile | null) => void
  openFiles: ProjectFile[]
  closeFile: (fileId: string) => void
  openFileTab: (file: ProjectFile) => void
  fileContents: Record<string, string>
  updateFileContent: (path: string, content: string) => void

  // Messages & Streaming
  messages: ChatMessage[]
  sendMessage: (content: string) => void
  approveTool: (messageId: string, toolId: string) => void
  rejectTool: (messageId: string, toolId: string) => void
  isStreaming: boolean
  
  // Agents & Swarm
  agents: AgentActivity[]
  activeModel: ModelConfig
  setActiveModel: (model: ModelConfig) => void
  availableModels: ModelConfig[]
  
  // Terminal
  terminalTabs: TerminalTab[]
  activeTerminalId: string
  setActiveTerminalId: (id: string) => void
  terminalOutput: Record<string, string[]>
  addTerminalLine: (tabId: string, line: string) => void
  clearTerminal: (tabId: string) => void

  // Ecosystem state
  mcpServers: MCPServer[]
  plugins: PluginItem[]
  connectors: ConnectorItem[]
  
  // Metrics
  totalTokensSession: number
  totalCostSession: number
}

const initialProject: WorkspaceProject = {
  id: 'proj_omniforge_core',
  name: 'OMNIFORGE Core',
  rootPath: 'D:\\OMNIFORGE Project',
  gitBranch: 'main',
  uncommittedChanges: 3,
  filesCount: 42,
  lastOpened: 'Just now'
}

const initialFiles: ProjectFile[] = [
  {
    id: 'f_arch',
    name: 'ARCHITECTURE.md',
    path: 'ARCHITECTURE.md',
    type: 'file',
    language: 'markdown',
    size: 25604,
    lastModified: '10m ago'
  },
  {
    id: 'f_roadmap',
    name: 'TECHNICAL_ROADMAP.md',
    path: 'TECHNICAL_ROADMAP.md',
    type: 'file',
    language: 'markdown',
    size: 14476,
    lastModified: '15m ago'
  },
  {
    id: 'f_db',
    name: 'DATABASE_SCHEMA.md',
    path: 'DATABASE_SCHEMA.md',
    type: 'file',
    language: 'markdown',
    size: 18176,
    lastModified: '20m ago'
  },
  {
    id: 'd_apps',
    name: 'apps',
    path: 'apps',
    type: 'directory',
    children: [
      {
        id: 'd_web',
        name: 'web',
        path: 'apps/web',
        type: 'directory',
        children: [
          {
            id: 'f_pkg',
            name: 'package.json',
            path: 'apps/web/package.json',
            type: 'file',
            language: 'json',
            size: 890,
            lastModified: '5m ago'
          },
          {
            id: 'f_app',
            name: 'App.tsx',
            path: 'apps/web/src/App.tsx',
            type: 'file',
            language: 'typescript',
            size: 4200,
            isModified: true
          }
        ]
      },
      {
        id: 'd_desktop',
        name: 'desktop',
        path: 'apps/desktop',
        type: 'directory',
        children: [
          {
            id: 'f_cargo',
            name: 'Cargo.toml',
            path: 'apps/desktop/Cargo.toml',
            type: 'file',
            language: 'toml',
            size: 620
          }
        ]
      }
    ]
  },
  {
    id: 'd_packages',
    name: 'packages',
    path: 'packages',
    type: 'directory',
    children: [
      {
        id: 'f_ai_mod',
        name: 'ai-engine',
        path: 'packages/ai-engine',
        type: 'directory',
        children: [
          {
            id: 'f_router_py',
            name: 'router.py',
            path: 'packages/ai-engine/router.py',
            type: 'file',
            language: 'python',
            size: 3200
          }
        ]
      },
      {
        id: 'f_agent_mod',
        name: 'agent-engine',
        path: 'packages/agent-engine',
        type: 'directory',
        children: [
          {
            id: 'f_orchestrator_py',
            name: 'orchestrator.py',
            path: 'packages/agent-engine/orchestrator.py',
            type: 'file',
            language: 'python',
            size: 5120
          }
        ]
      }
    ]
  }
]

const initialModels: ModelConfig[] = [
  {
    id: 'claude-3-5-sonnet',
    name: 'Claude 3.5 Sonnet',
    provider: 'anthropic',
    isLocal: false,
    contextWindow: 200000,
    supportsTools: true,
    supportsVision: true,
    costPer1k: 0.003,
    status: 'online',
    latencyMs: 140
  },
  {
    id: 'qwen2.5-coder-14b',
    name: 'Qwen 2.5 Coder 14B (Ollama)',
    provider: 'ollama',
    isLocal: true,
    contextWindow: 32768,
    supportsTools: true,
    supportsVision: false,
    costPer1k: 0.0,
    status: 'online',
    latencyMs: 18
  },
  {
    id: 'gpt-4o',
    name: 'GPT-4o (Omni)',
    provider: 'openai',
    isLocal: false,
    contextWindow: 128000,
    supportsTools: true,
    supportsVision: true,
    costPer1k: 0.0025,
    status: 'online',
    latencyMs: 165
  },
  {
    id: 'gemini-1.5-pro',
    name: 'Gemini 1.5 Pro',
    provider: 'google',
    isLocal: false,
    contextWindow: 2000000,
    supportsTools: true,
    supportsVision: true,
    costPer1k: 0.00125,
    status: 'online',
    latencyMs: 190
  },
  {
    id: 'deepseek-r1-distill',
    name: 'DeepSeek R1 Distill (LM Studio)',
    provider: 'lmstudio',
    isLocal: true,
    contextWindow: 32768,
    supportsTools: true,
    supportsVision: false,
    costPer1k: 0.0,
    status: 'online',
    latencyMs: 24
  }
]

const initialAgents: AgentActivity[] = [
  {
    id: 'ag_planner',
    agentName: 'PlannerAgent',
    agentRole: 'Goal Decomposition & Architecture',
    avatarColor: '#00f0ff',
    status: 'thinking',
    currentTask: 'Decomposing Phase 0 monorepo build scaffolding',
    activeTool: 'read_file',
    progress: 75,
    tokensUsed: 14200,
    startedAt: '4m ago'
  },
  {
    id: 'ag_coder',
    agentName: 'CodingAgent',
    agentRole: 'Synthesis & Code Modifications',
    avatarColor: '#00e599',
    status: 'executing',
    currentTask: 'Generating AppLayout and three-pane workspace panels',
    activeTool: 'edit_file',
    progress: 90,
    tokensUsed: 38400,
    startedAt: '3m ago'
  },
  {
    id: 'ag_reviewer',
    agentName: 'ReviewAgent',
    agentRole: 'AST Analysis & Security Auditor',
    avatarColor: '#8b5cf6',
    status: 'idle',
    currentTask: 'Standing by for diff verification',
    progress: 100,
    tokensUsed: 6200,
    startedAt: '12m ago'
  },
  {
    id: 'ag_terminal',
    agentName: 'TerminalAgent',
    agentRole: 'PTY Sandbox & Test Runner',
    avatarColor: '#ffb300',
    status: 'executing',
    currentTask: 'Monitoring vite dev server output on port 3000',
    activeTool: 'run_command',
    progress: 45,
    tokensUsed: 8900,
    startedAt: '1m ago'
  }
]

const initialMessages: ChatMessage[] = [
  {
    id: 'msg_1',
    role: 'user',
    content: 'Initialize the complete OMNIFORGE frontend developer environment with three-panel workspace, 14 navigation routes, and live agent telemetry.',
    timestamp: '11:42 PM'
  },
  {
    id: 'msg_2',
    role: 'assistant',
    content: 'I have designed and started synthesizing the complete OMNIFORGE frontend interface according to your architectural directives. The three-panel workspace integrates Monaco Editor, live agent telemetry, interactive terminal, and the 14-item navigation menu.',
    thought: 'The user requested a premium, futuristic, developer-first interface avoiding generic chatbot patterns. Initializing Tailwind theme with deep charcoal (#090a0d), neon cybernetic accents (cyan #00f0ff, emerald #00e599), and strict content-visibility containment for optimal 60fps rendering.',
    timestamp: '11:43 PM',
    modelId: 'Claude 3.5 Sonnet',
    tokensUsed: { input: 1240, output: 860 },
    planSteps: [
      { id: 'p1', title: 'Monorepo and Vite + React + TS scaffolding', status: 'completed' },
      { id: 'p2', title: 'Deep charcoal theme and futuristic layout design', status: 'completed' },
      { id: 'p3', title: 'Three-panel workspace (Left, Center, Right, Bottom)', status: 'in_progress', details: 'Rendering file tree, Monaco editor, agent inspector, and terminal tabs' },
      { id: 'p4', title: '14-item navigation views & ecosystem registries', status: 'pending' },
      { id: 'p5', title: 'Build validation and execution verification', status: 'pending' }
    ],
    tools: [
      {
        id: 't_edit',
        name: 'write_file',
        arguments: { path: 'apps/web/src/App.tsx' },
        status: 'completed',
        riskLevel: 'medium',
        output: 'Successfully created primary workspace layout container.',
        durationMs: 42
      }
    ],
    approvalRequest: {
      action: 'run_command',
      target: 'npm run build',
      risk: 'medium',
      details: 'Verify TypeScript compilation and Vite production bundle generation.',
      approved: true
    }
  }
]

const initialMCPServers: MCPServer[] = [
  { id: 'mcp_gh', name: 'GitHub MCP', transport: 'stdio', target: 'npx -y @modelcontextprotocol/server-github', status: 'connected', toolsCount: 14, resourcesCount: 6, promptsCount: 2, lastPingMs: 12 },
  { id: 'mcp_fs', name: 'Local Filesystem MCP', transport: 'stdio', target: 'npx -y @modelcontextprotocol/server-filesystem D:\\OMNIFORGE Project', status: 'connected', toolsCount: 8, resourcesCount: 1, promptsCount: 0, lastPingMs: 4 },
  { id: 'mcp_pg', name: 'PostgreSQL MCP', transport: 'stdio', target: 'docker run -i mcp/postgres', status: 'connected', toolsCount: 11, resourcesCount: 8, promptsCount: 1, lastPingMs: 28 },
  { id: 'mcp_brave', name: 'Brave Web Search', transport: 'sse', target: 'https://mcp.brave.com/v1', status: 'disconnected', toolsCount: 4, resourcesCount: 0, promptsCount: 1, lastPingMs: 310 }
]

const initialPlugins: PluginItem[] = [
  { id: 'pl_treesitter', name: 'Tree-sitter AST Indexer', version: '1.2.0', author: 'OMNIFORGE Core', description: 'Semantic code intelligence and syntax graph navigation for 12 languages.', isEnabled: true, isOfficial: true, capabilities: ['ast_parse', 'symbol_query'] },
  { id: 'pl_docker_sandbox', name: 'Docker Isolation Container', version: '0.9.4', author: 'Security SIG', description: 'Sandboxes terminal commands within ephemeral Docker containers.', isEnabled: true, isOfficial: true, capabilities: ['container_exec', 'fs_mount'] },
  { id: 'pl_playwright_test', name: 'Playwright Web Inspector', version: '2.1.0', author: 'OMNIFORGE Core', description: 'Automates browser sessions for UI preview verification and testing.', isEnabled: true, isOfficial: true, capabilities: ['browser_dom', 'screenshot'] },
  { id: 'pl_git_lens', name: 'Advanced Git Lens', version: '0.8.2', author: 'Community', description: 'In-gutter git blame annotations, 3-way merge conflict resolver.', isEnabled: false, isOfficial: false, capabilities: ['git_blame', 'diff_view'] }
]

const initialConnectors: ConnectorItem[] = [
  { id: 'conn_git', name: 'Git Core Engine', type: 'git', status: 'active', details: 'pygit2 / native git CLI v2.43.0' },
  { id: 'conn_docker', name: 'Docker Daemon Bridge', type: 'docker', status: 'active', details: 'Docker Engine v27.1.1 (WSL2)' },
  { id: 'conn_playwright', name: 'Playwright Chromium Worker', type: 'playwright', status: 'active', details: 'Chromium Headless v130.0' },
  { id: 'conn_pyright', name: 'Pyright Language Server (LSP)', type: 'lsp', status: 'active', details: 'Language Server Protocol v3.17' }
]

const AppContext = createContext<AppContextType | undefined>(undefined)

export const AppProvider: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  // Navigation
  const [activeNav, setActiveNav] = useState<NavItem>(() => {
    return (localStorage.getItem('omniforge_active_nav') as NavItem) || 'workspace'
  })

  // Panel States
  const [leftPanelOpen, setLeftPanelOpen] = useState(true)
  const [rightPanelOpen, setRightPanelOpen] = useState(true)
  const [bottomPanelOpen, setBottomPanelOpen] = useState(true)

  const [leftPanelTab, setLeftPanelTab] = useState<'explorer' | 'history' | 'workspaces'>('explorer')
  const [rightPanelTab, setRightPanelTab] = useState<'activities' | 'tasks' | 'model' | 'modifications'>('activities')
  const [bottomPanelTab, setBottomPanelTab] = useState<'terminal' | 'problems' | 'output' | 'tests' | 'git'>('terminal')

  // Projects & Files
  const [currentProject, setCurrentProject] = useState<WorkspaceProject>(initialProject)
  const [fileTree] = useState<ProjectFile[]>(initialFiles)
  const [activeFile, setActiveFile] = useState<ProjectFile | null>(initialFiles[0])
  const [openFiles, setOpenFiles] = useState<ProjectFile[]>([initialFiles[0], initialFiles[1]])
  
  const [fileContents, setFileContents] = useState<Record<string, string>>({
    'ARCHITECTURE.md': '# OMNIFORGE — Master System Architecture\n\n> Document Version: 1.0.0\n> Status: Final Architectural Proposal\n\n## 1. Executive Summary\nOMNIFORGE is an open-source autonomous AI software engineering platform...\n\n```python\nclass BaseProvider(ABC):\n    def __init__(self, provider_id: str):\n        self.provider_id = provider_id\n```',
    'TECHNICAL_ROADMAP.md': '# OMNIFORGE — Technical Roadmap & Phased Execution Plan\n\n## 1. Vision Statement\nOMNIFORGE aims to become the definitive open-source autonomous software engineering platform...\n\n- Phase 0: Foundation (Weeks 1-3)\n- Phase 1: Core Engine (Weeks 4-8)\n- Phase 2: Multi-Agent & Plugins (Weeks 9-14)',
    'DATABASE_SCHEMA.md': '-- OMNIFORGE Relational Meta-Store\nCREATE TABLE providers (\n    id TEXT PRIMARY KEY,\n    name TEXT NOT NULL UNIQUE,\n    provider_type TEXT NOT NULL,\n    base_url TEXT NOT NULL\n);'
  })

  // Messages & Streaming
  const [messages, setMessages] = useState<ChatMessage[]>(initialMessages)
  const [isStreaming, setIsStreaming] = useState(false)

  // Agents & Models
  const [agents] = useState<AgentActivity[]>(initialAgents)
  const [availableModels] = useState<ModelConfig[]>(initialModels)
  const [activeModel, setActiveModel] = useState<ModelConfig>(initialModels[0])

  // Terminal state
  const [terminalTabs] = useState<TerminalTab[]>([
    { id: 'term_1', title: 'bash (omniforge)', type: 'bash', active: true },
    { id: 'term_2', title: 'npm run dev', type: 'build', active: false },
    { id: 'term_3', title: 'pytest suite', type: 'tests', active: false }
  ])
  const [activeTerminalId, setActiveTerminalId] = useState('term_1')
  const [terminalOutput, setTerminalOutput] = useState<Record<string, string[]>>({
    term_1: [
      '[OMNIFORGE PTY Host] Authenticated localhost session established.',
      '[Sandbox] Path jailing enforced: D:\\OMNIFORGE Project',
      '$ git status',
      'On branch main',
      'Changes to be committed: (all 8 architecture specifications)',
      'nothing to commit, working tree clean',
      '$ _'
    ],
    term_2: [
      '> @omniforge/web@0.1.0 dev',
      '> vite',
      '',
      '  VITE v6.0.1  ready in 218 ms',
      '',
      '  ➜  Local:   http://localhost:3000/',
      '  ➜  Network: use --host to expose',
      '  ➜  press h + enter to show help'
    ],
    term_3: [
      '============================= test session starts =============================',
      'platform win32 -- Python 3.11.9, pytest-8.3.2, pluggy-1.5.0',
      'rootdir: D:\\OMNIFORGE Project',
      'collected 34 items',
      '',
      'packages/ai-engine/tests/test_router.py ........                         [ 23%]',
      'packages/agent-engine/tests/test_fsm.py ............                    [ 58%]',
      'packages/security/tests/test_sandbox.py ..............                   [100%]',
      '',
      '============================== 34 passed in 1.42s =============================='
    ]
  })

  // Ecosystem
  const [mcpServers] = useState<MCPServer[]>(initialMCPServers)
  const [plugins] = useState<PluginItem[]>(initialPlugins)
  const [connectors] = useState<ConnectorItem[]>(initialConnectors)

  // Metrics
  const [totalTokensSession, setTotalTokensSession] = useState(84200)
  const [totalCostSession, setTotalCostSession] = useState(0.24)

  useEffect(() => {
    localStorage.setItem('omniforge_active_nav', activeNav)
  }, [activeNav])

  const openFileTab = (file: ProjectFile) => {
    if (!openFiles.some(f => f.id === file.id)) {
      setOpenFiles([...openFiles, file])
    }
    setActiveFile(file)
  }

  const closeFile = (fileId: string) => {
    const updated = openFiles.filter(f => f.id !== fileId)
    setOpenFiles(updated)
    if (activeFile?.id === fileId) {
      setActiveFile(updated.length > 0 ? updated[updated.length - 1] : null)
    }
  }

  const updateFileContent = (path: string, content: string) => {
    setFileContents(prev => ({
      ...prev,
      [path]: content
    }))
  }

  const sendMessage = (content: string) => {
    if (!content.trim()) return

    const userMsg: ChatMessage = {
      id: `msg_${Date.now()}`,
      role: 'user',
      content,
      timestamp: new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })
    }

    setMessages(prev => [...prev, userMsg])
    setIsStreaming(true)

    // Simulate realistic agentic response streaming
    setTimeout(() => {
      const assistantMsg: ChatMessage = {
        id: `msg_${Date.now() + 1}`,
        role: 'assistant',
        content: `I've analyzed your instruction: "${content}". I am orchestrating the appropriate tools and checking affected dependencies in the active workspace.`,
        thought: `Evaluating prompt requirements. Task involves workspace analysis. Initiating file inspector tool and coordinating with ReviewAgent.`,
        timestamp: new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' }),
        modelId: activeModel.name,
        tokensUsed: { input: 820, output: 410 },
        tools: [
          {
            id: `t_${Date.now()}`,
            name: 'search_vector_index',
            arguments: { query: content, limit: 5 },
            status: 'completed',
            riskLevel: 'low',
            output: 'Found 3 semantic matches in ARCHITECTURE.md and COMPONENT_MAP.md'
          }
        ]
      }

      setMessages(prev => [...prev, assistantMsg])
      setIsStreaming(false)
      setTotalTokensSession(prev => prev + 1230)
      setTotalCostSession(prev => prev + 0.003)
    }, 1200)
  }

  const approveTool = (messageId: string, toolId: string) => {
    setMessages(prev =>
      prev.map(msg => {
        if (msg.id === messageId) {
          return {
            ...msg,
            approvalRequest: msg.approvalRequest ? { ...msg.approvalRequest, approved: true } : undefined,
            tools: msg.tools?.map(t => (t.id === toolId ? { ...t, status: 'completed', output: 'Approved by developer and executed.' } : t))
          }
        }
        return msg
      })
    )
    addTerminalLine('term_1', `[Action Approved] Executing tool: ${toolId}`)
  }

  const rejectTool = (messageId: string, toolId: string) => {
    setMessages(prev =>
      prev.map(msg => {
        if (msg.id === messageId) {
          return {
            ...msg,
            approvalRequest: msg.approvalRequest ? { ...msg.approvalRequest, approved: false } : undefined,
            tools: msg.tools?.map(t => (t.id === toolId ? { ...t, status: 'failed', output: 'Rejected by developer.' } : t))
          }
        }
        return msg
      })
    )
    addTerminalLine('term_1', `[Action Rejected] Developer declined tool grant.`)
  }

  const addTerminalLine = (tabId: string, line: string) => {
    setTerminalOutput(prev => ({
      ...prev,
      [tabId]: [...(prev[tabId] || []), line]
    }))
  }

  const clearTerminal = (tabId: string) => {
    setTerminalOutput(prev => ({
      ...prev,
      [tabId]: []
    }))
  }

  return (
    <AppContext.Provider
      value={{
        activeNav,
        setActiveNav,
        leftPanelOpen,
        setLeftPanelOpen,
        rightPanelOpen,
        setRightPanelOpen,
        bottomPanelOpen,
        setBottomPanelOpen,
        leftPanelTab,
        setLeftPanelTab,
        rightPanelTab,
        setRightPanelTab,
        bottomPanelTab,
        setBottomPanelTab,
        currentProject,
        setCurrentProject,
        fileTree,
        activeFile,
        setActiveFile,
        openFiles,
        closeFile,
        openFileTab,
        fileContents,
        updateFileContent,
        messages,
        sendMessage,
        approveTool,
        rejectTool,
        isStreaming,
        agents,
        activeModel,
        setActiveModel,
        availableModels,
        terminalTabs,
        activeTerminalId,
        setActiveTerminalId,
        terminalOutput,
        addTerminalLine,
        clearTerminal,
        mcpServers,
        plugins,
        connectors,
        totalTokensSession,
        totalCostSession
      }}
    >
      {children}
    </AppContext.Provider>
  )
}

export const useApp = () => {
  const context = useContext(AppContext)
  if (!context) {
    throw new Error('useApp must be used within an AppProvider')
  }
  return context
}
