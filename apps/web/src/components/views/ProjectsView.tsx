import React, { useState } from 'react'
import { Code, Folder, FolderGit2, GitBranch, Plus } from 'lucide-react'
import { useApp } from '../../context/AppContext'
import { DesktopBridge } from '../../services/desktopBridge'

export const ProjectsView: React.FC = () => {
  const { currentProject, setActiveNav, switchWorkspace } = useApp()
  const [recentProjects, setRecentProjects] = useState([currentProject])
  const [folderInput, setFolderInput] = useState('')
  const [errorMsg, setErrorMsg] = useState<string | null>(null)

  const handleOpenProject = async () => {
    setErrorMsg(null)
    const picked = await DesktopBridge.pickWorkspaceFolder()
    const targetPath = picked || folderInput.trim()
    if (!targetPath) return
    const res = await switchWorkspace(targetPath)
    if (!res.success) {
      setErrorMsg(res.error || 'Could not open folder.')
      return
    }
    setFolderInput('')
  }

  return (
    <div className="flex-1 h-full overflow-y-auto p-6 bg-[#090a0d] space-y-6 text-zinc-200">
      <div className="flex items-center justify-between border-b border-[#1f2430] pb-4 flex-wrap gap-3">
        <div>
          <h1 className="text-xl font-bold text-zinc-100 flex items-center space-x-2">
            <FolderGit2 className="w-5 h-5 text-cyan-400" />
            <span>Project Workspaces</span>
          </h1>
          <p className="text-xs text-zinc-400 mt-1">
            Open and manage local code repositories and unrestricted coding workspaces.
          </p>
        </div>

        <div className="flex items-center space-x-2">
          <input
            type="text"
            value={folderInput}
            onChange={e => setFolderInput(e.target.value)}
            placeholder="Enter directory path..."
            className="px-3 py-1.5 rounded-lg bg-[#11131a] border border-zinc-800 text-xs font-mono text-zinc-200 outline-none focus:border-cyan-500 w-64"
          />
          <button
            onClick={() => void handleOpenProject()}
            className="px-3 py-1.5 rounded-lg bg-cyan-500 hover:bg-cyan-400 text-black font-semibold text-xs flex items-center space-x-1.5"
          >
            <Plus className="w-3.5 h-3.5" />
            <span>Open Project</span>
          </button>
        </div>
      </div>

      {errorMsg && <div className="p-2.5 rounded bg-red-950/50 border border-red-800 text-red-300 text-xs">{errorMsg}</div>}

      <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
        {[currentProject, ...recentProjects.filter(p => p.rootPath !== currentProject.rootPath)].map(proj => {
          const isActive = proj.rootPath === currentProject.rootPath
          return (
            <div
              key={proj.rootPath}
              className={`p-4 rounded-lg border transition-all ${
                isActive ? 'bg-[#12151d] border-cyan-500/50' : 'bg-[#0e1015] border-[#1f2430] hover:border-zinc-700'
              }`}
            >
              <div className="flex items-center justify-between">
                <div className="flex items-center space-x-2">
                  <Folder className={`w-4 h-4 ${isActive ? 'text-cyan-400' : 'text-zinc-500'}`} />
                  <span className="font-semibold text-sm text-zinc-100">{proj.name}</span>
                </div>
                {isActive && (
                  <span className="text-[10px] px-2 py-0.5 rounded bg-cyan-950 text-cyan-300 border border-cyan-800 font-mono">
                    ACTIVE
                  </span>
                )}
              </div>

              <div className="mt-3 text-xs text-zinc-400 font-mono space-y-1">
                <div className="truncate">{proj.rootPath}</div>
                <div className="flex items-center space-x-3 text-zinc-500 text-[11px]">
                  <span className="flex items-center space-x-1">
                    <GitBranch className="w-3 h-3 text-cyan-400" />
                    <span>{proj.gitBranch}</span>
                  </span>
                  <span>• {proj.filesCount} files</span>
                  <span>• {proj.uncommittedChanges} uncommitted</span>
                </div>
              </div>

              <div className="mt-4 pt-3 border-t border-zinc-800/80 flex items-center justify-between text-xs">
                <button
                  onClick={() => {
                    if (!isActive) {
                      setRecentProjects(prev => [proj, ...prev])
                      void switchWorkspace(proj.rootPath)
                    }
                    setActiveNav('workspace')
                  }}
                  className="px-2.5 py-1 rounded bg-zinc-800 hover:bg-zinc-700 text-zinc-200 flex items-center space-x-1"
                >
                  <Code className="w-3 h-3" />
                  <span>Open in Workspace</span>
                </button>
              </div>
            </div>
          )
        })}
      </div>
    </div>
  )
}
