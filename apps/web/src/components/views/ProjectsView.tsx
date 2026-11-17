import React from 'react'
import { FolderGit2, Plus, GitBranch, Folder, RefreshCw, ExternalLink, Code } from 'lucide-react'
import { useApp } from '../../context/AppContext'

export const ProjectsView: React.FC = () => {
  const { currentProject, setActiveNav } = useApp()

  const projects = [
    currentProject,
    {
      id: 'proj_swe_bench',
      name: 'SWE-bench Automation Harness',
      rootPath: 'D:\\Workspaces\\swe-bench-eval',
      gitBranch: 'experiment/claude-vs-ollama',
      uncommittedChanges: 0,
      filesCount: 128,
      lastOpened: '2 hours ago'
    },
    {
      id: 'proj_agent_sdk',
      name: 'Omniforge Agent Python SDK',
      rootPath: 'D:\\Workspaces\\omniforge-sdk',
      gitBranch: 'feat/mcp-connector',
      uncommittedChanges: 5,
      filesCount: 64,
      lastOpened: 'Yesterday'
    }
  ]

  return (
    <div className="flex-1 h-full overflow-y-auto p-6 bg-[#090a0d] space-y-6 text-zinc-200">
      <div className="flex items-center justify-between border-b border-[#1f2430] pb-4">
        <div>
          <h1 className="text-xl font-bold text-zinc-100 flex items-center space-x-2">
            <FolderGit2 className="w-5 h-5 text-cyan-400" />
            <span>Project Workspaces</span>
          </h1>
          <p className="text-xs text-zinc-400 mt-1">
            Manage local code repositories, sandboxed directories, and Git branches.
          </p>
        </div>

        <button className="px-3 py-1.5 rounded-lg bg-cyan-500 hover:bg-cyan-400 text-black font-semibold text-xs flex items-center space-x-1.5 shadow-glow-cyan">
          <Plus className="w-3.5 h-3.5" />
          <span>Open Existing Project</span>
        </button>
      </div>

      <div className="grid grid-cols-2 gap-4">
        {projects.map(proj => {
          const isActive = proj.id === currentProject.id
          return (
            <div
              key={proj.id}
              className={`p-4 rounded-lg border transition-all ${
                isActive
                  ? 'bg-[#12151d] border-cyan-500/50 shadow-glow-cyan'
                  : 'bg-[#0e1015] border-[#1f2430] hover:border-zinc-700'
              }`}
            >
              <div className="flex items-center justify-between">
                <div className="flex items-center space-x-2">
                  <Folder className={`w-4 h-4 ${isActive ? 'text-cyan-400' : 'text-zinc-500'}`} />
                  <span className="font-semibold text-sm text-zinc-100">{proj.name}</span>
                </div>
                {isActive ? (
                  <span className="text-[10px] px-2 py-0.5 rounded bg-cyan-950 text-cyan-300 border border-cyan-800 font-mono">
                    ACTIVE
                  </span>
                ) : (
                  <span className="text-[10px] text-zinc-500 font-mono">{proj.lastOpened}</span>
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
                  <span>• {proj.uncommittedChanges} uncommitted changes</span>
                </div>
              </div>

              <div className="mt-4 pt-3 border-t border-zinc-800/80 flex items-center justify-between text-xs">
                <button
                  onClick={() => setActiveNav('workspace')}
                  className="px-2.5 py-1 rounded bg-zinc-800 hover:bg-zinc-700 text-zinc-200 flex items-center space-x-1 transition-colors"
                >
                  <Code className="w-3 h-3" />
                  <span>Launch in Editor</span>
                </button>
                <span className="text-[10px] text-emerald-400 font-mono">SQLite WAL Ready</span>
              </div>
            </div>
          )
        })}
      </div>
    </div>
  )
}
