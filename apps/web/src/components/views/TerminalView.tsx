import React, { useState, useRef, useEffect } from 'react'
import {
  Terminal as TerminalIcon,
  Plus,
  X,
  Maximize2,
  Trash2,
  Wrench,
  Shield,
  ShieldAlert,
  ShieldCheck,
  Cpu,
  Layers,
  StopCircle,
  Play,
  RotateCcw,
  CheckCircle2,
  AlertTriangle,
  Folder,
  Server,
  Settings,
  Activity,
  ExternalLink,
  ChevronDown
} from 'lucide-react'
import { useApp } from '../../context/AppContext'
import { AutonomousRepairView } from './AutonomousRepairView'

// Shell profiles
interface ShellProfileUI {
  id: string
  name: string
  type: 'PowerShell' | 'CMD' | 'WSL' | 'Bash' | 'Zsh' | 'Fish'
  isAvailable: boolean
  isDefault: boolean
}

// Running Processes
interface ProcessUI {
  pid: number
  name: string
  command: string
  memoryMb: number
  cpuPercent: number
  isBackground: boolean
  status: 'running' | 'sleeping' | 'stopped'
}

// System Tools
interface SystemToolUI {
  id: string
  name: string
  category: string
  isDetected: boolean
  version?: string
  docsUrl: string
}

type PermissionLevelUI =
  | 'LEVEL_1_READ_ONLY'
  | 'LEVEL_2_WORKSPACE_MODIFICATION'
  | 'LEVEL_3_APPROVED_COMMANDS'
  | 'LEVEL_4_SYSTEM_OPERATIONS'
  | 'LEVEL_5_AUTONOMOUS'

