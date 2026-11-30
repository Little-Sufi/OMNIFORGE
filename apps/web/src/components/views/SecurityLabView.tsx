import React, { useCallback, useEffect, useState } from 'react'
import {
  Activity,
  AlertTriangle,
  CheckCircle2,
  Download,
  Globe,
  Lock,
  Network,
  Play,
  RefreshCw,
  Send,
  Shield,
  ShieldAlert,
  ShieldCheck,
  Wifi
} from 'lucide-react'
import { useApp } from '../../context/AppContext'
import { DesktopBridge } from '../../services/desktopBridge'

interface SecFinding {
  id: string
  severity: 'CRITICAL' | 'HIGH' | 'MEDIUM' | 'LOW' | 'INFO'
  title: string
  component: string
  evidence: string
  remediation: string
}

interface NetworkInterface {
  name: string
  is_vpn: boolean
  is_up: boolean
  mtu: number | null
  primary_ip: string | null
  ipv4: Array<{ ip: string; netmask?: string | null }>
  ipv6: string[]
}

export const SecurityLabView: React.FC = () => {
  const { currentProject, sendMessage, setActiveNav } = useApp()
  const [activeTab, setActiveTab] = useState<'sast' | 'vpn' | 'netscan' | 'http'>('sast')
  const [aiSecTarget, setAiSecTarget] = useState('')
  const [aiSecObjective, setAiSecObjective] = useState('')

  const launchAutonomousSecurityEnum = () => {
    const tgt = aiSecTarget.trim()
    if (!tgt) return
    const obj =
      aiSecObjective.trim() ||
      'Perform multi-method enumeration (curl probes, DNS records, HTTP security headers, endpoints, open ports, tech stack) and identify vulnerabilities or misconfigurations.'
    const prompt = `AUTONOMOUS SECURITY ENUMERATION TASK\nTarget: ${tgt}\nObjective / Question: ${obj}\n\nINSTRUCTIONS:\n- Execute multiple enumeration methods iteratively (curl -sIL, curl -s, DNS lookup, robots.txt, sitemap.xml, security.txt, nmap/gobuster/nuclei via terminal).\n- Inspect each output and follow up with deeper probes to answer the user's question thoroughly with verified evidence.`
    setActiveNav('workspace')
    void sendMessage(prompt)
  }

  // SAST Workspace Scan State
  const [scanningSast, setScanningSast] = useState(false)
  const [sastResult, setSastResult] = useState<{
    target: string
    files_scanned: number
    findings_count: number
    severity_counts: Record<string, number>
    findings: SecFinding[]
  } | null>(null)

  // VPN & Interfaces State
  const [loadingVpn, setLoadingVpn] = useState(false)
  const [vpnState, setVpnState] = useState<{
    vpn_connected: boolean
    vpn_interfaces: NetworkInterface[]
    all_interfaces: NetworkInterface[]
    public_egress_ip: string | null
    net_tools: Record<string, boolean>
  } | null>(null)
  const [selectedBindIp, setSelectedBindIp] = useState<string>('')

  // Network Port/HTTP/TLS Scanner State (Zero Sudo)
  const [scanTarget, setScanTarget] = useState('127.0.0.1')
  const [scanPorts, setScanPorts] = useState('22,80,443,3000,5000,8000,8080,8443,8484')
  const [scanningNet, setScanningNet] = useState(false)
  const [netScanResult, setNetScanResult] = useState<Record<string, any> | null>(null)

  // VPN-Bound HTTP Request State
  const [httpUrl, setHttpUrl] = useState('https://api.ipify.org?format=json')
  const [httpMethod, setHttpMethod] = useState<'GET' | 'POST' | 'HEAD'>('GET')
  const [runningHttp, setRunningHttp] = useState(false)
  const [httpResult, setHttpResult] = useState<Record<string, any> | null>(null)

  const refreshVpnStatus = useCallback(async () => {
    setLoadingVpn(true)
    try {
      const res = await DesktopBridge.sidecarFetch('/api/network/vpn')
      if (res.ok) {
        const data = await res.json()
        setVpnState(data)
        const firstActiveVpnIp = data.vpn_interfaces?.find((v: NetworkInterface) => v.is_up && v.primary_ip)?.primary_ip
        if (firstActiveVpnIp && !selectedBindIp) {
          setSelectedBindIp(firstActiveVpnIp)
        }
      }
    } finally {
      setLoadingVpn(false)
    }
  }, [selectedBindIp])

  const runSastScan = useCallback(async () => {
    setScanningSast(true)
    try {
      const res = await DesktopBridge.sidecarFetch('/api/security/scan', {
        method: 'POST',
        body: JSON.stringify({ target: '.' })
      })
      if (res.ok) {
        setSastResult(await res.json())
      }
    } finally {
      setScanningSast(false)
    }
  }, [])

  useEffect(() => {
    void refreshVpnStatus()
    void runSastScan()
  }, [refreshVpnStatus, runSastScan])

  const runNetworkScan = async (e: React.FormEvent) => {
    e.preventDefault()
    if (!scanTarget.trim() || scanningNet) return
    setScanningNet(true)
    try {
      const res = await DesktopBridge.sidecarFetch('/api/network/scan', {
        method: 'POST',
        body: JSON.stringify({
          target: scanTarget.trim(),
          ports: scanPorts.trim(),
          bind_ip: selectedBindIp.trim() || null,
          do_http_audit: true,
          do_tls_check: true
        })
      })
      setNetScanResult(await res.json())
    } finally {
      setScanningNet(false)
    }
  }

  const runVpnHttp = async (e: React.FormEvent) => {
    e.preventDefault()
    if (!httpUrl.trim() || runningHttp) return
    setRunningHttp(true)
    try {
      const res = await DesktopBridge.sidecarFetch('/api/network/http', {
        method: 'POST',
        body: JSON.stringify({
          url: httpUrl.trim(),
          method: httpMethod,
          bind_ip: selectedBindIp.trim() || null
        })
      })
      setHttpResult(await res.json())
    } finally {
      setRunningHttp(false)
    }
  }

  const exportReport = () => {
    const payload = {
      generated_at: new Date().toISOString(),
      workspace: currentProject.rootPath,
      sast: sastResult,
      vpn: vpnState,
      last_network_scan: netScanResult
    }
    const blob = new Blob([JSON.stringify(payload, null, 2)], { type: 'application/json' })
    const url = URL.createObjectURL(blob)
    const a = document.createElement('a')
    a.href = url
    a.download = `omniforge-cybersec-report.json`
    a.click()
    URL.revokeObjectURL(url)
  }

  const severityBadge = (sev: string) => {
    if (sev === 'CRITICAL' || sev === 'HIGH') return 'bg-rose-500/20 text-rose-300 border-rose-500/40'
    if (sev === 'MEDIUM') return 'bg-amber-500/20 text-amber-300 border-amber-500/40'
    return 'bg-cyan-500/15 text-cyan-300 border-cyan-500/30'
  }

  return (
    <div className="flex-1 overflow-y-auto p-6 bg-canvas space-y-6">
      <div className="max-w-7xl mx-auto space-y-6">
        {/* Top Banner */}
        <div className="rounded-2xl border border-border-default bg-surface/80 p-5 shadow-panel flex flex-col lg:flex-row lg:items-center justify-between gap-4">
          <div className="flex items-center gap-3.5">
            <div className="w-11 h-11 rounded-xl bg-accent-cyan/15 border border-accent-cyan/30 flex items-center justify-center">
              <Shield className="w-5 h-5 text-accent-cyan" />
            </div>
            <div>
              <div className="flex flex-wrap items-center gap-2">
                <h1 className="text-lg font-bold text-text-primary">
                  CyberSecurity & VPN Tunnel Operations
                </h1>
                <span className="text-[11px] font-mono px-2 py-0.5 rounded bg-accent-emerald/15 text-accent-emerald border border-accent-emerald/30">
                  Unprivileged / Zero-Sudo Engine
                </span>
                {vpnState?.vpn_connected && (
                  <span className="text-[11px] font-mono px-2 py-0.5 rounded bg-accent-indigo/20 text-accent-indigo border border-accent-indigo/40">
                    VPN Tunnel Active
                  </span>
                )}
              </div>
              <p className="text-xs text-text-secondary mt-1">
                Real SAST & secret detection, browser-extension manifest audit, unprivileged TCP/TLS/HTTP scanning, and source-IP binding over allocated VPN tunnel IPs.
              </p>
            </div>
          </div>

          <div className="flex items-center gap-2">
            <button
              onClick={exportReport}
              className="px-3 py-1.5 rounded-lg bg-elevated hover:bg-hover border border-border-default text-xs text-text-primary flex items-center gap-1.5"
            >
              <Download className="w-3.5 h-3.5 text-accent-cyan" />
              Export JSON Report
            </button>
          </div>
        </div>

        {/* Autonomous AI Security Enumeration Launcher */}
        <div className="rounded-2xl border border-cyan-800/50 bg-[#0b121e] p-4 space-y-3">
          <div className="flex items-center justify-between">
            <div className="flex items-center gap-2 text-xs font-mono text-cyan-300 font-semibold">
              <ShieldAlert className="w-4 h-4 text-cyan-400" />
              <span>AUTONOMOUS AI SECURITY ENUMERATION AGENT (MULTI-METHOD CURL / DNS / NMAP / BUG BOUNTY)</span>
            </div>
          </div>
          <div className="grid grid-cols-1 md:grid-cols-3 gap-3">
            <input
              type="text"
              value={aiSecTarget}
              onChange={e => setAiSecTarget(e.target.value)}
              placeholder="Target IP / Domain / URL (e.g. 192.168.1.1 or https://target.com)"
              className="p-2 rounded-lg bg-zinc-950 border border-zinc-800 text-zinc-200 font-mono text-xs outline-none focus:border-cyan-500"
            />
            <input
              type="text"
              value={aiSecObjective}
              onChange={e => setAiSecObjective(e.target.value)}
              placeholder="Security question / objective (e.g. Find open ports, headers, endpoints, vulns)"
              className="p-2 rounded-lg bg-zinc-950 border border-zinc-800 text-zinc-200 font-mono text-xs outline-none focus:border-cyan-500"
            />
            <button
              onClick={launchAutonomousSecurityEnum}
              disabled={!aiSecTarget.trim()}
              className="px-4 py-2 rounded-lg bg-cyan-500 hover:bg-cyan-400 text-black font-semibold text-xs flex items-center justify-center gap-1.5 disabled:opacity-40"
            >
              <Play className="w-3.5 h-3.5" />
              <span>Launch Autonomous Enumeration</span>
            </button>
          </div>
        </div>

        {/* Navigation Tabs + Allocated VPN Bind Bar */}
        <div className="flex flex-col md:flex-row md:items-center justify-between gap-3 border-b border-border-subtle pb-2">
          <div className="flex items-center gap-1.5 overflow-x-auto">
            {[
              { id: 'sast', label: 'SAST & Secret Audit', icon: <ShieldAlert className="w-3.5 h-3.5" /> },
              { id: 'vpn', label: 'VPN Interfaces & IPs', icon: <Wifi className="w-3.5 h-3.5" /> },
              { id: 'netscan', label: 'TCP / TLS / HTTP Scanner', icon: <Network className="w-3.5 h-3.5" /> },
              { id: 'http', label: 'VPN-Bound HTTP Client', icon: <Globe className="w-3.5 h-3.5" /> }
            ].map(tab => (
              <button
                key={tab.id}
                onClick={() => setActiveTab(tab.id as any)}
                className={`flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-xs font-medium transition-colors shrink-0 ${
                  activeTab === tab.id
                    ? 'bg-accent-cyan/15 text-accent-cyan border border-accent-cyan/30'
                    : 'text-text-secondary hover:text-text-primary hover:bg-surface'
                }`}
              >
                {tab.icon}
                {tab.label}
              </button>
            ))}
          </div>

          <div className="flex items-center gap-2 text-xs">
            <span className="text-text-muted font-mono">Source Bind IP:</span>
            <select
              value={selectedBindIp}
              onChange={e => setSelectedBindIp(e.target.value)}
              className="bg-elevated border border-border-default rounded-lg px-2.5 py-1 text-xs font-mono text-text-primary focus:outline-none"
            >
              <option value="">Default OS Route</option>
              {(vpnState?.all_interfaces || []).map(iface =>
                iface.primary_ip ? (
                  <option key={`${iface.name}-${iface.primary_ip}`} value={iface.primary_ip}>
                    {iface.is_vpn ? '[VPN] ' : ''}
                    {iface.name}: {iface.primary_ip}
                  </option>
                ) : null
              )}
            </select>
          </div>
        </div>

        {/* TAB 1: WORKSPACE SAST & EXTENSION AUDIT */}
        {activeTab === 'sast' && (
          <div className="space-y-4 animate-view-enter">
            <div className="flex flex-wrap items-center justify-between gap-3 rounded-xl border border-border-default bg-surface/80 p-4">
              <div className="text-xs text-text-secondary space-y-0.5">
                <div className="font-semibold text-text-primary">
                  Target: <span className="font-mono text-accent-cyan">{currentProject.rootPath}</span>
                </div>
                {sastResult && (
                  <div className="font-mono text-[11px]">
                    Scanned {sastResult.files_scanned} source/config files • {sastResult.findings_count} findings
                  </div>
                )}
              </div>

              <button
                onClick={() => void runSastScan()}
                disabled={scanningSast}
                className="px-4 py-2 rounded-lg bg-accent-cyan/20 hover:bg-accent-cyan/30 border border-accent-cyan/40 text-accent-cyan text-xs font-semibold flex items-center gap-2 disabled:opacity-50"
              >
                <RefreshCw className={`w-3.5 h-3.5 ${scanningSast ? 'animate-spin' : ''}`} />
                {scanningSast ? 'Scanning Workspace...' : 'Run SAST & Secrets Scan'}
              </button>
            </div>

            {sastResult && sastResult.findings.length === 0 && (
              <div className="rounded-xl border border-accent-emerald/30 bg-accent-emerald/10 p-6 flex items-center gap-3 text-xs text-accent-emerald">
                <ShieldCheck className="w-5 h-5 shrink-0" />
                <span>Zero hardcoded secrets, critical injection sinks, or risky permissions detected across {sastResult.files_scanned} files.</span>
              </div>
            )}

            <div className="space-y-2.5">
              {(sastResult?.findings || []).map(f => (
                <div
                  key={f.id}
                  className="rounded-xl border border-border-default bg-surface/80 p-4 space-y-2 card-interactive"
                >
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <div className="flex items-center gap-2">
                      <span className={`text-[10px] font-mono px-2 py-0.5 rounded border ${severityBadge(f.severity)}`}>
                        {f.severity}
                      </span>
                      <span className="text-xs font-semibold text-text-primary">{f.title}</span>
                    </div>
                    <span className="text-[11px] font-mono text-accent-cyan">{f.component}</span>
                  </div>
                  <pre className="text-[11px] font-mono bg-elevated/80 border border-border-subtle rounded-lg p-2.5 text-text-secondary overflow-x-auto">
                    {f.evidence}
                  </pre>
                  <div className="text-[11px] text-text-muted">
                    <strong className="text-text-secondary">Remediation:</strong> {f.remediation}
                  </div>
                </div>
              ))}
            </div>
          </div>
        )}

        {/* TAB 2: VPN INTERFACES & ALLOCATED IPS */}
        {activeTab === 'vpn' && (
          <div className="space-y-4 animate-view-enter">
            <div className="rounded-xl border border-border-default bg-surface/80 p-4 flex flex-wrap items-center justify-between gap-3">
              <div className="space-y-1 text-xs">
                <div className="font-semibold text-text-primary flex items-center gap-2">
                  Live Network Adapters & VPN Tunnels
                  {vpnState?.public_egress_ip && (
                    <span className="font-mono text-[11px] px-2 py-0.5 rounded bg-elevated border border-border-subtle text-accent-emerald">
                      Public Egress IP: {vpnState.public_egress_ip}
                    </span>
                  )}
                </div>
                <div className="text-[11px] text-text-muted">
                  Click any allocated interface IP to bind outbound scanner & HTTP client traffic directly through that VPN tunnel.
                </div>
              </div>
              <button
                onClick={() => void refreshVpnStatus()}
                disabled={loadingVpn}
                className="px-3 py-1.5 rounded-lg bg-elevated hover:bg-hover border border-border-default text-xs text-text-primary flex items-center gap-1.5"
              >
                <RefreshCw className={`w-3.5 h-3.5 ${loadingVpn ? 'animate-spin text-accent-cyan' : ''}`} />
                Refresh Interfaces
              </button>
            </div>

            <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
              {(vpnState?.all_interfaces || []).map(iface => {
                const isSelected = iface.primary_ip && selectedBindIp === iface.primary_ip
                return (
                  <div
                    key={iface.name}
                    onClick={() => iface.primary_ip && setSelectedBindIp(iface.primary_ip)}
                    className={`p-4 rounded-xl border cursor-pointer transition-all space-y-2 card-interactive ${
                      isSelected
                        ? 'bg-accent-cyan/10 border-accent-cyan/50 shadow-glow-cyan'
                        : iface.is_vpn
                        ? 'bg-accent-indigo/10 border-accent-indigo/30'
                        : 'bg-surface/80 border-border-default'
                    }`}
                  >
                    <div className="flex items-center justify-between">
                      <span className="text-xs font-bold font-mono text-text-primary">{iface.name}</span>
                      <div className="flex items-center gap-1.5">
                        {iface.is_vpn && (
                          <span className="text-[10px] font-mono px-1.5 py-0.5 rounded bg-accent-indigo/25 text-accent-indigo">
                            VPN TUNNEL
                          </span>
                        )}
                        <span
                          className={`text-[10px] font-mono px-1.5 py-0.5 rounded ${
                            iface.is_up ? 'bg-accent-emerald/20 text-accent-emerald' : 'bg-elevated text-text-muted'
                          }`}
                        >
                          {iface.is_up ? 'UP' : 'DOWN'}
                        </span>
                      </div>
                    </div>

                    <div className="text-sm font-mono text-accent-cyan">
                      {iface.primary_ip || 'No IPv4 assigned'}
                    </div>
                    {iface.mtu && (
                      <div className="text-[10px] font-mono text-text-muted">MTU: {iface.mtu}</div>
                    )}
                  </div>
                )
              })}
            </div>

            {vpnState?.net_tools && (
              <div className="rounded-xl border border-border-default bg-surface/80 p-4 space-y-2">
                <div className="text-xs font-semibold text-text-primary">Detected Host VPN & Network CLIs</div>
                <div className="flex flex-wrap gap-2">
                  {Object.entries(vpnState.net_tools).map(([k, ok]) => (
                    <span
                      key={k}
                      className={`text-[11px] font-mono px-2.5 py-1 rounded border ${
                        ok
                          ? 'bg-accent-emerald/10 border-accent-emerald/30 text-accent-emerald'
                          : 'bg-elevated border-border-subtle text-text-muted'
                      }`}
                    >
                      {k}: {ok ? 'installed' : 'not found'}
                    </span>
                  ))}
                </div>
              </div>
            )}
          </div>
        )}

        {/* TAB 3: UNPRIVILEGED PORT / TLS / HTTP SCANNER */}
        {activeTab === 'netscan' && (
          <div className="space-y-4 animate-view-enter">
            <form onSubmit={runNetworkScan} className="rounded-xl border border-border-default bg-surface/80 p-5 space-y-4">
              <div className="grid grid-cols-1 md:grid-cols-3 gap-3">
                <div>
                  <label className="block text-[11px] text-text-muted mb-1 font-mono">Target Host / IP / URL</label>
                  <input
                    value={scanTarget}
                    onChange={e => setScanTarget(e.target.value)}
                    placeholder="127.0.0.1 or scanme.example.com"
                    className="w-full px-3 py-2 rounded-lg bg-elevated border border-border-default text-xs font-mono text-text-primary focus:border-accent-cyan focus:outline-none"
                  />
                </div>
                <div>
                  <label className="block text-[11px] text-text-muted mb-1 font-mono">Ports (CSV or range, no sudo)</label>
                  <input
                    value={scanPorts}
                    onChange={e => setScanPorts(e.target.value)}
                    placeholder="22,80,443,8080"
                    className="w-full px-3 py-2 rounded-lg bg-elevated border border-border-default text-xs font-mono text-text-primary focus:border-accent-cyan focus:outline-none"
                  />
                </div>
                <div className="flex items-end">
                  <button
                    type="submit"
                    disabled={scanningNet}
                    className="w-full px-4 py-2 rounded-lg bg-accent-cyan/20 hover:bg-accent-cyan/30 border border-accent-cyan/40 text-accent-cyan text-xs font-semibold flex items-center justify-center gap-2 disabled:opacity-50"
                  >
                    <Play className="w-3.5 h-3.5" />
                    {scanningNet ? 'Scanning...' : `Scan Target ${selectedBindIp ? `(via ${selectedBindIp})` : ''}`}
                  </button>
                </div>
              </div>
            </form>

            {netScanResult && (
              <div className="rounded-xl border border-border-default bg-surface/80 p-5 space-y-4">
                <div className="flex flex-wrap items-center justify-between gap-2 text-xs">
                  <div className="font-mono text-text-primary">
                    Host: <span className="text-accent-cyan">{netScanResult.host}</span> ({netScanResult.resolved_ip})
                    {netScanResult.bind_ip && (
                      <span className="ml-2 text-accent-indigo">• Bound IP: {netScanResult.bind_ip}</span>
                    )}
                  </div>
                  <span className="text-[11px] font-mono text-text-muted">
                    {netScanResult.open_ports?.length || 0} open of {netScanResult.ports_scanned} ports (unprivileged)
                  </span>
                </div>

                {netScanResult.error && (
                  <div className="text-xs text-rose-300 bg-rose-950/30 border border-rose-500/30 rounded-lg p-3">
                    {netScanResult.error}
                  </div>
                )}

                <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-2.5">
                  {(netScanResult.open_ports || []).map((p: any) => (
                    <div key={p.port} className="p-3 rounded-lg bg-elevated/65 border border-accent-emerald/30 space-y-1">
                      <div className="flex items-center justify-between text-xs font-mono">
                        <span className="text-accent-emerald font-bold">Port {p.port} OPEN</span>
                        <CheckCircle2 className="w-3.5 h-3.5 text-accent-emerald" />
                      </div>
                      {p.banner && <div className="text-[11px] font-mono text-text-muted truncate">{p.banner}</div>}
                    </div>
                  ))}
                </div>

                {netScanResult.http_audit && (
                  <pre className="text-[11px] font-mono bg-elevated/80 border border-border-subtle rounded-lg p-3 text-text-secondary overflow-x-auto">
                    {JSON.stringify({ http_audit: netScanResult.http_audit, tls: netScanResult.tls }, null, 2)}
                  </pre>
                )}
              </div>
            )}
          </div>
        )}

        {/* TAB 4: VPN-BOUND HTTP REQUEST CLIENT */}
        {activeTab === 'http' && (
          <div className="space-y-4 animate-view-enter">
            <form onSubmit={runVpnHttp} className="rounded-xl border border-border-default bg-surface/80 p-5 flex flex-col md:flex-row gap-3">
              <select
                value={httpMethod}
                onChange={e => setHttpMethod(e.target.value as any)}
                className="px-3 py-2 rounded-lg bg-elevated border border-border-default text-xs font-mono text-text-primary"
              >
                <option value="GET">GET</option>
                <option value="POST">POST</option>
                <option value="HEAD">HEAD</option>
              </select>
              <input
                value={httpUrl}
                onChange={e => setHttpUrl(e.target.value)}
                placeholder="https://..."
                className="flex-1 px-3 py-2 rounded-lg bg-elevated border border-border-default text-xs font-mono text-text-primary focus:border-accent-cyan focus:outline-none"
              />
              <button
                type="submit"
                disabled={runningHttp}
                className="px-4 py-2 rounded-lg bg-accent-cyan/20 hover:bg-accent-cyan/30 border border-accent-cyan/40 text-accent-cyan text-xs font-semibold flex items-center gap-2 disabled:opacity-50"
              >
                <Send className="w-3.5 h-3.5" />
                {runningHttp ? 'Sending...' : `Execute ${selectedBindIp ? `via ${selectedBindIp}` : 'Request'}`}
              </button>
            </form>

            {httpResult && (
              <pre className="rounded-xl border border-border-default bg-surface/80 p-4 text-xs font-mono text-text-secondary overflow-x-auto max-h-96">
                {JSON.stringify(httpResult, null, 2)}
              </pre>
            )}
          </div>
        )}
      </div>
    </div>
  )
}
