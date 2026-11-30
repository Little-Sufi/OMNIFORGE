import React, { useState } from 'react'
import { CheckCircle2, GitMerge, Play, Plus, Trash2, XCircle } from 'lucide-react'
import { useApp } from '../../context/AppContext'
import { DesktopBridge } from '../../services/desktopBridge'

interface WorkflowStepItem {
  id: string
  name: string
  type: 'workspace_scan' | 'sast_audit' | 'git_operation' | 'terminal_command' | 'vpn_probe' | 'browser_action' | 'ai_agent'
  status: 'pending' | 'running' | 'success' | 'failed'
  durationMs?: number
  output?: string
  config: Record<string, any>
}

export const WorkflowsView: React.FC = () => {
  const { activeModel } = useApp()
  const [workflowName, setWorkflowName] = useState('Workspace Integrity & Security Verification Pipeline')
  const [isRunning, setIsRunning] = useState(false)
  const [summaryMsg, setSummaryMsg] = useState<string | null>(null)
  const [steps, setSteps] = useState<WorkflowStepItem[]>([
    {
      id: 'step-1',
      name: 'Index Workspace Files',
      type: 'workspace_scan',
      status: 'pending',
      config: {}
    },
    {
      id: 'step-2',
      name: 'Run Security & Secret SAST Audit',
      type: 'sast_audit',
      status: 'pending',
      config: { target: '.' }
    },
    {
      id: 'step-3',
      name: 'Inspect Git Status',
      type: 'git_operation',
      status: 'pending',
      config: { command: 'git status -sb' }
    },
    {
      id: 'step-4',
      name: 'Probe VPN & Network Interfaces',
      type: 'vpn_probe',
      status: 'pending',
      config: {}
    }
  ])

  const [newStepName, setNewStepName] = useState('')
  const [newStepType, setNewStepType] = useState<WorkflowStepItem['type']>('terminal_command')
  const [newStepArg, setNewStepArg] = useState('')

  const handleAddStep = () => {
    if (!newStepName.trim()) return
    const cfg: Record<string, any> = {}
    if (newStepType === 'terminal_command' || newStepType === 'git_operation') cfg.command = newStepArg.trim() || 'echo OK'
    if (newStepType === 'browser_action') cfg.url = newStepArg.trim() || 'https://example.com'
    if (newStepType === 'ai_agent') cfg.prompt = newStepArg.trim() || 'Summarize the current workspace.'
    if (newStepType === 'sast_audit') cfg.target = newStepArg.trim() || '.'
    setSteps(prev => [
      ...prev,
      {
        id: `step-${Date.now()}`,
        name: newStepName.trim(),
        type: newStepType,
        status: 'pending',
        config: cfg
      }
    ])
    setNewStepName('')
    setNewStepArg('')
  }

  const handleRunPipeline = async () => {
    if (steps.length === 0) return
    setIsRunning(true)
    setSummaryMsg(null)
    setSteps(prev => prev.map(s => ({ ...s, status: 'running', output: undefined })))
    try {
      const payloadSteps = steps.map(s => ({
        id: s.id,
        name: s.name,
        type: s.type,
        config: s.type === 'ai_agent' ? { ...s.config, model: activeModel.id } : s.config
      }))
      const res = await DesktopBridge.sidecarFetch('/api/workflows/run', {
        method: 'POST',
        body: JSON.stringify({ name: workflowName, steps: payloadSteps })
      })
      const data = await res.json()
      const resultMap = new Map<string, any>()
      for (const r of data.steps || []) resultMap.set(r.id, r)
      setSteps(prev =>
        prev.map(s => {
          const r = resultMap.get(s.id)
          if (!r) return { ...s, status: 'failed' }
          return {
            ...s,
            status: r.status === 'success' ? 'success' : 'failed',
            durationMs: r.duration_ms,
            output: r.output
          }
        })
      )
      setSummaryMsg(
        `Pipeline "${data.workflow || workflowName}" finished in ${data.duration_ms || 0} ms (${data.success ? 'ALL STEPS PASSED' : 'PARTIAL / FAILED'})`
      )
    } catch (err: any) {
      setSteps(prev => prev.map(s => ({ ...s, status: 'failed', output: err?.message || 'Execution error' })))
      setSummaryMsg(err?.message || 'Workflow execution failed.')
    } finally {
      setIsRunning(false)
    }
  }

  return (
    <div className="flex-1 h-full overflow-y-auto p-6 bg-[#090a0d] space-y-6 text-zinc-200">
      <div className="flex flex-wrap items-center justify-between gap-3 border-b border-[#1f2430] pb-4">
        <div className="space-y-1">
          <h1 className="text-xl font-bold text-zinc-100 flex items-center space-x-2">
            <GitMerge className="w-5 h-5 text-cyan-400" />
            <span>Executable Workflow Pipelines</span>
          </h1>
          <input
            type="text"
            value={workflowName}
            onChange={e => setWorkflowName(e.target.value)}
            className="bg-transparent border-b border-zinc-800 focus:border-cyan-500 outline-none text-xs font-mono text-zinc-300 w-96 max-w-full py-0.5"
          />
        </div>

        <button
          onClick={() => void handleRunPipeline()}
          disabled={isRunning || steps.length === 0}
          className="px-4 py-2 rounded-lg bg-cyan-500 hover:bg-cyan-400 text-black font-semibold text-xs flex items-center space-x-1.5 disabled:opacity-50"
        >
          <Play className="w-3.5 h-3.5" />
          <span>{isRunning ? 'Executing Pipeline...' : 'Execute Live Pipeline'}</span>
        </button>
      </div>

      {summaryMsg && (
        <div className="p-3 rounded-lg bg-[#0e1118] border border-cyan-800/60 text-xs font-mono text-cyan-200">
          {summaryMsg}
        </div>
      )}

      {/* Steps List */}
      <div className="space-y-3">
        {steps.map((s, idx) => (
          <div key={s.id} className="p-4 rounded-xl bg-[#0e1015] border border-[#1f2430] space-y-2">
            <div className="flex items-center justify-between gap-2">
              <div className="flex items-center space-x-2">
                <span className="text-xs font-mono text-zinc-500">#{idx + 1}</span>
                <span className="font-semibold text-sm text-zinc-100">{s.name}</span>
                <span className="text-[10px] px-2 py-0.5 rounded bg-zinc-900 border border-zinc-700 font-mono text-cyan-300">
                  {s.type}
                </span>
              </div>
              <div className="flex items-center space-x-2">
                {s.durationMs !== undefined && (
                  <span className="text-[10px] font-mono text-zinc-400">{s.durationMs} ms</span>
                )}
                {s.status === 'success' && <CheckCircle2 className="w-4 h-4 text-emerald-400" />}
                {s.status === 'failed' && <XCircle className="w-4 h-4 text-red-400" />}
                <button
                  onClick={() => setSteps(prev => prev.filter(x => x.id !== s.id))}
                  className="p-1 rounded hover:bg-zinc-800 text-zinc-500 hover:text-red-400"
                  title="Remove step"
                >
                  <Trash2 className="w-3.5 h-3.5" />
                </button>
              </div>
            </div>

            {Object.keys(s.config).length > 0 && (
              <div className="text-[11px] font-mono text-zinc-500">{JSON.stringify(s.config)}</div>
            )}

            {s.output && (
              <pre className="p-2.5 rounded bg-black/60 border border-zinc-800 text-[11px] font-mono text-zinc-300 whitespace-pre-wrap max-h-48 overflow-y-auto">
                {s.output}
              </pre>
            )}
          </div>
        ))}
      </div>

      {/* Add Step Composer */}
      <div className="p-4 rounded-xl bg-[#0e1015] border border-[#1f2430] space-y-3">
        <div className="text-xs font-mono text-zinc-400">ADD PIPELINE STEP</div>
        <div className="grid grid-cols-1 md:grid-cols-4 gap-2">
          <input
            type="text"
            value={newStepName}
            onChange={e => setNewStepName(e.target.value)}
            placeholder="Step name (e.g., Run Pytest)"
            className="px-3 py-2 rounded-lg bg-zinc-900 border border-zinc-800 text-xs text-zinc-200 outline-none"
          />
          <select
            value={newStepType}
            onChange={e => setNewStepType(e.target.value as WorkflowStepItem['type'])}
            className="px-3 py-2 rounded-lg bg-zinc-900 border border-zinc-800 text-xs text-zinc-200 font-mono outline-none"
          >
            <option value="terminal_command">terminal_command</option>
            <option value="workspace_scan">workspace_scan</option>
            <option value="sast_audit">sast_audit</option>
            <option value="git_operation">git_operation</option>
            <option value="vpn_probe">vpn_probe</option>
            <option value="browser_action">browser_action</option>
            <option value="ai_agent">ai_agent</option>
          </select>
          <input
            type="text"
            value={newStepArg}
            onChange={e => setNewStepArg(e.target.value)}
            placeholder="Command, URL, target, or prompt..."
            className="px-3 py-2 rounded-lg bg-zinc-900 border border-zinc-800 text-xs font-mono text-zinc-200 outline-none"
          />
          <button
            onClick={handleAddStep}
            className="px-3 py-2 rounded-lg bg-zinc-800 hover:bg-zinc-700 border border-zinc-700 text-xs font-semibold text-zinc-100 flex items-center justify-center space-x-1.5"
          >
            <Plus className="w-3.5 h-3.5 text-cyan-400" />
            <span>Add Step</span>
          </button>
        </div>
      </div>
    </div>
  )
}
