import React, { useCallback, useEffect, useState } from 'react'
import {
  CheckCircle2,
  FileText,
  FolderOpen,
  GitBranch,
  Play,
  RefreshCw,
  Save
} from 'lucide-react'
import { useApp } from '../../context/AppContext'
import { DesktopBridge } from '../../services/desktopBridge'

export const ProjectsView: React.FC = () => {
  const { currentProject, switchWorkspace, setActiveNav } = useApp()
  const [pathInput, setPathInput] = useState(currentProject.rootPath)
  const [statusMsg, setStatusMsg] = useState<string | null>(null)
  const [rulesContent, setRulesContent] = useState('')
  const [rulesSaved, setRulesSaved] = useState<string | null>(null)
  const [gitInfo, setGitInfo] = useState<{ status: string; diff: string } | null>(null)

  const loadRulesAndGit = useCallback(async () => {
    try {
      const [rulesRes, gitRes] = await Promise.all([
        DesktopBridge.sidecarFetch('/api/workspace/rules'),
        DesktopBridge.sidecarFetch('/api/workspace/git')
      ])
      if (rulesRes.ok) {
        const d = await rulesRes.json()
        setRulesContent(d.content || '')
      }
      if (gitRes.ok) {
        setGitInfo(await gitRes.json())
      }
    } catch {
      // ignore offline
    }
  }, [])

  useEffect(() => {
    setPathInput(currentProject.rootPath)
    void loadRulesAndGit()
  }, [currentProject.rootPath, loadRulesAndGit])

  const handleBrowseNative = async () => {
    const picked = await DesktopBridge.pickWorkspaceFolder()
    if (picked) {
      setPathInput(picked)
      const res = await switchWorkspace(picked)
      setStatusMsg(res.success ? `Attached ${picked}` : res.error || 'Failed')
      await loadRulesAndGit()
    }
  }

  const handleSwitchPath = async (e: React.FormEvent) => {
    e.preventDefault()
    if (!pathInput.trim()) return
    const res = await switchWorkspace(pathInput.trim())
    setStatusMsg(res.success ? `Attached ${pathInput.trim()}` : res.error || 'Failed to open path')
    await loadRulesAndGit()
  }

  const handleSaveRules = async () => {
    const res = await DesktopBridge.sidecarFetch('/api/workspace/rules', {
      method: 'POST',
      body: JSON.stringify({ content: rulesContent })
    })
    if (res.ok) {
      setRulesSaved('Saved OMNIFORGE.md cleanly — loaded into every agent run.')
      setTimeout(() => setRulesSaved(null), 3000)
    }
  }

  return (
    <div className="flex-1 overflow-y-auto p-6 bg-canvas space-y-6">
      <div className="max-w-6xl mx-auto space-y-6">
        <div className="rounded-2xl border border-border-default bg-surface/80 p-5 shadow-panel flex flex-col lg:flex-row lg:items-center justify-between gap-4">
          <div>
            <h1 className="text-lg font-bold text-text-primary">Workspace Projects & Persistent Agent Rules</h1>
            <p className="text-xs text-text-secondary mt-0.5">
              Attach any folder cleanly and define repository instructions in <code className="text-accent-cyan">OMNIFORGE.md</code> (automatically loaded like CLAUDE.md / AGENTS.md).
            </p>
          </div>
          <button
            onClick={() => setActiveNav('workspace')}
            className="px-4 py-2 rounded-lg bg-accent-cyan/20 hover:bg-accent-cyan/30 border border-accent-cyan/40 text-accent-cyan text-xs font-semibold flex items-center gap-2 self-start lg:self-auto"
          >
            <Play className="w-3.5 h-3.5" />
            Open Agent IDE
          </button>
        </div>

        {/* Folder Switcher */}
        <form onSubmit={handleSwitchPath} className="rounded-xl border border-border-default bg-surface/80 p-5 space-y-3">
          <div className="text-xs font-semibold text-text-primary flex items-center justify-between">
            <span>Active Workspace Directory</span>
            <span className="font-mono text-accent-indigo flex items-center gap-1">
              <GitBranch className="w-3.5 h-3.5" /> {currentProject.gitBranch}
            </span>
          </div>
          <div className="flex flex-col sm:flex-row gap-2">
            <input
              value={pathInput}
              onChange={e => setPathInput(e.target.value)}
              className="flex-1 px-3 py-2 rounded-lg bg-elevated border border-border-default text-xs font-mono text-text-primary focus:border-accent-cyan focus:outline-none"
              placeholder="/path/to/your/project or C:\Projects\MyApp"
            />
            <button
              type="button"
              onClick={() => void handleBrowseNative()}
              className="px-3 py-2 rounded-lg bg-elevated hover:bg-hover border border-border-default text-xs text-text-primary flex items-center gap-1.5"
            >
              <FolderOpen className="w-3.5 h-3.5 text-accent-cyan" />
              Browse...
            </button>
            <button
              type="submit"
              className="px-4 py-2 rounded-lg bg-accent-cyan/20 hover:bg-accent-cyan/30 border border-accent-cyan/40 text-accent-cyan text-xs font-semibold"
            >
              Attach Workspace
            </button>
          </div>
          {statusMsg && <div className="text-xs font-mono text-accent-emerald">{statusMsg}</div>}
        </form>

        {/* Persistent Rules Editor (OMNIFORGE.md) */}
        <div className="rounded-xl border border-border-default bg-surface/80 p-5 space-y-3">
          <div className="flex items-center justify-between">
            <div className="flex items-center gap-2 text-xs font-semibold text-text-primary">
              <FileText className="w-4 h-4 text-accent-emerald" />
              Persistent Agent Memory & Rules (<code className="text-accent-cyan">OMNIFORGE.md</code>)
            </div>
            <button
              onClick={() => void handleSaveRules()}
              className="px-3.5 py-1.5 rounded-lg bg-accent-emerald/15 hover:bg-accent-emerald/25 border border-accent-emerald/30 text-accent-emerald text-xs font-semibold flex items-center gap-1.5"
            >
              <Save className="w-3.5 h-3.5" />
              Save Rules
            </button>
          </div>
          <textarea
            value={rulesContent}
            onChange={e => setRulesContent(e.target.value)}
            rows={8}
            placeholder="# Project Engineering Rules&#10;- Architecture overview&#10;- Build & test commands&#10;- Security constraints..."
            className="w-full rounded-xl bg-elevated border border-border-default focus:border-accent-cyan focus:outline-none p-3 text-xs font-mono text-text-primary"
          />
          {rulesSaved && (
            <div className="text-xs text-accent-emerald flex items-center gap-1.5">
              <CheckCircle2 className="w-3.5 h-3.5" />
              {rulesSaved}
            </div>
          )}
        </div>

        {/* Live Git Working Tree */}
        <div className="rounded-xl border border-border-default bg-surface/80 p-5 space-y-3">
          <div className="flex items-center justify-between">
            <span className="text-xs font-semibold text-text-primary">Live Git Status</span>
            <button
              onClick={() => void loadRulesAndGit()}
              className="px-2.5 py-1 rounded bg-elevated hover:bg-hover border border-border-default text-[11px] text-text-secondary flex items-center gap-1"
            >
              <RefreshCw className="w-3 h-3" /> Refresh
            </button>
          </div>
          <pre className="rounded-lg bg-[#090a0d] border border-border-subtle p-3 text-[11px] font-mono text-text-secondary overflow-x-auto max-h-64">
            {gitInfo?.status?.trim() || 'Clean working tree (or non-git folder).'}
          </pre>
        </div>
      </div>
    </div>
  )
}
