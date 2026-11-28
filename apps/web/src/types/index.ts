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
  | 'browser'
  | 'terminal'
  | 'memory'
  | 'security'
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

export type ConversationMode = 'chat' | 'assisted' | 'autonomous' | 'unrestricted'

export type UserIntent =
  | 'GREETING'
  | 'GENERAL_CONVERSATION'
  | 'QUESTION'
  | 'TECHNICAL_EXPLANATION'
  | 'CODE_ANALYSIS'
  | 'CODE_GENERATION'
  | 'CODE_MODIFICATION'
  | 'DEBUGGING'
  | 'PROJECT_ANALYSIS'
  | 'RESEARCH'
  | 'SECURITY_ASSESSMENT'
  | 'TOOL_EXECUTION'
  | 'MULTI_STEP_AUTONOMOUS_TASK'

export interface ToolInvocation {
  id: string
  name: string
  arguments: Record<string, any>
  status: 'pending' | 'running' | 'completed' | 'failed' | 'requires_approval'
  riskLevel: 'low' | 'medium' | 'high'
  output?: string
  diffText?: string
  checkpointId?: string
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
  checkpoints?: string[]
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
  intent?: UserIntent
  mode?: ConversationMode
  isFastPath?: boolean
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
  requiresApiKey?: boolean
  contextWindow: number
  supportsTools: boolean
  supportsVision: boolean
  costPer1k: number
  status: 'online' | 'offline' | 'degraded'
  latencyMs: number
  identifier?: string
  parameterSize?: string
  quantization?: string
  diskSizeBytes?: number
  diskSizeFormatted?: string
  format?: string
  hostingType?: 'Local' | 'Ollama Cloud' | 'Cloud Provider'
  category?: 'Installed Locally' | 'Ollama Cloud' | 'Cloud Providers' | 'Verified'
  isVerified?: boolean
  isFavorite?: boolean
  isLoaded?: boolean
  remoteHost?: string
}

export interface DetailedModelInfo {
  name: string
  identifier: string
  full_digest?: string
  model_variant?: string
  family?: string
  format?: string
  parameter_size?: string
  quantization_level?: string
  disk_size_bytes: number
  disk_size_formatted: string
  context_window?: number
  modified_at?: string
  is_cloud_model: boolean
  category: 'Installed Local Model' | 'Ollama Cloud Model'
  hosting_type: 'Local open-weight (on-disk)' | 'Cloud-hosted via Ollama' | 'Local LM Studio Server'
  storage_location?: string
  is_loaded?: boolean
  status: string
  remote_host?: string | null
  remote_model?: string | null
  vram_info?: {
    size_vram: number
    size_vram_formatted: string
    expires_at?: string
    context_length?: number
  } | null
}

