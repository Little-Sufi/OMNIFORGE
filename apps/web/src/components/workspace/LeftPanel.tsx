import React, { useState } from 'react'
import {
  ChevronDown,
  ChevronRight,
  Clock,
  FileCode,
  FileJson,
  FileText,
  Folder,
  FolderOpen,
  Layers,
  Plus,
  RefreshCw,
  RotateCcw
} from 'lucide-react'
import { useApp } from '../../context/AppContext'
import { ProjectFile } from '../../types'
import { DesktopBridge } from '../../services/desktopBridge'

export const LeftPanel: React.FC = () => {
  const {
    leftPanelTab,
    setLeftPanelTab,
    fileTree,
    activeFile,
    openFileTab,
    currentProject,
    refreshWorkspaceTree,
    createWorkspaceFile,
    switchWorkspace,
    modifiedFiles,
    sessionCheckpoints,
    rollbackCheckpoint
  } = useApp()

  const [expandedFolders, setExpandedFolders] = useState<Record<string, boolean>>({
    apps: true,
    packages: true,
    src: true
  })
  const [creatingFile, setCreatingFile] = useState(false)
  const [newFileName, setNewFileName] = useState('')
  const [customPathInput, setCustomPathInput] = useState('')
  const [attachError, setAttachError] = useState<string | null>(null)
  const [rollbackStatus, setRollbackStatus] = useState<string | null>(null)

  const toggleFolder = (path: string) => {
    setExpandedFolders(prev => ({
      ...prev,
      [path]: !prev[path]
    }))
  }

  const handleCreateFile = async (e: React.FormEvent) => {
    e.preventDefault()
    if (!newFileName.trim()) return
    const ok = await createWorkspaceFile(newFileName.trim(), '')
    if (ok) {
      setNewFileName('')
      setCreatingFile(false)
    }
  }

  const handleAttachFolder = async () => {
    setAttachError(null)
    const picked = await DesktopBridge.pickWorkspaceFolder()
    if (picked) {
      const res = await switchWorkspace(picked)
      if (!res.success) setAttachError(res.error || 'Could not switch workspace.')
      return
    }
    if (customPathInput.trim()) {
      const res = await switchWorkspace(customPathInput.trim())
      if (res.success) {
        setCustomPathInput('')
      } else {
        setAttachError(res.error || 'Invalid directory path.')
      }
    }
  }

  const handleRollback = async (id: string) => {
    const res = await rollbackCheckpoint(id)
    setRollbackStatus(res.message)
    setTimeout(() => setRollbackStatus(null), 3500)
  }

  const renderFileIcon = (file: ProjectFile) => {
    if (file.type === 'directory') {
      return expandedFolders[file.path] ? (
        <FolderOpen className="w-3.5 h-3.5 text-cyan-400 shrink-0" />
      ) : (
        <Folder className="w-3.5 h-3.5 text-zinc-400 shrink-0" />
      )
    }

    if (file.name.endsWith('.md')) return <FileText className="w-3.5 h-3.5 text-indigo-400 shrink-0" />
    if (file.name.endsWith('.json')) return <FileJson className="w-3.5 h-3.5 text-amber-400 shrink-0" />
    if (file.name.endsWith('.tsx') || file.name.endsWith('.ts')) return <FileCode className="w-3.5 h-3.5 text-cyan-400 shrink-0" />
    if (file.name.endsWith('.py')) return <FileCode className="w-3.5 h-3.5 text-emerald-400 shrink-0" />
    return <FileCode className="w-3.5 h-3.5 text-zinc-500 shrink-0" />
  }

  const renderTree = (files: ProjectFile[], level = 0) => {
    return files.map(file => {
      const isExpanded = expandedFolders[file.path]
      const isActive = activeFile?.path === file.path
      const isDirty = Boolean(modifiedFiles[file.path] || file.isModified)

      return (
        <div key={file.id} className="select-none">
          <div
            onClick={() => {
              if (file.type === 'directory') {
                toggleFolder(file.path)
              } else {
                openFileTab(file)
              }
            }}
            style={{ paddingLeft: `${level * 14 + 8}px` }}
            className={`flex items-center space-x-1.5 py-1 px-2 cursor-pointer transition-colors text-xs rounded-sm group ${
              isActive
                ? 'bg-cyan-950/40 text-cyan-300 font-medium border-l-2 border-cyan-400'
                : 'text-zinc-400 hover:text-zinc-200 hover:bg-zinc-800/40'
            }`}
          >
            {file.type === 'directory' ? (
              <span className="text-zinc-500 shrink-0">
                {isExpanded ? <ChevronDown className="w-3 h-3" /> : <ChevronRight className="w-3 h-3" />}
              </span>
            ) : (
              <span className="w-3 shrink-0" />
            )}

            {renderFileIcon(file)}

            <span className="truncate flex-1 font-mono text-[11px]">{file.name}</span>

            {isDirty && <span className="w-1.5 h-1.5 rounded-full bg-amber-400 shrink-0" title="Modified" />}
          </div>

          {file.type === 'directory' && isExpanded && file.children && (
            <div>{renderTree(file.children, level + 1)}</div>
          )}
        </div>
      )
    })
  }

  return (
    <aside className="h-full flex flex-col bg-[#0b0d12] border-r border-[#1f2430] w-64 min-w-[200px] select-none text-xs">
      {/* Top Header & Tabs */}
      <div className="flex items-center justify-between px-3 h-8 border-b border-[#1f2430] bg-[#0d0f15]">
        <div className="flex items-center space-x-1">
          <button
            onClick={() => setLeftPanelTab('explorer')}
            className={`px-2 py-1 rounded text-[11px] font-medium transition-colors ${
              leftPanelTab === 'explorer' ? 'text-cyan-400 bg-zinc-800/60' : 'text-zinc-500 hover:text-zinc-300'
            }`}
          >
            Explorer
          </button>
          <button
            onClick={() => setLeftPanelTab('history')}
            className={`px-2 py-1 rounded text-[11px] font-medium transition-colors ${
              leftPanelTab === 'history' ? 'text-cyan-400 bg-zinc-800/60' : 'text-zinc-500 hover:text-zinc-300'
            }`}
          >
            Checkpoints
          </button>
          <button
            onClick={() => setLeftPanelTab('workspaces')}
            className={`px-2 py-1 rounded text-[11px] font-medium transition-colors ${
              leftPanelTab === 'workspaces' ? 'text-cyan-400 bg-zinc-800/60' : 'text-zinc-500 hover:text-zinc-300'
            }`}
          >
            Spaces
          </button>
        </div>

        <div className="flex items-center space-x-1 text-zinc-500">
          <button
            onClick={() => void refreshWorkspaceTree()}
            className="p-1 hover:text-zinc-300 rounded"
            title="Refresh Files"
          >
            <RefreshCw className="w-3 h-3" />
          </button>
          <button
            onClick={() => setCreatingFile(v => !v)}
            className="p-1 hover:text-zinc-300 rounded"
            title="New File"
          >
            <Plus className="w-3 h-3" />
          </button>
        </div>
      </div>

      {/* New File Inline Input */}
      {creatingFile && (
        <form onSubmit={handleCreateFile} className="p-2 border-b border-zinc-800 bg-[#0d0f15] flex space-x-1">
          <input
            type="text"
            value={newFileName}
            onChange={e => setNewFileName(e.target.value)}
            placeholder="relative/path/file.py"
            className="flex-1 px-2 py-1 rounded bg-[#090a0d] border border-zinc-700 text-zinc-200 font-mono text-[11px] outline-none focus:border-cyan-500"
            autoFocus
          />
          <button type="submit" className="px-2 py-1 rounded bg-cyan-500 text-black font-semibold text-[10px]">
            Create
          </button>
        </form>
      )}

      {/* Main Tab Content */}
      <div className="flex-1 overflow-y-auto py-1">
        {leftPanelTab === 'explorer' && (
          <div>
            <div className="px-3 py-1 flex items-center justify-between text-zinc-500 text-[10px] uppercase font-mono tracking-wider font-semibold">
              <span className="truncate">{currentProject.name}</span>
              <span>{currentProject.filesCount} files</span>
            </div>
            {fileTree.length === 0 ? (
              <div className="p-4 text-center text-zinc-500 text-[11px] font-mono">
                No workspace files loaded. Click refresh or switch workspace.
              </div>
            ) : (
              <div className="mt-0.5">{renderTree(fileTree)}</div>
            )}
          </div>
        )}

        {leftPanelTab === 'history' && (
          <div className="p-3 space-y-2.5">
            <div className="text-[10px] uppercase font-mono text-zinc-500 font-semibold tracking-wider">
              Session Checkpoints ({sessionCheckpoints.length})
            </div>

            {rollbackStatus && (
              <div className="p-2 rounded bg-emerald-950/60 border border-emerald-700/50 text-emerald-300 text-[10px] font-mono">
                {rollbackStatus}
              </div>
            )}

            {sessionCheckpoints.length === 0 ? (
              <div className="p-3 rounded bg-zinc-900/40 border border-zinc-800/60 text-zinc-500 text-[11px]">
                No file edits recorded in this session yet. Automatic pre-edit checkpoints appear here whenever you or the coding agent modifies a file.
              </div>
            ) : (
              <div className="space-y-2 text-xs">
                {sessionCheckpoints.map(chk => (
                  <div key={chk.id} className="p-2 rounded bg-zinc-900/60 border border-zinc-800/80 space-y-1.5">
                    <div className="flex items-center justify-between text-zinc-300">
                      <div className="flex items-center space-x-1.5">
                        <Clock className="w-3 h-3 text-cyan-400" />
                        <span className="font-mono text-[10px] font-medium truncate max-w-[110px]">{chk.id}</span>
                      </div>
                      <span className="text-[10px] text-zinc-500">{chk.timestamp}</span>
                    </div>
                    <p className="text-zinc-400 text-[10px] font-mono truncate">{chk.path}</p>
                    <button
                      onClick={() => void handleRollback(chk.id)}
                      className="px-2 py-0.5 rounded bg-zinc-800 hover:bg-amber-950/70 hover:text-amber-300 text-zinc-300 text-[10px] flex items-center space-x-1 border border-zinc-700"
                    >
                      <RotateCcw className="w-2.5 h-2.5" />
                      <span>Restore Snapshot</span>
                    </button>
                  </div>
                ))}
              </div>
            )}
          </div>
        )}

        {leftPanelTab === 'workspaces' && (
          <div className="p-3 space-y-3">
            <div className="text-[10px] uppercase font-mono text-zinc-500 font-semibold tracking-wider">
              Active Workspace
            </div>

            <div className="p-2 rounded bg-cyan-950/30 border border-cyan-800/40 text-xs space-y-1">
              <div className="flex items-center justify-between">
                <span className="font-medium text-cyan-300 truncate">{currentProject.name}</span>
                <span className="text-[9px] px-1 rounded bg-cyan-900/60 text-cyan-300 font-mono">ACTIVE</span>
              </div>
              <div className="text-[10px] text-zinc-400 font-mono truncate" title={currentProject.rootPath}>
                {currentProject.rootPath}
              </div>
              <div className="text-[10px] text-zinc-500">
                Git: {currentProject.gitBranch} • {currentProject.uncommittedChanges} uncommitted
              </div>
            </div>

            <div className="space-y-1.5">
              <input
                type="text"
                value={customPathInput}
                onChange={e => setCustomPathInput(e.target.value)}
                placeholder="/path/to/workspace"
                className="w-full px-2 py-1 rounded bg-[#090a0d] border border-zinc-800 text-zinc-200 font-mono text-[11px] outline-none focus:border-cyan-500"
              />
              {attachError && <p className="text-[10px] text-red-400">{attachError}</p>}
              <button
                onClick={() => void handleAttachFolder()}
                className="w-full py-1.5 rounded border border-dashed border-zinc-700/80 hover:border-cyan-500/50 text-zinc-300 hover:text-cyan-400 text-xs transition-colors flex items-center justify-center space-x-1.5"
              >
                <Plus className="w-3.5 h-3.5" />
                <span>Open Folder / Switch Space</span>
              </button>
            </div>
          </div>
        )}
      </div>

      {/* Bottom Workspace Card */}
      <div className="p-2 border-t border-[#1f2430] bg-[#0d0f15]/80 text-[11px] text-zinc-400 flex items-center justify-between">
        <div className="flex items-center space-x-1.5 min-w-0">
          <Layers className="w-3.5 h-3.5 text-cyan-400 shrink-0" />
          <span className="truncate font-mono">{currentProject.name}</span>
        </div>
        <span className="text-[10px] font-mono text-emerald-400 bg-emerald-950/60 px-1 py-0.2 rounded border border-emerald-800/40">
          SYNCED
        </span>
      </div>
    </aside>
  )
}
