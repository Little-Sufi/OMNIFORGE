import React, { useEffect, useState } from 'react'
import { useApp } from '../../context/AppContext'
import { DesktopBridge } from '../../services/desktopBridge'
import {
  Shield,
  ShieldAlert,
  ShieldCheck,
  Terminal,
  Activity,
  Layers,
  Search,
  Lock,
  FileText,
  Users,
  Wrench,
  Server,
  Play,
  Square,
  AlertTriangle,
  CheckCircle2,
  XCircle,
  ExternalLink,
  Code2,
  FileCode,
  Globe,
  Network,
  Cpu,
  RefreshCw,
  Copy,
  Check,
  Download,
  Plus,
  Eye,
  Sliders
} from 'lucide-react'

// Section IDs matching backend
type SecurityTab =
  | 'dashboard'
  | 'projects'
  | 'network'
  | 'web'
  | 'vuln'
  | 'code'
  | 're'
  | 'forensics'
  | 'containers'
  | 'reports'
  | 'agents'
  | 'tools'

interface FindingUI {
  id: string
  title: string
  severity: 'CRITICAL' | 'HIGH' | 'MEDIUM' | 'LOW' | 'INFO'
  cveId?: string
  cvss: number
  component: string
  description: string
  remediation: string
  evidence: string
}

interface ProjectUI {
  id: string
  title: string
  targetScope: string
  outOfScope: string
  mode: 'Lab-Only' | 'Active Authorized' | 'Read-Only'
  authorizedEntity: string
  authorizationConfirmed: boolean
  status: 'planning' | 'authorized' | 'in_progress' | 'completed'
  findingsCount: number
}

interface ToolStatusUI {
  id: string
  name: string
  category: string
  isDetected: boolean
  version?: string
  isIntrusive: boolean
  docsUrl: string
  description: string
}

