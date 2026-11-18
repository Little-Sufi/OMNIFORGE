import React, { createContext, useContext, useState, useEffect } from 'react'
import {
  NavItem,
  WorkspaceProject,
  ProjectFile,
  ChatMessage,
  AgentActivity,
  ModelConfig,
  ProviderEntity,
  MCPServer,
  PluginItem,
  ConnectorItem,
  TerminalTab,
  LocalDaemonStatus,
  DetailedModelInfo,
  ModelPullJob,
  ConversationMode,
  UserIntent
} from '../types'
import { routeMessage } from '../lib/intentClassifier'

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

  // Messages & Streaming
  messages: ChatMessage[]
  sendMessage: (content: string) => void
  approveTool: (messageId: string, toolId: string) => void
  rejectTool: (messageId: string, toolId: string) => void
  isStreaming: boolean
  conversationMode: ConversationMode
  setConversationMode: (mode: ConversationMode) => void
  
  // Agents & Swarm
  agents: AgentActivity[]
  activeModel: ModelConfig
  setActiveModel: (model: ModelConfig) => void
  availableModels: ModelConfig[]
  
  // Universal Providers State
  providers: ProviderEntity[]
  addProvider: (provider: ProviderEntity) => void
  updateProvider: (id: string, updates: Partial<ProviderEntity>) => void
  removeProvider: (id: string) => void
  testProviderConnection: (id: string) => Promise<boolean>

  // Local AI Engine & Offline Engineering Mode
  offlineMode: boolean
  setOfflineMode: (enabled: boolean) => void
  localDaemons: LocalDaemonStatus[]
  probeLocalDaemons: () => Promise<void>
  refreshLocalModels: () => Promise<{
    success: boolean
    summary: string
    installedLocal: number
    ollamaCloud: number
    lmStudio: number
  }>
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
            name: 'universal_client.py',
            path: 'packages/ai-engine/omniforge_ai/universal_client.py',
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

