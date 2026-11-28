import React, { useEffect, useRef, useState } from 'react'
import {
  Activity,
  AlertTriangle,
  Cpu,
  Folder,
  Layers,
  Plus,
  RefreshCw,
  StopCircle,
  Terminal as TerminalIcon,
  Trash2,
  Wrench,
  X
} from 'lucide-react'
import { useApp } from '../../context/AppContext'
import { DesktopBridge } from '../../services/desktopBridge'
import { AutonomousRepairView } from './AutonomousRepairView'

interface ProcessUI {
  pid: number
  name: string
  command: string
  memoryMb: number
  cpuPercent: number
  status: string
}

interface SystemToolUI {
  name: string
  category?: string
  available: boolean
  version?: string
  path?: string
}

export const TerminalView: React.FC = () => {
  const {
    currentProject,
    terminalOutput,
    addTerminalLine,
    clearTerminal,
    runTerminalCommand,
    setActiveTerminalId
  } = useApp()

  const [activeViewMode, setActiveViewMode] = useState<'terminal' | 'processes' | 'tools' | 'repair'>('terminal')
  const [cmd, setCmd] = useState('')
  const [commandHistory, setCommandHistory] = useState<string[]>([])
  const [historyIndex, setHistoryIndex] = useState<number>(-1)
  const [isRunning, setIsRunning] = useState<boolean>(false)
  const [currentCwd, setCurrentCwd] = useState<string>(currentProject.rootPath || '.')
  const [unrestrictedShell, setUnrestrictedShell] = useState<boolean>(true)
  const [pendingDangerousCmd, setPendingDangerousCmd] = useState<string | null>(null)

  const [tabs, setTabs] = useState<Array<{ id: string; title: string }>>([
    { id: 'term-1', title: 'Host Shell' }
  ])
  const [activeTabId, setActiveTabId] = useState('term-1')

  const [processes, setProcesses] = useState<ProcessUI[]>([])
  const [systemTools, setSystemTools] = useState<SystemToolUI[]>([])
  const [systemInfo, setSystemInfo] = useState<Record<string, any> | null>(null)

  const terminalEndRef = useRef<HTMLDivElement>(null)

  useEffect(() => {
    setCurrentCwd(currentProject.rootPath || '.')
  }, [currentProject.rootPath])

  const loadHostTelemetry = async () => {
    try {
      const [sysRes, procRes, toolRes] = await Promise.all([
        DesktopBridge.sidecarFetch('/api/system'),
        DesktopBridge.sidecarFetch('/api/processes'),
        DesktopBridge.sidecarFetch('/api/tools')
      ])
      if (sysRes.ok) {
        const s = await sysRes.json()
        setSystemInfo(s)
      }
      if (procRes.ok) {
        const pData = await procRes.json()
        const list = Array.isArray(pData.processes) ? pData.processes : []
        setProcesses(
          list.slice(0, 50).map((p: any) => ({
            pid: Number(p.pid),
            name: p.name || 'process',
            command: p.command || p.cmdline || p.name || '',
            memoryMb: Number(p.memory_mb || 0),
            cpuPercent: Number(p.cpu_percent || 0),
            status: p.status || 'running'
          }))
        )
      }
      if (toolRes.ok) {
        const tData = await toolRes.json()
        const list = Array.isArray(tData.tools) ? tData.tools : []
        setSystemTools(
          list.map((t: any) => ({
            name: t.name || t.tool_id || 'tool',
            category: t.category || 'Development',
            available: Boolean(t.is_installed ?? t.available ?? t.detected ?? t.version),
            version: t.version,
            path: t.executable_path || t.path
          }))
        )
      }
    } catch {
      // ignore
    }
  }

  useEffect(() => {
    void loadHostTelemetry()
  }, [])

  useEffect(() => {
    if (!terminalOutput[activeTabId] || terminalOutput[activeTabId].length === 0) {
      addTerminalLine(
        activeTabId,
        `OMNIFORGE Native Host Terminal • OS: ${systemInfo?.os_type || 'Detecting...'} • CWD: ${currentProject.rootPath}`
      )
    }
  }, [activeTabId, addTerminalLine, currentProject.rootPath, systemInfo?.os_type, terminalOutput])

  const executeCommand = async (commandToRun: string) => {
    const cleanCmd = commandToRun.trim()
    if (!cleanCmd) return

    addTerminalLine(activeTabId, `${currentCwd}$ ${cleanCmd}`)
    setCommandHistory(prev => [...prev, cleanCmd])
    setHistoryIndex(-1)
    setCmd('')

    if (cleanCmd === 'clear' || cleanCmd === 'cls') {
      clearTerminal(activeTabId)
      return
    }

    setIsRunning(true)
    const res = await runTerminalCommand(cleanCmd, currentCwd, activeTabId)
    if (res.cwd) setCurrentCwd(res.cwd)
    setIsRunning(false)
    terminalEndRef.current?.scrollIntoView({ behavior: 'smooth' })
  }

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault()
    if (!cmd.trim()) return

    if (!unrestrictedShell && /(rm\s+-rf|del\s+\/f|format\s+)/i.test(cmd)) {
      setPendingDangerousCmd(cmd)
      return
    }
    void executeCommand(cmd)
  }

  const handleKeyDown = (e: React.KeyboardEvent<HTMLInputElement>) => {
    if (e.key === 'ArrowUp' && commandHistory.length > 0) {
      e.preventDefault()
      const nextIdx = historyIndex === -1 ? commandHistory.length - 1 : Math.max(0, historyIndex - 1)
      setHistoryIndex(nextIdx)
      setCmd(commandHistory[nextIdx])
    } else if (e.key === 'ArrowDown' && historyIndex !== -1) {
      e.preventDefault()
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

  const addNewTab = () => {
    const newId = `term-${Date.now().toString().slice(-4)}`
    setTabs(prev => [...prev, { id: newId, title: `Shell ${prev.length + 1}` }])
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

  const lines = terminalOutput[activeTabId] || []

  return (
    <div className="flex-1 h-full flex flex-col bg-[#08090d] text-zinc-200 overflow-hidden font-sans">
      {/* Header */}
      <div className="h-11 bg-[#0d0f16] border-b border-[#1b1f2b] flex items-center justify-between px-4 select-none">
        <div className="flex items-center space-x-2">
          <button
            onClick={() => setActiveViewMode('terminal')}
            className={`px-3 py-1 rounded-lg text-xs font-semibold flex items-center space-x-1.5 ${
              activeViewMode === 'terminal' ? 'bg-zinc-800/80 text-cyan-300 border border-cyan-500/30' : 'text-zinc-400 hover:text-zinc-200'
            }`}
          >
            <TerminalIcon className="w-3.5 h-3.5" />
            <span>Host Terminal</span>
          </button>

          <button
            onClick={() => {
              setActiveViewMode('processes')
              void loadHostTelemetry()
            }}
            className={`px-3 py-1 rounded-lg text-xs font-semibold flex items-center space-x-1.5 ${
              activeViewMode === 'processes' ? 'bg-zinc-800/80 text-emerald-300 border border-emerald-500/30' : 'text-zinc-400 hover:text-zinc-200'
            }`}
          >
            <Cpu className="w-3.5 h-3.5" />
            <span>Processes ({processes.length})</span>
          </button>

          <button
            onClick={() => {
              setActiveViewMode('tools')
              void loadHostTelemetry()
            }}
            className={`px-3 py-1 rounded-lg text-xs font-semibold flex items-center space-x-1.5 ${
              activeViewMode === 'tools' ? 'bg-zinc-800/80 text-amber-300 border border-amber-500/30' : 'text-zinc-400 hover:text-zinc-200'
            }`}
          >
            <Layers className="w-3.5 h-3.5" />
            <span>Detected Tools ({systemTools.filter(t => t.available).length})</span>
          </button>

          <button
            onClick={() => setActiveViewMode('repair')}
            className={`px-3 py-1 rounded-lg text-xs font-semibold flex items-center space-x-1.5 ${
              activeViewMode === 'repair' ? 'bg-purple-950/80 text-purple-300 border border-purple-800' : 'text-zinc-400 hover:text-zinc-200'
            }`}
          >
            <Wrench className="w-3.5 h-3.5 text-purple-400" />
            <span>Autonomous Repair</span>
          </button>
        </div>

        <button
          onClick={() => setUnrestrictedShell(v => !v)}
          className={`text-xs px-2.5 py-1 rounded-lg border font-mono ${
            unrestrictedShell
              ? 'bg-amber-950/60 text-amber-300 border-amber-700/60'
              : 'bg-zinc-900 text-zinc-300 border-zinc-700'
          }`}
        >
          {unrestrictedShell ? 'UNRESTRICTED SHELL' : 'SUPERVISED SHELL'}
        </button>
      </div>

      {activeViewMode === 'repair' ? (
        <AutonomousRepairView />
      ) : activeViewMode === 'processes' ? (
        <div className="flex-1 p-6 space-y-4 overflow-y-auto">
          <div className="flex items-center justify-between">
            <div>
              <h2 className="text-base font-bold text-white">Live Host Processes</h2>
              <p className="text-xs text-zinc-400">Real OS process snapshot from OMNIFORGE Sidecar</p>
            </div>
            <button
              onClick={() => void loadHostTelemetry()}
              className="px-3 py-1.5 rounded-lg bg-zinc-800 hover:bg-zinc-700 text-xs font-medium text-white flex items-center space-x-1.5"
            >
              <RefreshCw className="w-3.5 h-3.5" />
              <span>Refresh</span>
            </button>
          </div>

          <div className="bg-[#12141c] border border-[#1f2430] rounded-xl overflow-hidden">
            <table className="w-full text-left text-xs">
              <thead className="bg-[#161824] text-zinc-400 border-b border-[#242b3a]">
                <tr>
                  <th className="py-2.5 px-4">PID</th>
                  <th className="py-2.5 px-4">Name</th>
                  <th className="py-2.5 px-4">Command</th>
                  <th className="py-2.5 px-4">Memory</th>
                  <th className="py-2.5 px-4">Status</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-[#1e2230]">
                {processes.length === 0 ? (
                  <tr>
                    <td colSpan={5} className="py-6 text-center text-zinc-500">
                      No process telemetry returned yet.
                    </td>
                  </tr>
                ) : (
                  processes.map(proc => (
                    <tr key={proc.pid} className="hover:bg-[#161926]">
                      <td className="py-2 px-4 font-mono text-zinc-300">{proc.pid}</td>
                      <td className="py-2 px-4 font-semibold text-white">{proc.name}</td>
                      <td className="py-2 px-4 font-mono text-zinc-400 text-[11px] truncate max-w-md">{proc.command}</td>
                      <td className="py-2 px-4 font-mono text-zinc-300">{proc.memoryMb.toFixed(1)} MB</td>
                      <td className="py-2 px-4 font-mono text-emerald-400">{proc.status}</td>
                    </tr>
                  ))
                )}
              </tbody>
            </table>
          </div>
        </div>
      ) : activeViewMode === 'tools' ? (
        <div className="flex-1 p-6 space-y-4 overflow-y-auto">
          <div className="flex items-center justify-between">
            <div>
              <h2 className="text-base font-bold text-white">Host Development Tools</h2>
              <p className="text-xs text-zinc-400">Live tool binaries detected on host PATH</p>
            </div>
            <button
              onClick={() => void loadHostTelemetry()}
              className="px-3 py-1.5 rounded-lg bg-zinc-800 hover:bg-zinc-700 text-xs font-medium text-white flex items-center space-x-1.5"
            >
              <RefreshCw className="w-3.5 h-3.5" />
              <span>Rescan Host</span>
            </button>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
            {systemTools.map(tool => (
              <div key={tool.name} className="bg-[#12141c] border border-[#1f2430] rounded-xl p-4 space-y-1.5">
                <div className="flex items-center justify-between">
                  <span className="font-semibold text-xs text-white">{tool.name}</span>
                  <span
                    className={`px-2 py-0.5 rounded text-[10px] font-bold ${
                      tool.available ? 'bg-emerald-500/20 text-emerald-400 border border-emerald-500/40' : 'bg-zinc-800 text-zinc-500'
                    }`}
                  >
                    {tool.available ? tool.version || 'Detected' : 'Missing'}
                  </span>
                </div>
                {tool.path && <div className="text-[10px] font-mono text-zinc-400 truncate">{tool.path}</div>}
              </div>
            ))}
          </div>
        </div>
      ) : (
        <div className="flex-1 flex flex-col overflow-hidden">
          <div className="h-9 bg-[#0b0c12] border-b border-[#1b1f2b] flex items-center justify-between px-3">
            <div className="flex items-center space-x-1 overflow-x-auto">
              {tabs.map(tab => (
                <div
                  key={tab.id}
                  onClick={() => {
                    setActiveTabId(tab.id)
                    setActiveTerminalId(tab.id)
                  }}
                  className={`flex items-center space-x-2 px-3 py-1 rounded-t-md text-xs font-mono cursor-pointer border-t border-x ${
                    activeTabId === tab.id ? 'bg-[#08090d] text-cyan-300 border-[#242b3a]' : 'bg-transparent text-zinc-500 border-transparent'
                  }`}
                >
                  <TerminalIcon className="w-3 h-3" />
                  <span>{tab.title}</span>
                  {tabs.length > 1 && (
                    <button onClick={e => closeTab(tab.id, e)} className="hover:text-red-400 ml-1 p-0.5 rounded">
                      <X className="w-2.5 h-2.5" />
                    </button>
                  )}
                </div>
              ))}
              <button onClick={addNewTab} className="p-1 text-zinc-500 hover:text-cyan-400 rounded ml-1" title="New Tab">
                <Plus className="w-3.5 h-3.5" />
              </button>
            </div>

            <button onClick={() => clearTerminal(activeTabId)} className="p-1 text-zinc-500 hover:text-zinc-200" title="Clear">
              <Trash2 className="w-3.5 h-3.5" />
            </button>
          </div>

          <div className="px-4 py-1.5 bg-[#0a0b10] border-b border-[#171a24] flex items-center justify-between text-[11px] font-mono text-zinc-400">
            <div className="flex items-center space-x-2">
              <Folder className="w-3.5 h-3.5 text-amber-400" />
              <span className="text-zinc-200">{currentCwd}</span>
            </div>
            {isRunning && (
              <div className="flex items-center space-x-2 text-amber-400">
                <Activity className="w-3.5 h-3.5 animate-spin" />
                <span>Executing...</span>
              </div>
            )}
          </div>

          <div className="flex-1 p-4 overflow-y-auto font-mono text-xs space-y-1 bg-[#08090d] text-zinc-300 select-text">
            {lines.map((l, idx) => (
              <div key={idx} className="whitespace-pre-wrap leading-relaxed">
                {l}
              </div>
            ))}
            <div ref={terminalEndRef} />
          </div>

          <form onSubmit={handleSubmit} className="p-3 border-t border-[#1b1f2b] bg-[#0c0e14] flex items-center space-x-2 font-mono text-xs">
            <span className="text-cyan-400 font-bold select-none">{'$'}</span>
            <input
              type="text"
              value={cmd}
              onChange={e => setCmd(e.target.value)}
              onKeyDown={handleKeyDown}
              placeholder="Run any native shell command on host..."
              disabled={isRunning}
              className="flex-1 bg-transparent text-zinc-100 outline-none placeholder:text-zinc-600 disabled:opacity-50"
            />
            {isRunning && (
              <StopCircle className="w-4 h-4 text-amber-400 animate-pulse" />
            )}
          </form>
        </div>
      )}

      {pendingDangerousCmd && (
        <div className="fixed inset-0 bg-black/70 flex items-center justify-center z-50 p-4">
          <div className="bg-[#12141c] border border-amber-500/50 rounded-xl p-6 max-w-md w-full space-y-4 shadow-2xl">
            <div className="flex items-center space-x-3 text-amber-400">
              <AlertTriangle className="w-6 h-6" />
              <h3 className="font-bold text-base text-white">Confirm Command</h3>
            </div>
            <div className="p-3 bg-[#0a0b10] border border-[#232736] rounded-lg font-mono text-xs text-amber-300">
              {pendingDangerousCmd}
            </div>
            <div className="flex justify-end space-x-3">
              <button onClick={() => setPendingDangerousCmd(null)} className="px-3 py-1.5 text-xs text-zinc-400">
                Cancel
              </button>
              <button
                onClick={() => {
                  const target = pendingDangerousCmd
                  setPendingDangerousCmd(null)
                  void executeCommand(target)
                }}
                className="px-4 py-1.5 text-xs font-semibold rounded-lg bg-amber-600 text-white"
              >
                Run
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  )
}
export default TerminalView
