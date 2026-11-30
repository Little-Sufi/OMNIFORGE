import React, { createContext, useCallback, useContext, useEffect, useRef, useState } from 'react'
import {
  AgentActivity,
  ChatMessage,
  ConnectorItem,
  ConversationMode,
  DetailedModelInfo,
  DiscoveredModelEntity,
  KeyAccountEntity,
  LocalDaemonStatus,
  MCPServer,
  ModelConfig,
  ModelPullJob,
  NavItem,
  PluginItem,
  ProjectFile,
  ProviderEntity,
  TerminalTab,
  ToolInvocation,
  WorkspaceProject
} from '../types'
import { routeMessage } from '../lib/intentClassifier'
import { DesktopBridge } from '../services/desktopBridge'

export interface ExecutionStageInfo {
  id: number
  name: string
  desc: string
  status: 'pending' | 'running' | 'completed' | 'failed'
}

export interface SessionCheckpoint {
  id: string
  path: string
  timestamp: string
}

export interface RefreshModelsResult {
  success: boolean
  summary: string
  installedLocal: number
  ollamaCloud: number
  lmStudio: number
}

export interface GoogleAuthStatus {
  verified: boolean
  email: string
  name: string
  picture?: string
  sub?: string
  auth_method: string
  verified_at?: string
  openrouter_linked: boolean
}

export interface FreeCloudServerInfo {
  id: string
  name: string
  endpoint: string
  tier: string
  requires_api_key: boolean
  unlocked: boolean
  has_key: boolean
  auth_note: string
}

export interface FreeCloudModelItem {
  id: string
  provider_id: string
  server_name: string
  display_name: string
  context_window: number
  requires_api_key: boolean
  has_key: boolean
  google_verified_required: boolean
  unlocked: boolean
  status: 'ready' | 'needs_google_auth' | 'needs_free_tier_key'
  supports_tools: boolean
}

export interface FreeCloudCatalogPayload {
  verified: boolean
  auth: GoogleAuthStatus
  openrouter_live_crawled: boolean
  servers: FreeCloudServerInfo[]
  models: FreeCloudModelItem[]
}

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

  bottomPanelTab: 'terminal' | 'problems' | 'output' | 'tests' | 'git' | 'repair'
  setBottomPanelTab: (tab: 'problems' | 'terminal' | 'output' | 'tests' | 'git' | 'repair') => void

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
  saveActiveFile: (path?: string) => Promise<boolean>
  createWorkspaceFile: (path: string, content?: string) => Promise<boolean>
  refreshWorkspaceTree: () => Promise<void>
  switchWorkspace: (newPath: string) => Promise<{ success: boolean; error?: string }>
  rollbackCheckpoint: (checkpointId: string) => Promise<{ success: boolean; message: string }>
  gitStatus: string
  gitDiff: string
  modifiedFiles: Record<string, boolean>

  // Messages & Streaming
  messages: ChatMessage[]
  sendMessage: (content: string) => Promise<void>
  stopGeneration: () => void
  clearMessages: () => void
  approveTool: (messageId: string, toolId: string) => Promise<void>
  rejectTool: (messageId: string, toolId: string) => void
  isStreaming: boolean
  conversationMode: ConversationMode
  setConversationMode: (mode: ConversationMode) => void
  executionStages: ExecutionStageInfo[]
  sessionCheckpoints: SessionCheckpoint[]

  // Agents & Swarm
  agents: AgentActivity[]
  activeModel: ModelConfig
  setActiveModel: (model: ModelConfig) => void
  availableModels: ModelConfig[]

  // Universal Providers State
  providers: ProviderEntity[]
  refreshProviders: () => Promise<void>
  addProvider: (provider: ProviderEntity) => Promise<void>
  updateProvider: (id: string, updates: Partial<ProviderEntity>) => void
  removeProvider: (id: string) => void
  testProviderConnection: (id: string) => Promise<boolean>

  // Key Vault & Live Discovery Catalog
  vaultKeys: KeyAccountEntity[]
  refreshVaultKeys: () => Promise<void>
  registerVaultKey: (providerId: string, apiKey: string, label?: string) => Promise<boolean>
  deleteVaultKey: (providerId: string, keyId: string) => Promise<boolean>
  discoveryCatalog: DiscoveredModelEntity[]
  syncDiscoveryCatalog: (force?: boolean) => Promise<DiscoveredModelEntity[]>
  testCatalogModel: (modelId: string, runInference?: boolean) => Promise<Record<string, any>>
  activateCatalogModel: (modelId: string) => Promise<boolean>

  // Local AI Engine & Offline Engineering Mode
  offlineMode: boolean
  setOfflineMode: (enabled: boolean) => void
  sidecarOnline: boolean
  localDaemons: LocalDaemonStatus[]
  probeLocalDaemons: () => Promise<void>
  refreshLocalModels: () => Promise<RefreshModelsResult>
  lastLocalScanTime: string
  installedLocalModels: DetailedModelInfo[]
  ollamaCloudModels: DetailedModelInfo[]
  roleModelMappings: Record<string, string>
  setRoleModelMapping: (role: string, modelId: string) => void
  pullJob: ModelPullJob | null
  startPullModel: (modelName: string) => Promise<void>

  // Terminal
  terminalTabs: TerminalTab[]
  activeTerminalId: string
  setActiveTerminalId: (id: string) => void
  terminalOutput: Record<string, string[]>
  addTerminalLine: (tabId: string, line: string) => void
  clearTerminal: (tabId: string) => void
  runTerminalCommand: (command: string, cwd?: string, tabId?: string) => Promise<{ stdout: string; stderr: string; exitCode: number; cwd: string }>

  // Ecosystem state
  mcpServers: MCPServer[]
  plugins: PluginItem[]
  connectors: ConnectorItem[]

  // Google Auth & Free Cloud Models Hub
  googleAuth: GoogleAuthStatus
  freeCloudCatalog: FreeCloudCatalogPayload | null
  isFreeCloudModalOpen: boolean
  setIsFreeCloudModalOpen: (open: boolean) => void
  refreshGoogleAuth: () => Promise<GoogleAuthStatus>
  refreshFreeCloudCatalog: (force?: boolean) => Promise<FreeCloudCatalogPayload | null>
  verifyGoogleToken: (opts: { idToken?: string; accessToken?: string }) => Promise<GoogleAuthStatus & { error?: string }>
  startGoogleOAuth: (clientId?: string) => Promise<{ success: boolean; auth_url?: string; error?: string }>
  startOpenRouterGoogleOAuth: () => Promise<{ success: boolean; auth_url?: string; error?: string }>
  logoutGoogleAuth: () => Promise<void>
  testFreeCloudModel: (modelId: string, prompt?: string) => Promise<{ success: boolean; latency_ms?: number; response?: string; error?: string; code?: string }>

  // Metrics
  totalTokensSession: number
  totalCostSession: number
}

const DEFAULT_STAGES: ExecutionStageInfo[] = [
  { id: 1, name: 'UNDERSTAND', desc: 'Parse developer request & workspace scope', status: 'pending' },
  { id: 2, name: 'ANALYZE', desc: 'Inspect files, symbols & git state', status: 'pending' },
  { id: 3, name: 'PLAN', desc: 'Formulate tool & code execution strategy', status: 'pending' },
  { id: 4, name: 'IMPLEMENT', desc: 'Apply surgical edits & create checkpoints', status: 'pending' },
  { id: 5, name: 'VERIFY', desc: 'Execute tests, linter, or shell verification', status: 'pending' },
  { id: 6, name: 'COMPLETE', desc: 'Report exact diffs & observed results', status: 'pending' }
]

