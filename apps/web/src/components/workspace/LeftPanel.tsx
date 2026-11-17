import React, { useState } from 'react'
import {
  Folder,
  FolderOpen,
  FileCode,
  FileText,
  FileJson,
  ChevronRight,
  ChevronDown,
  History,
  Layers,
  Plus,
  RefreshCw,
  MoreVertical,
  CheckCircle2,
  GitCommit,
  Clock
} from 'lucide-react'
import { useApp } from '../../context/AppContext'
import { ProjectFile } from '../../types'

export const LeftPanel: React.FC = () => {
  const {
    leftPanelTab,
    setLeftPanelTab,
    fileTree,
    activeFile,
    openFileTab,
    currentProject
  } = useApp()

  const [expandedFolders, setExpandedFolders] = useState<Record<string, boolean>>({
    'apps': true,
    'apps/web': true,
    'packages': true,
    'packages/ai-engine': true,
    'packages/agent-engine': true
  })

  const toggleFolder = (path: string) => {
    setExpandedFolders(prev => ({
      ...prev,
      [path]: !prev[path]
    }))
  }

  const renderFileIcon = (file: ProjectFile) => {
    if (file.type === 'directory') {
      return expandedFolders[file.path] ? (
        <FolderOpen className="w-3.5 h-3.5 text-cyan-400" />
      ) : (
        <Folder className="w-3.5 h-3.5 text-zinc-400" />
      )
    }

    if (file.name.endsWith('.md')) {
      return <FileText className="w-3.5 h-3.5 text-indigo-400" />
    }
    if (file.name.endsWith('.json')) {
      return <FileJson className="w-3.5 h-3.5 text-amber-400" />
    }
    if (file.name.endsWith('.tsx') || file.name.endsWith('.ts')) {
      return <FileCode className="w-3.5 h-3.5 text-cyan-400" />
    }
    if (file.name.endsWith('.py')) {
      return <FileCode className="w-3.5 h-3.5 text-emerald-400" />
    }
    return <FileCode className="w-3.5 h-3.5 text-zinc-500" />
  }

  const renderTree = (files: ProjectFile[], level = 0) => {
    return files.map(file => {
      const isExpanded = expandedFolders[file.path]
      const isActive = activeFile?.id === file.id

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
              <span className="text-zinc-500">
                {isExpanded ? (
                  <ChevronDown className="w-3 h-3" />
                ) : (
                  <ChevronRight className="w-3 h-3" />
                )}
              </span>
            ) : (
              <span className="w-3" />
            )}

            {renderFileIcon(file)}

            <span className="truncate flex-1 font-mono text-[11px]">{file.name}</span>

            {file.isModified && (
              <span className="w-1.5 h-1.5 rounded-full bg-amber-400" title="Modified" />
            )}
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
              leftPanelTab === 'explorer'
                ? 'text-cyan-400 bg-zinc-800/60'
                : 'text-zinc-500 hover:text-zinc-300'
            }`}
          >
            Explorer
          </button>
          <button
            onClick={() => setLeftPanelTab('history')}
            className={`px-2 py-1 rounded text-[11px] font-medium transition-colors ${
              leftPanelTab === 'history'
                ? 'text-cyan-400 bg-zinc-800/60'
                : 'text-zinc-500 hover:text-zinc-300'
            }`}
          >
            History
          </button>
          <button
            onClick={() => setLeftPanelTab('workspaces')}
            className={`px-2 py-1 rounded text-[11px] font-medium transition-colors ${
              leftPanelTab === 'workspaces'
                ? 'text-cyan-400 bg-zinc-800/60'
                : 'text-zinc-500 hover:text-zinc-300'
            }`}
          >
            Spaces
          </button>
        </div>

        <div className="flex items-center space-x-1 text-zinc-500">
          <button className="p-1 hover:text-zinc-300 rounded" title="Refresh Files">
            <RefreshCw className="w-3 h-3" />
          </button>
          <button className="p-1 hover:text-zinc-300 rounded" title="New File">
            <Plus className="w-3 h-3" />
          </button>
        </div>
      </div>

      {/* Main Tab Content */}
      <div className="flex-1 overflow-y-auto py-1">
        {leftPanelTab === 'explorer' && (
          <div>
            {/* Project Folder Banner */}
            <div className="px-3 py-1 flex items-center justify-between text-zinc-500 text-[10px] uppercase font-mono tracking-wider font-semibold">
              <span>{currentProject.name}</span>
              <span>{currentProject.filesCount} files</span>
            </div>
            <div className="mt-0.5">{renderTree(fileTree)}</div>
          </div>
        )}

        {leftPanelTab === 'history' && (
          <div className="p-3 space-y-3">
            <div className="text-[10px] uppercase font-mono text-zinc-500 font-semibold tracking-wider">
              Autonomous Action History
            </div>

            <div className="space-y-2 text-xs">
              <div className="p-2 rounded bg-zinc-900/60 border border-zinc-800/80 space-y-1">
                <div className="flex items-center justify-between text-zinc-300">
                  <div className="flex items-center space-x-1.5">
                    <GitCommit className="w-3 h-3 text-cyan-400" />
                    <span className="font-mono text-[11px] font-medium">12a4463</span>
                  </div>
                  <span className="text-[10px] text-zinc-500">Just now</span>
                </div>
                <p className="text-zinc-400 text-[11px]">
                  docs: complete OMNIFORGE master architecture and engineering specifications
                </p>
                <div className="text-[10px] text-emerald-400 font-mono">+5,376 lines • 16 files</div>
              </div>

              <div className="p-2 rounded bg-zinc-900/30 border border-zinc-800/40 space-y-1">
                <div className="flex items-center justify-between text-zinc-400">
                  <div className="flex items-center space-x-1.5">
                    <Clock className="w-3 h-3 text-indigo-400" />
                    <span className="font-mono text-[11px]">Session Init</span>
                  </div>
                  <span className="text-[10px] text-zinc-500">15m ago</span>
                </div>
                <p className="text-zinc-500 text-[11px]">
                  Initialized repository on branch 'main' with git scaffolding.
                </p>
              </div>
            </div>
          </div>
        )}

        {leftPanelTab === 'workspaces' && (
          <div className="p-3 space-y-3">
            <div className="text-[10px] uppercase font-mono text-zinc-500 font-semibold tracking-wider">
              Registered Workspaces
            </div>

            <div className="p-2 rounded bg-cyan-950/30 border border-cyan-800/40 text-xs space-y-1">
              <div className="flex items-center justify-between">
                <span className="font-medium text-cyan-300">{currentProject.name}</span>
                <span className="text-[9px] px-1 rounded bg-cyan-900/60 text-cyan-300 font-mono">
                  ACTIVE
                </span>
              </div>
              <div className="text-[10px] text-zinc-400 font-mono truncate">
                {currentProject.rootPath}
              </div>
              <div className="text-[10px] text-zinc-500">
                Git: {currentProject.gitBranch} • Clean working tree
              </div>
            </div>

            <button className="w-full py-1.5 rounded border border-dashed border-zinc-700/80 hover:border-cyan-500/50 text-zinc-400 hover:text-cyan-400 text-xs transition-colors flex items-center justify-center space-x-1.5">
              <Plus className="w-3.5 h-3.5" />
              <span>Attach New Folder...</span>
            </button>
          </div>
        )}
      </div>

      {/* Bottom Workspace Management Card */}
      <div className="p-2 border-t border-[#1f2430] bg-[#0d0f15]/80 text-[11px] text-zinc-400 flex items-center justify-between">
        <div className="flex items-center space-x-1.5">
          <Layers className="w-3.5 h-3.5 text-cyan-400" />
          <span className="truncate max-w-[130px] font-mono">{currentProject.name}</span>
        </div>
        <span className="text-[10px] font-mono text-emerald-400 bg-emerald-950/60 px-1 py-0.2 rounded border border-emerald-800/40">
          LOCAL
        </span>
      </div>
    </aside>
  )
}
