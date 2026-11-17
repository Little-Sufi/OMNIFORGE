export type NavItem =
  | 'dashboard'
  | 'workspace'
  | 'projects'
  | 'agents'
  | 'swarms'
  | 'models'
  | 'mcp'
  | 'plugins'
  | 'connectors'
  | 'workflows'
  | 'terminal'
  | 'memory'
  | 'analytics'
  | 'settings'

export interface NavConfig {
  id: NavItem
  label: string
  iconName: string
  badge?: string | number
  badgeColor?: 'cyan' | 'emerald' | 'amber' | 'crimson' | 'indigo'
  category?: 'core' | 'intelligence' | 'ecosystem' | 'system'
}

export interface ProjectFile {
  id: string
  name: string
  path: string
  type: 'file' | 'directory'
  language?: string
  size?: number
  lastModified?: string
  children?: ProjectFile[]
  isModified?: boolean
}

export interface WorkspaceProject {
  id: string
  name: string
  rootPath: string
  gitBranch: string
  uncommittedChanges: number
  filesCount: number
  lastOpened: string
}

export type MessageRole = 'user' | 'assistant' | 'system' | 'tool'

export interface ToolInvocation {
  id: string
  name: string
  arguments: Record<string, any>
  status: 'pending' | 'running' | 'completed' | 'failed' | 'requires_approval'
  riskLevel: 'low' | 'medium' | 'high'
  output?: string
  diff?: {
    file: string
    oldContent: string
    newContent: string
  }
  durationMs?: number
}

export interface ChatMessage {
  id: string
  role: MessageRole
  content: string
  thought?: string
  timestamp: string
  modelId?: string
  tokensUsed?: {
    input: number
    output: number
  }
  tools?: ToolInvocation[]
  planSteps?: {
    id: string
    title: string
    status: 'pending' | 'in_progress' | 'completed' | 'failed'
    details?: string
  }[]
  approvalRequest?: {
    action: string
    target: string
    risk: 'low' | 'medium' | 'high'
    details: string
    approved?: boolean
  }
}

export interface AgentActivity {
  id: string
  agentName: string
  agentRole: string
  avatarColor: string
  status: 'idle' | 'thinking' | 'executing' | 'waiting'
  currentTask: string
  activeTool?: string
  progress: number
  tokensUsed: number
  startedAt: string
}

export interface ModelConfig {
  id: string
  name: string
  provider: string
  isLocal: boolean
  contextWindow: number
  supportsTools: boolean
  supportsVision: boolean
  costPer1k: number
  status: 'online' | 'offline' | 'degraded'
  latencyMs: number
}

export interface ProviderEntity {
  id: string
  name: string
  type: string
  baseUrl: string
  apiKeys: string[]
  isLocal: boolean
  defaultModel: string
  contextWindow: number
  supportsTools: boolean
  supportsVision: boolean
  supportsJsonSchema: boolean
  supportsReasoning: boolean
  status: 'online' | 'offline' | 'degraded' | 'testing'
  latencyMs: number
  discoveredModels: string[]
  lastTested?: string
}

export interface MCPServer {
  id: string
  name: string
  transport: 'stdio' | 'sse'
  target: string
  status: 'connected' | 'disconnected' | 'error'
  toolsCount: number
  resourcesCount: number
  promptsCount: number
  lastPingMs: number
}

export interface PluginItem {
  id: string
  name: string
  version: string
  author: string
  description: string
  isEnabled: boolean
  isOfficial: boolean
  capabilities: string[]
}

export interface ConnectorItem {
  id: string
  name: string
  type: 'git' | 'docker' | 'playwright' | 'lsp' | 'custom'
  status: 'active' | 'inactive' | 'error'
  details: string
}

export interface LocalDaemonStatus {
  id: string
  name: string
  port: number
  baseUrl: string
  isRunning: boolean
  version?: string
  detectedModels: string[]
  latencyMs: number
  errorDetail?: string
}

export interface ModelPullJob {
  modelName: string
  status: 'idle' | 'pulling' | 'verifying' | 'completed' | 'failed'
  percent: number
  totalBytes?: number
  completedBytes?: number
  errorMessage?: string
}

export interface TerminalTab {
  id: string
  title: string
  type: 'bash' | 'powershell' | 'build' | 'tests'
  active: boolean
}