const NO_KEY_FREE_DEFAULT_MODEL: ModelConfig = {
  id: 'pollinations/openai-fast',
  name: 'openai-fast',
  provider: 'Pollinations AI',
  isLocal: false,
  requiresApiKey: false,
  contextWindow: 128000,
  supportsTools: true,
  supportsVision: true,
  costPer1k: 0.0,
  status: 'offline',
  latencyMs: 0,
  hostingType: 'Cloud Provider',
  category: 'Cloud Providers',
  isVerified: false
}

const initialProject: WorkspaceProject = {
  id: 'ws_loading',
  name: 'Workspace',
  rootPath: '.',
  gitBranch: 'main',
  uncommittedChanges: 0,
  filesCount: 0,
  lastOpened: 'Syncing...'
}

const initialAgents: AgentActivity[] = [
  {
    id: 'agent_coding',
    agentName: 'CodingAgent',
    agentRole: 'Autonomous Workspace Engineer',
    avatarColor: '#06b6d4',
    status: 'idle',
    currentTask: 'Ready for unrestricted workspace execution',
    progress: 0,
    tokensUsed: 0,
    startedAt: '-'
  },
  {
    id: 'agent_planner',
    agentName: 'PlannerAgent',
    agentRole: 'Architecture & Task Router',
    avatarColor: '#6366f1',
    status: 'idle',
    currentTask: 'Standby',
    progress: 0,
    tokensUsed: 0,
    startedAt: '-'
  },
  {
    id: 'agent_debug',
    agentName: 'DebugAgent',
    agentRole: 'Test & Build Verifier',
    avatarColor: '#10b981',
    status: 'idle',
    currentTask: 'Standby',
    progress: 0,
    tokensUsed: 0,
    startedAt: '-'
  }
]

const initialTerminalTabs: TerminalTab[] = [
  { id: 'term_1', title: 'Workspace Shell', type: 'bash', active: true },
  { id: 'term_build', title: 'Build & Verify', type: 'build', active: false }
]

const AppContext = createContext<AppContextType | undefined>(undefined)

function formatUnifiedDiff(diffObj?: { file?: string; oldContent?: string; newContent?: string }): string | undefined {
  if (!diffObj) return undefined
  const header = diffObj.file ? `--- a/${diffObj.file}\n+++ b/${diffObj.file}` : '--- before\n+++ after'
  const oldLines = (diffObj.oldContent || '').split('\n').slice(0, 30).map(l => `- ${l}`)
  const newLines = (diffObj.newContent || '').split('\n').slice(0, 30).map(l => `+ ${l}`)
  return [header, ...oldLines, ...newLines].join('\n')
}