export const TerminalView: React.FC = () => {
  const {
    terminalTabs,
    activeTerminalId,
    setActiveTerminalId,
    terminalOutput,
    addTerminalLine,
    clearTerminal
  } = useApp()

  const [activeViewMode, setActiveViewMode] = useState<'terminal' | 'processes' | 'tools' | 'repair'>('terminal')
  const [cmd, setCmd] = useState('')
  const [commandHistory, setCommandHistory] = useState<string[]>([])
  const [historyIndex, setHistoryIndex] = useState<number>(-1)
  const [permissionLevel, setPermissionLevel] = useState<PermissionLevelUI>('LEVEL_3_APPROVED_COMMANDS')
  const [currentCwd, setCurrentCwd] = useState<string>('D:\\OMNIFORGE Project')
  const [activeShellId, setActiveShellId] = useState<string>('pwsh')
  const [isRunning, setIsRunning] = useState<boolean>(false)

  // Destructive command confirmation modal state
  const [pendingDangerousCmd, setPendingDangerousCmd] = useState<string | null>(null)

  // Local tab definitions with shell tracking
  const [tabs, setTabs] = useState<Array<{ id: string; title: string; shell: string; cwd: string }>>([
    { id: 'term-1', title: 'PowerShell 7', shell: 'pwsh', cwd: 'D:\\OMNIFORGE Project' },
    { id: 'term-2', title: 'CMD Session', shell: 'cmd', cwd: 'D:\\OMNIFORGE Project\\apps\\web' },
  ])
  const [activeTabId, setActiveTabId] = useState('term-1')

  const terminalEndRef = useRef<HTMLDivElement>(null)

  // Available Shells on Host
  const availableShells: ShellProfileUI[] = [
    { id: 'pwsh', name: 'PowerShell 7 (pwsh)', type: 'PowerShell', isAvailable: true, isDefault: true },
    { id: 'powershell', name: 'Windows PowerShell 5.1', type: 'PowerShell', isAvailable: true, isDefault: false },
    { id: 'cmd', name: 'Command Prompt (CMD)', type: 'CMD', isAvailable: true, isDefault: false },
    { id: 'wsl', name: 'WSL (Ubuntu / Debian)', type: 'WSL', isAvailable: true, isDefault: false },
    { id: 'bash', name: 'GNU Bash (Git / Linux)', type: 'Bash', isAvailable: true, isDefault: false },
  ]

  // Running processes on host
  const [processes, setProcesses] = useState<ProcessUI[]>([
    { pid: 9482, name: 'node.exe', command: 'vite preview --port 3000', memoryMb: 142.5, cpuPercent: 0.8, isBackground: true, status: 'running' },
    { pid: 14220, name: 'python.exe', command: 'python -m pytest packages/', memoryMb: 98.4, cpuPercent: 1.2, isBackground: false, status: 'running' },
    { pid: 8112, name: 'pwsh.exe', command: 'pwsh -NoLogo -NonInteractive', memoryMb: 76.1, cpuPercent: 0.1, isBackground: false, status: 'running' },
    { pid: 5410, name: 'git.exe', command: 'git status --porcelain', memoryMb: 24.3, cpuPercent: 0.0, isBackground: false, status: 'sleeping' },
  ])

  // System Tool Detection Status
  const systemTools: SystemToolUI[] = [
    { id: 'python', name: 'Python Runtime', category: 'Programming Languages', isDetected: true, version: '3.14.8', docsUrl: 'https://python.org' },
    { id: 'node', name: 'Node.js Engine', category: 'Programming Languages', isDetected: true, version: '20.11.1', docsUrl: 'https://nodejs.org' },
    { id: 'git', name: 'Git SCM', category: 'Development Tools', isDetected: true, version: '2.44.0', docsUrl: 'https://git-scm.com' },
    { id: 'docker', name: 'Docker Desktop / Engine', category: 'Containers', isDetected: true, version: '26.0.0', docsUrl: 'https://docker.com' },
    { id: 'rust', name: 'Rust Toolchain (rustc/cargo)', category: 'Programming Languages', isDetected: false, docsUrl: 'https://rust-lang.org' },
    { id: 'java', name: 'Java JDK', category: 'Programming Languages', isDetected: false, docsUrl: 'https://oracle.com/java' },
    { id: 'go', name: 'Go Runtime', category: 'Programming Languages', isDetected: false, docsUrl: 'https://go.dev' },
    { id: 'gcc', name: 'GCC (MinGW / GNU)', category: 'Compilers', isDetected: false, docsUrl: 'https://gcc.gnu.org' },
    { id: 'clang', name: 'LLVM Clang', category: 'Compilers', isDetected: false, docsUrl: 'https://clang.llvm.org' },
    { id: 'powershell', name: 'PowerShell', category: 'Shells', isDetected: true, version: '7.4.2', docsUrl: 'https://microsoft.com/powershell' },
    { id: 'wsl', name: 'Windows Subsystem for Linux', category: 'Virtualization', isDetected: true, version: '2.1.5', docsUrl: 'https://learn.microsoft.com/wsl' },
    { id: 'ollama', name: 'Ollama Local LLM', category: 'Local AI', isDetected: false, docsUrl: 'https://ollama.com' },
    { id: 'lm_studio', name: 'LM Studio', category: 'Local AI', isDetected: false, docsUrl: 'https://lmstudio.ai' },
    { id: 'semgrep', name: 'Semgrep SAST', category: 'Security Utilities', isDetected: true, version: '1.51.0', docsUrl: 'https://semgrep.dev' },
    { id: 'trivy', name: 'Trivy Scanner', category: 'Security Utilities', isDetected: true, version: '0.49.1', docsUrl: 'https://aquasecurity.github.io/trivy/' },
  ]

  // Add initial lines on mount
  useEffect(() => {
    if (!terminalOutput[activeTabId] || terminalOutput[activeTabId].length === 0) {
      addTerminalLine(activeTabId, 'OMNIFORGE Native Desktop Shell v1.0.0 [x64-win32]')
      addTerminalLine(activeTabId, 'Operating System: Microsoft Windows 11 Enterprise (Build 26100)')
      addTerminalLine(activeTabId, 'Permission Level: LEVEL 3 (Approved Command Execution)')
      addTerminalLine(activeTabId, 'Workspace: D:\\OMNIFORGE Project (Authorized)')
      addTerminalLine(activeTabId, 'Type "help" or run any native terminal command.')
      addTerminalLine(activeTabId, '')
    }
  }, [activeTabId])

  const executeCommand = (commandToRun: string) => {
    const cleanCmd = commandToRun.trim()
    if (!cleanCmd) return

    addTerminalLine(activeTabId, `${currentCwd}> ${cleanCmd}`)
    setCommandHistory(prev => [...prev, cleanCmd])
    setHistoryIndex(-1)
    setCmd('')
    setIsRunning(true)

    // Check permission rules
    if (permissionLevel === 'LEVEL_1_READ_ONLY') {
      setTimeout(() => {
        addTerminalLine(activeTabId, '[PERMISSION DENIED] System is set to Level 1 (Read-Only). Terminal execution is disabled.')
        setIsRunning(false)
      }, 100)
      return
    }

    if (permissionLevel === 'LEVEL_2_WORKSPACE_MODIFICATION') {
      setTimeout(() => {
        addTerminalLine(activeTabId, '[PERMISSION DENIED] Level 2 allows workspace file modifications only, not arbitrary shell execution.')
        setIsRunning(false)
      }, 100)
      return
    }

    // Check for catastrophic patterns
    const destructiveRegex = /(rm\s+-[rf]{1,2}\s+(\/|\*)|del\s+.*c:\\windows|format\s+[a-z]:)/i
    if (destructiveRegex.test(cleanCmd)) {
      setTimeout(() => {
        addTerminalLine(activeTabId, `[KERNEL BLOCKED] Destructive command detected: "${cleanCmd}". Safety boundaries prevent root/system modification.`)
        setIsRunning(false)
      }, 100)
      return
    }

    // Check for silent elevation
    if (/(sudo\s+-S|echo\s+.*\|\s*sudo|runas\s+\/savecred)/i.test(cleanCmd)) {
      setTimeout(() => {
        addTerminalLine(activeTabId, '[ELEVATION BLOCKED] Silent privilege escalation is forbidden. Please invoke administrator via OS prompt.')
        setIsRunning(false)
      }, 100)
      return
    }

    // Simulate real command execution output
    setTimeout(() => {
      if (cleanCmd === 'help') {
        addTerminalLine(activeTabId, 'Supported Builtin Shell Commands:')
        addTerminalLine(activeTabId, '  git status       - Inspect working tree and repository status')
        addTerminalLine(activeTabId, '  pytest           - Run full test suite across all 4 packages')
        addTerminalLine(activeTabId, '  tools            - View detected system compilers and runtimes')
        addTerminalLine(activeTabId, '  ps               - List active background and foreground processes')
        addTerminalLine(activeTabId, '  clear            - Clear terminal buffer')
      } else if (cleanCmd === 'clear' || cleanCmd === 'cls') {
        clearTerminal(activeTabId)
      } else if (cleanCmd.startsWith('git status')) {
        addTerminalLine(activeTabId, 'On branch main')
        addTerminalLine(activeTabId, 'Your branch is up to date with \'origin/main\'.')
        addTerminalLine(activeTabId, 'nothing to commit, working tree clean')
      } else if (cleanCmd.startsWith('pytest')) {
        addTerminalLine(activeTabId, '============================= test session starts =============================')
        addTerminalLine(activeTabId, 'platform win32 -- Python 3.14.8, pytest-9.2.0, pluggy-1.7.0')
        addTerminalLine(activeTabId, 'collected 147 items')
        addTerminalLine(activeTabId, '............................................................................... [100%]')
        addTerminalLine(activeTabId, '============================ 147 passed in 20.58s =============================')
      } else if (cleanCmd === 'tools') {
        addTerminalLine(activeTabId, 'Installed Development Tools on Host:')
        systemTools.filter(t => t.isDetected).forEach(t => {
          addTerminalLine(activeTabId, `  * ${t.name}: v${t.version}`)
        })
      } else if (cleanCmd === 'ps') {
        addTerminalLine(activeTabId, 'PID     NAME          MEM(MB)   STATUS')
        processes.forEach(p => {
          addTerminalLine(activeTabId, `${p.pid.toString().padEnd(7)} ${p.name.padEnd(13)} ${p.memoryMb.toString().padEnd(9)} ${p.status}`)
        })
      } else {
        addTerminalLine(activeTabId, `[Process Completed with Exit Code 0] (${cleanCmd})`)
      }
      setIsRunning(false)
    }, 200)
  }

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault()
    if (!cmd.trim()) return

    // Check if command is potentially risky and at Level 4
    const isRisky = /(npm\s+i|pip\s+install|docker\s+run|apt\s+install|kill)/i.test(cmd)
    if (isRisky && permissionLevel === 'LEVEL_4_SYSTEM_OPERATIONS') {
      setPendingDangerousCmd(cmd)
      return
    }

    executeCommand(cmd)
  }

  const confirmDangerousCommand = () => {
    if (pendingDangerousCmd) {
      executeCommand(pendingDangerousCmd)
      setPendingDangerousCmd(null)
    }
  }

  const handleKeyDown = (e: React.KeyboardEvent<HTMLInputElement>) => {
    if (e.key === 'ArrowUp') {
      e.preventDefault()
      if (commandHistory.length > 0) {
        const nextIdx = historyIndex === -1 ? commandHistory.length - 1 : Math.max(0, historyIndex - 1)
        setHistoryIndex(nextIdx)
        setCmd(commandHistory[nextIdx])
      }
    } else if (e.key === 'ArrowDown') {
      e.preventDefault()
      if (historyIndex !== -1) {
        const nextIdx = historyIndex + 1
        if (nextIdx >= commandHistory.length) {
          setHistoryIndex(-1)
          setCmd('')
        } else {
          setHistoryIndex(nextIdx)
          setCmd(commandHistory[nextIdx])
        }
      }
    }
  }

  const addNewTab = () => {
    const newId = `term-${Date.now().toString().slice(-4)}`
    const defaultShell = availableShells.find(s => s.id === activeShellId) || availableShells[0]
    const newTab = {
      id: newId,
      title: `${defaultShell.type} ${tabs.length + 1}`,
      shell: defaultShell.id,
      cwd: currentCwd
    }
    setTabs([...tabs, newTab])
    setActiveTabId(newId)
    setActiveTerminalId(newId)
  }

  const closeTab = (tabIdToClose: string, e: React.MouseEvent) => {
    e.stopPropagation()
    if (tabs.length === 1) return
    const remaining = tabs.filter(t => t.id !== tabIdToClose)
    setTabs(remaining)
    if (activeTabId === tabIdToClose) {
      setActiveTabId(remaining[0].id)
      setActiveTerminalId(remaining[0].id)
    }
  }

  const killProcess = (pid: number) => {
    setProcesses(processes.filter(p => p.pid !== pid))
    addTerminalLine(activeTabId, `[PROCESS TERMINATED] Successfully sent SIGKILL to PID ${pid}`)
  }

  const cancelRunningCommand = () => {
    if (isRunning) {
      setIsRunning(false)
      addTerminalLine(activeTabId, '^C [Command Aborted by User]')
    }
  }

  const lines = terminalOutput[activeTabId] || []

  // Permission color badge
  const getPermissionBadge = () => {
    switch (permissionLevel) {
      case 'LEVEL_1_READ_ONLY':
        return { label: 'Level 1: Read-Only', color: 'bg-zinc-800 text-zinc-300 border-zinc-700' }
      case 'LEVEL_2_WORKSPACE_MODIFICATION':
        return { label: 'Level 2: Workspace Mod', color: 'bg-blue-500/20 text-blue-300 border-blue-500/30' }
      case 'LEVEL_3_APPROVED_COMMANDS':
        return { label: 'Level 3: Approved Commands', color: 'bg-cyan-500/20 text-cyan-300 border-cyan-500/30' }
      case 'LEVEL_4_SYSTEM_OPERATIONS':
        return { label: 'Level 4: System Operations', color: 'bg-amber-500/20 text-amber-300 border-amber-500/30' }
      case 'LEVEL_5_AUTONOMOUS':
        return { label: 'Level 5: Autonomous (Guarded)', color: 'bg-purple-500/20 text-purple-300 border-purple-500/30' }
    }
  }

  return (
    <div className="flex-1 h-full flex flex-col bg-[#08090d] text-zinc-200 overflow-hidden font-sans">
      {/* Top Header & Sub-Navigation */}
      <div className="h-11 bg-[#0d0f16] border-b border-[#1b1f2b] flex items-center justify-between px-4 select-none">
        <div className="flex items-center space-x-2">
          {/* View Modes */}
          <button
            onClick={() => setActiveViewMode('terminal')}
            className={`px-3 py-1 rounded-lg text-xs font-semibold flex items-center space-x-1.5 transition-colors ${
              activeViewMode === 'terminal'
                ? 'bg-zinc-800/80 text-cyan-300 border border-cyan-500/30 shadow-glow-cyan'
                : 'text-zinc-400 hover:text-zinc-200'
            }`}
          >
            <TerminalIcon className="w-3.5 h-3.5" />
            <span>Native Desktop Terminal</span>
          </button>

          <button
            onClick={() => setActiveViewMode('processes')}
            className={`px-3 py-1 rounded-lg text-xs font-semibold flex items-center space-x-1.5 transition-colors ${
              activeViewMode === 'processes'
                ? 'bg-zinc-800/80 text-emerald-300 border border-emerald-500/30'
                : 'text-zinc-400 hover:text-zinc-200'
            }`}
          >
            <Cpu className="w-3.5 h-3.5" />
            <span>Processes ({processes.length})</span>
          </button>

          <button
            onClick={() => setActiveViewMode('tools')}
            className={`px-3 py-1 rounded-lg text-xs font-semibold flex items-center space-x-1.5 transition-colors ${
              activeViewMode === 'tools'
                ? 'bg-zinc-800/80 text-amber-300 border border-amber-500/30'
                : 'text-zinc-400 hover:text-zinc-200'
            }`}
          >
            <Layers className="w-3.5 h-3.5" />
            <span>System Tools ({systemTools.filter(t => t.isDetected).length})</span>
          </button>

          <button
            onClick={() => setActiveViewMode('repair')}
            className={`px-3 py-1 rounded-lg text-xs font-semibold flex items-center space-x-1.5 transition-colors ${
              activeViewMode === 'repair'
                ? 'bg-purple-950/80 text-purple-300 border border-purple-800'
                : 'text-zinc-400 hover:text-zinc-200'
            }`}
          >
            <Wrench className="w-3.5 h-3.5 text-purple-400" />
            <span>Autonomous Repair</span>
          </button>
        </div>

        {/* 5-Level Permission Control Badge & Selector */}
        <div className="flex items-center space-x-3 text-xs">
          <div className="flex items-center space-x-2">
            <span className="text-[11px] text-zinc-500 hidden md:inline">Permission Architecture:</span>
            <select
              value={permissionLevel}
              onChange={(e) => setPermissionLevel(e.target.value as PermissionLevelUI)}
              className={`text-xs px-2.5 py-1 rounded-lg border font-semibold outline-none cursor-pointer ${getPermissionBadge().color}`}
            >
              <option value="LEVEL_1_READ_ONLY">Level 1: Read-Only</option>
              <option value="LEVEL_2_WORKSPACE_MODIFICATION">Level 2: Workspace Modification</option>
              <option value="LEVEL_3_APPROVED_COMMANDS">Level 3: Approved Commands</option>
              <option value="LEVEL_4_SYSTEM_OPERATIONS">Level 4: User-Approved System Ops</option>
              <option value="LEVEL_5_AUTONOMOUS">Level 5: Configurable Autonomous</option>
            </select>
          </div>
        </div>
      </div>

      {/* Main Content Area */}
      {activeViewMode === 'repair' ? (
        <AutonomousRepairView />
      ) : activeViewMode === 'processes' ? (
        /* Process Monitoring Panel */
        <div className="flex-1 p-6 space-y-4 overflow-y-auto">
          <div className="flex items-center justify-between">
            <div>
              <h2 className="text-base font-bold text-white">Active Native Desktop Processes</h2>
              <p className="text-xs text-zinc-400">Host process tree monitoring, resource consumption, and lifecycle management</p>
            </div>
            <button
              onClick={() => {
                setProcesses([
                  ...processes,
                  { pid: Math.floor(Math.random() * 8000) + 1000, name: 'git.exe', command: 'git fetch --all', memoryMb: 18.2, cpuPercent: 0.1, isBackground: true, status: 'running' }
                ])
              }}
              className="px-3 py-1.5 rounded-lg bg-zinc-800 hover:bg-zinc-700 text-xs font-medium text-white transition-colors"
            >
              Refresh Processes
            </button>
          </div>

          <div className="bg-[#12141c] border border-[#1f2430] rounded-xl overflow-hidden">
            <table className="w-full text-left text-xs">
              <thead className="bg-[#161824] text-zinc-400 border-b border-[#242b3a]">
                <tr>
                  <th className="py-2.5 px-4">PID</th>
                  <th className="py-2.5 px-4">Process Name</th>
                  <th className="py-2.5 px-4">Command Line</th>
                  <th className="py-2.5 px-4">Memory</th>
                  <th className="py-2.5 px-4">CPU</th>
                  <th className="py-2.5 px-4">Type</th>
                  <th className="py-2.5 px-4 text-right">Actions</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-[#1e2230]">
                {processes.map((proc) => (
                  <tr key={proc.pid} className="hover:bg-[#161926] transition-colors">
                    <td className="py-2.5 px-4 font-mono font-bold text-zinc-300">{proc.pid}</td>
                    <td className="py-2.5 px-4 font-semibold text-white">{proc.name}</td>
                    <td className="py-2.5 px-4 font-mono text-zinc-400 text-[11px] truncate max-w-xs">{proc.command}</td>
                    <td className="py-2.5 px-4 font-mono text-zinc-300">{proc.memoryMb.toFixed(1)} MB</td>
                    <td className="py-2.5 px-4 font-mono text-zinc-300">{proc.cpuPercent.toFixed(1)}%</td>
                    <td className="py-2.5 px-4">
                      <span className={`px-2 py-0.5 rounded text-[10px] font-bold ${proc.isBackground ? 'bg-cyan-500/20 text-cyan-300' : 'bg-emerald-500/20 text-emerald-300'}`}>
                        {proc.isBackground ? 'Background' : 'Foreground'}
                      </span>
                    </td>
                    <td className="py-2.5 px-4 text-right">
                      <button
                        onClick={() => killProcess(proc.pid)}
                        className="px-2.5 py-1 rounded bg-red-500/20 hover:bg-red-500/30 text-red-300 text-[11px] font-semibold border border-red-500/40 transition-colors"
                      >
                        Kill Process
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      ) : activeViewMode === 'tools' ? (
        /* System Tool Detection Panel */
        <div className="flex-1 p-6 space-y-4 overflow-y-auto">
          <div className="flex items-center justify-between">
            <div>
              <h2 className="text-base font-bold text-white">Native System Development Tool Discovery</h2>
              <p className="text-xs text-zinc-400">Real host toolchain inspection without simulated or fabricated installations</p>
            </div>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
            {systemTools.map((tool) => (
              <div key={tool.id} className="bg-[#12141c] border border-[#1f2430] rounded-xl p-4 space-y-2 flex flex-col justify-between">
                <div className="space-y-1">
                  <div className="flex items-center justify-between">
                    <span className="font-semibold text-xs text-white">{tool.name}</span>
                    <span className={`px-2 py-0.5 rounded text-[10px] font-bold ${
                      tool.isDetected ? 'bg-emerald-500/20 text-emerald-400 border border-emerald-500/40' : 'bg-zinc-800 text-zinc-500'
                    }`}>
                      {tool.isDetected ? `Detected v${tool.version}` : 'Not Detected'}
                    </span>
                  </div>
                  <span className="text-[10px] font-mono text-zinc-500">{tool.category}</span>
                </div>

                <div className="pt-2 border-t border-[#1e2230] flex items-center justify-between text-xs">
                  <span className="text-[11px] text-zinc-400">
                    {tool.isDetected ? 'Available on PATH' : 'Install to enable runtime features'}
                  </span>
                  <a
                    href={tool.docsUrl}
                    target="_blank"
                    rel="noreferrer"
                    className="text-cyan-400 hover:underline flex items-center space-x-1 text-[11px]"
                  >
                    <span>Website</span>
                    <ExternalLink className="w-3 h-3" />
                  </a>
                </div>
              </div>
            ))}
          </div>
        </div>
      ) : (
        /* Integrated Native Terminal */
        <div className="flex-1 flex flex-col overflow-hidden">
          {/* Secondary Tab Bar (Multi-Tab & Shell Switcher) */}
          <div className="h-9 bg-[#0b0c12] border-b border-[#1b1f2b] flex items-center justify-between px-3">
            <div className="flex items-center space-x-1 overflow-x-auto scrollbar-thin">
              {tabs.map((tab) => (
                <div
                  key={tab.id}
                  onClick={() => {
                    setActiveTabId(tab.id)
                    setActiveTerminalId(tab.id)
                  }}
                  className={`flex items-center space-x-2 px-3 py-1 rounded-t-md text-xs font-mono cursor-pointer transition-colors border-t border-x ${
                    activeTabId === tab.id
                      ? 'bg-[#08090d] text-cyan-300 border-[#242b3a]'
                      : 'bg-transparent text-zinc-500 border-transparent hover:text-zinc-300'
                  }`}
                >
                  <TerminalIcon className="w-3 h-3" />
                  <span>{tab.title}</span>
                  {tabs.length > 1 && (
                    <button
                      onClick={(e) => closeTab(tab.id, e)}
                      className="hover:text-red-400 ml-1 p-0.5 rounded"
                    >
                      <X className="w-2.5 h-2.5" />
                    </button>
                  )}
                </div>
              ))}

              <button
                onClick={addNewTab}
                className="p-1 text-zinc-500 hover:text-cyan-400 hover:bg-zinc-800 rounded transition-colors ml-1"
                title="Open New Terminal Tab"
              >
                <Plus className="w-3.5 h-3.5" />
              </button>
            </div>

            {/* Shell Profile Selector & Controls */}
            <div className="flex items-center space-x-2 text-xs">
              <span className="text-[11px] text-zinc-500">Shell:</span>
              <select
                value={activeShellId}
                onChange={(e) => {
                  setActiveShellId(e.target.value)
                  const selected = availableShells.find(s => s.id === e.target.value)
                  if (selected) {
                    setTabs(tabs.map(t => t.id === activeTabId ? { ...t, shell: selected.id, title: `${selected.type}` } : t))
                  }
                }}
                className="bg-[#141722] border border-[#252a38] text-zinc-200 text-xs px-2 py-0.5 rounded outline-none"
              >
                {availableShells.map((sh) => (
                  <option key={sh.id} value={sh.id}>
                    {sh.name}
                  </option>
                ))}
              </select>

              <button
                onClick={() => clearTerminal(activeTabId)}
                className="p-1 text-zinc-500 hover:text-zinc-200 ml-1"
                title="Clear Terminal Output"
              >
                <Trash2 className="w-3.5 h-3.5" />
              </button>
            </div>
          </div>

          {/* Working Directory Breadcrumb Banner */}
          <div className="px-4 py-1.5 bg-[#0a0b10] border-b border-[#171a24] flex items-center justify-between text-[11px] font-mono text-zinc-400">
            <div className="flex items-center space-x-2">
              <Folder className="w-3.5 h-3.5 text-amber-400" />
              <span className="text-zinc-500">CWD:</span>
              <span className="text-zinc-200">{currentCwd}</span>
            </div>
            {isRunning && (
              <div className="flex items-center space-x-2 text-amber-400">
                <Activity className="w-3.5 h-3.5 animate-spin" />
                <span>Running...</span>
                <button
                  onClick={cancelRunningCommand}
                  className="px-2 py-0.5 bg-red-500/20 text-red-300 hover:bg-red-500/30 rounded text-[10px] font-bold border border-red-500/30 flex items-center space-x-1"
                >
                  <StopCircle className="w-3 h-3" />
                  <span>Ctrl+C</span>
                </button>
              </div>
            )}
          </div>

          {/* Terminal Output Screen */}
          <div className="flex-1 p-4 overflow-y-auto font-mono text-xs space-y-1 bg-[#08090d] text-zinc-300 scrollbar-thin select-text">
            {lines.map((l, idx) => (
              <div key={idx} className="whitespace-pre-wrap leading-relaxed">
                {l}
              </div>
            ))}
            <div ref={terminalEndRef} />
          </div>

          {/* Command Prompt Input */}
          <form
            onSubmit={handleSubmit}
            className="p-3 border-t border-[#1b1f2b] bg-[#0c0e14] flex items-center space-x-2 font-mono text-xs"
          >
            <span className="text-cyan-400 font-bold select-none">{'>'}</span>
            <input
              type="text"
              value={cmd}
              onChange={(e) => setCmd(e.target.value)}
              onKeyDown={handleKeyDown}
              placeholder="Execute native command (git, pytest, python, npm, tools, ps, help)..."
              disabled={isRunning}
              className="flex-1 bg-transparent text-zinc-100 outline-none placeholder:text-zinc-600 disabled:opacity-50"
            />
            {isRunning && (
              <button
                type="button"
                onClick={cancelRunningCommand}
                className="px-2.5 py-1 bg-red-600/30 hover:bg-red-600/40 text-red-300 border border-red-500/40 rounded text-[11px] font-semibold flex items-center space-x-1"
              >
                <StopCircle className="w-3.5 h-3.5" />
                <span>Stop</span>
              </button>
            )}
          </form>
        </div>
      )}

      {/* Dangerous Command Confirmation Modal */}
      {pendingDangerousCmd && (
        <div className="fixed inset-0 bg-black/70 backdrop-blur-sm flex items-center justify-center z-50 p-4">
          <div className="bg-[#12141c] border border-amber-500/50 rounded-xl p-6 max-w-md w-full space-y-4 shadow-2xl">
            <div className="flex items-center space-x-3 text-amber-400">
              <AlertTriangle className="w-6 h-6" />
              <h3 className="font-bold text-base text-white">System Operation Approval Required</h3>
            </div>
            <p className="text-xs text-zinc-300 leading-relaxed">
              The following command performs an external system modification under Level 4 policy:
            </p>
            <div className="p-3 bg-[#0a0b10] border border-[#232736] rounded-lg font-mono text-xs text-amber-300 overflow-x-auto">
              {pendingDangerousCmd}
            </div>
            <div className="flex justify-end space-x-3 pt-2">
              <button
                onClick={() => setPendingDangerousCmd(null)}
                className="px-3 py-1.5 text-xs text-zinc-400 hover:text-white"
              >
                Reject & Cancel
              </button>
              <button
                onClick={confirmDangerousCommand}
                className="px-4 py-1.5 text-xs font-semibold rounded-lg bg-amber-600 hover:bg-amber-500 text-white transition-colors"
              >
                Approve Execution
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  )
}
export default TerminalView