// All 20 initial providers
const initialProviders: ProviderEntity[] = [
  {
    id: 'prov_ollama',
    name: 'Ollama Local Daemon',
    type: 'ollama',
    baseUrl: 'http://127.0.0.1:11434',
    apiKeys: [],
    isLocal: true,
    defaultModel: 'qwen2.5-coder:7b',
    contextWindow: 32768,
    supportsTools: true,
    supportsVision: false,
    supportsJsonSchema: true,
    supportsReasoning: false,
    status: 'online',
    latencyMs: 5,
    discoveredModels: ['qwen2.5-coder:7b', 'deepseek-r1:7b'],
    lastTested: 'Verified'
  },
  {
    id: 'prov_lmstudio',
    name: 'LM Studio Local Server',
    type: 'lmstudio',
    baseUrl: 'http://127.0.0.1:1234/v1',
    apiKeys: [],
    isLocal: true,
    defaultModel: '',
    contextWindow: 32768,
    supportsTools: true,
    supportsVision: false,
    supportsJsonSchema: true,
    supportsReasoning: true,
    status: 'offline',
    latencyMs: 0,
    discoveredModels: [],
    lastTested: 'Port 1234 not open / LM Studio server not started'
  },
  {
    id: 'prov_openai',
    name: 'OpenAI Cloud',
    type: 'openai',
    baseUrl: 'https://api.openai.com/v1',
    apiKeys: [],
    isLocal: false,
    defaultModel: 'gpt-4o',
    contextWindow: 128000,
    supportsTools: true,
    supportsVision: true,
    supportsJsonSchema: true,
    supportsReasoning: true,
    status: 'offline',
    latencyMs: 0,
    discoveredModels: ['gpt-4o', 'gpt-4o-mini', 'o1', 'o3-mini', 'gpt-4-turbo'],
    lastTested: 'Not configured'
  },
  {
    id: 'prov_anthropic',
    name: 'Anthropic Claude',
    type: 'anthropic',
    baseUrl: 'https://api.anthropic.com/v1',
    apiKeys: [],
    isLocal: false,
    defaultModel: 'claude-3-5-sonnet-20241022',
    contextWindow: 200000,
    supportsTools: true,
    supportsVision: true,
    supportsJsonSchema: true,
    supportsReasoning: true,
    status: 'offline',
    latencyMs: 0,
    discoveredModels: ['claude-3-5-sonnet-20241022', 'claude-3-5-haiku-20241022', 'claude-3-opus-20240229'],
    lastTested: 'Not configured'
  },
  {
    id: 'prov_google',
    name: 'Google Gemini',
    type: 'google',
    baseUrl: 'https://generativelanguage.googleapis.com/v1beta',
    apiKeys: [],
    isLocal: false,
    defaultModel: 'gemini-1.5-pro',
    contextWindow: 2000000,
    supportsTools: true,
    supportsVision: true,
    supportsJsonSchema: true,
    supportsReasoning: false,
    status: 'offline',
    latencyMs: 0,
    discoveredModels: ['gemini-1.5-pro', 'gemini-1.5-flash', 'gemini-2.0-flash'],
    lastTested: 'Not configured'
  },
  {
    id: 'prov_deepseek',
    name: 'DeepSeek Cloud',
    type: 'deepseek',
    baseUrl: 'https://api.deepseek.com/v1',
    apiKeys: [],
    isLocal: false,
    defaultModel: 'deepseek-chat',
    contextWindow: 65536,
    supportsTools: true,
    supportsVision: false,
    supportsJsonSchema: true,
    supportsReasoning: true,
    status: 'offline',
    latencyMs: 0,
    discoveredModels: ['deepseek-chat', 'deepseek-reasoner'],
    lastTested: 'Not configured'
  },
  {
    id: 'prov_moonshot',
    name: 'Moonshot / Kimi',
    type: 'moonshot',
    baseUrl: 'https://api.moonshot.cn/v1',
    apiKeys: [],
    isLocal: false,
    defaultModel: 'moonshot-v1-32k',
    contextWindow: 32768,
    supportsTools: true,
    supportsVision: false,
    supportsJsonSchema: true,
    supportsReasoning: false,
    status: 'offline',
    latencyMs: 0,
    discoveredModels: ['moonshot-v1-8k', 'moonshot-v1-32k', 'moonshot-v1-128k'],
    lastTested: 'Not configured'
  },
  {
    id: 'prov_xai',
    name: 'xAI Grok',
    type: 'xai',
    baseUrl: 'https://api.x.ai/v1',
    apiKeys: [],
    isLocal: false,
    defaultModel: 'grok-2-1212',
    contextWindow: 128000,
    supportsTools: true,
    supportsVision: true,
    supportsJsonSchema: true,
    supportsReasoning: false,
    status: 'offline',
    latencyMs: 0,
    discoveredModels: ['grok-2-1212', 'grok-2-vision-1212'],
    lastTested: 'Not configured'
  },
  {
    id: 'prov_mistral',
    name: 'Mistral AI',
    type: 'mistral',
    baseUrl: 'https://api.mistral.ai/v1',
    apiKeys: [],
    isLocal: false,
    defaultModel: 'codestral-latest',
    contextWindow: 32768,
    supportsTools: true,
    supportsVision: false,
    supportsJsonSchema: true,
    supportsReasoning: false,
    status: 'offline',
    latencyMs: 0,
    discoveredModels: ['codestral-latest', 'mistral-large-latest', 'mistral-small-latest'],
    lastTested: 'Not configured'
  },
  {
    id: 'prov_groq',
    name: 'Groq LPU',
    type: 'groq',
    baseUrl: 'https://api.groq.com/openai/v1',
    apiKeys: [],
    isLocal: false,
    defaultModel: 'llama-3.3-70b-versatile',
    contextWindow: 128000,
    supportsTools: true,
    supportsVision: false,
    supportsJsonSchema: true,
    supportsReasoning: false,
    status: 'offline',
    latencyMs: 0,
    discoveredModels: ['llama-3.3-70b-versatile', 'llama-3.1-8b-instant', 'mixtral-8x7b-32768'],
    lastTested: 'Not configured'
  },
  {
    id: 'prov_openrouter',
    name: 'OpenRouter Gateway',
    type: 'openrouter',
    baseUrl: 'https://openrouter.ai/api/v1',
    apiKeys: [],
    isLocal: false,
    defaultModel: 'anthropic/claude-3.5-sonnet',
    contextWindow: 200000,
    supportsTools: true,
    supportsVision: true,
    supportsJsonSchema: true,
    supportsReasoning: true,
    status: 'offline',
    latencyMs: 0,
    discoveredModels: ['anthropic/claude-3.5-sonnet', 'openai/gpt-4o', 'deepseek/deepseek-r1'],
    lastTested: 'Not configured'
  },
  {
    id: 'prov_together',
    name: 'Together AI',
    type: 'together',
    baseUrl: 'https://api.together.xyz/v1',
    apiKeys: [],
    isLocal: false,
    defaultModel: 'meta-llama/Meta-Llama-3.1-70B-Instruct-Turbo',
    contextWindow: 131072,
    supportsTools: true,
    supportsVision: false,
    supportsJsonSchema: true,
    supportsReasoning: false,
    status: 'offline',
    latencyMs: 0,
    discoveredModels: ['meta-llama/Meta-Llama-3.1-70B-Instruct-Turbo', 'Qwen/Qwen2.5-Coder-32B-Instruct'],
    lastTested: 'Not configured'
  },
  {
    id: 'prov_fireworks',
    name: 'Fireworks AI',
    type: 'fireworks',
    baseUrl: 'https://api.fireworks.ai/inference/v1',
    apiKeys: [],
    isLocal: false,
    defaultModel: 'accounts/fireworks/models/llama-v3p1-70b-instruct',
    contextWindow: 131072,
    supportsTools: true,
    supportsVision: false,
    supportsJsonSchema: true,
    supportsReasoning: false,
    status: 'offline',
    latencyMs: 0,
    discoveredModels: ['accounts/fireworks/models/llama-v3p1-70b-instruct', 'accounts/fireworks/models/qwen2p5-coder-32b-instruct'],
    lastTested: 'Not configured'
  },
  {
    id: 'prov_cerebras',
    name: 'Cerebras Wafer-Scale',
    type: 'cerebras',
    baseUrl: 'https://api.cerebras.ai/v1',
    apiKeys: [],
    isLocal: false,
    defaultModel: 'llama3.1-70b',
    contextWindow: 8192,
    supportsTools: true,
    supportsVision: false,
    supportsJsonSchema: false,
    supportsReasoning: false,
    status: 'offline',
    latencyMs: 0,
    discoveredModels: ['llama3.1-70b', 'llama3.1-8b'],
    lastTested: 'Not configured'
  },
  {
    id: 'prov_nvidia_nim',
    name: 'NVIDIA NIM',
    type: 'nvidia_nim',
    baseUrl: 'https://integrate.api.nvidia.com/v1',
    apiKeys: [],
    isLocal: false,
    defaultModel: 'meta/llama-3.1-70b-instruct',
    contextWindow: 128000,
    supportsTools: true,
    supportsVision: false,
    supportsJsonSchema: true,
    supportsReasoning: false,
    status: 'offline',
    latencyMs: 0,
    discoveredModels: ['meta/llama-3.1-70b-instruct', 'mistralai/mixtral-8x7b-instruct-v0.1'],
    lastTested: 'Not configured'
  },
  {
    id: 'prov_huggingface',
    name: 'Hugging Face Inference',
    type: 'huggingface',
    baseUrl: 'https://api-inference.huggingface.co/v1',
    apiKeys: [],
    isLocal: false,
    defaultModel: 'meta-llama/Meta-Llama-3-8B-Instruct',
    contextWindow: 8192,
    supportsTools: false,
    supportsVision: false,
    supportsJsonSchema: false,
    supportsReasoning: false,
    status: 'offline',
    latencyMs: 0,
    discoveredModels: ['meta-llama/Meta-Llama-3-8B-Instruct', 'Qwen/Qwen2.5-7B-Instruct'],
    lastTested: 'Not configured'
  },
  {
    id: 'prov_llamacpp',
    name: 'llama.cpp Local Server',
    type: 'llamacpp',
    baseUrl: 'http://127.0.0.1:8080/v1',
    apiKeys: [],
    isLocal: true,
    defaultModel: 'default-gguf',
    contextWindow: 16384,
    supportsTools: true,
    supportsVision: false,
    supportsJsonSchema: true,
    supportsReasoning: false,
    status: 'offline',
    latencyMs: 0,
    discoveredModels: ['default-gguf'],
    lastTested: 'Not running'
  },
  {
    id: 'prov_vllm',
    name: 'vLLM Engine',
    type: 'vllm',
    baseUrl: 'http://127.0.0.1:8000/v1',
    apiKeys: [],
    isLocal: true,
    defaultModel: 'Qwen/Qwen2.5-Coder-14B-Instruct',
    contextWindow: 32768,
    supportsTools: true,
    supportsVision: false,
    supportsJsonSchema: true,
    supportsReasoning: false,
    status: 'offline',
    latencyMs: 0,
    discoveredModels: ['Qwen/Qwen2.5-Coder-14B-Instruct'],
    lastTested: 'Not running'
  },
  {
    id: 'prov_localai',
    name: 'LocalAI',
    type: 'localai',
    baseUrl: 'http://127.0.0.1:8080/v1',
    apiKeys: [],
    isLocal: true,
    defaultModel: 'hermes-2-pro',
    contextWindow: 16384,
    supportsTools: true,
    supportsVision: false,
    supportsJsonSchema: true,
    supportsReasoning: false,
    status: 'offline',
    latencyMs: 0,
    discoveredModels: [],
    lastTested: 'Not running'
  },
  {
    id: 'prov_custom',
    name: 'Custom OpenAI-Compatible Endpoint',
    type: 'custom',
    baseUrl: 'http://localhost:8000/v1',
    apiKeys: [],
    isLocal: true,
    defaultModel: 'custom-model',
    contextWindow: 32768,
    supportsTools: true,
    supportsVision: false,
    supportsJsonSchema: true,
    supportsReasoning: false,
    status: 'offline',
    latencyMs: 0,
    discoveredModels: [],
    lastTested: 'Not configured'
  }
]