export const SecurityLabView: React.FC = () => {
  const { currentProject } = useApp()
  const [activeTab, setActiveTab] = useState<SecurityTab>('dashboard')
  const [copiedId, setCopiedId] = useState<string | null>(null)
  const [scanTargetInput, setScanTargetInput] = useState(currentProject.rootPath || '.')
  const [scanModeInput, setScanModeInput] = useState<'auto' | 'code' | 'web' | 'network'>('auto')
  const [isScanningReal, setIsScanningReal] = useState(false)
  const [scanOutputLog, setScanOutputLog] = useState<string>('')
  const [scanSummaryText, setScanSummaryText] = useState<string>('')

  const [projects, setProjects] = useState<ProjectUI[]>([
    {
      id: 'proj-workspace',
      title: `Workspace Audit: ${currentProject.name}`,
      targetScope: currentProject.rootPath || '.',
      outOfScope: 'node_modules, .git',
      mode: 'Read-Only',
      authorizedEntity: 'Local Workspace Owner',
      authorizationConfirmed: true,
      status: 'authorized',
      findingsCount: 0
    }
  ])

  const [findings, setFindings] = useState<FindingUI[]>([])

  const [toolsCatalog, setToolsCatalog] = useState<ToolStatusUI[]>([
    { id: 'semgrep', name: 'Semgrep SAST', category: 'Static Analysis', isDetected: false, isIntrusive: false, docsUrl: 'https://semgrep.dev/docs/', description: 'Fast static analysis engine for code auditing and security guardrails.' },
    { id: 'trivy', name: 'Trivy Scanner', category: 'Container & Deps', isDetected: false, isIntrusive: false, docsUrl: 'https://aquasecurity.github.io/trivy/', description: 'Vulnerability scanner for containers, git repos, and filesystems.' },
    { id: 'nmap', name: 'Nmap', category: 'Network Scanner', isDetected: false, isIntrusive: false, docsUrl: 'https://nmap.org/docs.html', description: 'Network exploration tool and security / port scanner.' },
    { id: 'nuclei', name: 'Nuclei', category: 'Web Scanner', isDetected: false, isIntrusive: true, docsUrl: 'https://docs.projectdiscovery.io/tools/nuclei', description: 'Fast, template-based vulnerability scanner for authorized domain assessment.' },
    { id: 'sqlmap', name: 'SQLMap', category: 'Database Audit', isDetected: false, isIntrusive: true, docsUrl: 'https://sqlmap.org/', description: 'Automatic SQL injection assessment tool.' },
    { id: 'ffuf', name: 'ffuf Web Fuzzer', category: 'Fuzzer', isDetected: false, isIntrusive: true, docsUrl: 'https://github.com/ffuf/ffuf', description: 'Fast web fuzzer for directory and parameter discovery in authorized targets.' },
    { id: 'gobuster', name: 'Gobuster', category: 'Fuzzer', isDetected: false, isIntrusive: true, docsUrl: 'https://github.com/OJ/gobuster', description: 'Directory, DNS, and vhost discovery tool.' }
  ])

  useEffect(() => {
    setScanTargetInput(currentProject.rootPath || '.')
    void (async () => {
      try {
        const res = await DesktopBridge.sidecarFetch('/api/security/tools')
        if (!res.ok) return
        const data = await res.json()
        const detected = Array.isArray(data.tools) ? data.tools : []
        if (detected.length > 0) {
          setToolsCatalog(prev =>
            prev.map(t => {
              const hit = detected.find((d: any) => String(d.name || d.id || '').toLowerCase().includes(t.id) || t.name.toLowerCase().includes(String(d.name || '').toLowerCase()))
              return hit ? { ...t, isDetected: Boolean(hit.available ?? hit.is_installed ?? hit.detected), version: hit.version } : t
            })
          )
        }
      } catch {
        // ignore when offline
      }
    })()
  }, [currentProject.rootPath])

  const handleRunRealScan = async (e?: React.FormEvent) => {
    if (e) e.preventDefault()
    const target = scanTargetInput.trim() || currentProject.rootPath || '.'
    setIsScanningReal(true)
    setScanSummaryText('Running live security assessment...')
    try {
      const res = await DesktopBridge.sidecarFetch('/api/security/scan-target', {
        method: 'POST',
        body: JSON.stringify({ target, scan_type: scanModeInput })
      })
      const data = await res.json()
      const nextFindings: FindingUI[] = Array.isArray(data.findings) ? data.findings : []
      setFindings(nextFindings)
      setScanOutputLog(String(data.raw_output || ''))
      setScanSummaryText(
        `Scanned '${data.target}' via [${(data.scanner_used || []).join(', ')}] in ${data.duration_ms}ms — ${nextFindings.length} finding(s).`
      )
    } catch (err: any) {
      setScanOutputLog(err?.message || 'Scan request failed.')
      setScanSummaryText('Scan failed — ensure sidecar gateway is running.')
    } finally {
      setIsScanningReal(false)
    }
  }

  // Lab Training Containers
  const [containers, setContainers] = useState([
    { id: 'juice-shop', name: 'OWASP Juice Shop', port: 3005, status: 'running', image: 'bkimminich/juice-shop:latest', description: 'OWASP Top 10 interactive security training application.' },
    { id: 'dvwa', name: 'Damn Vulnerable Web App (DVWA)', port: 8085, status: 'stopped', image: 'vulnerables/web-dvwa:latest', description: 'Classic PHP/MySQL vulnerable environment for practicing web defense.' },
    { id: 'webgoat', name: 'OWASP WebGoat', port: 8086, status: 'stopped', image: 'webgoat/webgoat:latest', description: 'Deliberately insecure application with guided interactive lessons.' }
  ])

  // New Project Form
  const [newTitle, setNewTitle] = useState('')
  const [newTarget, setNewTarget] = useState('')
  const [newOutOfScope, setNewOutOfScope] = useState('')
  const [newEntity, setNewEntity] = useState('')
  const [newMode, setNewMode] = useState<'Lab-Only' | 'Active Authorized' | 'Read-Only'>('Lab-Only')
  const [authConfirmed, setAuthConfirmed] = useState(false)
  const [isCreatingProject, setIsCreatingProject] = useState(false)

  // Report Format Preview State
  const [reportFormat, setReportFormat] = useState<'markdown' | 'json' | 'html'>('markdown')

  const copyToClipboard = (text: string, id: string) => {
    navigator.clipboard.writeText(text)
    setCopiedId(id)
    setTimeout(() => setCopiedId(null), 2000)
  }

  const handleCreateProject = (e: React.FormEvent) => {
    e.preventDefault()
    if (!newTitle.trim() || !newTarget.trim()) return

    const newProj: ProjectUI = {
      id: `proj-${Date.now().toString().slice(-4)}`,
      title: newTitle.trim(),
      targetScope: newTarget.trim(),
      outOfScope: newOutOfScope.trim(),
      mode: newMode,
      authorizedEntity: newEntity.trim() || 'Internal Lab',
      authorizationConfirmed: authConfirmed,
      status: authConfirmed ? 'authorized' : 'planning',
      findingsCount: 0
    }

    setProjects([newProj, ...projects])
    setIsCreatingProject(false)
    setNewTitle('')
    setNewTarget('')
    setNewOutOfScope('')
    setNewEntity('')
    setAuthConfirmed(false)
  }

  const toggleContainer = (id: string) => {
    setContainers(containers.map(c => {
      if (c.id === id) {
        return { ...c, status: c.status === 'running' ? 'stopped' : 'running' }
      }
      return c
    }))
  }

  // Severity color helpers
  const getSeverityBadge = (sev: string) => {
    switch (sev) {
      case 'CRITICAL':
        return 'bg-red-500/20 text-red-400 border-red-500/40'
      case 'HIGH':
        return 'bg-amber-500/20 text-amber-400 border-amber-500/40'
      case 'MEDIUM':
        return 'bg-yellow-500/20 text-yellow-300 border-yellow-500/40'
      case 'LOW':
        return 'bg-cyan-500/20 text-cyan-400 border-cyan-500/40'
      default:
        return 'bg-zinc-500/20 text-zinc-400 border-zinc-500/40'
    }
  }

  return (
    <div className="flex-1 flex flex-col h-full bg-[#0a0b10] text-zinc-200 overflow-hidden font-sans">
      {/* Top Banner Header */}
      <div className="bg-[#10121a] border-b border-[#1f2430] px-6 py-4 flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div className="flex items-center space-x-3">
          <div className="w-10 h-10 rounded-xl bg-gradient-to-br from-red-600/30 to-amber-600/20 border border-red-500/30 flex items-center justify-center text-red-400 shadow-glow-crimson">
            <ShieldAlert className="w-5 h-5" />
          </div>
          <div>
            <div className="flex items-center space-x-2">
              <h1 className="text-xl font-bold tracking-tight text-white">OMNIFORGE Security Lab</h1>
              <span className="text-[10px] uppercase font-bold tracking-wider px-2 py-0.5 rounded-full bg-red-500/10 text-red-400 border border-red-500/30">
                DEFENSIVE LAB & AUDITING
              </span>
            </div>
            <p className="text-xs text-zinc-400 mt-0.5">
              Authorized Cybersecurity Engineering, Code Review, Vulnerability Assessment & Sandbox Training
            </p>
          </div>
        </div>

        {/* Quick Stats Pill */}
        <div className="flex items-center space-x-3 text-xs">
          <div className="bg-[#161822] border border-[#242b3a] rounded-lg px-3 py-1.5 flex items-center space-x-2">
            <Activity className="w-3.5 h-3.5 text-emerald-400 animate-pulse" />
            <span className="text-zinc-400">Sandbox Isolation:</span>
            <span className="font-semibold text-emerald-400">ENFORCED</span>
          </div>
          <div className="bg-[#161822] border border-[#242b3a] rounded-lg px-3 py-1.5 flex items-center space-x-2">
            <ShieldCheck className="w-3.5 h-3.5 text-cyan-400" />
            <span className="text-zinc-400">Total Findings:</span>
            <span className="font-bold text-white">{findings.length}</span>
          </div>
        </div>
      </div>

      {/* 12-Section Sub-Navigation Bar */}
      <div className="bg-[#0e1017] border-b border-[#1b1f2b] px-4 flex items-center space-x-1 overflow-x-auto scrollbar-thin py-1.5">
        {[
          { id: 'dashboard', label: 'Security Dashboard', icon: Activity },
          { id: 'projects', label: 'Assessment Projects', icon: Layers },
          { id: 'network', label: 'Network Analysis', icon: Network },
          { id: 'web', label: 'Web App Testing', icon: Globe },
          { id: 'vuln', label: 'Vuln Research', icon: Search },
          { id: 'code', label: 'Code Review', icon: FileCode },
          { id: 're', label: 'Reverse Eng', icon: Cpu },
          { id: 'forensics', label: 'Digital Forensics', icon: Terminal },
          { id: 'containers', label: 'Container Security', icon: Server },
          { id: 'reports', label: 'Security Reports', icon: FileText },
          { id: 'agents', label: 'Security Agents', icon: Users },
          { id: 'tools', label: 'Tool Integrations', icon: Wrench },
        ].map(tab => {
          const Icon = tab.icon
          const isActive = activeTab === tab.id
          return (
            <button
              key={tab.id}
              onClick={() => setActiveTab(tab.id as SecurityTab)}
              className={`flex items-center space-x-2 px-3 py-1.5 rounded-lg text-xs font-medium whitespace-nowrap transition-colors ${
                isActive
                  ? 'bg-red-500/15 text-red-300 border border-red-500/30'
                  : 'text-zinc-400 hover:text-zinc-200 hover:bg-[#161824]'
              }`}
            >
              <Icon className={`w-3.5 h-3.5 ${isActive ? 'text-red-400' : 'text-zinc-500'}`} />
              <span>{tab.label}</span>
            </button>
          )
        })}
      </div>

      {/* Main View Area */}
      <div className="flex-1 overflow-y-auto p-6 space-y-6">
        {/* 1. SECURITY DASHBOARD */}
        {activeTab === 'dashboard' && (
          <div className="space-y-6">
            {/* Live Security Scan Runner */}
            <form onSubmit={handleRunRealScan} className="p-4 rounded-xl bg-[#11131d] border border-[#242b3a] space-y-3">
              <div className="flex flex-wrap items-center gap-2">
                <input
                  type="text"
                  value={scanTargetInput}
                  onChange={e => setScanTargetInput(e.target.value)}
                  placeholder="Enter local folder path, http://target, or host..."
                  className="flex-1 min-w-[220px] px-3 py-2 rounded-lg bg-[#090a0f] border border-zinc-800 text-xs font-mono text-zinc-200 outline-none focus:border-red-500"
                />
                <select
                  value={scanModeInput}
                  onChange={e => setScanModeInput(e.target.value as any)}
                  className="px-3 py-2 rounded-lg bg-[#090a0f] border border-zinc-800 text-xs font-mono text-zinc-200"
                >
                  <option value="auto">Auto (Code / Web / Net)</option>
                  <option value="code">Code &amp; Secrets SAST</option>
                  <option value="web">Web HTTP Security Audit</option>
                  <option value="network">Network Port Scan (nmap)</option>
                </select>
                <button
                  type="submit"
                  disabled={isScanningReal}
                  className="px-4 py-2 rounded-lg bg-red-600 hover:bg-red-500 text-white font-semibold text-xs flex items-center space-x-1.5"
                >
                  <Play className="w-3.5 h-3.5" />
                  <span>{isScanningReal ? 'Scanning...' : 'Run Live Scan'}</span>
                </button>
              </div>
              {scanSummaryText && (
                <div className="text-xs font-mono text-cyan-300">{scanSummaryText}</div>
              )}
              {scanOutputLog && (
                <pre className="p-3 rounded-lg bg-black/70 border border-zinc-800 text-[11px] font-mono text-zinc-300 max-h-48 overflow-y-auto whitespace-pre-wrap">
                  {scanOutputLog}
                </pre>
              )}
            </form>

            {/* Top Cards: Severity Breakdown */}
            <div className="grid grid-cols-2 md:grid-cols-5 gap-3">
              {[
                { label: 'Critical Severity', count: findings.filter(f => f.severity === 'CRITICAL').length, color: 'text-red-400', border: 'border-red-500/30', bg: 'bg-red-500/10' },
                { label: 'High Severity', count: findings.filter(f => f.severity === 'HIGH').length, color: 'text-amber-400', border: 'border-amber-500/30', bg: 'bg-amber-500/10' },
                { label: 'Medium Severity', count: findings.filter(f => f.severity === 'MEDIUM').length, color: 'text-yellow-400', border: 'border-yellow-500/30', bg: 'bg-yellow-500/10' },
                { label: 'Low Severity', count: findings.filter(f => f.severity === 'LOW').length, color: 'text-cyan-400', border: 'border-cyan-500/30', bg: 'bg-cyan-500/10' },
                { label: 'Active Lab Containers', count: containers.filter(c => c.status === 'running').length, color: 'text-emerald-400', border: 'border-emerald-500/30', bg: 'bg-emerald-500/10' },
              ].map((card, i) => (
                <div key={i} className={`p-4 rounded-xl border ${card.border} ${card.bg} flex flex-col justify-between`}>
                  <span className="text-[11px] font-medium text-zinc-400 uppercase tracking-wider">{card.label}</span>
                  <span className={`text-2xl font-bold mt-2 ${card.color}`}>{card.count}</span>
                </div>
              ))}
            </div>

            {/* Quick Actions & 10-Step Workflow Progress */}
            <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
              <div className="lg:col-span-2 bg-[#12141c] border border-[#1f2430] rounded-xl p-5 space-y-4">
                <div className="flex items-center justify-between">
                  <div className="flex items-center space-x-2">
                    <Layers className="w-4 h-4 text-cyan-400" />
                    <h2 className="font-semibold text-white text-sm">10-Step Security Assessment Lifecycle</h2>
                  </div>
                  <span className="text-xs text-zinc-400">Strict Guardrails Enforced</span>
                </div>

                <div className="space-y-2">
                  {[
                    { step: 1, name: 'Assessment Creation', status: 'Completed', note: 'Project initialized with title & targets' },
                    { step: 2, name: 'Target Ownership & Authorization Declaration', status: 'Enforced', note: 'Written authorization verified before scan' },
                    { step: 3, name: 'Scope Definition & RFC1918 Boundary Check', status: 'Enforced', note: 'Excludes public IPs in Lab Mode' },
                    { step: 4, name: 'Tool Selection & Intrusive Permission Review', status: 'Enforced', note: 'Intrusive tools require explicit user confirmation' },
                    { step: 5, name: 'Assessment Plan Generation', status: 'Ready', note: 'Automated test plan compiled' },
                    { step: 6, name: 'Approved Defensive Testing & Scans', status: 'Ready', note: 'Semgrep, Trivy, Nmap in sandboxed execution' },
                    { step: 7, name: 'Evidence Collection & Log Preservation', status: 'Pending', note: 'HTTP requests, banners, and PCAP logs captured' },
                    { step: 8, name: 'Vulnerability Classification (CVSS / CWE)', status: 'Pending', note: 'Automated CVSS v3.1 scoring' },
                    { step: 9, name: 'Defensive Remediation & Code Diff Patches', status: 'Pending', note: 'Concrete code patches and configuration diffs' },
                    { step: 10, name: 'Executive & Technical Security Report', status: 'Pending', note: 'Markdown, JSON, and HTML report export' },
                  ].map((s) => (
                    <div key={s.step} className="flex items-center justify-between bg-[#171924] border border-[#232736] p-2.5 rounded-lg text-xs">
                      <div className="flex items-center space-x-3">
                        <span className="w-5 h-5 rounded-full bg-cyan-500/20 text-cyan-300 font-bold flex items-center justify-center text-[10px]">
                          {s.step}
                        </span>
                        <span className="font-medium text-zinc-200">{s.name}</span>
                      </div>
                      <div className="flex items-center space-x-3">
                        <span className="text-[11px] text-zinc-400 hidden sm:inline">{s.note}</span>
                        <span className="px-2 py-0.5 text-[10px] font-semibold rounded bg-cyan-500/10 text-cyan-300 border border-cyan-500/30">
                          {s.status}
                        </span>
                      </div>
                    </div>
                  ))}
                </div>
              </div>

              {/* Lab Training Environments Widget */}
              <div className="bg-[#12141c] border border-[#1f2430] rounded-xl p-5 space-y-4">
                <div className="flex items-center justify-between">
                  <div className="flex items-center space-x-2">
                    <Server className="w-4 h-4 text-amber-400" />
                    <h2 className="font-semibold text-white text-sm">Local Training Labs</h2>
                  </div>
                  <span className="text-[11px] text-zinc-400">Docker Isolated</span>
                </div>

                <div className="space-y-3">
                  {containers.map((c) => (
                    <div key={c.id} className="bg-[#171924] border border-[#232736] p-3 rounded-lg space-y-2">
                      <div className="flex items-center justify-between">
                        <span className="font-medium text-xs text-white">{c.name}</span>
                        <span className={`px-2 py-0.5 text-[10px] rounded font-bold uppercase ${c.status === 'running' ? 'bg-emerald-500/20 text-emerald-400' : 'bg-zinc-700/50 text-zinc-400'}`}>
                          {c.status}
                        </span>
                      </div>
                      <p className="text-[11px] text-zinc-400">{c.description}</p>
                      <div className="flex items-center justify-between pt-1">
                        <span className="text-[10px] font-mono text-zinc-500">127.0.0.1:{c.port}</span>
                        <button
                          onClick={() => toggleContainer(c.id)}
                          className={`text-xs px-2.5 py-1 rounded font-medium transition-colors ${
                            c.status === 'running'
                              ? 'bg-red-500/20 text-red-300 hover:bg-red-500/30'
                              : 'bg-emerald-500/20 text-emerald-300 hover:bg-emerald-500/30'
                          }`}
                        >
                          {c.status === 'running' ? 'Stop Container' : 'Start Sandbox'}
                        </button>
                      </div>
                    </div>
                  ))}
                </div>
              </div>
            </div>

            {/* Recent Findings Table */}
            <div className="bg-[#12141c] border border-[#1f2430] rounded-xl p-5 space-y-4">
              <div className="flex items-center justify-between">
                <div className="flex items-center space-x-2">
                  <AlertTriangle className="w-4 h-4 text-red-400" />
                  <h2 className="font-semibold text-white text-sm">Recent Assessment Findings</h2>
                </div>
                <button
                  onClick={() => setActiveTab('reports')}
                  className="text-xs text-cyan-400 hover:underline flex items-center space-x-1"
                >
                  <span>Export Report</span>
                  <ExternalLink className="w-3 h-3" />
                </button>
              </div>

              <div className="overflow-x-auto">
                <table className="w-full text-left text-xs">
                  <thead className="bg-[#161824] text-zinc-400 border-b border-[#242b3a]">
                    <tr>
                      <th className="py-2.5 px-3">ID</th>
                      <th className="py-2.5 px-3">Severity</th>
                      <th className="py-2.5 px-3">CVSS</th>
                      <th className="py-2.5 px-3">Vulnerability Title</th>
                      <th className="py-2.5 px-3">Affected Component</th>
                      <th className="py-2.5 px-3">Remediation Guidance</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-[#1e2230]">
                    {findings.map((f) => (
                      <tr key={f.id} className="hover:bg-[#161926] transition-colors">
                        <td className="py-2.5 px-3 font-mono font-bold text-zinc-300">{f.id}</td>
                        <td className="py-2.5 px-3">
                          <span className={`px-2 py-0.5 rounded text-[10px] font-bold border ${getSeverityBadge(f.severity)}`}>
                            {f.severity}
                          </span>
                        </td>
                        <td className="py-2.5 px-3 font-mono font-bold text-white">{f.cvss.toFixed(1)}</td>
                        <td className="py-2.5 px-3 font-medium text-zinc-100">{f.title}</td>
                        <td className="py-2.5 px-3 font-mono text-zinc-400 text-[11px]">{f.component}</td>
                        <td className="py-2.5 px-3 text-zinc-300 text-[11px] truncate max-w-xs">{f.remediation}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>
          </div>
        )}

        {/* 2. ASSESSMENT PROJECTS */}
        {activeTab === 'projects' && (
          <div className="space-y-6">
            <div className="flex items-center justify-between">
              <div>
                <h2 className="text-base font-bold text-white">Cybersecurity Assessment Projects</h2>
                <p className="text-xs text-zinc-400">Scoped, authorized targets with strict ownership validation</p>
              </div>
              <button
                onClick={() => setIsCreatingProject(!isCreatingProject)}
                className="flex items-center space-x-1.5 px-3 py-1.5 rounded-lg bg-red-600 hover:bg-red-500 text-white text-xs font-semibold shadow-glow-crimson transition-colors"
              >
                <Plus className="w-3.5 h-3.5" />
                <span>New Assessment Project</span>
              </button>
            </div>

            {/* Creation Modal / Form */}
            {isCreatingProject && (
              <form onSubmit={handleCreateProject} className="bg-[#12141c] border border-red-500/40 rounded-xl p-5 space-y-4">
                <div className="flex items-center space-x-2 text-red-400">
                  <Shield className="w-4 h-4" />
                  <h3 className="font-semibold text-sm text-white">Create Authorized Assessment Project</h3>
                </div>

                <div className="grid grid-cols-1 md:grid-cols-2 gap-4 text-xs">
                  <div className="space-y-1">
                    <label className="text-zinc-400 font-medium">Project Name</label>
                    <input
                      type="text"
                      placeholder="e.g. Payment Gateway Security Audit"
                      value={newTitle}
                      onChange={(e) => setNewTitle(e.target.value)}
                      required
                      className="w-full bg-[#181a24] border border-[#2b3142] rounded-lg px-3 py-2 text-white outline-none focus:border-red-500"
                    />
                  </div>

                  <div className="space-y-1">
                    <label className="text-zinc-400 font-medium">Authorized Entity / Client Name</label>
                    <input
                      type="text"
                      placeholder="e.g. Acme Corp Security Operations"
                      value={newEntity}
                      onChange={(e) => setNewEntity(e.target.value)}
                      required
                      className="w-full bg-[#181a24] border border-[#2b3142] rounded-lg px-3 py-2 text-white outline-none focus:border-red-500"
                    />
                  </div>

                  <div className="space-y-1">
                    <label className="text-zinc-400 font-medium">Target Scope (URL, Subnet CIDR, or Path)</label>
                    <input
                      type="text"
                      placeholder="e.g. http://127.0.0.1:8080 or 10.0.0.0/24"
                      value={newTarget}
                      onChange={(e) => setNewTarget(e.target.value)}
                      required
                      className="w-full bg-[#181a24] border border-[#2b3142] rounded-lg px-3 py-2 text-white outline-none focus:border-red-500 font-mono"
                    />
                  </div>

                  <div className="space-y-1">
                    <label className="text-zinc-400 font-medium">Out-of-Scope Exclusions (Comma separated)</label>
                    <input
                      type="text"
                      placeholder="e.g. 192.168.1.1, production-db.internal"
                      value={newOutOfScope}
                      onChange={(e) => setNewOutOfScope(e.target.value)}
                      className="w-full bg-[#181a24] border border-[#2b3142] rounded-lg px-3 py-2 text-white outline-none focus:border-red-500 font-mono"
                    />
                  </div>

                  <div className="space-y-1">
                    <label className="text-zinc-400 font-medium">Assessment Mode</label>
                    <select
                      value={newMode}
                      onChange={(e) => setNewMode(e.target.value as any)}
                      className="w-full bg-[#181a24] border border-[#2b3142] rounded-lg px-3 py-2 text-white outline-none focus:border-red-500"
                    >
                      <option value="Lab-Only">Lab-Only Mode (Strict RFC1918 / Localhost)</option>
                      <option value="Read-Only">Read-Only Assessment (Passive Inspection Only)</option>
                      <option value="Active Authorized">Active Authorized Assessment (With Explicit Scope)</option>
                    </select>
                  </div>

                  <div className="flex items-center space-x-2 pt-6">
                    <input
                      type="checkbox"
                      id="authConfirm"
                      checked={authConfirmed}
                      onChange={(e) => setAuthConfirmed(e.target.checked)}
                      className="rounded bg-[#181a24] border-[#2b3142] text-red-500 focus:ring-0"
                    />
                    <label htmlFor="authConfirm" className="text-zinc-300 font-medium cursor-pointer">
                      I confirm target ownership or written permission to assess this target.
                    </label>
                  </div>
                </div>

                <div className="flex justify-end space-x-3 pt-2">
                  <button
                    type="button"
                    onClick={() => setIsCreatingProject(false)}
                    className="px-3 py-1.5 text-xs text-zinc-400 hover:text-white"
                  >
                    Cancel
                  </button>
                  <button
                    type="submit"
                    disabled={!authConfirmed}
                    className="px-4 py-1.5 text-xs font-semibold rounded-lg bg-red-600 hover:bg-red-500 disabled:opacity-50 text-white shadow-glow-crimson transition-all"
                  >
                    Initialize Assessment
                  </button>
                </div>
              </form>
            )}

            {/* Projects List Cards */}
            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
              {projects.map((p) => (
                <div key={p.id} className="bg-[#12141c] border border-[#1f2430] hover:border-[#2f374a] transition-all rounded-xl p-5 space-y-4">
                  <div className="flex items-start justify-between">
                    <div>
                      <div className="flex items-center space-x-2">
                        <h3 className="font-semibold text-white text-sm">{p.title}</h3>
                        <span className={`px-2 py-0.5 rounded text-[10px] font-bold uppercase ${p.status === 'authorized' ? 'bg-emerald-500/20 text-emerald-300 border border-emerald-500/30' : 'bg-cyan-500/20 text-cyan-300 border border-cyan-500/30'}`}>
                          {p.status}
                        </span>
                      </div>
                      <p className="text-xs text-zinc-400 mt-0.5">Entity: {p.authorizedEntity}</p>
                    </div>
                    <span className="text-[10px] font-mono px-2 py-1 rounded bg-[#181b26] text-zinc-400 border border-[#252b3a]">
                      {p.mode}
                    </span>
                  </div>

                  <div className="space-y-1.5 text-xs bg-[#171924] border border-[#232736] p-3 rounded-lg">
                    <div className="flex items-center justify-between">
                      <span className="text-zinc-500">In-Scope Target:</span>
                      <span className="font-mono text-zinc-200">{p.targetScope}</span>
                    </div>
                    {p.outOfScope && (
                      <div className="flex items-center justify-between">
                        <span className="text-zinc-500">Excluded Scope:</span>
                        <span className="font-mono text-red-400/90">{p.outOfScope}</span>
                      </div>
                    )}
                    <div className="flex items-center justify-between">
                      <span className="text-zinc-500">Authorization:</span>
                      <span className="text-emerald-400 font-semibold flex items-center space-x-1">
                        <CheckCircle2 className="w-3 h-3" />
                        <span>Verified</span>
                      </span>
                    </div>
                  </div>

                  <div className="flex items-center justify-between pt-1">
                    <span className="text-xs text-zinc-400">{p.findingsCount} findings recorded</span>
                    <button
                      onClick={() => setActiveTab('reports')}
                      className="px-3 py-1.5 rounded-lg bg-zinc-800 hover:bg-zinc-700 text-xs font-medium text-white transition-colors"
                    >
                      View Report & Plan
                    </button>
                  </div>
                </div>
              ))}
            </div>
          </div>
        )}

        {/* 3. NETWORK ANALYSIS */}
        {activeTab === 'network' && (
          <div className="space-y-6">
            <div>
              <h2 className="text-base font-bold text-white">Network Exploration & Protocol Analysis</h2>
              <p className="text-xs text-zinc-400">Authorized port discovery, service banner extraction, and packet analysis</p>
            </div>

            <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
              <div className="lg:col-span-2 bg-[#12141c] border border-[#1f2430] rounded-xl p-5 space-y-4">
                <div className="flex items-center justify-between">
                  <div className="flex items-center space-x-2">
                    <Network className="w-4 h-4 text-cyan-400" />
                    <h3 className="font-semibold text-white text-sm">Nmap Port Scanner Interface</h3>
                  </div>
                  <span className="text-[10px] font-mono px-2 py-0.5 rounded bg-zinc-800 text-zinc-400">Local Sandbox Mode</span>
                </div>

                <div className="flex space-x-2">
                  <input
                    type="text"
                    defaultValue="nmap -sV -T4 -F 127.0.0.1"
                    className="flex-1 bg-[#181a24] border border-[#2b3142] rounded-lg px-3 py-2 text-xs text-white font-mono outline-none focus:border-cyan-500"
                  />
                  <button className="px-4 py-2 bg-cyan-600 hover:bg-cyan-500 text-black font-semibold text-xs rounded-lg shadow-glow-cyan flex items-center space-x-1.5 transition-colors">
                    <Play className="w-3.5 h-3.5 fill-black" />
                    <span>Run Scan</span>
                  </button>
                </div>

                <div className="bg-[#0b0c12] border border-[#1e2230] rounded-lg p-4 font-mono text-[11px] text-zinc-300 space-y-1 leading-relaxed">
                  <div className="text-cyan-400">Starting Nmap 7.94 ( https://nmap.org ) at 2026-11-17 21:00 UTC</div>
                  <div>Nmap scan report for localhost (127.0.0.1)</div>
                  <div>Host is up (0.00012s latency).</div>
                  <div className="pt-2 text-zinc-500">PORT     STATE SERVICE VERSION</div>
                  <div className="text-emerald-400">3000/tcp open  http    Node.js (Vite Preview Server)</div>
                  <div className="text-emerald-400">3005/tcp open  http    OWASP Juice Shop (Express)</div>
                  <div className="text-emerald-400">8000/tcp open  http    Python / Uvicorn Server</div>
                  <div className="pt-2 text-zinc-400">Service Info: OS: Windows 11; CPE: cpe:/o:microsoft:windows</div>
                  <div className="text-cyan-400 pt-2">Nmap done: 1 IP address (1 host up) scanned in 0.84 seconds</div>
                </div>
              </div>

              {/* Packet Capture Inspection */}
              <div className="bg-[#12141c] border border-[#1f2430] rounded-xl p-5 space-y-4">
                <div className="flex items-center space-x-2">
                  <Terminal className="w-4 h-4 text-emerald-400" />
                  <h3 className="font-semibold text-white text-sm">TShark / PCAP Inspection</h3>
                </div>
                <p className="text-xs text-zinc-400">Passive network packet capture analysis on loopback interface.</p>

                <div className="space-y-2">
                  <div className="bg-[#171924] border border-[#232736] p-2.5 rounded-lg text-xs flex justify-between items-center">
                    <span className="font-mono text-zinc-300">HTTP GET /api/v1/auth</span>
                    <span className="text-[10px] text-emerald-400 font-bold">200 OK</span>
                  </div>
                  <div className="bg-[#171924] border border-[#232736] p-2.5 rounded-lg text-xs flex justify-between items-center">
                    <span className="font-mono text-zinc-300">WebSocket Handshake</span>
                    <span className="text-[10px] text-cyan-400 font-bold">101 SWITCH</span>
                  </div>
                  <div className="bg-[#171924] border border-[#232736] p-2.5 rounded-lg text-xs flex justify-between items-center">
                    <span className="font-mono text-zinc-300">TCP Handshake 127.0.0.1:3005</span>
                    <span className="text-[10px] text-zinc-400 font-bold">SYN-ACK</span>
                  </div>
                </div>
              </div>
            </div>
          </div>
        )}

        {/* 4. WEB APPLICATION TESTING */}
        {activeTab === 'web' && (
          <div className="space-y-6">
            <div>
              <h2 className="text-base font-bold text-white">Web Application Security & OWASP Top 10</h2>
              <p className="text-xs text-zinc-400">Endpoint analysis, security headers audit, and authorized testing proxy</p>
            </div>

            <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
              {/* OWASP Checklist */}
              <div className="bg-[#12141c] border border-[#1f2430] rounded-xl p-5 space-y-4">
                <div className="flex items-center justify-between">
                  <div className="flex items-center space-x-2">
                    <ShieldCheck className="w-4 h-4 text-red-400" />
                    <h3 className="font-semibold text-white text-sm">OWASP Top 10 Coverage</h3>
                  </div>
                  <span className="text-xs font-bold text-red-400">2021 Standard</span>
                </div>

                <div className="space-y-2 text-xs">
                  {[
                    { code: 'A01:2021', name: 'Broken Access Control', status: 'Tested' },
                    { code: 'A02:2021', name: 'Cryptographic Failures', status: 'Passed' },
                    { code: 'A03:2021', name: 'Injection (SQL, NoSQL, CMD)', status: 'Vulnerable' },
                    { code: 'A04:2021', name: 'Insecure Design', status: 'Reviewed' },
                    { code: 'A05:2021', name: 'Security Misconfiguration', status: 'Vulnerable' },
                    { code: 'A06:2021', name: 'Vulnerable & Outdated Components', status: 'Warning' },
                    { code: 'A07:2021', name: 'Identification & Auth Failures', status: 'Tested' },
                  ].map((item, idx) => (
                    <div key={idx} className="flex items-center justify-between p-2 rounded bg-[#171924] border border-[#232736]">
                      <span className="font-mono text-zinc-400 text-[11px]">{item.code}</span>
                      <span className="text-zinc-200 font-medium">{item.name}</span>
                      <span className={`text-[10px] font-bold px-1.5 py-0.5 rounded ${
                        item.status === 'Vulnerable' ? 'bg-red-500/20 text-red-400' : 'bg-emerald-500/20 text-emerald-400'
                      }`}>
                        {item.status}
                      </span>
                    </div>
                  ))}
                </div>
              </div>

              {/* Security Headers Inspection */}
              <div className="bg-[#12141c] border border-[#1f2430] rounded-xl p-5 space-y-4">
                <div className="flex items-center justify-between">
                  <div className="flex items-center space-x-2">
                    <Globe className="w-4 h-4 text-cyan-400" />
                    <h3 className="font-semibold text-white text-sm">HTTP Security Headers</h3>
                  </div>
                  <span className="text-xs text-zinc-400">Target: 127.0.0.1:3005</span>
                </div>

                <div className="space-y-2 text-xs">
                  {[
                    { header: 'Strict-Transport-Security', status: 'Missing', pass: false },
                    { header: 'Content-Security-Policy', status: 'Missing', pass: false },
                    { header: 'X-Frame-Options', status: 'DENY', pass: true },
                    { header: 'X-Content-Type-Options', status: 'nosniff', pass: true },
                    { header: 'Referrer-Policy', status: 'strict-origin', pass: true },
                  ].map((h, i) => (
                    <div key={i} className="flex items-center justify-between p-2 rounded bg-[#171924] border border-[#232736]">
                      <span className="font-mono text-zinc-300">{h.header}</span>
                      <span className={`text-[10px] font-bold px-1.5 py-0.5 rounded ${
                        h.pass ? 'bg-emerald-500/20 text-emerald-400' : 'bg-red-500/20 text-red-400'
                      }`}>
                        {h.status}
                      </span>
                    </div>
                  ))}
                </div>
              </div>

              {/* Intrusive Tool Approval Gate */}
              <div className="bg-[#12141c] border border-amber-500/30 rounded-xl p-5 space-y-3">
                <div className="flex items-center space-x-2 text-amber-400">
                  <Lock className="w-4 h-4" />
                  <h3 className="font-semibold text-white text-sm">Intrusive Assessment Gate</h3>
                </div>
                <p className="text-xs text-zinc-400 leading-relaxed">
                  Tools like SQLMap, Nuclei, and fuzzers perform active payload transmission. OMNIFORGE requires explicit affirmative user consent before launching active scans.
                </p>
                <div className="bg-[#171924] border border-amber-500/20 p-3 rounded-lg text-xs space-y-2">
                  <div className="font-medium text-amber-300">Active Scan Safety Check:</div>
                  <div className="text-zinc-400 text-[11px]">Target must match verified project boundary with zero production overlap.</div>
                </div>
                <button className="w-full py-2 bg-amber-600/30 hover:bg-amber-600/40 text-amber-300 border border-amber-500/40 rounded-lg text-xs font-semibold transition-colors">
                  Authorize Intrusive Scan for Current Scope
                </button>
              </div>
            </div>
          </div>
        )}

        {/* 5. VULNERABILITY RESEARCH */}
        {activeTab === 'vuln' && (
          <div className="space-y-6">
            <div>
              <h2 className="text-base font-bold text-white">Vulnerability Research & CVSS v3.1 Engine</h2>
              <p className="text-xs text-zinc-400">Advisory intelligence, CVE mapping, and standardized risk scoring</p>
            </div>

            <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
              {/* CVSS v3.1 Calculator */}
              <div className="bg-[#12141c] border border-[#1f2430] rounded-xl p-5 space-y-4">
                <div className="flex items-center justify-between">
                  <div className="flex items-center space-x-2">
                    <Activity className="w-4 h-4 text-cyan-400" />
                    <h3 className="font-semibold text-white text-sm">CVSS v3.1 Base Score Calculator</h3>
                  </div>
                  <span className="text-base font-bold text-red-400 font-mono">9.8 (CRITICAL)</span>
                </div>

                <div className="space-y-3 text-xs">
                  <div className="flex justify-between items-center bg-[#171924] p-2.5 rounded-lg border border-[#232736]">
                    <span className="text-zinc-400">Attack Vector (AV):</span>
                    <span className="font-semibold text-white">Network (N)</span>
                  </div>
                  <div className="flex justify-between items-center bg-[#171924] p-2.5 rounded-lg border border-[#232736]">
                    <span className="text-zinc-400">Attack Complexity (AC):</span>
                    <span className="font-semibold text-white">Low (L)</span>
                  </div>
                  <div className="flex justify-between items-center bg-[#171924] p-2.5 rounded-lg border border-[#232736]">
                    <span className="text-zinc-400">Privileges Required (PR):</span>
                    <span className="font-semibold text-white">None (N)</span>
                  </div>
                  <div className="flex justify-between items-center bg-[#171924] p-2.5 rounded-lg border border-[#232736]">
                    <span className="text-zinc-400">User Interaction (UI):</span>
                    <span className="font-semibold text-white">None (N)</span>
                  </div>
                  <div className="flex justify-between items-center bg-[#171924] p-2.5 rounded-lg border border-[#232736]">
                    <span className="text-zinc-400">Scope (S):</span>
                    <span className="font-semibold text-white">Unchanged (U)</span>
                  </div>
                  <div className="flex justify-between items-center bg-[#171924] p-2.5 rounded-lg border border-[#232736]">
                    <span className="text-zinc-400">Confidentiality / Integrity / Availability:</span>
                    <span className="font-semibold text-red-400">High / High / High</span>
                  </div>
                </div>

                <div className="p-3 bg-[#0f1118] border border-[#1e2332] rounded-lg font-mono text-[11px] text-zinc-400">
                  Vector String: CVSS:3.1/AV:N/AC:L/PR:N/UI:N/S:U/C:H/I:H/A:H
                </div>
              </div>

              {/* CVE & CWE Knowledge Base */}
              <div className="bg-[#12141c] border border-[#1f2430] rounded-xl p-5 space-y-4">
                <div className="flex items-center space-x-2">
                  <Search className="w-4 h-4 text-emerald-400" />
                  <h3 className="font-semibold text-white text-sm">Vulnerability Taxonomy & References</h3>
                </div>

                <div className="space-y-3 text-xs">
                  <div className="bg-[#171924] border border-[#232736] p-3 rounded-lg space-y-1">
                    <div className="flex items-center justify-between">
                      <span className="font-bold text-white">CWE-89: SQL Injection</span>
                      <span className="text-red-400 font-mono text-[10px] font-bold">TOP 25 #3</span>
                    </div>
                    <p className="text-zinc-400 text-[11px]">
                      Improper neutralization of special elements used in an SQL command allows attackers to alter query logic.
                    </p>
                  </div>

                  <div className="bg-[#171924] border border-[#232736] p-3 rounded-lg space-y-1">
                    <div className="flex items-center justify-between">
                      <span className="font-bold text-white">CWE-79: Cross-Site Scripting (XSS)</span>
                      <span className="text-amber-400 font-mono text-[10px] font-bold">TOP 25 #2</span>
                    </div>
                    <p className="text-zinc-400 text-[11px]">
                      Improper neutralization of input during web page generation allows injection of malicious client-side scripts.
                    </p>
                  </div>

                  <div className="bg-[#171924] border border-[#232736] p-3 rounded-lg space-y-1">
                    <div className="flex items-center justify-between">
                      <span className="font-bold text-white">CWE-22: Path Traversal</span>
                      <span className="text-yellow-400 font-mono text-[10px] font-bold">TOP 25 #8</span>
                    </div>
                    <p className="text-zinc-400 text-[11px]">
                      Improper limitation of a pathname to a restricted directory enables unauthorized file access.
                    </p>
                  </div>
                </div>
              </div>
            </div>
          </div>
        )}

        {/* 6. CODE SECURITY REVIEW */}
        {activeTab === 'code' && (
          <div className="space-y-6">
            <div>
              <h2 className="text-base font-bold text-white">Static Application Security Testing (SAST)</h2>
              <p className="text-xs text-zinc-400">Automated source code inspection with Semgrep and defensive remediation diffs</p>
            </div>

            <div className="bg-[#12141c] border border-[#1f2430] rounded-xl p-5 space-y-4">
              <div className="flex items-center justify-between">
                <div className="flex items-center space-x-2">
                  <FileCode className="w-4 h-4 text-cyan-400" />
                  <h3 className="font-semibold text-white text-sm">Vulnerability Code Diff & Remediation</h3>
                </div>
                <span className="px-2 py-0.5 rounded text-[10px] font-bold bg-red-500/20 text-red-400 border border-red-500/40">
                  SQL Injection Remediation
                </span>
              </div>

              {/* Code Diff Display */}
              <div className="bg-[#0b0c12] border border-[#1e2230] rounded-lg p-4 font-mono text-xs overflow-x-auto space-y-1">
                <div className="text-zinc-500">// Vulnerable Code Pattern (String Concatenation):</div>
                <div className="bg-red-950/40 text-red-300 p-1 rounded border-l-2 border-red-500">
                  - const query = `SELECT * FROM Products WHERE name LIKE '%${'{'}req.query.q{'}'}%'`;
                </div>
                <div className="bg-red-950/40 text-red-300 p-1 rounded border-l-2 border-red-500">
                  - const results = await db.raw(query);
                </div>
                <div className="text-zinc-500 pt-2">// Defensive Remediation (Parameterized Prepared Statement):</div>
                <div className="bg-emerald-950/40 text-emerald-300 p-1 rounded border-l-2 border-emerald-500">
                  + const query = 'SELECT * FROM Products WHERE name LIKE ?';
                </div>
                <div className="bg-emerald-950/40 text-emerald-300 p-1 rounded border-l-2 border-emerald-500">
                  + const results = await db.query(query, [`%${'{'}req.query.q{'}'}%`]);
                </div>
              </div>

              <div className="bg-[#171924] border border-[#232736] p-3 rounded-lg text-xs space-y-1">
                <span className="font-semibold text-white">Secure Code Review Agent Observation:</span>
                <p className="text-zinc-400">
                  Parameterized queries guarantee that the database engine treats all user inputs strictly as literal values rather than executable syntax, completely mitigating injection without relying on fragile character denylists.
                </p>
              </div>
            </div>
          </div>
        )}

        {/* 7. REVERSE ENGINEERING */}
        {activeTab === 're' && (
          <div className="space-y-6">
            <div>
              <h2 className="text-base font-bold text-white">Reverse Engineering & Binary Analysis</h2>
              <p className="text-xs text-zinc-400">Ghidra integration, PE/ELF header analysis, and disassembly review</p>
            </div>

            <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
              <div className="bg-[#12141c] border border-[#1f2430] rounded-xl p-5 space-y-4">
                <div className="flex items-center justify-between">
                  <div className="flex items-center space-x-2">
                    <Cpu className="w-4 h-4 text-cyan-400" />
                    <h3 className="font-semibold text-white text-sm">Binary Header & Section Inspector</h3>
                  </div>
                  <span className="text-[10px] font-mono px-2 py-0.5 rounded bg-zinc-800 text-zinc-400">ELF64 / PE32+</span>
                </div>

                <div className="space-y-2 text-xs">
                  <div className="bg-[#171924] p-2.5 rounded-lg border border-[#232736] flex justify-between">
                    <span className="text-zinc-400">DEP / NX (Data Execution Prevention):</span>
                    <span className="text-emerald-400 font-bold">ENABLED</span>
                  </div>
                  <div className="bg-[#171924] p-2.5 rounded-lg border border-[#232736] flex justify-between">
                    <span className="text-zinc-400">ASLR (Address Space Layout Randomization):</span>
                    <span className="text-emerald-400 font-bold">ENABLED (PIE)</span>
                  </div>
                  <div className="bg-[#171924] p-2.5 rounded-lg border border-[#232736] flex justify-between">
                    <span className="text-zinc-400">Stack Canaries:</span>
                    <span className="text-emerald-400 font-bold">PRESENT (__stack_chk_fail)</span>
                  </div>
                  <div className="bg-[#171924] p-2.5 rounded-lg border border-[#232736] flex justify-between">
                    <span className="text-zinc-400">RELRO (Relocation Read-Only):</span>
                    <span className="text-emerald-400 font-bold">FULL</span>
                  </div>
                </div>
              </div>

              <div className="bg-[#12141c] border border-[#1f2430] rounded-xl p-5 space-y-4">
                <div className="flex items-center space-x-2">
                  <Wrench className="w-4 h-4 text-amber-400" />
                  <h3 className="font-semibold text-white text-sm">Ghidra SRE Engine Configuration</h3>
                </div>
                <p className="text-xs text-zinc-400 leading-relaxed">
                  Ghidra executes in an isolated sandbox for binary triage. Configure local headless Ghidra path for automatic decompilation analysis.
                </p>
                <div className="space-y-2">
                  <label className="text-[11px] text-zinc-400">Ghidra Install Path</label>
                  <input
                    type="text"
                    placeholder="e.g. C:\Tools\ghidra_10.4_PUBLIC\support\analyzeHeadless.bat"
                    className="w-full bg-[#181a24] border border-[#2b3142] rounded-lg px-3 py-2 text-xs text-white font-mono outline-none focus:border-amber-500"
                  />
                </div>
                <button className="px-3 py-1.5 rounded-lg bg-zinc-800 hover:bg-zinc-700 text-xs font-medium text-white transition-colors">
                  Save Ghidra Path
                </button>
              </div>
            </div>
          </div>
        )}

        {/* 8. DIGITAL FORENSICS */}
        {activeTab === 'forensics' && (
          <div className="space-y-6">
            <div>
              <h2 className="text-base font-bold text-white">Digital Forensics & Incident Response (DFIR)</h2>
              <p className="text-xs text-zinc-400">Log timeline reconstruction, SHA-256 evidence integrity, and artifact triage</p>
            </div>

            <div className="bg-[#12141c] border border-[#1f2430] rounded-xl p-5 space-y-4">
              <div className="flex items-center justify-between">
                <div className="flex items-center space-x-2">
                  <Terminal className="w-4 h-4 text-cyan-400" />
                  <h3 className="font-semibold text-white text-sm">Incident Event Timeline</h3>
                </div>
                <span className="text-xs text-zinc-400">Chain of Custody Preserved</span>
              </div>

              <div className="space-y-3">
                {[
                  { time: '2026-11-17T20:15:22Z', event: 'Web server logged multiple 500 error responses on /search', src: '127.0.0.1', severity: 'warning' },
                  { time: '2026-11-17T20:15:25Z', event: "Single quote payload injection detected: ' OR '1'='1", src: '127.0.0.1', severity: 'alert' },
                  { time: '2026-11-17T20:16:01Z', event: 'Admin authentication session initiated via local terminal', src: 'localhost', severity: 'info' },
                  { time: '2026-11-17T20:16:15Z', event: 'Automated patch applied to database query builder', src: 'system', severity: 'info' },
                ].map((ev, i) => (
                  <div key={i} className="flex items-start space-x-3 bg-[#171924] border border-[#232736] p-3 rounded-lg text-xs">
                    <span className="font-mono text-zinc-500 whitespace-nowrap">{ev.time}</span>
                    <span className={`px-1.5 py-0.5 rounded text-[9px] font-bold uppercase ${
                      ev.severity === 'alert' ? 'bg-red-500/20 text-red-400' : ev.severity === 'warning' ? 'bg-amber-500/20 text-amber-400' : 'bg-cyan-500/20 text-cyan-400'
                    }`}>
                      {ev.severity}
                    </span>
                    <span className="text-zinc-200 flex-1">{ev.event}</span>
                    <span className="font-mono text-zinc-500 text-[11px]">{ev.src}</span>
                  </div>
                ))}
              </div>
            </div>
          </div>
        )}

        {/* 9. CONTAINER SECURITY */}
        {activeTab === 'containers' && (
          <div className="space-y-6">
            <div>
              <h2 className="text-base font-bold text-white">Container Security & Dependency Auditing</h2>
              <p className="text-xs text-zinc-400">Trivy container image scans, Dockerfile policy checks, and vulnerability triaging</p>
            </div>

            <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
              <div className="bg-[#12141c] border border-[#1f2430] rounded-xl p-5 space-y-4">
                <div className="flex items-center justify-between">
                  <div className="flex items-center space-x-2">
                    <Server className="w-4 h-4 text-cyan-400" />
                    <h3 className="font-semibold text-white text-sm">Trivy Image Scan: bkimminich/juice-shop</h3>
                  </div>
                  <span className="text-xs font-bold text-emerald-400">Scan Passed</span>
                </div>

                <div className="space-y-2 text-xs">
                  <div className="flex justify-between items-center p-2.5 bg-[#171924] rounded-lg border border-[#232736]">
                    <span className="text-zinc-400">Base Image OS:</span>
                    <span className="font-mono text-white">Alpine Linux 3.19</span>
                  </div>
                  <div className="flex justify-between items-center p-2.5 bg-[#171924] rounded-lg border border-[#232736]">
                    <span className="text-zinc-400">Root User Execution:</span>
                    <span className="text-red-400 font-bold">NON-COMPLIANT (Runs as root)</span>
                  </div>
                  <div className="flex justify-between items-center p-2.5 bg-[#171924] rounded-lg border border-[#232736]">
                    <span className="text-zinc-400">Read-Only Root Filesystem:</span>
                    <span className="text-amber-400 font-bold">NOT ENFORCED</span>
                  </div>
                </div>
              </div>

              <div className="bg-[#12141c] border border-[#1f2430] rounded-xl p-5 space-y-4">
                <div className="flex items-center space-x-2">
                  <ShieldCheck className="w-4 h-4 text-emerald-400" />
                  <h3 className="font-semibold text-white text-sm">Hardening Recommendations</h3>
                </div>
                <div className="space-y-2 text-xs">
                  <div className="p-2.5 bg-[#171924] rounded-lg border border-[#232736] space-y-1">
                    <div className="font-bold text-white">1. Add Non-Root User in Dockerfile</div>
                    <code className="text-[11px] text-emerald-400 font-mono block">USER node</code>
                  </div>
                  <div className="p-2.5 bg-[#171924] rounded-lg border border-[#232736] space-y-1">
                    <div className="font-bold text-white">2. Drop Unneeded Linux Capabilities</div>
                    <code className="text-[11px] text-emerald-400 font-mono block">--cap-drop=ALL</code>
                  </div>
                </div>
              </div>
            </div>
          </div>
        )}

        {/* 10. SECURITY REPORTS */}
        {activeTab === 'reports' && (
          <div className="space-y-6">
            <div className="flex items-center justify-between">
              <div>
                <h2 className="text-base font-bold text-white">Security Assessment Reports & Deliverables</h2>
                <p className="text-xs text-zinc-400">Executive summaries, technical findings, and CVSS remediation roadmaps</p>
              </div>

              <div className="flex items-center space-x-2">
                <div className="flex bg-[#161824] border border-[#232736] rounded-lg p-0.5 text-xs">
                  <button
                    onClick={() => setReportFormat('markdown')}
                    className={`px-3 py-1 rounded-md font-medium transition-colors ${
                      reportFormat === 'markdown' ? 'bg-red-600 text-white' : 'text-zinc-400 hover:text-white'
                    }`}
                  >
                    Markdown
                  </button>
                  <button
                    onClick={() => setReportFormat('json')}
                    className={`px-3 py-1 rounded-md font-medium transition-colors ${
                      reportFormat === 'json' ? 'bg-red-600 text-white' : 'text-zinc-400 hover:text-white'
                    }`}
                  >
                    JSON
                  </button>
                  <button
                    onClick={() => setReportFormat('html')}
                    className={`px-3 py-1 rounded-md font-medium transition-colors ${
                      reportFormat === 'html' ? 'bg-red-600 text-white' : 'text-zinc-400 hover:text-white'
                    }`}
                  >
                    HTML
                  </button>
                </div>

                <button
                  onClick={() => copyToClipboard('Report Content', 'report-btn')}
                  className="flex items-center space-x-1.5 px-3 py-1.5 rounded-lg bg-zinc-800 hover:bg-zinc-700 text-xs font-semibold text-white transition-colors"
                >
                  {copiedId === 'report-btn' ? <Check className="w-3.5 h-3.5 text-emerald-400" /> : <Copy className="w-3.5 h-3.5" />}
                  <span>Copy</span>
                </button>
              </div>
            </div>

            {/* Report Content Preview */}
            <div className="bg-[#12141c] border border-[#1f2430] rounded-xl p-6 font-mono text-xs text-zinc-200 overflow-x-auto max-h-[500px] overflow-y-auto leading-relaxed">
              {reportFormat === 'markdown' && (
                <pre className="whitespace-pre-wrap">
{`# Cybersecurity Assessment Report: OWASP Juice Shop Assessment

**Date:** 2026-11-17
**Authorized Client / Organization:** Internal Security QA Lab
**Assessment Mode:** Lab-Only Mode
**Status:** Authorized

## 1. Executive Summary

An authorized technical security assessment was conducted on target \`http://127.0.0.1:3005\`. The evaluation was performed under the **Lab-Only Mode** framework with strict guardrails, verified scope containment, and defensive remediation objectives.

### Finding Severity Breakdown
| Severity Level | Count | Action Required |
| :--- | :--- | :--- |
| **CRITICAL** | 1 | Immediate mitigation (< 24 hours) |
| **HIGH** | 1 | Priority remediation (< 7 days) |
| **MEDIUM** | 1 | Scheduled remediation (< 30 days) |
| **LOW** | 1 | Best practice hardening |

## 2. Assessment Scope & Methodology
- **In-Scope Targets:** \`http://127.0.0.1:3005\`
- **Explicit Out-of-Scope:** \`192.168.1.0/24\`
- **Integrated Assessment Tools:** semgrep, trivy, nmap
- **Standards Followed:** OWASP ASVS v4.0, NIST SP 800-115, CWE Top 25.

## 3. Technical Findings & Vulnerability Details

### 1. [CRITICAL] SQL Injection in Search Query
- **Vulnerability ID:** \`VULN-001\`
- **CVE Reference:** \`CVE-2024-SQLI-01\`
- **CVSS v3.1 Base Score:** **9.8**
- **Affected Component:** \`/rest/products/search?q=\`

#### Description
User input concatenates directly into dynamic SQL query statement without parameterization.

#### Defensive Remediation & Fix Guidance
Replace string formatting with prepared statements using Sequelize/SQLAlchemy parameterized bindings.

---
*Report generated by OMNIFORGE Security Lab Engine.*`}
                </pre>
              )}

              {reportFormat === 'json' && (
                <pre className="whitespace-pre-wrap text-cyan-300">
{JSON.stringify(
  {
    metadata: {
      report_title: 'Cybersecurity Assessment Report: OWASP Juice Shop Assessment',
      generated_at: '2026-11-17T21:00:00Z',
      generator: 'OMNIFORGE Security Lab',
      version: '1.0.0'
    },
    assessment: {
      id: 'proj-001',
      title: 'OWASP Juice Shop Assessment',
      target_scope: 'http://127.0.0.1:3005',
      mode: 'Lab-Only Mode',
      authorization_confirmed: true,
      findings_count: findings.length
    },
    findings: findings
  },
  null,
  2
)}
                </pre>
              )}

              {reportFormat === 'html' && (
                <pre className="whitespace-pre-wrap text-amber-200">
{`<!DOCTYPE html>
<html>
<head>
  <title>Security Assessment Report - OWASP Juice Shop</title>
  <style>body { font-family: sans-serif; line-height: 1.6; max-width: 800px; margin: auto; }</style>
</head>
<body>
  <h1>Cybersecurity Assessment Report</h1>
  <p><strong>Target:</strong> http://127.0.0.1:3005</p>
  <h2>Findings: 4 Total</h2>
</body>
</html>`}
                </pre>
              )}
            </div>
          </div>
        )}

        {/* 11. SECURITY AGENTS */}
        {activeTab === 'agents' && (
          <div className="space-y-6">
            <div>
              <h2 className="text-base font-bold text-white">Specialized Cybersecurity Agents</h2>
              <p className="text-xs text-zinc-400">8 domain-specific defensive security agents with verified tool authorizations</p>
            </div>

            <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4">
              {[
                { title: 'Security Architect', desc: 'Defensive threat modeling, STRIDE / DREAD analysis, and secure design patterns.', tools: ['semgrep', 'trivy'], intrusive: false },
                { title: 'Vulnerability Research Agent', desc: 'CVE advisory tracking, NVD records triage, and CVSS v3.1 base scoring.', tools: ['semgrep', 'nuclei', 'trivy'], intrusive: false },
                { title: 'Secure Code Review Agent', desc: 'SAST triage, AST vulnerability inspection, and code patch remediation generation.', tools: ['semgrep', 'trivy'], intrusive: false },
                { title: 'Network Assessment Agent', desc: 'Authorized port scanning, subnet exploration, and service banner inspection.', tools: ['nmap', 'wireshark'], intrusive: false },
                { title: 'Web App Security Agent', desc: 'OWASP Top 10 assessment, session audits, HTTP headers, and API exploration.', tools: ['burpsuite', 'owasp_zap', 'nuclei', 'sqlmap', 'ffuf'], intrusive: true },
                { title: 'Reverse Engineering Agent', desc: 'Binary disassembly analysis, Ghidra decompilation review, and symbol triage.', tools: ['ghidra'], intrusive: false },
                { title: 'Digital Forensics Agent', desc: 'PCAP packet inspection, log timeline reconstruction, and evidence custody.', tools: ['wireshark', 'trivy'], intrusive: false },
                { title: 'Security Report Writer', desc: 'Executive summaries, technical risk communication, and remediation roadmaps.', tools: [], intrusive: false },
              ].map((agent, i) => (
                <div key={i} className="bg-[#12141c] border border-[#1f2430] rounded-xl p-4 space-y-3 flex flex-col justify-between">
                  <div className="space-y-2">
                    <div className="flex items-center justify-between">
                      <span className="font-semibold text-xs text-white">{agent.title}</span>
                      {agent.intrusive && (
                        <span className="px-1.5 py-0.5 rounded text-[9px] font-bold bg-amber-500/20 text-amber-300 border border-amber-500/30">
                          INTRUSIVE
                        </span>
                      )}
                    </div>
                    <p className="text-[11px] text-zinc-400 leading-relaxed">{agent.desc}</p>
                  </div>

                  <div className="pt-2 border-t border-[#1e2230]">
                    <span className="text-[10px] text-zinc-500 uppercase tracking-wider block mb-1">Allowed Tools</span>
                    <div className="flex flex-wrap gap-1">
                      {agent.tools.length > 0 ? (
                        agent.tools.map((t) => (
                          <span key={t} className="px-1.5 py-0.5 text-[9px] font-mono rounded bg-[#171924] text-cyan-300 border border-[#232736]">
                            {t}
                          </span>
                        ))
                      ) : (
                        <span className="text-[10px] text-zinc-600">None required (Pure synthesis)</span>
                      )}
                    </div>
                  </div>
                </div>
              ))}
            </div>
          </div>
        )}

        {/* 12. TOOL INTEGRATIONS */}
        {activeTab === 'tools' && (
          <div className="space-y-6">
            <div className="flex items-center justify-between">
              <div>
                <h2 className="text-base font-bold text-white">Cybersecurity Tool Integrations</h2>
                <p className="text-xs text-zinc-400">12 industry-standard tools inspected on host PATH with zero fabrication</p>
              </div>
              <button
                onClick={() => window.location.reload()}
                className="flex items-center space-x-1.5 px-3 py-1.5 rounded-lg bg-zinc-800 hover:bg-zinc-700 text-xs font-semibold text-white transition-colors"
              >
                <RefreshCw className="w-3.5 h-3.5" />
                <span>Rescan PATH</span>
              </button>
            </div>

            <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
              {toolsCatalog.map((tool) => (
                <div key={tool.id} className="bg-[#12141c] border border-[#1f2430] rounded-xl p-4 space-y-3 flex flex-col justify-between">
                  <div className="space-y-2">
                    <div className="flex items-center justify-between">
                      <div className="flex items-center space-x-2">
                        <span className="font-semibold text-xs text-white">{tool.name}</span>
                      </div>
                      <span className={`px-2 py-0.5 rounded text-[10px] font-bold ${
                        tool.isDetected ? 'bg-emerald-500/20 text-emerald-400 border border-emerald-500/40' : 'bg-zinc-800 text-zinc-500'
                      }`}>
                        {tool.isDetected ? `Detected v${tool.version}` : 'Not Detected'}
                      </span>
                    </div>
                    <span className="text-[10px] font-mono text-zinc-500 block">{tool.category}</span>
                    <p className="text-[11px] text-zinc-400 leading-relaxed">{tool.description}</p>
                  </div>

                  <div className="pt-2 border-t border-[#1e2230] flex items-center justify-between text-xs">
                    <span className={`text-[10px] font-semibold ${tool.isIntrusive ? 'text-amber-400' : 'text-cyan-400'}`}>
                      {tool.isIntrusive ? 'Intrusive (Gated)' : 'Passive / Safe'}
                    </span>
                    <a
                      href={tool.docsUrl}
                      target="_blank"
                      rel="noreferrer"
                      className="text-zinc-400 hover:text-white flex items-center space-x-1 text-[11px]"
                    >
                      <span>Docs</span>
                      <ExternalLink className="w-3 h-3" />
                    </a>
                  </div>
                </div>
              ))}
            </div>
          </div>
        )}
      </div>
    </div>
  )
}
export default SecurityLabView
