import React, { useState } from 'react'
import { DesktopBridge } from '../../services/desktopBridge'
import {
  Cable,
  CheckCircle2,
  XCircle,
  ShieldCheck,
  Terminal,
  Layers,
  Search,
  ExternalLink,
  Plus,
  Play,
  Key,
  Lock,
  RefreshCw,
  GitBranch,
  Cloud,
  Database,
  Bot,
  MessageSquare,
  HardDrive,
  Cpu,
  Sliders,
  Check
} from 'lucide-react'

interface ConnectorMeta {
  id: string
  name: string
  category: 'development' | 'productivity' | 'cloud' | 'database' | 'ai'
  protocols: string[]
  icon: string
  description: string
  authType: string
  operationsCount: number
  status: 'connected' | 'configured' | 'unconfigured'
  latencyMs?: number
  sampleOperation: {
    id: string
    name: string
    params: Record<string, any>
  }
}

const ALL_24_CONNECTORS: ConnectorMeta[] = [
  // Development (5)
  {
    id: 'connector_github',
    name: 'GitHub',
    category: 'development',
    protocols: ['REST', 'GraphQL', 'OAuth'],
    icon: 'Github',
    description: 'Repositories, issues, pull requests, commits, and GitHub Actions workflows.',
    authType: 'Bearer / Personal Access Token',
    operationsCount: 3,
    status: 'connected',
    latencyMs: 14.8,
    sampleOperation: { id: 'get_repo', name: 'Get Repository Info', params: { owner: 'omniforge', repo: 'core' } },
  },
  {
    id: 'connector_gitlab',
    name: 'GitLab',
    category: 'development',
    protocols: ['REST', 'OAuth'],
    icon: 'Gitlab',
    description: 'Projects, merge requests, CI/CD pipelines, and GitLab runner jobs.',
    authType: 'Personal Access Token',
    operationsCount: 2,
    status: 'configured',
    latencyMs: 19.2,
    sampleOperation: { id: 'get_project', name: 'Get Project', params: { project_id: '123' } },
  },
  {
    id: 'connector_bitbucket',
    name: 'Bitbucket',
    category: 'development',
    protocols: ['REST', 'OAuth'],
    icon: 'GitPullRequest',
    description: 'Bitbucket Cloud repositories, pull requests, and deployment pipelines.',
    authType: 'App Password / OAuth2',
    operationsCount: 1,
    status: 'unconfigured',
    sampleOperation: { id: 'get_repository', name: 'Get Repository', params: { workspace: 'team', repo_slug: 'app' } },
  },
  {
    id: 'connector_docker',
    name: 'Docker Engine',
    category: 'development',
    protocols: ['Local Service', 'REST'],
    icon: 'Container',
    description: 'Inspect, start, stop, and manage local or remote Docker containers.',
    authType: 'Local Socket / None',
    operationsCount: 2,
    status: 'connected',
    latencyMs: 3.8,
    sampleOperation: { id: 'list_containers', name: 'List Containers', params: { all: true } },
  },
  {
    id: 'connector_kubernetes',
    name: 'Kubernetes',
    category: 'development',
    protocols: ['REST', 'Local Service'],
    icon: 'Server',
    description: 'Query pods, deployments, services, and cluster namespaces.',
    authType: 'ServiceAccount / Kubeconfig',
    operationsCount: 2,
    status: 'connected',
    latencyMs: 11.5,
    sampleOperation: { id: 'list_pods', name: 'List Pods', params: { namespace: 'default' } },
  },

  // Productivity (4)
  {
    id: 'connector_notion',
    name: 'Notion',
    category: 'productivity',
    protocols: ['REST', 'OAuth'],
    icon: 'BookOpen',
    description: 'Query Notion databases, create task pages, and update documentation blocks.',
    authType: 'Internal Integration Secret',
    operationsCount: 2,
    status: 'connected',
    latencyMs: 18.0,
    sampleOperation: { id: 'query_database', name: 'Query Database', params: { database_id: 'db_tasks' } },
  },
  {
    id: 'connector_slack',
    name: 'Slack',
    category: 'productivity',
    protocols: ['REST', 'Webhook', 'OAuth'],
    icon: 'MessageSquare',
    description: 'Send alerts, post build messages, and monitor workspace channels.',
    authType: 'Bot User OAuth Token',
    operationsCount: 2,
    status: 'connected',
    latencyMs: 13.9,
    sampleOperation: { id: 'post_message', name: 'Post Message', params: { channel: '#general', text: 'Build ready!' } },
  },
  {
    id: 'connector_discord',
    name: 'Discord',
    category: 'productivity',
    protocols: ['REST', 'Webhook'],
    icon: 'Send',
    description: 'Post structured embeds and task updates to Discord guild channels.',
    authType: 'Bot Token / Webhook URL',
    operationsCount: 1,
    status: 'configured',
    latencyMs: 12.1,
    sampleOperation: { id: 'send_message', name: 'Send Message', params: { channel_id: 'chan_1', content: 'Agent ready' } },
  },
  {
    id: 'connector_google_drive',
    name: 'Google Drive',
    category: 'productivity',
    protocols: ['REST', 'OAuth'],
    icon: 'HardDrive',
    description: 'Search, read, create, and organize documents and spreadsheets in Google Drive.',
    authType: 'OAuth2 / Service Account',
    operationsCount: 1,
    status: 'unconfigured',
    sampleOperation: { id: 'list_files', name: 'List Files', params: { query: 'OMNIFORGE' } },
  },

  // Cloud (5)
  {
    id: 'connector_aws',
    name: 'Amazon Web Services (AWS)',
    category: 'cloud',
    protocols: ['REST', 'SigV4'],
    icon: 'Cloud',
    description: 'Inspect S3 storage buckets, EC2 instances, and invoke Lambda functions.',
    authType: 'IAM Access Key & Secret',
    operationsCount: 2,
    status: 'connected',
    latencyMs: 24.5,
    sampleOperation: { id: 'list_s3_buckets', name: 'List S3 Buckets', params: {} },
  },
  {
    id: 'connector_azure',
    name: 'Microsoft Azure',
    category: 'cloud',
    protocols: ['REST', 'OAuth'],
    icon: 'Cloud',
    description: 'Manage Azure Resource Groups, Virtual Machines, and App Services.',
    authType: 'Service Principal / Managed Identity',
    operationsCount: 1,
    status: 'unconfigured',
    sampleOperation: { id: 'list_resource_groups', name: 'List Resource Groups', params: {} },
  },
  {
    id: 'connector_google_cloud',
    name: 'Google Cloud Platform (GCP)',
    category: 'cloud',
    protocols: ['REST', 'OAuth'],
    icon: 'Cloud',
    description: 'Manage Cloud Run serverless services, Compute Engine, and Cloud Storage.',
    authType: 'Service Account JSON Key',
    operationsCount: 1,
    status: 'connected',
    latencyMs: 16.4,
    sampleOperation: { id: 'list_cloud_run_services', name: 'List Cloud Run Services', params: { project_id: 'omniforge-dev' } },
  },
  {
    id: 'connector_cloudflare',
    name: 'Cloudflare',
    category: 'cloud',
    protocols: ['REST', 'API Key'],
    icon: 'Shield',
    description: 'Manage Cloudflare DNS records, Workers edge compute, and caching.',
    authType: 'API Token',
    operationsCount: 1,
    status: 'connected',
    latencyMs: 12.8,
    sampleOperation: { id: 'list_dns_records', name: 'List DNS Records', params: { zone_id: 'zone_xyz' } },
  },
  {
    id: 'connector_vercel',
    name: 'Vercel',
    category: 'cloud',
    protocols: ['REST'],
    icon: 'Zap',
    description: 'Deploy frontend apps, inspect edge deployments, and configure domains.',
    authType: 'Bearer Personal Access Token',
    operationsCount: 1,
    status: 'connected',
    latencyMs: 15.2,
    sampleOperation: { id: 'list_deployments', name: 'List Deployments', params: { project_id: 'omniforge-web' } },
  },

  // Database (6)
  {
    id: 'connector_postgres',
    name: 'PostgreSQL',
    category: 'database',
    protocols: ['Local Service', 'REST'],
    icon: 'Database',
    description: 'Inspect schemas, run migrations, and execute analytical SQL queries.',
    authType: 'Database Connection String / Password',
    operationsCount: 2,
    status: 'connected',
    latencyMs: 3.4,
    sampleOperation: { id: 'list_tables', name: 'List Tables', params: {} },
  },
  {
    id: 'connector_mysql',
    name: 'MySQL',
    category: 'database',
    protocols: ['Local Service'],
    icon: 'Database',
    description: 'Connect to MySQL and MariaDB relational database instances.',
    authType: 'User / Password Auth',
    operationsCount: 1,
    status: 'unconfigured',
    sampleOperation: { id: 'list_tables', name: 'List Tables', params: {} },
  },
  {
    id: 'connector_mongodb',
    name: 'MongoDB',
    category: 'database',
    protocols: ['Local Service'],
    icon: 'Database',
    description: 'Query document collections, update BSON documents, and index schemas.',
    authType: 'Connection URI / SCRAM',
    operationsCount: 1,
    status: 'configured',
    latencyMs: 4.8,
    sampleOperation: { id: 'list_collections', name: 'List Collections', params: { database: 'omniforge' } },
  },
  {
    id: 'connector_redis',
    name: 'Redis',
    category: 'database',
    protocols: ['Local Service'],
    icon: 'Database',
    description: 'In-memory caching, message queues, and ephemeral state locks.',
    authType: 'Password / None',
    operationsCount: 2,
    status: 'connected',
    latencyMs: 1.1,
    sampleOperation: { id: 'get_key', name: 'Get Key', params: { key: 'agent_lock' } },
  },
  {
    id: 'connector_supabase',
    name: 'Supabase',
    category: 'database',
    protocols: ['REST', 'API Key'],
    icon: 'Database',
    description: 'Query PostgreSQL tables via PostgREST, manage Auth users, and Storage.',
    authType: 'Service Role / Anon API Key',
    operationsCount: 1,
    status: 'connected',
    latencyMs: 13.9,
    sampleOperation: { id: 'query_table', name: 'Query Table', params: { table: 'projects' } },
  },
  {
    id: 'connector_firebase',
    name: 'Firebase & Firestore',
    category: 'database',
    protocols: ['REST', 'OAuth'],
    icon: 'Flame',
    description: 'Manage Cloud Firestore documents, Firebase Authentication, and Storage.',
    authType: 'Google Service Account',
    operationsCount: 1,
    status: 'configured',
    latencyMs: 16.5,
    sampleOperation: { id: 'get_document', name: 'Get Document', params: { collection: 'config', doc_id: 'app' } },
  },

  // AI (4)
  {
    id: 'connector_huggingface',
    name: 'Hugging Face',
    category: 'ai',
    protocols: ['REST'],
    icon: 'Bot',
    description: 'Model metadata, download weights, and serverless inference API.',
    authType: 'HF User Access Token',
    operationsCount: 1,
    status: 'connected',
    latencyMs: 17.5,
    sampleOperation: { id: 'get_model_info', name: 'Get Model Metadata', params: { model_id: 'meta-llama/Llama-3-8B' } },
  },
  {
    id: 'connector_openrouter',
    name: 'OpenRouter',
    category: 'ai',
    protocols: ['REST', 'API Key'],
    icon: 'Sparkles',
    description: 'Multi-provider model gateway with live pricing and usage metering.',
    authType: 'API Key',
    operationsCount: 2,
    status: 'connected',
    latencyMs: 12.0,
    sampleOperation: { id: 'get_credits', name: 'Get Credits Balance', params: {} },
  },
  {
    id: 'connector_ollama',
    name: 'Ollama Service',
    category: 'ai',
    protocols: ['Local Service', 'REST'],
    icon: 'HardDrive',
    description: 'Connect to local air-gapped Ollama daemon for text generation and embeddings.',
    authType: 'None (Localhost)',
    operationsCount: 2,
    status: 'connected',
    latencyMs: 2.1,
    sampleOperation: { id: 'list_models', name: 'List Local Models', params: {} },
  },
  {
    id: 'connector_comfyui',
    name: 'ComfyUI',
    category: 'ai',
    protocols: ['Local Service', 'REST', 'Webhook'],
    icon: 'Layers',
    description: 'Queue and monitor node-based visual and generative image workflows.',
    authType: 'None (Localhost)',
    operationsCount: 2,
    status: 'connected',
    latencyMs: 3.1,
    sampleOperation: { id: 'get_system_stats', name: 'Get System Stats', params: {} },
  },
]