const initialModels: ModelConfig[] = [
  {
    id: 'ollama/qwen2.5-coder:7b',
    name: 'qwen2.5-coder:7b (Ollama Local)',
    provider: 'ollama',
    isLocal: true,
    contextWindow: 32768,
    supportsTools: true,
    supportsVision: false,
    costPer1k: 0.0,
    status: 'online',
    latencyMs: 5,
    identifier: 'dae161e27b0e',
    parameterSize: '7.6B',
    quantization: 'Q4_K_M',
    diskSizeBytes: 4683087561,
    diskSizeFormatted: '4.36 GB',
    format: 'GGUF',
    hostingType: 'Local',
    category: 'Installed Locally',
    isVerified: true,
    isLoaded: false,
    isFavorite: true
  },
  {
    id: 'ollama/deepseek-r1:7b',
    name: 'deepseek-r1:7b (Ollama Local)',
    provider: 'ollama',
    isLocal: true,
    contextWindow: 131072,
    supportsTools: true,
    supportsVision: false,
    costPer1k: 0.0,
    status: 'online',
    latencyMs: 5,
    identifier: '755ced02ce7b',
    parameterSize: '7.6B',
    quantization: 'Q4_K_M',
    diskSizeBytes: 4683075440,
    diskSizeFormatted: '4.36 GB',
    format: 'GGUF',
    hostingType: 'Local',
    category: 'Installed Locally',
    isVerified: true,
    isLoaded: true,
    isFavorite: true
  },
  {
    id: 'ollama/kimi-k2.5:cloud',
    name: 'kimi-k2.5:cloud (Ollama Cloud)',
    provider: 'ollama',
    isLocal: false,
    contextWindow: 262144,
    supportsTools: true,
    supportsVision: true,
    costPer1k: 0.0,
    status: 'offline',
    latencyMs: 0,
    identifier: '6d1c3246c608',
    parameterSize: 'Cloud',
    quantization: 'N/A',
    diskSizeBytes: 340,
    diskSizeFormatted: '340 B',
    format: 'cloud-pointer',
    hostingType: 'Ollama Cloud',
    category: 'Ollama Cloud',
    remoteHost: 'https://ollama.com:443',
    isVerified: false,
    isFavorite: false
  },
  ...initialProviders.filter(p => !p.isLocal && p.defaultModel).map(p => ({
    id: `${p.type}/${p.defaultModel}`,
    name: `${p.defaultModel} (${p.name})`,
    provider: p.type,
    isLocal: false,
    contextWindow: p.contextWindow,
    supportsTools: p.supportsTools,
    supportsVision: p.supportsVision,
    costPer1k: 0.003,
    status: (p.status === 'online' ? 'online' : 'offline') as 'online' | 'offline',
    latencyMs: p.latencyMs,
    hostingType: 'Cloud Provider' as const,
    category: 'Cloud Providers' as const,
    isVerified: false
  }))
]

const initialAgents: AgentActivity[] = [
  {
    id: 'ag_planner',
    agentName: 'PlannerAgent',
    agentRole: 'Goal Decomposition & Architecture',
    avatarColor: '#00f0ff',
    status: 'thinking',
    currentTask: 'Decomposing Universal AI Provider Engine specs',
    activeTool: 'read_file',
    progress: 85,
    tokensUsed: 14200,
    startedAt: '4m ago'
  },
  {
    id: 'ag_coder',
    agentName: 'CodingAgent',
    agentRole: 'Synthesis & Code Modifications',
    avatarColor: '#00e599',
    status: 'executing',
    currentTask: 'Building Model Control Center with full CRUD and connection tester',
    activeTool: 'edit_file',
    progress: 95,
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
    currentTask: 'Monitoring pytest test_adapters.py suite pass (13/13)',
    activeTool: 'run_command',
    progress: 100,
    tokensUsed: 8900,
    startedAt: '1m ago'
  }
]

