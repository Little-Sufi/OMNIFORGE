import React, { useState } from 'react'
import { CheckCircle2, Code, Folder, FolderGit2, FolderOpen, GitBranch, Plus, Upload } from 'lucide-react'
import { useApp } from '../../context/AppContext'
import { DesktopBridge } from '../../services/desktopBridge'

export const ProjectsView: React.FC = () => {
  const { currentProject, setActiveNav, switchWorkspace } = useApp()
  const [recentProjects, setRecentProjects] = useState([currentProject])
  const [folderInput, setFolderInput] = useState('')
  const [errorMsg, setErrorMsg] = useState<string | null>(null)
  const [statusMsg, setStatusMsg] = useState<string | null>(null)

  const [showPublishModal, setShowPublishModal] = useState(false)
  const [repoUrl, setRepoUrl] = useState('')
  const [branchName, setBranchName] = useState('main')
  const [commitMsg, setCommitMsg] = useState('Publish workspace updates via OMNIFORGE')
  const [ghUser, setGhUser] = useState('')
  const [ghToken, setGhToken] = useState('')
  const [isPublishing, setIsPublishing] = useState(false)

  const handleBrowseFolder = async () => {
    setErrorMsg(null)
    const picked = await DesktopBridge.pickWorkspaceFolder()
    if (!picked) {
      setErrorMsg('No folder selected from OS dialog. Enter path manually if running headless.')
      return
    }
    const res = await switchWorkspace(picked)
    if (!res.success) {
      setErrorMsg(res.error || 'Could not open selected folder.')
      return
    }
    setStatusMsg(`Mounted workspace: ${picked}`)
    setFolderInput('')
  }

  const handleOpenProject = async () => {
    setErrorMsg(null)
    const typed = folderInput.trim()
    const targetPath = typed || (await DesktopBridge.pickWorkspaceFolder())
    if (!targetPath) {
      setErrorMsg('Enter a folder path or click Browse OS Folder.')
      return
    }
    const res = await switchWorkspace(targetPath)
    if (!res.success) {
      setErrorMsg(res.error || 'Could not open folder.')
      return
    }
    setStatusMsg(`Mounted workspace: ${targetPath}`)
    setFolderInput('')
  }

  const handlePublishGithub = async (e: React.FormEvent) => {
    e.preventDefault()
    setErrorMsg(null)
    setStatusMsg(null)
    setIsPublishing(true)
    try {
      const res = await DesktopBridge.sidecarFetch('/api/workspace/git/publish', {
        method: 'POST',
        body: JSON.stringify({
          repo_url: repoUrl.trim(),
          branch: branchName.trim() || 'main',
          commit_message: commitMsg.trim() || 'Update via OMNIFORGE Studio',
          username: ghUser.trim(),
          token: ghToken.trim(),
        })
      })
      const data = await res.json()
      if (!res.ok || !data.success) {
        setErrorMsg(data.error || 'GitHub publish failed.')
      } else {
        setStatusMsg(`Published '${currentProject.name}' to ${data.repo_url} (${data.branch}).`)
        setShowPublishModal(false)
        setGhToken('')
      }
    } catch (err: any) {
      setErrorMsg(err?.message || 'GitHub publish request failed.')
    } finally {
      setIsPublishing(false)
    }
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
            Select any local OS folder as your workspace or publish changes directly to GitHub.
          </p>
        </div>

        <div className="flex items-center space-x-2 flex-wrap gap-2">
          <button
            onClick={() => void handleBrowseFolder()}
            className="px-3 py-1.5 rounded-lg bg-zinc-800 hover:bg-zinc-700 border border-zinc-700 text-cyan-300 font-semibold text-xs flex items-center space-x-1.5"
          >
            <FolderOpen className="w-3.5 h-3.5" />
            <span>Browse OS Folder</span>
          </button>
          <input
            type="text"
            value={folderInput}
            onChange={e => setFolderInput(e.target.value)}
            onKeyDown={e => { if (e.key === 'Enter') void handleOpenProject() }}
            placeholder="/path/to/project folder..."
            className="px-3 py-1.5 rounded-lg bg-[#11131a] border border-zinc-800 text-xs font-mono text-zinc-200 outline-none focus:border-cyan-500 w-56"
          />
          <button
            onClick={() => void handleOpenProject()}
            className="px-3 py-1.5 rounded-lg bg-cyan-500 hover:bg-cyan-400 text-black font-semibold text-xs flex items-center space-x-1.5"
          >
            <Plus className="w-3.5 h-3.5" />
            <span>Open Path</span>
          </button>
          <button
            onClick={() => setShowPublishModal(true)}
            className="px-3 py-1.5 rounded-lg bg-emerald-600 hover:bg-emerald-500 text-black font-semibold text-xs flex items-center space-x-1.5"
          >
            <Upload className="w-3.5 h-3.5" />
            <span>Publish to GitHub</span>
          </button>
        </div>
      </div>

      {statusMsg && (
        <div className="p-2.5 rounded bg-emerald-950/60 border border-emerald-700/60 text-emerald-300 text-xs flex items-center space-x-2">
          <CheckCircle2 className="w-4 h-4 shrink-0" />
          <span>{statusMsg}</span>
        </div>
      )}
      {errorMsg && <div className="p-2.5 rounded bg-red-950/50 border border-red-800 text-red-300 text-xs">{errorMsg}</div>}

      {showPublishModal && (
        <div className="fixed inset-0 z-50 bg-black/75 flex items-center justify-center p-4">
          <form onSubmit={handlePublishGithub} className="w-full max-w-md bg-[#11131a] border border-zinc-700 rounded-xl p-5 space-y-3 text-xs">
            <h2 className="text-sm font-bold text-zinc-100 flex items-center space-x-2">
              <Upload className="w-4 h-4 text-emerald-400" />
              <span>Publish '{currentProject.name}' to GitHub</span>
            </h2>
            <p className="text-[11px] text-zinc-400">
              Commits workspace changes and pushes using your GitHub credentials (token is not saved to .git/config).
            </p>
            <input type="text" value={repoUrl} onChange={e => setRepoUrl(e.target.value)} placeholder="https://github.com/username/repo.git" className="w-full p-2 rounded bg-[#090a0d] border border-zinc-800 font-mono text-zinc-200" required />
            <div className="grid grid-cols-2 gap-2">
              <input type="text" value={branchName} onChange={e => setBranchName(e.target.value)} placeholder="main" className="w-full p-2 rounded bg-[#090a0d] border border-zinc-800 font-mono text-zinc-200" />
              <input type="text" value={ghUser} onChange={e => setGhUser(e.target.value)} placeholder="GitHub username" className="w-full p-2 rounded bg-[#090a0d] border border-zinc-800 font-mono text-zinc-200" />
            </div>
            <input type="password" value={ghToken} onChange={e => setGhToken(e.target.value)} placeholder="GitHub Personal Access Token (PAT)" className="w-full p-2 rounded bg-[#090a0d] border border-zinc-800 font-mono text-zinc-200" />
            <input type="text" value={commitMsg} onChange={e => setCommitMsg(e.target.value)} placeholder="Commit message" className="w-full p-2 rounded bg-[#090a0d] border border-zinc-800 text-zinc-200" />
            <div className="flex justify-end space-x-2 pt-2">
              <button type="button" onClick={() => setShowPublishModal(false)} className="px-3 py-1.5 rounded bg-zinc-800 text-zinc-300">Cancel</button>
              <button type="submit" disabled={isPublishing} className="px-3 py-1.5 rounded bg-emerald-500 text-black font-semibold">{isPublishing ? 'Pushing...' : 'Commit & Push'}</button>
            </div>
          </form>
        </div>
      )}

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