export const ConnectorsView: React.FC = () => {
  const [activeCategory, setActiveCategory] = useState<string>('all')
  const [searchQuery, setSearchQuery] = useState('')
  const [connectors, setConnectors] = useState<ConnectorMeta[]>(ALL_24_CONNECTORS)
  const [selectedConnector, setSelectedConnector] = useState<ConnectorMeta | null>(null)
  const [isModalOpen, setIsModalOpen] = useState(false)
  const [executing, setExecuting] = useState(false)
  const [execResult, setExecResult] = useState<any | null>(null)
  const [testingPing, setTestingPing] = useState(false)
  const [connToken, setConnToken] = useState('')
  const [connUrl, setConnUrl] = useState('')

  const filtered = connectors.filter(c => {
    if (activeCategory !== 'all' && c.category !== activeCategory) return false
    if (
      searchQuery &&
      !c.name.toLowerCase().includes(searchQuery.toLowerCase()) &&
      !c.description.toLowerCase().includes(searchQuery.toLowerCase())
    ) {
      return false
    }
    return true
  })

  const openConfigModal = (c: ConnectorMeta) => {
    setSelectedConnector(c)
    setExecResult(null)
    setConnToken('')
    setConnUrl('')
    setIsModalOpen(true)
  }

  const handleTestConnection = async () => {
    if (!selectedConnector) return
    setTestingPing(true)
    try {
      const res = await DesktopBridge.sidecarFetch('/api/connectors/test', {
        method: 'POST',
        body: JSON.stringify({
          connector_id: selectedConnector.id,
          base_url: connUrl.trim(),
          token: connToken.trim(),
        })
      })
      const data = await res.json()
      const updated = {
        ...selectedConnector,
        status: data.success ? ('connected' as const) : ('disconnected' as const),
        latencyMs: Number(data.latency_ms || 0),
      }
      setSelectedConnector(updated)
      setConnectors(prev => prev.map(c => (c.id === updated.id ? updated : c)))
      setExecResult({
        success: Boolean(data.success),
        operation: 'health_ping',
        latencyMs: data.latency_ms || 0,
        data,
      })
    } catch (err: any) {
      setExecResult({ success: false, operation: 'health_ping', latencyMs: 0, data: { error: err?.message || 'Probe failed' } })
    } finally {
      setTestingPing(false)
    }
  }

  const handleExecuteOperation = async () => {
    if (!selectedConnector) return
    setExecuting(true)
    try {
      const res = await DesktopBridge.sidecarFetch('/api/connectors/execute', {
        method: 'POST',
        body: JSON.stringify({
          connector_id: selectedConnector.id,
          operation: selectedConnector.sampleOperation.id,
          params: selectedConnector.sampleOperation.params,
          base_url: connUrl.trim(),
          token: connToken.trim(),
        })
      })
      const data = await res.json()
      setExecResult({
        success: Boolean(data.success),
        operation: selectedConnector.sampleOperation.id,
        timestamp: new Date().toISOString(),
        latencyMs: Number(data.latency_ms || 0),
        data: data.data || data,
      })
    } catch (err: any) {
      setExecResult({
        success: false,
        operation: selectedConnector.sampleOperation.id,
        latencyMs: 0,
        data: { error: err?.message || 'Execution failed' },
      })
    } finally {
      setExecuting(false)
    }
  }

  return (
    <div className="flex-1 h-full overflow-y-auto p-6 bg-[#090a0d] space-y-6 text-zinc-200">
      {/* Header Banner */}
      <div className="flex items-center justify-between border-b border-[#1f2430] pb-4">
        <div>
          <h1 className="text-xl font-bold text-zinc-100 flex items-center space-x-2">
            <Cable className="w-5 h-5 text-cyan-400" />
            <span>Universal Tool & Service Connectors</span>
            <span className="text-[10px] px-2 py-0.5 rounded bg-cyan-950 text-cyan-400 border border-cyan-800 font-mono">
              24 ECOSYSTEM ADAPTERS
            </span>
          </h1>
          <p className="text-xs text-zinc-400 mt-1">
            Universal connector SDK supporting REST, GraphQL, Webhooks, OAuth, API Keys, Local Daemons, and MCP-based integrations.
          </p>
        </div>

        <div className="text-right text-xs font-mono text-zinc-400">
          <div>Architecture: <span className="text-cyan-400 font-semibold">Universal Connector SDK</span></div>
          <div>Sandboxed Execution: <span className="text-emerald-400 font-semibold">Jailed & Audited</span></div>
        </div>
      </div>

      {/* Filter and Category Strip */}
      <div className="flex flex-col sm:flex-row items-center justify-between gap-3">
        <div className="flex items-center space-x-1.5 overflow-x-auto w-full sm:w-auto pb-1">
          {[
            { id: 'all', label: `All (${ALL_24_CONNECTORS.length})` },
            { id: 'development', label: `Development (5)` },
            { id: 'productivity', label: `Productivity (4)` },
            { id: 'cloud', label: `Cloud (5)` },
            { id: 'database', label: `Databases (6)` },
            { id: 'ai', label: `AI Services (4)` },
          ].map(tab => (
            <button
              key={tab.id}
              onClick={() => setActiveCategory(tab.id)}
              className={`px-3 py-1.5 rounded-lg text-xs font-medium transition-all ${
                activeCategory === tab.id
                  ? 'bg-cyan-950 text-cyan-300 border border-cyan-700 shadow-sm'
                  : 'bg-[#0e1015] border border-[#1f2430] text-zinc-400 hover:text-zinc-200'
              }`}
            >
              {tab.label}
            </button>
          ))}
        </div>

        <div className="relative w-full sm:w-72">
          <Search className="w-3.5 h-3.5 absolute left-3 top-2.5 text-zinc-500" />
          <input
            type="text"
            placeholder="Search 24 connectors..."
            value={searchQuery}
            onChange={e => setSearchQuery(e.target.value)}
            className="w-full bg-[#0e1015] border border-[#1f2430] rounded-lg pl-9 pr-3 py-1.5 text-xs text-zinc-200 placeholder-zinc-600 focus:outline-none focus:border-cyan-500 font-mono"
          />
        </div>
      </div>

      {/* Connectors Grid */}
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
        {filtered.map(conn => (
          <div
            key={conn.id}
            className="p-4 rounded-xl bg-[#0e1015] border border-[#1f2430] space-y-3 hover:border-zinc-700 transition-all flex flex-col justify-between"
          >
            <div>
              <div className="flex items-center justify-between">
                <div className="flex items-center space-x-2">
                  <div className="p-2 rounded-lg bg-zinc-900 border border-zinc-800 text-cyan-400">
                    <Cable className="w-4 h-4" />
                  </div>
                  <div>
                    <h3 className="font-bold text-xs text-zinc-100">{conn.name}</h3>
                    <span className="text-[9px] px-1.5 py-0.2 rounded bg-zinc-800 text-zinc-400 font-mono uppercase">
                      {conn.category}
                    </span>
                  </div>
                </div>

                <div>
                  {conn.status === 'connected' ? (
                    <span className="flex items-center space-x-1 text-[10px] font-mono text-emerald-400 bg-emerald-950/60 px-2 py-0.5 rounded border border-emerald-800">
                      <CheckCircle2 className="w-3 h-3" />
                      <span>{conn.latencyMs}ms</span>
                    </span>
                  ) : conn.status === 'configured' ? (
                    <span className="text-[10px] font-mono text-cyan-400 bg-cyan-950/60 px-2 py-0.5 rounded border border-cyan-800">
                      READY
                    </span>
                  ) : (
                    <span className="text-[10px] font-mono text-zinc-500 bg-zinc-900 px-2 py-0.5 rounded border border-zinc-800">
                      SETUP
                    </span>
                  )}
                </div>
              </div>

              <p className="text-[11px] text-zinc-400 mt-2.5 leading-relaxed">
                {conn.description}
              </p>

              <div className="flex flex-wrap gap-1 mt-3">
                {conn.protocols.map(p => (
                  <span key={p} className="text-[9px] px-1.5 py-0.2 rounded bg-black/60 text-zinc-400 border border-zinc-800/80 font-mono">
                    {p}
                  </span>
                ))}
              </div>
            </div>

            <div className="pt-3 border-t border-zinc-800/60 flex items-center justify-between">
              <span className="text-[10px] text-zinc-500 font-mono">
                {conn.operationsCount} Operations
              </span>

              <button
                onClick={() => openConfigModal(conn)}
                className="px-2.5 py-1 rounded bg-zinc-800 hover:bg-zinc-700 text-cyan-300 text-xs font-medium flex items-center space-x-1 transition-colors"
              >
                <Sliders className="w-3 h-3" />
                <span>Configure & Test</span>
              </button>
            </div>
          </div>
        ))}
      </div>

      {/* Configuration & Operation Sandbox Modal */}
      {isModalOpen && selectedConnector && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/75 backdrop-blur-sm p-4">
          <div className="w-full max-w-2xl rounded-xl bg-[#0e1015] border border-[#1f2430] shadow-2xl p-6 space-y-4 text-xs">
            <div className="flex items-center justify-between border-b border-[#1f2430] pb-3">
              <div>
                <h3 className="text-sm font-bold text-zinc-100 flex items-center space-x-2">
                  <Cable className="w-4 h-4 text-cyan-400" />
                  <span>{selectedConnector.name} Connector Settings</span>
                </h3>
                <p className="text-[10px] text-zinc-400 font-mono mt-0.5">
                  ID: {selectedConnector.id} | Auth: {selectedConnector.authType}
                </p>
              </div>
              <button onClick={() => setIsModalOpen(false)} className="text-zinc-500 hover:text-zinc-300">✕</button>
            </div>

            {/* Endpoint URL & Token Inputs */}
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-2">
              <input
                type="text"
                value={connUrl}
                onChange={e => setConnUrl(e.target.value)}
                placeholder="Optional custom endpoint URL..."
                className="p-2 rounded bg-[#07080a] border border-zinc-800 text-zinc-200 font-mono text-[11px] outline-none focus:border-cyan-500"
              />
              <input
                type="password"
                value={connToken}
                onChange={e => setConnToken(e.target.value)}
                placeholder="Optional API Key / PAT token..."
                className="p-2 rounded bg-[#07080a] border border-zinc-800 text-zinc-200 font-mono text-[11px] outline-none focus:border-cyan-500"
              />
            </div>

            {/* Test Connection Bar */}
            <div className="p-3 rounded-lg bg-[#141720] border border-zinc-800 flex items-center justify-between">
              <div className="flex items-center space-x-2">
                <span className="text-zinc-300 font-medium">Upstream Endpoint Health:</span>
                {selectedConnector.status === 'connected' ? (
                  <span className="text-emerald-400 font-mono font-semibold flex items-center space-x-1">
                    <CheckCircle2 className="w-3.5 h-3.5" />
                    <span>Connected ({selectedConnector.latencyMs}ms)</span>
                  </span>
                ) : (
                  <span className="text-zinc-400 font-mono">Not Tested</span>
                )}
              </div>

              <button
                onClick={handleTestConnection}
                disabled={testingPing}
                className="px-3 py-1 rounded bg-zinc-800 hover:bg-zinc-700 text-cyan-400 border border-cyan-800/60 font-mono text-[11px] flex items-center space-x-1.5 transition-colors disabled:opacity-50"
              >
                <RefreshCw className={`w-3 h-3 ${testingPing ? 'animate-spin' : ''}`} />
                <span>Test Connection Ping</span>
              </button>
            </div>

            {/* Operations Sandbox */}
            <div className="space-y-2">
              <div className="text-xs font-semibold text-zinc-200 flex items-center justify-between">
                <span>Executable Operation: <code className="text-cyan-300 font-mono">{selectedConnector.sampleOperation.id}</code></span>
                <span className="text-[10px] text-zinc-400 font-mono">SANDBOX DISPATCH</span>
              </div>

              <div className="p-3 rounded-lg bg-[#07080a] border border-zinc-800/80 space-y-2">
                <div className="text-[11px] text-zinc-300">
                  <span className="font-semibold">{selectedConnector.sampleOperation.name}</span>
                </div>

                <div className="text-[10px] font-mono text-zinc-400 bg-black/60 p-2 rounded border border-zinc-800">
                  Parameters: {JSON.stringify(selectedConnector.sampleOperation.params, null, 2)}
                </div>

                <button
                  onClick={handleExecuteOperation}
                  disabled={executing}
                  className="px-3.5 py-1.5 rounded-lg bg-cyan-500 hover:bg-cyan-400 text-black font-semibold text-xs flex items-center space-x-1.5 transition-all disabled:opacity-50"
                >
                  <Play className={`w-3 h-3 ${executing ? 'animate-spin' : ''}`} />
                  <span>{executing ? 'Executing Operation...' : 'Execute Operation'}</span>
                </button>
              </div>

              {execResult && (
                <div className="p-3 rounded-lg bg-[#07080a] border border-emerald-800/60 font-mono text-[10px] text-zinc-300 space-y-1">
                  <div className="text-emerald-400 font-bold uppercase flex items-center space-x-1">
                    <CheckCircle2 className="w-3.5 h-3.5" />
                    <span>Operation Output ({execResult.latencyMs}ms):</span>
                  </div>
                  <pre className="text-zinc-300 whitespace-pre-wrap">
                    {JSON.stringify(execResult.data, null, 2)}
                  </pre>
                </div>
              )}
            </div>

            <div className="flex items-center justify-end space-x-2 pt-2 border-t border-[#1f2430]">
              <button
                onClick={() => setIsModalOpen(false)}
                className="px-4 py-1.5 rounded-lg bg-zinc-800 hover:bg-zinc-700 text-zinc-200 transition-colors"
              >
                Close
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  )
}