export const AppProvider: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const [activeNav, setActiveNav] = useState<NavItem>('workspace')
  const [leftPanelOpen, setLeftPanelOpen] = useState(true)
  const [rightPanelOpen, setRightPanelOpen] = useState(true)
  const [bottomPanelOpen, setBottomPanelOpen] = useState(true)
  const [leftPanelTab, setLeftPanelTab] = useState<'explorer' | 'history' | 'workspaces'>('explorer')
  const [rightPanelTab, setRightPanelTab] = useState<'activities' | 'tasks' | 'model' | 'modifications'>('activities')
  const [bottomPanelTab, setBottomPanelTab] = useState<'terminal' | 'problems' | 'output' | 'tests' | 'git' | 'repair'>('terminal')

  const [sidecarOnline, setSidecarOnline] = useState(false)
  const [currentProject, setCurrentProject] = useState<WorkspaceProject>(initialProject)
  const [fileTree, setFileTree] = useState<ProjectFile[]>([])
  const [activeFile, setActiveFile] = useState<ProjectFile | null>(null)
  const [openFiles, setOpenFiles] = useState<ProjectFile[]>([])
  const [fileContents, setFileContents] = useState<Record<string, string>>({})
  const [modifiedFiles, setModifiedFiles] = useState<Record<string, boolean>>({})
  const [gitStatus, setGitStatus] = useState<string>('')
  const [gitDiff, setGitDiff] = useState<string>('')

  const [messages, setMessages] = useState<ChatMessage[]>([])
  const [isStreaming, setIsStreaming] = useState(false)
  const [conversationMode, setConversationMode] = useState<ConversationMode>('unrestricted')
  const [executionStages, setExecutionStages] = useState<ExecutionStageInfo[]>(DEFAULT_STAGES)
  const [sessionCheckpoints, setSessionCheckpoints] = useState<SessionCheckpoint[]>([])
  const abortControllerRef = useRef<AbortController | null>(null)

  const [agents, setAgents] = useState<AgentActivity[]>(initialAgents)
  const [availableModels, setAvailableModels] = useState<ModelConfig[]>([NO_KEY_FREE_DEFAULT_MODEL])
  const [activeModel, setActiveModel] = useState<ModelConfig>(NO_KEY_FREE_DEFAULT_MODEL)
  const [providers, setProviders] = useState<ProviderEntity[]>([])
  const [vaultKeys, setVaultKeys] = useState<KeyAccountEntity[]>([])
  const [discoveryCatalog, setDiscoveryCatalog] = useState<DiscoveredModelEntity[]>([])

  const [offlineMode, setOfflineMode] = useState<boolean>(false)
  const [localDaemons, setLocalDaemons] = useState<LocalDaemonStatus[]>([])
  const [lastLocalScanTime, setLastLocalScanTime] = useState<string>('Never')
  const [installedLocalModels, setInstalledLocalModels] = useState<DetailedModelInfo[]>([])
  const [ollamaCloudModels, setOllamaCloudModels] = useState<DetailedModelInfo[]>([])
  const [roleModelMappings, setRoleModelMappingsState] = useState<Record<string, string>>({
    Coding: 'auto',
    Planning: 'auto',
    Debugging: 'auto',
    Chat: 'auto'
  })
  const [pullJob, setPullJob] = useState<ModelPullJob | null>(null)

  const [terminalTabs] = useState<TerminalTab[]>(initialTerminalTabs)
  const [activeTerminalId, setActiveTerminalId] = useState<string>('term_1')
  const [terminalOutput, setTerminalOutput] = useState<Record<string, string[]>>({
    term_1: ['OMNIFORGE Terminal ready. Connected to sidecar /api/terminal/exec.'],
    term_build: ['Build & Verification log stream initialized.']
  })

  const [mcpServers, setMcpServers] = useState<MCPServer[]>([])
  const [plugins, setPlugins] = useState<PluginItem[]>([])
  const [connectors, setConnectors] = useState<ConnectorItem[]>([])

  const [totalTokensSession, setTotalTokensSession] = useState<number>(0)
  const [totalCostSession, setTotalCostSession] = useState<number>(0)

  const [googleAuth, setGoogleAuth] = useState<GoogleAuthStatus>({
    verified: false,
    email: '',
    name: '',
    picture: '',
    sub: '',
    auth_method: '',
    verified_at: '',
    openrouter_linked: false
  })
  const [freeCloudCatalog, setFreeCloudCatalog] = useState<FreeCloudCatalogPayload | null>(null)
  const [isFreeCloudModalOpen, setIsFreeCloudModalOpen] = useState<boolean>(false)

  const addTerminalLine = useCallback((tabId: string, line: string) => {
    setTerminalOutput(prev => ({
      ...prev,
      [tabId]: [...(prev[tabId] || []), line]
    }))
  }, [])

  const clearTerminal = useCallback((tabId: string) => {
    setTerminalOutput(prev => ({ ...prev, [tabId]: [] }))
  }, [])

  const setRoleModelMapping = useCallback((role: string, modelId: string) => {
    setRoleModelMappingsState(prev => ({ ...prev, [role]: modelId }))
  }, [])

  const refreshGitState = useCallback(async () => {
    try {
      const res = await DesktopBridge.sidecarFetch('/api/workspace/git')
      if (!res.ok) return
      const data = await res.json()
      setGitStatus(data.status || '')
      setGitDiff(data.diff || '')
    } catch {
      // ignore if sidecar unavailable
    }
  }, [])

  const refreshWorkspaceTree = useCallback(async () => {
    try {
      const [wsRes, treeRes] = await Promise.all([
        DesktopBridge.sidecarFetch('/api/workspace'),
        DesktopBridge.sidecarFetch('/api/workspace/tree?depth=4')
      ])
      if (wsRes.ok) {
        const ws = await wsRes.json()
        setSidecarOnline(true)
        setCurrentProject({
          id: ws.id || 'ws_active',
          name: ws.name || 'Workspace',
          rootPath: ws.root_path || '.',
          gitBranch: ws.git_branch || 'main',
          uncommittedChanges: Number(ws.uncommitted_changes || 0),
          filesCount: Number(ws.files_count || 0),
          lastOpened: 'Active'
        })
      }
      if (treeRes.ok) {
        const treeData = await treeRes.json()
        setFileTree(Array.isArray(treeData.tree) ? treeData.tree : [])
      }
      await refreshGitState()
    } catch {
      setSidecarOnline(false)
    }
  }, [refreshGitState])

  const loadWorkspaceFile = useCallback(async (filePath: string) => {
    try {
      const res = await DesktopBridge.sidecarFetch(`/api/workspace/file?path=${encodeURIComponent(filePath)}`)
      if (res.ok) {
        const data = await res.json()
        setFileContents(prev => ({ ...prev, [filePath]: data.content ?? '' }))
        setModifiedFiles(prev => ({ ...prev, [filePath]: false }))
      }
    } catch {
      // ignore read errors
    }
  }, [])

  const openFileTab = useCallback((file: ProjectFile) => {
    if (file.type === 'directory') return
    setOpenFiles(prev => (prev.some(f => f.path === file.path) ? prev : [...prev, file]))
    setActiveFile(file)
    setFileContents(prev => {
      if (prev[file.path] === undefined) {
        void loadWorkspaceFile(file.path)
      }
      return prev
    })
  }, [loadWorkspaceFile])

  const closeFile = useCallback((fileId: string) => {
    setOpenFiles(prev => {
      const next = prev.filter(f => f.id !== fileId)
      setActiveFile(curr => (curr?.id === fileId ? next[next.length - 1] || null : curr))
      return next
    })
  }, [])

  const updateFileContent = useCallback((path: string, content: string) => {
    setFileContents(prev => ({ ...prev, [path]: content }))
    setModifiedFiles(prev => ({ ...prev, [path]: true }))
  }, [])

  const saveActiveFile = useCallback(async (targetPath?: string): Promise<boolean> => {
    const p = targetPath || activeFile?.path
    if (!p) return false
    const content = fileContents[p] ?? ''
    try {
      const res = await DesktopBridge.sidecarFetch('/api/workspace/file', {
        method: 'POST',
        body: JSON.stringify({ path: p, content })
      })
      if (!res.ok) return false
      const data = await res.json()
      setModifiedFiles(prev => ({ ...prev, [p]: false }))
      if (data.checkpoint_id) {
        setSessionCheckpoints(prev => [
          { id: data.checkpoint_id, path: p, timestamp: new Date().toLocaleTimeString([], { hour12: false }) },
          ...prev.slice(0, 49)
        ])
      }
      await refreshGitState()
      return true
    } catch {
      return false
    }
  }, [activeFile, fileContents, refreshGitState])

  const createWorkspaceFile = useCallback(async (filePath: string, content = ''): Promise<boolean> => {
    try {
      const res = await DesktopBridge.sidecarFetch('/api/workspace/file', {
        method: 'POST',
        body: JSON.stringify({ path: filePath, content })
      })
      if (!res.ok) return false
      setFileContents(prev => ({ ...prev, [filePath]: content }))
      const newFile: ProjectFile = {
        id: `f_${filePath}`,
        name: filePath.split('/').pop() || filePath,
        path: filePath,
        type: 'file',
        language: filePath.endsWith('.py') ? 'python' : filePath.endsWith('.tsx') || filePath.endsWith('.ts') ? 'typescript' : 'plaintext'
      }
      setOpenFiles(prev => (prev.some(f => f.path === filePath) ? prev : [...prev, newFile]))
      setActiveFile(newFile)
      await refreshWorkspaceTree()
      return true
    } catch {
      return false
    }
  }, [refreshWorkspaceTree])

  const switchWorkspace = useCallback(async (newPath: string): Promise<{ success: boolean; error?: string }> => {
    try {
      const res = await DesktopBridge.sidecarFetch('/api/workspace/select', {
        method: 'POST',
        body: JSON.stringify({ path: newPath })
      })
      const data = await res.json()
      if (!res.ok) {
        return { success: false, error: data.error || 'Failed to switch workspace.' }
      }
      setOpenFiles([])
      setActiveFile(null)
      setFileContents({})
      setModifiedFiles({})
      await refreshWorkspaceTree()
      addTerminalLine('term_1', `[Workspace Switched] ${data.root_path || newPath}`)
      return { success: true }
    } catch (err: any) {
      return { success: false, error: err?.message || 'Network error switching workspace.' }
    }
  }, [addTerminalLine, refreshWorkspaceTree])

  const rollbackCheckpoint = useCallback(async (checkpointId: string): Promise<{ success: boolean; message: string }> => {
    try {
      const res = await DesktopBridge.sidecarFetch('/api/workspace/rollback', {
        method: 'POST',
        body: JSON.stringify({ checkpoint_id: checkpointId })
      })
      const data = await res.json()
      if (data.success) {
        await refreshWorkspaceTree()
        for (const f of openFiles) {
          void loadWorkspaceFile(f.path)
        }
        return { success: true, message: `Restored checkpoint ${checkpointId}` }
      }
      return { success: false, message: data.error || 'Rollback failed.' }
    } catch (err: any) {
      return { success: false, message: err?.message || 'Rollback request failed.' }
    }
  }, [loadWorkspaceFile, openFiles, refreshWorkspaceTree])

  const refreshProviders = useCallback(async () => {
    try {
      const res = await DesktopBridge.sidecarFetch('/api/providers')
      if (!res.ok) return
      const data = await res.json()
      const list = Array.isArray(data.providers) ? data.providers : []
      const mapped: ProviderEntity[] = list.map((p: any) => ({
        id: p.id,
        name: p.name,
        type: p.type,
        baseUrl: p.base_url || '',
        apiKeys: p.has_key ? ['configured-in-vault'] : [],
        isLocal: Boolean(p.is_local),
        requiresApiKey: p.requires_api_key !== false,
        defaultModel: p.default_model || '',
        contextWindow: 128000,
        supportsTools: true,
        supportsVision: ['gemini', 'openrouter', 'openai', 'anthropic', 'pollinations', 'github_models'].includes(p.id),
        supportsJsonSchema: true,
        supportsReasoning: true,
        status: p.is_available ? 'online' : 'offline',
        latencyMs: 0,
        discoveredModels: p.default_model ? [p.default_model] : []
      }))
      setProviders(mapped)
    } catch {
      // ignore if sidecar down
    }
  }, [])

  const refreshVaultKeys = useCallback(async () => {
    try {
      const res = await DesktopBridge.sidecarFetch('/api/vault/keys')
      if (!res.ok) return
      const data = await res.json()
      const keys = Array.isArray(data.keys) ? data.keys : []
      setVaultKeys(
        keys.map((k: any) => ({
          id: k.key_id,
          providerId: k.provider_id,
          providerName: k.provider_id,
          label: k.label || 'Default Account',
          keyMasked: k.api_key_masked || '****',
          apiKey: '',
          status: (k.health_status || 'HEALTHY').toUpperCase(),
          tier: 'Configured',
          requestCount: Number(k.total_requests || 0),
          tokenCount: Number(k.total_tokens || 0),
          estimatedCostUsd: 0
        }))
      )
    } catch {
      // ignore
    }
  }, [])

  const registerVaultKey = useCallback(async (providerId: string, apiKey: string, label = 'Default Account'): Promise<boolean> => {
    try {
      const res = await DesktopBridge.sidecarFetch('/api/vault/keys', {
        method: 'POST',
        body: JSON.stringify({ provider_id: providerId, api_key: apiKey, label })
      })
      if (!res.ok) return false
      await Promise.all([refreshVaultKeys(), refreshProviders()])
      return true
    } catch {
      return false
    }
  }, [refreshProviders, refreshVaultKeys])

  const deleteVaultKey = useCallback(async (providerId: string, keyId: string): Promise<boolean> => {
    try {
      const res = await DesktopBridge.sidecarFetch('/api/vault/keys/delete', {
        method: 'POST',
        body: JSON.stringify({ provider_id: providerId, key_id: keyId })
      })
      if (!res.ok) return false
      await Promise.all([refreshVaultKeys(), refreshProviders()])
      return true
    } catch {
      return false
    }
  }, [refreshProviders, refreshVaultKeys])

  const syncDiscoveryCatalog = useCallback(async (force = false): Promise<DiscoveredModelEntity[]> => {
    try {
      const res = await DesktopBridge.sidecarFetch(`/api/models/catalog?force=${force ? 'true' : 'false'}`)
      if (!res.ok) return []
      const data = await res.json()
      const rawModels = Array.isArray(data.models) ? data.models : []
      const mapped: DiscoveredModelEntity[] = rawModels.map((m: any) => ({
        id: m.id,
        name: m.name,
        providerId: m.provider_id,
        providerName: m.provider_name || m.provider_id,
        description: m.description || '',
        categories: Array.isArray(m.categories) ? m.categories : [],
        accessClassification: m.access_classification || 'Availability Unverified',
        accessRequirementsDescription: m.access_requirements_description || '',
        contextWindow: Number(m.context_window || 8192),
        maxOutputTokens: Number(m.max_output_tokens || 4096),
        inputCostPerM: Number(m.input_cost_per_m || 0),
        outputCostPerM: Number(m.output_cost_per_m || 0),
        supportsTools: Boolean(m.supports_tools),
        supportsVision: Boolean(m.supports_vision),
        supportsStreaming: m.supports_streaming !== false,
        supportsJsonSchema: Boolean(m.supports_json_schema),
        supportsReasoning: Boolean(m.supports_reasoning),
        isDeprecated: Boolean(m.is_deprecated),
        isDownloadable: Boolean(m.is_downloadable),
        downloadSizeBytes: m.download_size_bytes,
        parameterSize: m.parameter_size,
        quantization: m.quantization,
        licenseInfo: {
          licenseName: m.license_info?.license_name || 'Open / Provider Terms',
          hostingProvider: m.license_info?.hosting_provider || m.provider_name || 'Unknown',
          modelOrigin: m.license_info?.model_origin || 'Unknown',
          requiredAuthentication: m.license_info?.required_authentication || 'None'
        },
        healthStatus: m.health_status || 'untested',
        availabilityStatus: m.availability_status,
        isActive: Boolean(m.is_active),
        isLoaded: Boolean(m.is_loaded),
        latencyMs: Number(m.latency_ms || 0),
        lastVerifiedAt: m.last_verified_at || 'Never',
        isFavorite: Boolean(m.is_favorite),
        assignedAgentRoles: Array.isArray(m.assigned_agent_roles) ? m.assigned_agent_roles : []
      }))
      setDiscoveryCatalog(mapped)
      return mapped
    } catch {
      return []
    }
  }, [])

  const testCatalogModel = useCallback(async (modelId: string, runInference = true): Promise<Record<string, any>> => {
    try {
      const res = await DesktopBridge.sidecarFetch('/api/models/test', {
        method: 'POST',
        body: JSON.stringify({ model_id: modelId, run_inference: runInference })
      })
      return await res.json()
    } catch (err: any) {
      return { success: false, error: err?.message || 'Model probe request failed.' }
    }
  }, [])

  const activateCatalogModel = useCallback(async (modelId: string): Promise<boolean> => {
    try {
      const res = await DesktopBridge.sidecarFetch('/api/models/activate', {
        method: 'POST',
        body: JSON.stringify({ model_id: modelId })
      })
      const data = await res.json()
      return Boolean(data.success)
    } catch {
      return false
    }
  }, [])

  const applyLocalDiscoveryPayload = useCallback((data: any): RefreshModelsResult => {
    const ollama = data?.ollama || {}
    const lm = data?.lm_studio || {}

    const localDetailed: DetailedModelInfo[] = Array.isArray(ollama.installed_local_models)
      ? ollama.installed_local_models
      : []
    const cloudDetailed: DetailedModelInfo[] = Array.isArray(ollama.ollama_cloud_models)
      ? ollama.ollama_cloud_models
      : Array.isArray(ollama.cloud_models)
        ? ollama.cloud_models
        : []

    setInstalledLocalModels(localDetailed)
    setOllamaCloudModels(cloudDetailed)

    const daemons: LocalDaemonStatus[] = [
      {
        id: 'ollama',
        name: 'Ollama Local Daemon',
        port: 11434,
        baseUrl: ollama.base_url || 'http://127.0.0.1:11434',
        isRunning: Boolean(ollama.is_running),
        version: ollama.version,
        detectedModels: localDetailed.map(m => m.name),
        detailedModels: localDetailed,
        latencyMs: Number(ollama.latency_ms || 0),
        errorDetail: ollama.error
      },
      {
        id: 'lmstudio',
        name: 'LM Studio Local Server',
        port: 1234,
        baseUrl: lm.base_url || 'http://127.0.0.1:1234',
        isRunning: Boolean(lm.is_running),
        detectedModels: Array.isArray(lm.models) ? lm.models : [],
        latencyMs: Number(lm.latency_ms || 0),
        errorDetail: lm.error
      }
    ]
    setLocalDaemons(daemons)

    const liveModels: ModelConfig[] = []

    for (const m of localDetailed) {
      liveModels.push({
        id: `ollama/${m.name}`,
        name: m.name,
        provider: 'Ollama',
        isLocal: true,
        requiresApiKey: false,
        contextWindow: Number(m.context_window || 32768),
        supportsTools: true,
        supportsVision: /vision|llava|vl/i.test(m.name),
        costPer1k: 0,
        status: ollama.is_running ? 'online' : 'offline',
        latencyMs: Number(ollama.latency_ms || 0),
        parameterSize: m.parameter_size,
        quantization: m.quantization_level,
        diskSizeBytes: m.disk_size_bytes,
        diskSizeFormatted: m.disk_size_formatted,
        format: m.format,
        hostingType: 'Local',
        category: 'Installed Locally',
        isVerified: Boolean(ollama.is_running),
        isLoaded: Boolean(m.is_loaded)
      })
    }

    for (const m of cloudDetailed) {
      liveModels.push({
        id: `ollama/${m.name}`,
        name: m.name,
        provider: 'Ollama Cloud',
        isLocal: false,
        requiresApiKey: false,
        contextWindow: 128000,
        supportsTools: true,
        supportsVision: /vision|vl/i.test(m.name),
        costPer1k: 0,
        status: ollama.is_running ? 'online' : 'offline',
        latencyMs: Number(ollama.latency_ms || 0),
        hostingType: 'Ollama Cloud',
        category: 'Ollama Cloud',
        remoteHost: m.remote_host || 'https://ollama.com',
        isVerified: Boolean(ollama.is_running)
      })
    }

    if (lm.is_running && Array.isArray(lm.models)) {
      for (const mName of lm.models) {
        liveModels.push({
          id: `lmstudio/${mName}`,
          name: mName,
          provider: 'LM Studio',
          isLocal: true,
          requiresApiKey: false,
          contextWindow: 32768,
          supportsTools: true,
          supportsVision: false,
          costPer1k: 0,
          status: 'online',
          latencyMs: Number(lm.latency_ms || 0),
          hostingType: 'Local',
          category: 'Installed Locally',
          isVerified: true
        })
      }
    }

    // Add Pollinations free zero-key cloud models (unlocked only after Google verification)
    const freePollinationsSpecs: Array<{ id: string; name: string }> = [
      { id: 'pollinations/openai-fast', name: 'openai-fast (Free Cloud · Google Auth)' },
      { id: 'pollinations/openai', name: 'openai (Free Cloud · Google Auth)' },
      { id: 'pollinations/gpt-oss', name: 'gpt-oss (Free Cloud · Google Auth)' }
    ]
    for (const pm of freePollinationsSpecs) {
      if (!liveModels.some(x => x.id === pm.id)) {
        liveModels.push({
          id: pm.id,
          name: pm.name,
          provider: 'Pollinations AI',
          isLocal: false,
          requiresApiKey: false,
          contextWindow: 128000,
          supportsTools: false,
          supportsVision: true,
          costPer1k: 0,
          status: googleAuth.verified ? 'online' : 'offline',
          latencyMs: 0,
          hostingType: 'Cloud Provider',
          category: 'Cloud Providers',
          isVerified: googleAuth.verified
        })
      }
    }

    // Add OpenRouter :free cloud models if discovered & verified
    if (freeCloudCatalog?.models) {
      for (const fm of freeCloudCatalog.models) {
        if (fm.unlocked && !liveModels.some(x => x.id === fm.id)) {
          liveModels.push({
            id: fm.id,
            name: fm.display_name,
            provider: fm.server_name,
            isLocal: false,
            requiresApiKey: fm.requires_api_key,
            contextWindow: fm.context_window,
            supportsTools: fm.supports_tools,
            supportsVision: false,
            costPer1k: 0,
            status: 'online',
            latencyMs: 0,
            hostingType: 'Cloud Provider',
            category: 'Cloud Providers',
            isVerified: true
          })
        }
      }
    }

    // Include configured providers that have keys or defaults
    for (const prov of providers) {
      if (!prov.isLocal && prov.apiKeys.length > 0 && prov.defaultModel) {
        const specId = `${prov.id}/${prov.defaultModel}`
        if (!liveModels.some(x => x.id === specId)) {
          liveModels.push({
            id: specId,
            name: prov.defaultModel,
            provider: prov.name,
            isLocal: false,
            requiresApiKey: prov.requiresApiKey,
            contextWindow: prov.contextWindow || 128000,
            supportsTools: prov.supportsTools,
            supportsVision: prov.supportsVision,
            costPer1k: 0,
            status: prov.status === 'online' ? 'online' : 'offline',
            latencyMs: prov.latencyMs,
            hostingType: 'Cloud Provider',
            category: 'Cloud Providers',
            isVerified: prov.status === 'online'
          })
        }
      }
    }

    setAvailableModels(liveModels)
    setLastLocalScanTime(new Date().toLocaleTimeString([], { hour12: false }))

    // Ensure activeModel always points to a REAL local model when detected instead of placeholder fallback
    setActiveModel(prev => {
      const coderLocal = liveModels.find(m => m.isLocal && /coder/i.test(m.name))
      const anyLocal = liveModels.find(m => m.isLocal)
      if (prev.id === NO_KEY_FREE_DEFAULT_MODEL.id && (coderLocal || anyLocal)) {
        return coderLocal || anyLocal || NO_KEY_FREE_DEFAULT_MODEL
      }
      const exactMatch = liveModels.find(m => m.id === prev.id || m.name === prev.name)
      if (exactMatch) return exactMatch
      return coderLocal || anyLocal || liveModels[0] || NO_KEY_FREE_DEFAULT_MODEL
    })

    const countLocal = localDetailed.length
    const countCloud = cloudDetailed.length
    const countLm = Array.isArray(lm.models) ? lm.models.length : 0
    return {
      success: Boolean(ollama.is_running || lm.is_running),
      summary: `Detected ${countLocal} local Ollama, ${countCloud} Ollama Cloud, ${countLm} LM Studio models.`,
      installedLocal: countLocal,
      ollamaCloud: countCloud,
      lmStudio: countLm
    }
  }, [freeCloudCatalog, googleAuth.verified, providers])

  const refreshLocalModels = useCallback(async (): Promise<RefreshModelsResult> => {
    try {
      const res = await DesktopBridge.sidecarFetch('/api/local-ai/refresh', { method: 'POST' })
      if (res.ok) {
        const data = await res.json()
        return applyLocalDiscoveryPayload(data)
      }
    } catch {
      // fallback to native Tauri IPC if sidecar unreachable
    }
    const bridgeStatus = await DesktopBridge.detectLocalAi()
    return applyLocalDiscoveryPayload({
      ollama: {
        is_running: bridgeStatus.ollamaDetected,
        installed_local_models: bridgeStatus.ollamaModels.map(name => ({
          name,
          identifier: name,
          disk_size_bytes: 0,
          disk_size_formatted: '-',
          is_cloud_model: false,
          category: 'Installed Local Model',
          hosting_type: 'Local open-weight (on-disk)',
          status: 'available'
        })),
        cloud_models: []
      },
      lm_studio: {
        is_running: bridgeStatus.lmStudioDetected,
        models: bridgeStatus.lmStudioModels
      }
    })
  }, [applyLocalDiscoveryPayload])

  const probeLocalDaemons = useCallback(async () => {
    await refreshLocalModels()
  }, [refreshLocalModels])

  const startPullModel = useCallback(async (modelName: string) => {
    const clean = modelName.trim()
    if (!clean) return
    setPullJob({ modelName: clean, status: 'pulling', percent: 0 })
    addTerminalLine('term_1', `[Ollama] Pulling model ${clean}...`)
    try {
      const res = await DesktopBridge.sidecarFetch('/api/local-ai/pull', {
        method: 'POST',
        body: JSON.stringify({ model: clean })
      })
      if (!res.ok || !res.body) {
        throw new Error(`HTTP ${res.status}`)
      }
      const reader = res.body.getReader()
      const decoder = new TextDecoder()
      let buffer = ''
      while (true) {
        const { done, value } = await reader.read()
        if (done) break
        buffer += decoder.decode(value, { stream: true })
        const lines = buffer.split('\n')
        buffer = lines.pop() || ''
        for (const line of lines) {
          if (!line.startsWith('data: ')) continue
          try {
            const ev = JSON.parse(line.slice(6))
            setPullJob({
              modelName: clean,
              status: ev.status || 'pulling',
              percent: Number(ev.percent || 0),
              completedBytes: ev.completed_bytes,
              totalBytes: ev.total_bytes,
              errorMessage: ev.error
            })
            if (ev.done && ev.status === 'completed') {
              addTerminalLine('term_1', `[Ollama] Successfully pulled ${clean}.`)
              await refreshLocalModels()
            } else if (ev.status === 'failed') {
              addTerminalLine('term_1', `[Ollama] Pull failed: ${ev.error || 'Unknown error'}`)
            }
          } catch {
            // ignore partial SSE line
          }
        }
      }
    } catch (err: any) {
      setPullJob({ modelName: clean, status: 'failed', percent: 0, errorMessage: err?.message })
      addTerminalLine('term_1', `[Ollama] Pull error: ${err?.message}`)
    }
  }, [addTerminalLine, refreshLocalModels])

  const addProvider = useCallback(async (provider: ProviderEntity) => {
    setProviders(prev => [...prev.filter(p => p.id !== provider.id), provider])
    try {
      await DesktopBridge.sidecarFetch('/api/providers/configure', {
        method: 'POST',
        body: JSON.stringify({
          id: provider.id,
          name: provider.name,
          type: provider.type,
          base_url: provider.baseUrl,
          api_key: provider.apiKeys[0] || '',
          is_local: provider.isLocal,
          requires_api_key: provider.requiresApiKey,
          default_model: provider.defaultModel
        })
      })
      await refreshProviders()
    } catch {
      // ignore
    }
  }, [refreshProviders])

  const updateProvider = useCallback((id: string, updates: Partial<ProviderEntity>) => {
    setProviders(prev => prev.map(p => (p.id === id ? { ...p, ...updates } : p)))
    const current = providers.find(p => p.id === id)
    if (updates.apiKeys && updates.apiKeys[0]) {
      void registerVaultKey(id, updates.apiKeys[0], `${current?.name || id} Key`)
    }
    if (updates.baseUrl || updates.defaultModel) {
      void DesktopBridge.sidecarFetch('/api/providers/configure', {
        method: 'POST',
        body: JSON.stringify({
          id,
          name: updates.name || current?.name || id,
          type: updates.type || current?.type || id,
          base_url: updates.baseUrl || current?.baseUrl,
          default_model: updates.defaultModel || current?.defaultModel
        })
      })
    }
  }, [providers, registerVaultKey])

  const removeProvider = useCallback((id: string) => {
    setProviders(prev => prev.filter(p => p.id !== id))
  }, [])

  const testProviderConnection = useCallback(async (id: string): Promise<boolean> => {
    setProviders(prev => prev.map(p => (p.id === id ? { ...p, status: 'testing' } : p)))
    try {
      const res = await DesktopBridge.sidecarFetch('/api/providers/test', {
        method: 'POST',
        body: JSON.stringify({ provider_id: id })
      })
      const data = await res.json()
      const ok = Boolean(data.success)
      setProviders(prev =>
        prev.map(p =>
          p.id === id
            ? {
                ...p,
                status: ok ? 'online' : 'offline',
                latencyMs: Number(data.latency_ms || 0),
                discoveredModels: Array.isArray(data.available_models) && data.available_models.length > 0
                  ? data.available_models
                  : p.discoveredModels,
                lastTested: new Date().toLocaleTimeString([], { hour12: false })
              }
            : p
        )
      )
      return ok
    } catch {
      setProviders(prev => prev.map(p => (p.id === id ? { ...p, status: 'offline' } : p)))
      return false
    }
  }, [])

  const runTerminalCommand = useCallback(
    async (command: string, cwd?: string, tabId = 'term_1') => {
      try {
        const res = await DesktopBridge.sidecarFetch('/api/terminal/exec', {
          method: 'POST',
          body: JSON.stringify({ command, cwd: cwd || currentProject.rootPath })
        })
        const data = await res.json()
        const stdout = data.stdout || ''
        const stderr = data.stderr || data.error || ''
        const exitCode = Number(data.exit_code ?? (res.ok ? 0 : 1))
        if (stdout) {
          stdout.split('\n').forEach((line: string) => line && addTerminalLine(tabId, line))
        }
        if (stderr) {
          stderr.split('\n').forEach((line: string) => line && addTerminalLine(tabId, `[stderr] ${line}`))
        }
        addTerminalLine(tabId, `[exit ${exitCode}]`)
        return { stdout, stderr, exitCode, cwd: data.cwd || currentProject.rootPath }
      } catch (err: any) {
        const msg = err?.message || 'Sidecar terminal execution failed.'
        addTerminalLine(tabId, `[error] ${msg}`)
        return { stdout: '', stderr: msg, exitCode: 1, cwd: currentProject.rootPath }
      }
    },
    [addTerminalLine, currentProject.rootPath]
  )

  const refreshEcosystem = useCallback(async () => {
    try {
      const [mcpRes, plRes, connRes] = await Promise.all([
        DesktopBridge.sidecarFetch('/api/mcp/servers'),
        DesktopBridge.sidecarFetch('/api/plugins'),
        DesktopBridge.sidecarFetch('/api/connectors')
      ])
      if (mcpRes.ok) {
        const d = await mcpRes.json()
        setMcpServers(Array.isArray(d.servers) ? d.servers : [])
      }
      if (plRes.ok) {
        const d = await plRes.json()
        setPlugins(Array.isArray(d.plugins) ? d.plugins : [])
      }
      if (connRes.ok) {
        const d = await connRes.json()
        setConnectors(Array.isArray(d.connectors) ? d.connectors : [])
      }
    } catch {
      // ignore
    }
  }, [])

  const refreshGoogleAuth = useCallback(async (): Promise<GoogleAuthStatus> => {
    try {
      const res = await DesktopBridge.sidecarFetch('/api/auth/status')
      if (res.ok) {
        const data = (await res.json()) as GoogleAuthStatus
        setGoogleAuth(data)
        return data
      }
    } catch {
      // ignore
    }
    return googleAuth
  }, [googleAuth])

  const refreshFreeCloudCatalog = useCallback(async (force = false): Promise<FreeCloudCatalogPayload | null> => {
    try {
      const res = await DesktopBridge.sidecarFetch(`/api/free-cloud/catalog?force=${force ? 'true' : 'false'}`)
      if (res.ok) {
        const data = (await res.json()) as FreeCloudCatalogPayload
        setFreeCloudCatalog(data)
        if (data.auth) {
          setGoogleAuth(data.auth)
        }
        setAvailableModels(prev => {
          const next = [...prev]
          for (const fm of data.models || []) {
            const idx = next.findIndex(x => x.id === fm.id)
            const entry: ModelConfig = {
              id: fm.id,
              name: fm.display_name,
              provider: fm.server_name,
              isLocal: false,
              requiresApiKey: fm.requires_api_key,
              contextWindow: fm.context_window,
              supportsTools: fm.supports_tools,
              supportsVision: fm.provider_id === 'pollinations',
              costPer1k: 0,
              status: fm.unlocked ? 'online' : 'offline',
              latencyMs: 0,
              hostingType: 'Cloud Provider',
              category: 'Cloud Providers',
              isVerified: fm.unlocked
            }
            if (idx >= 0) next[idx] = { ...next[idx], ...entry }
            else if (fm.unlocked || fm.provider_id === 'pollinations') next.push(entry)
          }
          return next
        })
        return data
      }
    } catch {
      // ignore
    }
    return null
  }, [])

  const verifyGoogleToken = useCallback(
    async (opts: { idToken?: string; accessToken?: string }) => {
      try {
        const res = await DesktopBridge.sidecarFetch('/api/auth/google/verify-token', {
          method: 'POST',
          body: JSON.stringify({
            id_token: opts.idToken || '',
            access_token: opts.accessToken || ''
          })
        })
        const data = await res.json()
        if (data.verified) {
          setGoogleAuth(data)
          await Promise.all([refreshFreeCloudCatalog(true), refreshProviders(), refreshLocalModels()])
        }
        return data
      } catch (err: any) {
        return { verified: false, email: '', name: '', auth_method: '', openrouter_linked: false, error: err?.message || 'Verification request failed.' }
      }
    },
    [refreshFreeCloudCatalog, refreshLocalModels, refreshProviders]
  )

  const startGoogleOAuth = useCallback(async (clientId?: string) => {
    try {
      const res = await DesktopBridge.sidecarFetch('/api/auth/google/start', {
        method: 'POST',
        body: JSON.stringify({ client_id: clientId || '', open_browser: true })
      })
      const data = await res.json()
      if (data.auth_url) {
        try {
          window.open(data.auth_url, '_blank', 'noopener,noreferrer')
        } catch {
          // OS webbrowser.open already attempted by sidecar
        }
      }
      return data
    } catch (err: any) {
      return { success: false, error: err?.message || 'Failed to initiate Google OAuth.' }
    }
  }, [])

  const startOpenRouterGoogleOAuth = useCallback(async () => {
    try {
      const res = await DesktopBridge.sidecarFetch('/api/auth/openrouter/start', {
        method: 'POST',
        body: JSON.stringify({ open_browser: true })
      })
      const data = await res.json()
      if (data.auth_url) {
        try {
          window.open(data.auth_url, '_blank', 'noopener,noreferrer')
        } catch {
          // OS webbrowser.open already attempted by sidecar
        }
      }
      return data
    } catch (err: any) {
      return { success: false, error: err?.message || 'Failed to start OpenRouter Google OAuth.' }
    }
  }, [])

  const logoutGoogleAuth = useCallback(async () => {
    try {
      const res = await DesktopBridge.sidecarFetch('/api/auth/logout', { method: 'POST' })
      if (res.ok) {
        const data = (await res.json()) as GoogleAuthStatus
        setGoogleAuth(data)
      }
    } catch {
      setGoogleAuth({
        verified: false,
        email: '',
        name: '',
        auth_method: '',
        openrouter_linked: false
      })
    }
    await refreshFreeCloudCatalog(false)
    await refreshLocalModels()
  }, [refreshFreeCloudCatalog, refreshLocalModels])

  const testFreeCloudModel = useCallback(async (modelId: string, prompt?: string) => {
    try {
      const res = await DesktopBridge.sidecarFetch('/api/free-cloud/test', {
        method: 'POST',
        body: JSON.stringify({ model_id: modelId, prompt })
      })
      return await res.json()
    } catch (err: any) {
      return { success: false, error: err?.message || 'Free cloud test request failed.' }
    }
  }, [])

  // Initial real state hydration + automatic sidecar startup retry loop
  useEffect(() => {
    let active = true
    const hydrateAll = async () => {
      await refreshWorkspaceTree()
      await Promise.all([
        refreshProviders(),
        refreshVaultKeys(),
        refreshLocalModels(),
        refreshEcosystem(),
        refreshGoogleAuth(),
        refreshFreeCloudCatalog(false)
      ])
    }
    void hydrateAll()

    const onWindowFocus = () => {
      if (!active) return
      void refreshGoogleAuth().then(st => {
        if (st.verified) {
          void refreshFreeCloudCatalog(true)
        }
      })
    }
    const onMessage = (ev: MessageEvent) => {
      if (ev?.data?.type === 'omniforge-google-verified') {
        void refreshGoogleAuth()
        void refreshFreeCloudCatalog(true)
        void refreshLocalModels()
      }
    }
    window.addEventListener('focus', onWindowFocus)
    window.addEventListener('message', onMessage)

    const retryTimer = setInterval(() => {
      if (!active || sidecarOnline) return
      void (async () => {
        try {
          const res = await DesktopBridge.sidecarFetch('/health')
          if (res.ok && active) {
            await hydrateAll()
          }
        } catch {
          // Sidecar still booting (e.g., Windows PyInstaller cold extract); keep retrying cleanly
        }
      })()
    }, 1200)

    return () => {
      active = false
      window.removeEventListener('focus', onWindowFocus)
      window.removeEventListener('message', onMessage)
      clearInterval(retryTimer)
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [sidecarOnline])

  const stopGeneration = useCallback(() => {
    if (abortControllerRef.current) {
      abortControllerRef.current.abort()
      abortControllerRef.current = null
    }
    setIsStreaming(false)
    setAgents(prev => prev.map(a => ({ ...a, status: 'idle', currentTask: 'Stopped by user' })))
  }, [])

  const clearMessages = useCallback(() => {
    setMessages([])
    setExecutionStages(DEFAULT_STAGES)
  }, [])

  const sendMessage = useCallback(
    async (content: string) => {
      const trimmed = content.trim()
      if (!trimmed) return

      if (abortControllerRef.current) {
        abortControllerRef.current.abort()
      }
      const controller = new AbortController()
      abortControllerRef.current = controller

      const routing = routeMessage(trimmed, conversationMode)
      const userMsg: ChatMessage = {
        id: `msg_${Date.now()}_u`,
        role: 'user',
        content: trimmed,
        timestamp: new Date().toLocaleTimeString([], { hour12: false }),
        intent: routing.intent,
        mode: conversationMode
      }

      const assistantMsgId = `msg_${Date.now() + 1}_a`
      const assistantPlaceholder: ChatMessage = {
        id: assistantMsgId,
        role: 'assistant',
        content: '',
        thought: '',
        tools: [],
        checkpoints: [],
        timestamp: new Date().toLocaleTimeString([], { hour12: false }),
        modelId: activeModel.id,
        intent: routing.intent,
        mode: conversationMode,
        isFastPath: routing.fastPath
      }

      setMessages(prev => [...prev, userMsg, assistantPlaceholder])
      setIsStreaming(true)
      setExecutionStages(DEFAULT_STAGES.map((s, idx) => ({ ...s, status: idx === 0 ? 'running' : 'pending' })))
      setAgents(prev =>
        prev.map(a =>
          a.id === 'agent_coding'
            ? { ...a, status: 'executing', currentTask: trimmed.slice(0, 60), progress: 20, startedAt: new Date().toLocaleTimeString([], { hour12: false }) }
            : a
        )
      )

      const modelSpec = activeModel.id.includes('/')
        ? activeModel.id
        : activeModel.isLocal
          ? `ollama/${activeModel.name}`
          : activeModel.name

      const historyPayload = [
        ...messages.slice(-12).map(m => ({ role: m.role, content: m.content })),
        { role: 'user', content: trimmed }
      ]

      try {
        const response = await DesktopBridge.sidecarFetch('/api/chat/completions', {
          method: 'POST',
          signal: controller.signal,
          body: JSON.stringify({
            model: modelSpec,
            messages: historyPayload,
            stream: true,
            temperature: 0.2,
            mode: conversationMode,
            use_tools: conversationMode !== 'chat' && !routing.fastPath,
            workspace_root: currentProject.rootPath
          })
        })

        if (!response.ok) {
          let errDetail = `HTTP ${response.status} ${response.statusText}`
          try {
            const errJson = await response.json()
            if (errJson.error) errDetail = errJson.error
            if (errJson.code === 'GOOGLE_AUTH_REQUIRED') {
              setIsFreeCloudModalOpen(true)
            }
          } catch {
            // ignore
          }
          throw new Error(errDetail)
        }

        if (!response.body) {
          throw new Error('Streaming response body unavailable.')
        }

        const reader = response.body.getReader()
        const decoder = new TextDecoder()
        let buffer = ''
        let accumulatedText = ''
        let accumulatedThought = ''
        let inTokens = 0
        let outTokens = 0
        let modifiedAnyFile = false

        while (true) {
          const { done, value } = await reader.read()
          if (done) break

          buffer += decoder.decode(value, { stream: true })
          const lines = buffer.split('\n')
          buffer = lines.pop() || ''

          for (const line of lines) {
            const trimmedLine = line.trim()
            if (!trimmedLine || !trimmedLine.startsWith('data: ')) continue
            try {
              const ev = JSON.parse(trimmedLine.slice(6))
              if (ev.error) throw new Error(ev.error)

              if (ev.delta) {
                accumulatedText += ev.delta
                setMessages(prev =>
                  prev.map(m => (m.id === assistantMsgId ? { ...m, content: accumulatedText } : m))
                )
              }

              if (ev.thought_delta) {
                accumulatedThought += ev.thought_delta
                setMessages(prev =>
                  prev.map(m => (m.id === assistantMsgId ? { ...m, thought: accumulatedThought } : m))
                )
              }

              if (ev.stage) {
                const stepMatch = String(ev.stage).match(/STEP_(\d+)/)
                const stepNum = stepMatch ? Number(stepMatch[1]) : 1
                setExecutionStages(prev =>
                  prev.map((s, idx) => ({
                    ...s,
                    status: idx + 1 < stepNum ? 'completed' : idx + 1 === Math.min(stepNum + 1, prev.length) ? 'running' : s.status
                  }))
                )
              }

              if (ev.tool_event) {
                const te = ev.tool_event
                const toolCard: ToolInvocation = {
                  id: te.id,
                  name: te.name,
                  arguments: te.arguments || {},
                  status: te.status || 'running',
                  riskLevel: te.name === 'execute_command' ? 'medium' : 'low',
                  output: te.output,
                  diff: te.diff,
                  diffText: formatUnifiedDiff(te.diff),
                  checkpointId: te.checkpoint_id,
                  durationMs: te.durationMs
                }

                if (te.checkpoint_id && te.diff?.file) {
                  setSessionCheckpoints(prev => [
                    { id: te.checkpoint_id, path: te.diff.file, timestamp: new Date().toLocaleTimeString([], { hour12: false }) },
                    ...prev.filter(c => c.id !== te.checkpoint_id).slice(0, 49)
                  ])
                }

                setMessages(prev =>
                  prev.map(m => {
                    if (m.id !== assistantMsgId) return m
                    const existing = m.tools || []
                    const idx = existing.findIndex(t => t.id === toolCard.id)
                    const nextTools =
                      idx >= 0
                        ? existing.map((t, i) => (i === idx ? { ...t, ...toolCard } : t))
                        : [...existing, toolCard]
                    return { ...m, tools: nextTools }
                  })
                )

                if (te.status === 'running') {
                  addTerminalLine('term_build', `[Agent Tool] ${te.name}(${JSON.stringify(te.arguments || {}).slice(0, 120)})`)
                }
              }

              if (ev.file_modified) {
                modifiedAnyFile = true
                if (openFiles.some(f => f.path === ev.file_modified)) {
                  void loadWorkspaceFile(ev.file_modified)
                }
              }

              if (Array.isArray(ev.checkpoints) && ev.checkpoints.length > 0) {
                setMessages(prev =>
                  prev.map(m => (m.id === assistantMsgId ? { ...m, checkpoints: ev.checkpoints } : m))
                )
              }

              if (ev.input_tokens) inTokens = Number(ev.input_tokens)
              if (ev.output_tokens) outTokens = Number(ev.output_tokens)
            } catch (pe: any) {
              if (pe?.message && !pe.message.includes('JSON')) throw pe
            }
          }
        }

        if (modifiedAnyFile) {
          await refreshWorkspaceTree()
        }

        const finalIn = inTokens || Math.max(1, Math.round(trimmed.length / 4))
        const finalOut = outTokens || Math.max(1, Math.round(accumulatedText.length / 4))

        setMessages(prev =>
          prev.map(m =>
            m.id === assistantMsgId
              ? {
                  ...m,
                  content: accumulatedText || '(Completed with tool outputs above.)',
                  thought: accumulatedThought || undefined,
                  tokensUsed: { input: finalIn, output: finalOut }
                }
              : m
          )
        )
        setTotalTokensSession(prev => prev + finalIn + finalOut)
        setTotalCostSession(prev => prev + ((activeModel.costPer1k || 0) * (finalIn + finalOut)) / 1000)
        setExecutionStages(DEFAULT_STAGES.map(s => ({ ...s, status: 'completed' })))
      } catch (err: any) {
        if (err?.name === 'AbortError') {
          setMessages(prev =>
            prev.map(m =>
              m.id === assistantMsgId
                ? { ...m, content: (m.content ? `${m.content}\n\n` : '') + '[Generation aborted by developer]' }
                : m
            )
          )
        } else {
          setMessages(prev =>
            prev.map(m =>
              m.id === assistantMsgId
                ? {
                    ...m,
                    content: `Execution error for model \`${modelSpec}\`: ${err?.message || 'Unknown error'}.\n\nVerify sidecar connection, model availability, or select another model (e.g. local Ollama or Pollinations AI).`
                  }
                : m
            )
          )
          setExecutionStages(prev => prev.map(s => (s.status === 'running' ? { ...s, status: 'failed' } : s)))
        }
      } finally {
        abortControllerRef.current = null
        setIsStreaming(false)
        setAgents(prev =>
          prev.map(a =>
            a.id === 'agent_coding' ? { ...a, status: 'idle', currentTask: 'Ready', progress: 100 } : a
          )
        )
      }
    },
    [activeModel, addTerminalLine, conversationMode, loadWorkspaceFile, messages, openFiles, refreshWorkspaceTree]
  )

  const approveTool = useCallback(
    async (messageId: string, toolId: string) => {
      const targetMsg = messages.find(m => m.id === messageId)
      const targetTool = targetMsg?.tools?.find(t => t.id === toolId)
      setMessages(prev =>
        prev.map(msg =>
          msg.id === messageId
            ? {
                ...msg,
                tools: msg.tools?.map(t => (t.id === toolId ? { ...t, status: 'running' } : t))
              }
            : msg
        )
      )

      if (targetTool?.name === 'execute_command' && targetTool.arguments?.command) {
        const res = await runTerminalCommand(targetTool.arguments.command)
        setMessages(prev =>
          prev.map(msg =>
            msg.id === messageId
              ? {
                  ...msg,
                  tools: msg.tools?.map(t =>
                    t.id === toolId
                      ? {
                          ...t,
                          status: res.exitCode === 0 ? 'completed' : 'failed',
                          output: res.stdout || res.stderr || `Exited with ${res.exitCode}`
                        }
                      : t
                  )
                }
              : msg
          )
        )
        return
      }

      setMessages(prev =>
        prev.map(msg =>
          msg.id === messageId
            ? {
                ...msg,
                tools: msg.tools?.map(t => (t.id === toolId ? { ...t, status: 'completed', output: t.output || 'Approved.' } : t))
              }
            : msg
        )
      )
    },
    [messages, runTerminalCommand]
  )

  const rejectTool = useCallback(
    (messageId: string, toolId: string) => {
      setMessages(prev =>
        prev.map(msg =>
          msg.id === messageId
            ? {
                ...msg,
                tools: msg.tools?.map(t => (t.id === toolId ? { ...t, status: 'failed', output: 'Rejected by user.' } : t))
              }
            : msg
        )
      )
      addTerminalLine('term_1', `[Tool Rejected] ${toolId}`)
    },
    [addTerminalLine]
  )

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
        saveActiveFile,
        createWorkspaceFile,
        refreshWorkspaceTree,
        switchWorkspace,
        rollbackCheckpoint,
        gitStatus,
        gitDiff,
        modifiedFiles,
        messages,
        sendMessage,
        stopGeneration,
        clearMessages,
        approveTool,
        rejectTool,
        isStreaming,
        conversationMode,
        setConversationMode,
        executionStages,
        sessionCheckpoints,
        agents,
        activeModel,
        setActiveModel,
        availableModels,
        providers,
        refreshProviders,
        addProvider,
        updateProvider,
        removeProvider,
        testProviderConnection,
        vaultKeys,
        refreshVaultKeys,
        registerVaultKey,
        deleteVaultKey,
        discoveryCatalog,
        syncDiscoveryCatalog,
        testCatalogModel,
        activateCatalogModel,
        offlineMode,
        setOfflineMode,
        sidecarOnline,
        localDaemons,
        probeLocalDaemons,
        refreshLocalModels,
        lastLocalScanTime,
        installedLocalModels,
        ollamaCloudModels,
        roleModelMappings,
        setRoleModelMapping,
        pullJob,
        startPullModel,
        terminalTabs,
        activeTerminalId,
        setActiveTerminalId,
        terminalOutput,
        addTerminalLine,
        clearTerminal,
        runTerminalCommand,
        mcpServers,
        plugins,
        connectors,
        googleAuth,
        freeCloudCatalog,
        isFreeCloudModalOpen,
        setIsFreeCloudModalOpen,
        refreshGoogleAuth,
        refreshFreeCloudCatalog,
        verifyGoogleToken,
        startGoogleOAuth,
        startOpenRouterGoogleOAuth,
        logoutGoogleAuth,
        testFreeCloudModel,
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