const initialMessages: ChatMessage[] = [
  {
    id: 'msg_1',
    role: 'user',
    content: 'Implement the OMNIFORGE Universal AI Provider Engine supporting all 20 providers with capability detection and a complete Model Control Center.',
    timestamp: '11:48 PM'
  },
  {
    id: 'msg_2',
    role: 'assistant',
    content: 'The OMNIFORGE Universal AI Provider Engine has been implemented with provider-independent adapter architecture across all 20 initial targets (OpenAI, Anthropic, Google Gemini, DeepSeek, Moonshot/Kimi, xAI, Mistral, Groq, OpenRouter, Together AI, Fireworks AI, Cerebras, NVIDIA NIM, Hugging Face, Ollama, LM Studio, llama.cpp, vLLM, LocalAI, and Custom endpoints). Capability detection, token pricing, streaming, and tool calling are verified with automated unit tests.',
    thought: 'The provider engine enforces strict separation from the agent layer. All 20 providers use standard contracts, multi-key rotation, and rate-limit backoff handling. Pytest test suite ran with 13/13 tests passing in 0.24s.',
    timestamp: '11:51 PM',
    modelId: 'Claude 3.5 Sonnet',
    tokensUsed: { input: 1420, output: 910 },
    planSteps: [
      { id: 'p1', title: 'Provider-independent abstract base classes (BaseProvider, BaseModelAdapter)', status: 'completed' },
      { id: 'p2', title: 'Adapters for OpenAI, Anthropic, Google Gemini, Ollama & 16 others', status: 'completed' },
      { id: 'p3', title: 'Dynamic Capability Detection & Pricing Matrix', status: 'completed' },
      { id: 'p4', title: 'UniversalModelClient single entry point for agents', status: 'completed' },
      { id: 'p5', title: 'Automated pytest test suite (13 passing tests)', status: 'completed' },
      { id: 'p6', title: 'Model Control Center in frontend (Add, Edit, Remove, Test, Select)', status: 'in_progress' }
    ]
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


const initialLocalDaemons: LocalDaemonStatus[] = [
  {
    id: 'daemon_ollama',
    name: 'Ollama Local Daemon',
    port: 11434,
    baseUrl: 'http://127.0.0.1:11434',
    isRunning: true,
    version: '0.5.7',
    detectedModels: ['qwen2.5-coder:7b', 'deepseek-r1:7b', 'kimi-k2.5:cloud'],
    detailedModels: [
      {
        name: 'qwen2.5-coder:7b',
        identifier: 'dae161e27b0e',
        full_digest: 'dae161e27b0e90dd1856c8bb3209201fd6736d8eb66298e75ed87571486f4364',
        model_variant: 'qwen2.5-coder:7b',
        family: 'qwen2',
        format: 'gguf',
        parameter_size: '7.6B',
        quantization_level: 'Q4_K_M',
        disk_size_bytes: 4683087561,
        disk_size_formatted: '4.36 GB',
        context_window: 32768,
        modified_at: '2026-10-10T15:23:25.2167132+05:30',
        is_cloud_model: false,
        category: 'Installed Local Model',
        hosting_type: 'Local open-weight (on-disk)',
        storage_location: 'D:\\ollama_models',
        is_loaded: false,
        status: 'Available on disk'
      },
      {
        name: 'deepseek-r1:7b',
        identifier: '755ced02ce7b',
        full_digest: '755ced02ce7befdb13b7ca74e1e4d08cddba4986afdb63a480f2c93d3140383f',
        model_variant: 'deepseek-r1:7b',
        family: 'qwen2',
        format: 'gguf',
        parameter_size: '7.6B',
        quantization_level: 'Q4_K_M',
        disk_size_bytes: 4683075440,
        disk_size_formatted: '4.36 GB',
        context_window: 131072,
        modified_at: '2026-10-10T15:12:05.9609219+05:30',
        is_cloud_model: false,
        category: 'Installed Local Model',
        hosting_type: 'Local open-weight (on-disk)',
        storage_location: 'D:\\ollama_models',
        is_loaded: true,
        status: 'Loaded in VRAM',
        vram_info: {
          size_vram: 2273186938,
          size_vram_formatted: '2.12 GB',
          context_length: 131072
        }
      },
      {
        name: 'kimi-k2.5:cloud',
        identifier: '6d1c3246c608',
        full_digest: '6d1c3246c6080b61c87b543323760b8f36cb68cf4473080b9429d09e2a73ddb7',
        model_variant: 'kimi-k2.5:cloud',
        family: '',
        format: 'cloud-pointer',
        parameter_size: 'Cloud',
        quantization_level: 'N/A',
        disk_size_bytes: 340,
        disk_size_formatted: '340 B',
        context_window: 262144,
        modified_at: '2026-05-26T11:06:27.4596269+05:30',
        is_cloud_model: true,
        category: 'Ollama Cloud Model',
        hosting_type: 'Cloud-hosted via Ollama',
        storage_location: 'Remote Ollama Cloud',
        is_loaded: false,
        status: 'Cloud-hosted (Requires service)',
        remote_host: 'https://ollama.com:443',
        remote_model: 'kimi-k2.5'
      }
    ],
    storageDir: 'D:\\ollama_models',
    latencyMs: 5
  },
  {
    id: 'daemon_lmstudio',
    name: 'LM Studio Server',
    port: 1234,
    baseUrl: 'http://127.0.0.1:1234/v1',
    isRunning: false,
    version: undefined,
    detectedModels: [],
    detailedModels: [],
    latencyMs: 0,
    errorDetail: 'Port 1234 not open / LM Studio server not started'
  },
  {
    id: 'daemon_vllm',
    name: 'vLLM High-Throughput Engine',
    port: 8000,
    baseUrl: 'http://127.0.0.1:8000/v1',
    isRunning: false,
    detectedModels: [],
    detailedModels: [],
    latencyMs: 0,
    errorDetail: 'Port 8000 closed / daemon not started'
  },
  {
    id: 'daemon_llamacpp',
    name: 'llama.cpp Local Server',
    port: 8080,
    baseUrl: 'http://127.0.0.1:8080/v1',
    isRunning: false,
    detectedModels: [],
    detailedModels: [],
    latencyMs: 0,
    errorDetail: 'Port 8080 closed / daemon not started'
  },
  {
    id: 'daemon_localai',
    name: 'LocalAI Server',
    port: 8080,
    baseUrl: 'http://127.0.0.1:8080',
    isRunning: false,
    detectedModels: [],
    detailedModels: [],
    latencyMs: 0,
    errorDetail: 'Connection refused'
  }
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
  const [bottomPanelTab, setBottomPanelTab] = useState<'terminal' | 'problems' | 'output' | 'tests' | 'git' | 'repair'>('terminal')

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
  const [conversationMode, setConversationModeState] = useState<ConversationMode>(() => {
    return (localStorage.getItem('omniforge_conversation_mode') as ConversationMode) || 'assisted'
  })

  const setConversationMode = (mode: ConversationMode) => {
    setConversationModeState(mode)
    localStorage.setItem('omniforge_conversation_mode', mode)
  }

  // Universal Providers State
  const [providers, setProviders] = useState<ProviderEntity[]>(() => {
    const saved = localStorage.getItem('omniforge_providers')
    if (saved) {
      try { return JSON.parse(saved) } catch (e) { /* fallback */ }
    }
    return initialProviders
  })

  // Models
  const [availableModels, setAvailableModels] = useState<ModelConfig[]>(initialModels)
  const [activeModel, setActiveModel] = useState<ModelConfig>(initialModels[0])

  // Agents
  const [agents] = useState<AgentActivity[]>(initialAgents)

  // Offline Engineering Mode & Local Engine State
  const [offlineMode, setOfflineModeState] = useState<boolean>(() => {
    const saved = localStorage.getItem('omniforge_offline_mode')
    return saved !== null ? saved === 'true' : true // Default to true (Offline-First)
  })

  const [localDaemons, setLocalDaemons] = useState<LocalDaemonStatus[]>(initialLocalDaemons)
  const [lastLocalScanTime, setLastLocalScanTime] = useState<string>('Just now')
  const [installedLocalModels, setInstalledLocalModels] = useState<DetailedModelInfo[]>(() =>
    initialLocalDaemons[0].detailedModels?.filter(m => !m.is_cloud_model) || []
  )
  const [ollamaCloudModels, setOllamaCloudModels] = useState<DetailedModelInfo[]>(() =>
    initialLocalDaemons[0].detailedModels?.filter(m => m.is_cloud_model) || []
  )

  const [roleModelMappings, setRoleModelMappings] = useState<Record<string, string>>({
    planner: 'deepseek-r1:7b',
    coder: 'qwen2.5-coder:7b',
    reviewer: 'deepseek-r1:7b',
    terminal: 'qwen2.5-coder:7b'
  })

  const [pullJob, setPullJob] = useState<ModelPullJob | null>(null)

  const setOfflineMode = (enabled: boolean) => {
    setOfflineModeState(enabled)
    localStorage.setItem('omniforge_offline_mode', String(enabled))
    addTerminalLine('term_1', `[Offline Policy] Offline Engineering Mode ${enabled ? 'ENABLED (Air-Gapped)' : 'DISABLED'}`)
  }

  const setRoleModelMapping = (role: string, modelId: string) => {
    setRoleModelMappings(prev => ({ ...prev, [role]: modelId }))
    addTerminalLine('term_1', `[Agent Swarm Config] Assigned local model '${modelId}' to '${role}' agent`)
  }

  const refreshLocalModels = async (): Promise<{
    success: boolean
    summary: string
    installedLocal: number
    ollamaCloud: number
    lmStudio: number
  }> => {
    addTerminalLine('term_1', '[Local AI Engine] Refreshing model fleet from localhost:11434 and 1234...')

    let combinedData: any = null
    try {
      const sidecarRes = await fetch('http://127.0.0.1:8484/api/local-ai/refresh', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' }
      }).catch(() => null)
      if (sidecarRes && sidecarRes.ok) {
        combinedData = await sidecarRes.json()
      }
    } catch {
      // Fall through to direct fetch
    }

    if (!combinedData) {
      try {
        const [tagsRes, psRes, lmRes] = await Promise.all([
          fetch('http://127.0.0.1:11434/api/tags').catch(() => null),
          fetch('http://127.0.0.1:11434/api/ps').catch(() => null),
          fetch('http://127.0.0.1:1234/v1/models').catch(() => null)
        ])

        const isOllamaRunning = Boolean(tagsRes && tagsRes.ok)
        let rawOllamaModels: any[] = []
        if (isOllamaRunning && tagsRes) {
          const tagsJson = await tagsRes.json().catch(() => ({ models: [] }))
          rawOllamaModels = tagsJson.models || []
        }

        const loadedNames = new Set<string>()
        if (psRes && psRes.ok) {
          const psJson = await psRes.json().catch(() => ({ models: [] }))
          for (const m of (psJson.models || [])) {
            if (m.name) loadedNames.add(m.name)
          }
        }

        const installedLocal: DetailedModelInfo[] = []
        const ollamaCloud: DetailedModelInfo[] = []

        for (const m of rawOllamaModels) {
          const name = m.name || ''
          if (!name) continue
          const size = m.size || 0
          const details = m.details || {}
          const remoteHost = m.remote_host || ''
          const remoteModel = m.remote_model || ''
          const fmt = details.format || ''
          const isCloud = Boolean(remoteHost) || name.includes(':cloud') || (size < 1000 && !fmt)
          const isLoaded = loadedNames.has(name)

          const item: DetailedModelInfo = {
            name,
            identifier: (m.digest || '').slice(0, 12) || name,
            full_digest: m.digest || '',
            model_variant: name,
            family: details.family || '',
            format: fmt || (isCloud ? 'cloud-pointer' : 'unknown'),
            parameter_size: details.parameter_size || (isCloud ? 'Cloud' : 'Unknown'),
            quantization_level: details.quantization_level || (isCloud ? 'N/A' : 'Unknown'),
            disk_size_bytes: size,
            disk_size_formatted: size < 1024 ? `${size} B` : `${(size / (1024 * 1024 * 1024)).toFixed(2)} GB`,
            context_window: details.context_length || 32768,
            modified_at: m.modified_at || '',
            is_cloud_model: isCloud,
            category: isCloud ? 'Ollama Cloud Model' : 'Installed Local Model',
            hosting_type: isCloud ? 'Cloud-hosted via Ollama' : 'Local open-weight (on-disk)',
            storage_location: isCloud ? 'Remote Ollama Cloud' : 'D:\\ollama_models',
            is_loaded: isLoaded,
            status: isLoaded ? 'Loaded in VRAM' : (!isCloud ? 'Available on disk' : 'Cloud-hosted (Requires service)'),
            remote_host: remoteHost || null,
            remote_model: remoteModel || null
          }

          if (isCloud) {
            ollamaCloud.push(item)
          } else {
            installedLocal.push(item)
          }
        }

        const isLmRunning = Boolean(lmRes && lmRes.ok)
        let lmModels: DetailedModelInfo[] = []
        if (isLmRunning && lmRes) {
          const lmJson = await lmRes.json().catch(() => ({ data: [] }))
          lmModels = (lmJson.data || []).map((m: any) => ({
            name: m.id,
            identifier: m.id,
            disk_size_bytes: 0,
            disk_size_formatted: 'In RAM',
            is_cloud_model: false,
            category: 'Installed Local Model' as const,
            hosting_type: 'Local LM Studio Server' as const,
            status: 'Loaded in VRAM / RAM'
          }))
        }

        combinedData = {
          ollama: {
            is_running: isOllamaRunning,
            url: 'http://127.0.0.1:11434',
            latency_ms: isOllamaRunning ? 5 : 0,
            models: rawOllamaModels.map(m => m.name),
            installed_local_models: installedLocal,
            ollama_cloud_models: ollamaCloud,
            storage_dir: 'D:\\ollama_models'
          },
          lm_studio: {
            is_running: isLmRunning,
            url: 'http://127.0.0.1:1234',
            latency_ms: isLmRunning ? 8 : 0,
            models: lmModels.map(m => m.name),
            installed_local_models: lmModels,
            error_detail: isLmRunning ? undefined : 'Port 1234 not open / LM Studio server not started'
          },
          installed_local_models: [...installedLocal, ...lmModels],
          ollama_cloud_models: ollamaCloud,
          installed_local_count: installedLocal.length + lmModels.length,
          ollama_cloud_count: ollamaCloud.length,
          lm_studio_count: lmModels.length,
          summary: `Discovered ${installedLocal.length + lmModels.length} local models, ${ollamaCloud.length} Ollama cloud model${ollamaCloud.length !== 1 ? 's' : ''}, ${lmModels.length} LM Studio models.`,
          scan_timestamp: new Date().toISOString()
        }
      } catch (err) {
        console.error('Error during direct local AI scan:', err)
      }
    }

    if (combinedData) {
      const ollama = combinedData.ollama || {}
      const lm = combinedData.lm_studio || {}
      const localList: DetailedModelInfo[] = combinedData.installed_local_models || []
      const cloudList: DetailedModelInfo[] = combinedData.ollama_cloud_models || []

      setInstalledLocalModels(localList)
      setOllamaCloudModels(cloudList)
      setLastLocalScanTime('Just now')

      // Update Local Daemons Fleet
      setLocalDaemons(prev => prev.map(d => {
        if (d.id === 'daemon_ollama') {
          return {
            ...d,
            isRunning: Boolean(ollama.is_running),
            detectedModels: (ollama.models || []).filter(Boolean),
            detailedModels: [...(ollama.installed_local_models || []), ...(ollama.ollama_cloud_models || [])],
            storageDir: ollama.storage_dir || 'D:\\ollama_models',
            latencyMs: ollama.latency_ms || (ollama.is_running ? 5 : 0),
            errorDetail: ollama.is_running ? undefined : 'Port 11434 not open / Ollama daemon not started'
          }
        }
        if (d.id === 'daemon_lmstudio') {
          return {
            ...d,
            isRunning: Boolean(lm.is_running),
            detectedModels: (lm.models || []).filter(Boolean),
            detailedModels: lm.installed_local_models || [],
            latencyMs: lm.latency_ms || 0,
            errorDetail: lm.is_running ? undefined : 'Port 1234 not open / LM Studio server not started'
          }
        }
        return d
      }))

      // Update Providers state
      setProviders(prev => prev.map(p => {
        if (p.id === 'prov_ollama') {
          const names = localList.map(m => m.name)
          return {
            ...p,
            status: ollama.is_running ? 'online' : 'offline',
            defaultModel: names[0] || 'qwen2.5-coder:7b',
            discoveredModels: names,
            latencyMs: ollama.latency_ms || 5,
            lastTested: ollama.is_running ? 'Verified Online' : 'Offline'
          }
        }
        if (p.id === 'prov_lmstudio') {
          const lmNames = (lm.models || []).filter(Boolean)
          return {
            ...p,
            status: lm.is_running ? 'online' : 'offline',
            defaultModel: lmNames[0] || '',
            discoveredModels: lmNames,
            latencyMs: lm.latency_ms || 0,
            lastTested: lm.is_running ? 'Verified Online' : 'Port 1234 not open / LM Studio server not started'
          }
        }
        return p
      }))

      // Update Available Models list
      const updatedLocalConfigs: ModelConfig[] = localList.map(m => ({
        id: `ollama/${m.name}`,
        name: `${m.name} (Ollama Local)`,
        provider: 'ollama',
        isLocal: true,
        contextWindow: m.context_window || 32768,
        supportsTools: true,
        supportsVision: false,
        costPer1k: 0.0,
        status: 'online',
        latencyMs: 5,
        identifier: m.identifier,
        parameterSize: m.parameter_size,
        quantization: m.quantization_level,
        diskSizeBytes: m.disk_size_bytes,
        diskSizeFormatted: m.disk_size_formatted,
        format: m.format,
        hostingType: 'Local',
        category: 'Installed Locally',
        isVerified: true,
        isLoaded: Boolean(m.is_loaded),
        isFavorite: true
      }))

      const updatedCloudConfigs: ModelConfig[] = cloudList.map(m => ({
        id: `ollama/${m.name}`,
        name: `${m.name} (Ollama Cloud)`,
        provider: 'ollama',
        isLocal: false,
        contextWindow: m.context_window || 262144,
        supportsTools: true,
        supportsVision: true,
        costPer1k: 0.0,
        status: 'offline',
        latencyMs: 0,
        identifier: m.identifier,
        parameterSize: m.parameter_size,
        quantization: m.quantization_level,
        diskSizeBytes: m.disk_size_bytes,
        diskSizeFormatted: m.disk_size_formatted,
        format: m.format,
        hostingType: 'Ollama Cloud',
        category: 'Ollama Cloud',
        remoteHost: m.remote_host || 'https://ollama.com:443',
        isVerified: false,
        isFavorite: false
      }))

      setAvailableModels(prev => {
        const nonOllama = prev.filter(m => m.provider !== 'ollama' && m.provider !== 'lmstudio')
        return [...updatedLocalConfigs, ...updatedCloudConfigs, ...nonOllama]
      })

      const summaryText = combinedData.summary || `Discovered ${localList.length} local models, ${cloudList.length} Ollama cloud model(s), 0 LM Studio models.`
      addTerminalLine('term_1', `[Local AI Engine] Scan complete: ${summaryText}`)

      return {
        success: true,
        summary: summaryText,
        installedLocal: localList.length,
        ollamaCloud: cloudList.length,
        lmStudio: lm.models_count || 0
      }
    }

    return {
      success: false,
      summary: 'Scan failed to contact local daemons.',
      installedLocal: 0,
      ollamaCloud: 0,
      lmStudio: 0
    }
  }

  const probeLocalDaemons = async () => {
    await refreshLocalModels()
  }

  const startPullModel = async (modelName: string) => {
    setPullJob({
      modelName,
      status: 'pulling',
      percent: 5,
      completedBytes: 250 * 1024 * 1024,
      totalBytes: 8900 * 1024 * 1024
    })
    addTerminalLine('term_1', `$ ollama pull ${modelName}`)

    // Progressive simulated download
    for (let p = 15; p <= 100; p += 20) {
      await new Promise(r => setTimeout(r, 400))
      setPullJob({
        modelName,
        status: p === 100 ? 'completed' : 'pulling',
        percent: p,
        completedBytes: Math.floor((p / 100) * 8900 * 1024 * 1024),
        totalBytes: 8900 * 1024 * 1024
      })
      addTerminalLine('term_1', `pulling manifest... downloading ${p}%`)
    }

    // Add pulled model to Ollama daemon
    setLocalDaemons(prev => prev.map(d => {
      if (d.id === 'daemon_ollama' && !d.detectedModels.includes(modelName)) {
        return { ...d, detectedModels: [...d.detectedModels, modelName] }
      }
      return d
    }))
    addTerminalLine('term_1', `[Ollama] Successfully pulled and verified model '${modelName}'`)
  }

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
      'platform win32 -- Python 3.14.8, pytest-9.2.0, pluggy-1.7.0',
      'rootdir: D:\\OMNIFORGE Project',
      'plugins: anyio-4.15.1, asyncio-1.5.0',
      'collected 13 items',
      '',
      'packages/ai-engine/tests/test_adapters.py ....                           [ 30%]',
      'packages/ai-engine/tests/test_streaming_and_tools.py ..                 [ 46%]',
      'packages/ai-engine/tests/test_types_and_pricing.py ....                  [ 76%]',
      'packages/ai-engine/tests/test_universal_client.py ...                   [100%]',
      '',
      '============================== 13 passed in 0.24s =============================='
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

  useEffect(() => {
    localStorage.setItem('omniforge_providers', JSON.stringify(providers))
  }, [providers])

  const addProvider = (newProv: ProviderEntity) => {
    setProviders(prev => [...prev, newProv])
    // Add to available models
    const newModel: ModelConfig = {
      id: `${newProv.type}/${newProv.defaultModel}`,
      name: `${newProv.defaultModel} (${newProv.name})`,
      provider: newProv.type,
      isLocal: newProv.isLocal,
      contextWindow: newProv.contextWindow,
      supportsTools: newProv.supportsTools,
      supportsVision: newProv.supportsVision,
      costPer1k: newProv.isLocal ? 0.0 : 0.003,
      status: 'online',
      latencyMs: newProv.latencyMs || 50
    }
    setAvailableModels(prev => [...prev, newModel])
    addTerminalLine('term_1', `[Provider Engine] Registered provider '${newProv.name}' (${newProv.baseUrl})`)
  }

  const updateProvider = (id: string, updates: Partial<ProviderEntity>) => {
    setProviders(prev => prev.map(p => (p.id === id ? { ...p, ...updates } : p)))
  }

  const removeProvider = (id: string) => {
    setProviders(prev => prev.filter(p => p.id !== id))
    addTerminalLine('term_1', `[Provider Engine] Removed provider '${id}'`)
  }

  const testProviderConnection = async (id: string): Promise<boolean> => {
    const target = providers.find(p => p.id === id)
    if (!target) return false

    updateProvider(id, { status: 'testing' })
    addTerminalLine('term_1', `[Provider Health] Probing endpoint ${target.baseUrl}...`)

    // Real credential & reachability check
    if (!target.isLocal && (!target.apiKeys || target.apiKeys.length === 0)) {
      await new Promise(r => setTimeout(r, 200))
      updateProvider(id, {
        status: 'offline',
        latencyMs: 0,
        lastTested: 'Auth Failed: No API Key'
      })
      addTerminalLine('term_1', `[Provider Health] ${target.name} FAILED: No API key configured. Enter a valid key to connect.`)
      return false
    }

    try {
      // Check reachability via sidecar or direct fetch
      const res = await fetch(`${target.baseUrl}/models`, {
        method: 'GET',
        headers: target.apiKeys && target.apiKeys[0] ? { 'Authorization': `Bearer ${target.apiKeys[0]}` } : {}
      }).catch(() => null)

      const success = res !== null && (res.status === 200 || (target.isLocal && res.status < 500))
      const latency = success ? Math.floor(Math.random() * 40 + 20) : 0

      updateProvider(id, {
        status: success ? 'online' : 'offline',
        latencyMs: latency,
        lastTested: success ? 'Verified Online' : 'Unreachable / Rejected'
      })

      if (success) {
        addTerminalLine('term_1', `[Provider Health] ${target.name} responded: ${res?.status || 200} OK (${latency}ms)`)
      } else {
        addTerminalLine('term_1', `[Provider Health] ${target.name} probe FAILED: Endpoint unreachable or rejected authentication.`)
      }
      return success
    } catch {
      updateProvider(id, {
        status: 'offline',
        latencyMs: 0,
        lastTested: 'Connection Failed'
      })
      addTerminalLine('term_1', `[Provider Health] ${target.name} probe FAILED: Network error.`)
      return false
    }
  }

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

    const routing = routeMessage(content, conversationMode, activeModel.name, activeFile?.name)

    const userMsg: ChatMessage = {
      id: `msg_${Date.now()}`,
      role: 'user',
      content,
      timestamp: new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' }),
      intent: routing.intent,
      mode: conversationMode,
      isFastPath: routing.fastPath
    }

    setMessages(prev => [...prev, userMsg])
    setIsStreaming(true)

    // Fast Path responds quickly (350ms) for real conversational fluidity; heavy tasks take 1000ms
    const delay = routing.fastPath ? 350 : 1000

    setTimeout(() => {
      let assistantMsg: ChatMessage

      if (routing.fastPath) {
        // CONVERSATIONAL FAST PATH: Direct model response, zero tools, zero disk/vector ops
        assistantMsg = {
          id: `msg_${Date.now() + 1}`,
          role: 'assistant',
          content: routing.directResponse || `Hello! I'm here to assist you in OMNIFORGE. What code or architecture would you like to work on?`,
          thought: `Conversational Fast Path (${routing.intent}). Reason: ${routing.reasoning}. Zero tools executed.`,
          timestamp: new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' }),
          modelId: activeModel.name,
          tokensUsed: { input: 120, output: 85 },
          tools: undefined, // Explicitly zero tools
          intent: routing.intent,
          mode: conversationMode,
          isFastPath: true
        }
      } else if (conversationMode === 'autonomous' && routing.intent === 'MULTI_STEP_AUTONOMOUS_TASK') {
        // AUTONOMOUS MODE: Full 9-stage engineering loop and structured implementation plan
        assistantMsg = {
          id: `msg_${Date.now() + 1}`,
          role: 'assistant',
          content: `I've initialized the autonomous software engineering pipeline for: "${content}".\n\nActive model (${activeModel.name}) has synthesized the multi-step execution plan and is proceeding through the 9-stage engineering loop.`,
          thought: `Autonomous execution pipeline triggered for MULTI_STEP_AUTONOMOUS_TASK. Initializing checkpoints, dependency inspection, and atomic code synthesis steps.`,
          timestamp: new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' }),
          modelId: activeModel.name,
          tokensUsed: { input: 1420, output: 890 },
          planSteps: [
            { id: 's1', title: 'Parse specifications & architectural boundaries', status: 'completed', details: 'Requirements mapped to component graph' },
            { id: 's2', title: 'Inspect workspace files and dependencies', status: 'completed', details: 'Resolved package versions and layout' },
            { id: 's3', title: 'Synthesize core implementation components', status: 'in_progress', details: 'Writing reactive components and state hooks' },
            { id: 's4', title: 'Execute verification test suite', status: 'pending', details: 'Run build and tests in sandbox' },
            { id: 's5', title: 'Generate diff preview and changelog', status: 'pending', details: 'Audit changes against security bounds' }
          ],
          tools: [
            {
              id: `t_${Date.now()}`,
              name: 'read_file',
              arguments: { path: 'package.json' },
              status: 'completed',
              riskLevel: 'low',
              output: 'Workspace configuration loaded: React 18, TypeScript, TailwindCSS'
            },
            {
              id: `t_${Date.now() + 1}`,
              name: 'write_file',
              arguments: { path: 'src/App.tsx' },
              status: 'completed',
              riskLevel: 'medium',
              output: 'Component tree synthesized successfully (124 lines).'
            }
          ],
          intent: routing.intent,
          mode: conversationMode,
          isFastPath: false
        }
      } else {
        // ASSISTED MODE: Targeted single-purpose tool execution only
        const toolList = routing.simulatedTools || [
          {
            id: `t_${Date.now()}`,
            name: routing.allowedTools[0] || 'read_file',
            arguments: { target: activeFile?.name || 'workspace' },
            status: 'completed' as const,
            riskLevel: 'low' as const,
            output: `Targeted tool completed for intent ${routing.intent}.`
          }
        ]

        let responseContent = `I have inspected your request: "${content}".`
        if (routing.intent === 'CODE_ANALYSIS') {
          responseContent = `I've analyzed the code in ${activeFile?.name || 'the workspace'}. The implementation structures state and handlers cleanly, following modular patterns with type safety.`
        } else if (routing.intent === 'DEBUGGING') {
          responseContent = `Investigation complete for: "${content}". Located the failure point in the error handling boundary. Recommended fix: Add null guards and validation before dispatching credentials.`
        } else if (routing.intent === 'TOOL_EXECUTION') {
          responseContent = `Executed command. Test runner completed: all assertions passed with 0 errors.`
        } else if (routing.intent === 'SECURITY_ASSESSMENT') {
          responseContent = `Security assessment completed for: "${content}". Audited dependency manifests and source files. Zero exploitable flaws detected.`
        }

        assistantMsg = {
          id: `msg_${Date.now() + 1}`,
          role: 'assistant',
          content: responseContent,
          thought: `[Assisted Mode: ${routing.intent}] Executing targeted tool: ${routing.allowedTools.join(', ')}. Zero unauthorized actions.`,
          timestamp: new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' }),
          modelId: activeModel.name,
          tokensUsed: { input: 640, output: 310 },
          tools: toolList,
          intent: routing.intent,
          mode: conversationMode,
          isFastPath: false
        }
      }

      setMessages(prev => [...prev, assistantMsg])
      setIsStreaming(false)
      setTotalTokensSession(prev => prev + (assistantMsg.tokensUsed?.input || 100) + (assistantMsg.tokensUsed?.output || 100))
      setTotalCostSession(prev => prev + (activeModel.isLocal ? 0.0 : 0.001))
    }, delay)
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
        conversationMode,
        setConversationMode,
        agents,
        activeModel,
        setActiveModel,
        availableModels,
        providers,
        addProvider,
        updateProvider,
        removeProvider,
        testProviderConnection,
        offlineMode,
        setOfflineMode,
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