export interface ProviderEntity {
  id: string
  name: string
  type: string
  baseUrl: string
  apiKeys: string[]
  isLocal: boolean
  requiresApiKey?: boolean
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
  detailedModels?: DetailedModelInfo[]
  storageDir?: string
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

export type KeySelectionStrategyType =
  | 'ROUND_ROBIN'
  | 'LEAST_RECENTLY_USED'
  | 'LOWEST_USAGE'
  | 'HEALTH_BASED'
  | 'MANUAL'
  | 'PROVIDER_RECOMMENDED'

export type KeyHealthStatus =
  | 'HEALTHY'
  | 'DEGRADED'
  | 'RATE_LIMITED'
  | 'COOLING_DOWN'
  | 'QUOTA_EXHAUSTED'
  | 'INVALID_CREDENTIAL'
  | 'DISABLED'

export interface KeyAccountEntity {
  id: string
  providerId: string
  providerName: string
  label: string
  keyMasked: string
  apiKey: string
  status: KeyHealthStatus
  tier: string
  requestCount: number
  tokenCount: number
  estimatedCostUsd: number
  cooldownRemainingSec?: number
  lastUsed?: string
  lastError?: string
}

export type RoutingStrategyType =
  | 'BEST_QUALITY'
  | 'BEST_SPEED'
  | 'LOWEST_COST'
  | 'LOCAL_FIRST'
  | 'CLOUD_FIRST'
  | 'BALANCED'
  | 'USER_DEFINED'

export interface FailoverChainConfig {
  id: string
  name: string
  strategy: RoutingStrategyType
  primaryProvider: string
  primaryModel: string
  secondaryProvider: string
  secondaryModel: string
  tertiaryProvider: string
  tertiaryModel: string
  fallbackProvider: string
  fallbackModel: string
  maxRetriesPerProvider: number
  preserveTaskState: boolean
}

export type ModelCategoryType =
  | 'Free Cloud Models'
  | 'Free Coding Models'
  | 'Advanced Reasoning Models'
  | 'Local Open-Weight Models'
  | 'Cybersecurity Models'
  | 'Penetration Testing Research Models'
  | 'Defensive Security Models'
  | 'Vision Models'
  | 'Multimodal Models'
  | 'Lightweight Models'
  | 'Large Context Models'
  | 'Embedding Models'
  | 'Reranking Models'
  | 'Agent-Compatible Models'

export type FreeAccessClassificationType =
  | 'Completely Free and Open Weight'
  | 'Free Cloud API'
  | 'Free with Registration'
  | 'Free Trial'
  | 'Free with Daily Limits'
  | 'Free with Monthly Limits'
  | 'Local Inference Required'
  | 'Paid'
  | 'Availability Unverified'

export interface ModelLicenseInfo {
  licenseName: string
  commercialUseAllowed?: boolean
  dataRetentionPolicy?: string
  trainingDataPolicy?: string
  hostingProvider: string
  modelOrigin: string
  requiredAuthentication: string
  licenseUrl?: string
}

export type ModelAvailabilityStatusType =
  | 'DISCOVERED'
  | 'CONNECTED'
  | 'AVAILABLE'
  | 'VERIFIED'
  | 'ACTIVE'
  | 'LOADED'
  | 'UNAVAILABLE'
  | 'RATE_LIMITED'
  | 'AUTHENTICATION_FAILED'
  | 'PROVIDER_OFFLINE'
  | 'UNKNOWN'

export interface ModelVerificationRecordEntity {
  modelId: string
  providerId: string
  status: ModelAvailabilityStatusType
  lastVerifiedAt: number
  verificationMethod: string
  latencyMs?: number
  errorMessage?: string
  isStale: boolean
  details?: Record<string, any>
}

export interface ModelVerificationDashboardStats {
  totalDiscovered: number
  connectedProviders: number
  verifiedModels: number
  activeModels: number
  unavailableModels: number
  rateLimitedModels: number
  localModelsInstalled: number
  localModelsLoaded: number
}

export interface DiscoveredModelEntity {
  id: string
  name: string
  providerId: string
  providerName: string
  description: string
  categories: ModelCategoryType[]
  accessClassification: FreeAccessClassificationType
  accessRequirementsDescription: string
  contextWindow: number
  maxOutputTokens: number
  inputCostPerM: number
  outputCostPerM: number
  supportsTools: boolean
  supportsVision: boolean
  supportsStreaming: boolean
  supportsJsonSchema: boolean
  supportsReasoning: boolean
  rateLimits?: Record<string, any>
  isDeprecated: boolean
  isDownloadable: boolean
  downloadSizeBytes?: number
  parameterSize?: string
  quantization?: string
  licenseInfo: ModelLicenseInfo
  healthStatus: 'online' | 'offline' | 'degraded' | 'untested'
  availabilityStatus?: ModelAvailabilityStatusType
  isActive?: boolean
  isLoaded?: boolean
  verificationRecord?: ModelVerificationRecordEntity
  latencyMs: number
  lastVerifiedAt: string
  isFavorite: boolean
  assignedAgentRoles: string[]
}

export type BenchmarkSourceCategory =
  | 'Official benchmark results'
  | 'Independent benchmark results'
  | 'Community evaluations'
  | 'Internal OMNIFORGE testing'
  | 'Estimated capability assessments'

export interface BenchmarkScoreEntity {
  suiteName: string
  score: number
  metric: string
  sourceType: BenchmarkSourceCategory
  sourceReference: string
  verifiedDate: string
}

export interface ModelCapabilityProfileEntity {
  modelId: string
  modelName: string
  providerId: string
  version: string
  modelSize?: string
  contextWindow: number
  inputModalities: string[]
  outputModalities: string[]
  supportsTools: boolean
  supportsStructuredOutput: boolean
  supportsStreaming: boolean
  licence: string
  hostingRequirements: string
  freeStatus: string
  strengths: string[]
  weaknesses: string[]
  benchmarks: BenchmarkScoreEntity[]
  codingScore: number
  reasoningScore: number
  securityScore: number
  toolScore: number
  speedTokensPerSec: number
  costEfficiencyScore: number
}

export interface TaskRecommendationEntity {
  taskType: string
  recommendedModelId: string
  modelName: string
  providerName: string
  fitScore: number
  rationale: string
  alternativeModelIds: string[]
}

export interface RankedModelEntity {
  rank: number
  modelId: string
  modelName: string
  providerName: string
  score: number
  badge: string
  primaryMetric: string
}



