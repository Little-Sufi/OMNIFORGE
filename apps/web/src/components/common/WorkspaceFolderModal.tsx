import React, { useEffect, useState } from 'react'
import { ArrowUp, Folder, FolderOpen, HardDrive, Home, Layers, RefreshCw, ShieldAlert, X } from 'lucide-react'
import { DesktopBridge } from '../../services/desktopBridge'
import { useApp } from '../../context/AppContext'

interface DirItem {
  name: string
  path: string
}

interface QuickPath {
  label: string
  path: string
}

interface WorkspaceFolderModalProps {
  isOpen: boolean
  onClose: () => void
  onSelected?: (path: string) => void
}

export const WorkspaceFolderModal: React.FC<WorkspaceFolderModalProps> = ({ isOpen, onClose, onSelected }) => {
  const { currentProject, switchWorkspace } = useApp()
  const [currentDir, setCurrentDir] = useState('')
  const [parentDir, setParentDir] = useState('')
  const [quickPaths, setQuickPaths] = useState<QuickPath[]>([])
  const [directories, setDirectories] = useState<DirItem[]>([])
  const [pathInput, setPathInput] = useState('')
  const [loading, setLoading] = useState(false)
  const [browsingNative, setBrowsingNative] = useState(false)
  const [errorMsg, setErrorMsg] = useState<string | null>(null)

  const loadDirectory = async (target?: string) => {
    setLoading(true)
    setErrorMsg(null)
    try {
      const res = await DesktopBridge.sidecarFetch('/api/workspace/list-dirs', {
        method: 'POST',
        body: JSON.stringify({ path: target ?? '' })
      })
      const data = await res.json()
      if (!res.ok || data.error) {
        setErrorMsg(data.error || 'Could not list directory.')
      } else {
        setCurrentDir(data.current || '')
        setPathInput(data.current || '')
        setParentDir(data.parent || '')
        setQuickPaths(Array.isArray(data.quick_paths) ? data.quick_paths : [])
        setDirectories(Array.isArray(data.directories) ? data.directories : [])
      }
    } catch (err: any) {
      setErrorMsg(err?.message || 'Sidecar directory listing unavailable.')
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    if (isOpen) {
      void loadDirectory(currentProject.rootPath && currentProject.rootPath !== '.' ? currentProject.rootPath : '')
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [isOpen])

  if (!isOpen) return null

  const mountPath = async (targetPath: string) => {
    const clean = targetPath.trim()
    if (!clean) return
    setErrorMsg(null)
    const res = await switchWorkspace(clean)
    if (!res.success) {
      setErrorMsg(res.error || 'Could not switch workspace folder.')
      return
    }
    onSelected?.(clean)
    onClose()
  }

  const handleNativeBrowse = async () => {
    setBrowsingNative(true)
    setErrorMsg(null)
    try {
      const picked = await DesktopBridge.pickWorkspaceFolder()
      if (picked) {
        await mountPath(picked)
        return
      }
      setErrorMsg('No folder picked from native dialog. Select a folder directly below.')
    } finally {
      setBrowsingNative(false)
    }
  }

  return (
    <div className="fixed inset-0 z-50 bg-black/75 backdrop-blur-sm flex items-center justify-center p-4">
      <div className="w-full max-w-2xl bg-[#0e1118] border border-zinc-700/80 rounded-xl shadow-2xl overflow-hidden flex flex-col max-h-[82vh] text-zinc-200">
        {/* Header */}
        <div className="flex items-center justify-between px-4 py-3 border-b border-zinc-800 bg-[#121620]">
          <div className="flex items-center space-x-2">
            <Layers className="w-4 h-4 text-cyan-400" />
            <span className="font-semibold text-sm text-zinc-100">Select Project Workspace Folder</span>
          </div>
          <div className="flex items-center space-x-2">
            <button
              type="button"
              onClick={() => void handleNativeBrowse()}
              disabled={browsingNative}
              className="px-2.5 py-1 rounded bg-zinc-800 hover:bg-zinc-700 border border-zinc-700 text-[11px] font-mono text-cyan-300 flex items-center space-x-1"
            >
              <FolderOpen className="w-3 h-3" />
              <span>{browsingNative ? 'Opening OS Dialog...' : 'OS File Dialog'}</span>
            </button>
            <button type="button" onClick={onClose} className="p-1 rounded hover:bg-zinc-800 text-zinc-400 hover:text-zinc-100">
              <X className="w-4 h-4" />
            </button>
          </div>
        </div>

        {/* Manual Path Bar */}
        <form
          onSubmit={e => {
            e.preventDefault()
            void mountPath(pathInput)
          }}
          className="px-4 py-2.5 border-b border-zinc-800/80 bg-[#0b0d13] flex items-center space-x-2"
        >
          <button
            type="button"
            disabled={!parentDir || loading}
            onClick={() => parentDir && void loadDirectory(parentDir)}
            title="Go to parent directory"
            className="p-1.5 rounded bg-zinc-900 hover:bg-zinc-800 border border-zinc-700 text-zinc-300 disabled:opacity-40"
          >
            <ArrowUp className="w-3.5 h-3.5" />
          </button>
          <input
            type="text"
            value={pathInput}
            onChange={e => setPathInput(e.target.value)}
            placeholder="/path/to/project"
            className="flex-1 px-3 py-1.5 rounded bg-[#07090d] border border-zinc-700 text-zinc-100 font-mono text-xs outline-none focus:border-cyan-500"
          />
          <button
            type="button"
            onClick={() => void loadDirectory(pathInput)}
            className="px-2.5 py-1.5 rounded bg-zinc-800 hover:bg-zinc-700 border border-zinc-700 text-xs text-zinc-200 flex items-center space-x-1"
          >
            <RefreshCw className={`w-3 h-3 ${loading ? 'animate-spin text-cyan-400' : ''}`} />
            <span>Browse</span>
          </button>
          <button type="submit" className="px-3 py-1.5 rounded bg-cyan-500 hover:bg-cyan-400 text-black font-semibold text-xs">
            Open This Folder
          </button>
        </form>

        {/* Quick Shortcuts */}
        {quickPaths.length > 0 && (
          <div className="px-4 py-2 border-b border-zinc-800/60 bg-[#0c0f16] flex items-center flex-wrap gap-1.5">
            {quickPaths.map(q => (
              <button
                key={q.path + q.label}
                type="button"
                onClick={() => void loadDirectory(q.path)}
                className={`px-2 py-0.5 rounded text-[11px] font-mono border flex items-center space-x-1 transition-colors ${
                  currentDir === q.path
                    ? 'bg-cyan-950/60 border-cyan-700 text-cyan-300'
                    : 'bg-zinc-900/80 border-zinc-800 text-zinc-300 hover:border-zinc-700'
                }`}
              >
                {q.label === 'Home' ? <Home className="w-3 h-3 text-cyan-400" /> : <HardDrive className="w-3 h-3 text-zinc-400" />}
                <span>{q.label}</span>
              </button>
            ))}
          </div>
        )}

        {/* Directory List */}
        <div className="flex-1 overflow-y-auto p-3 space-y-1">
          {errorMsg && (
            <div className="p-2.5 rounded-lg bg-red-950/50 border border-red-800/60 text-red-300 text-xs flex items-center space-x-2 mb-2">
              <ShieldAlert className="w-4 h-4 shrink-0" />
              <span>{errorMsg}</span>
            </div>
          )}

          {loading ? (
            <div className="py-10 text-center text-xs font-mono text-zinc-500">Scanning host directories...</div>
          ) : directories.length === 0 ? (
            <div className="py-8 text-center text-xs font-mono text-zinc-500">
              No subdirectories in {currentDir || '/'}. Click &ldquo;Open This Folder&rdquo; above to mount it.
            </div>
          ) : (
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-1.5">
              {directories.map(dir => (
                <div
                  key={dir.path}
                  className="flex items-center justify-between px-2.5 py-2 rounded-lg bg-zinc-900/50 hover:bg-zinc-800/80 border border-zinc-800/80 hover:border-cyan-500/40 group transition-colors"
                >
                  <button
                    type="button"
                    onClick={() => void loadDirectory(dir.path)}
                    className="flex items-center space-x-2 flex-1 min-w-0 text-left"
                    title={`Open into ${dir.path}`}
                  >
                    <Folder className="w-4 h-4 text-cyan-400 shrink-0" />
                    <span className="font-mono text-xs text-zinc-200 truncate">{dir.name}</span>
                  </button>
                  <button
                    type="button"
                    onClick={() => void mountPath(dir.path)}
                    className="px-2 py-0.5 rounded bg-cyan-500/15 hover:bg-cyan-500 text-cyan-300 hover:text-black text-[10px] font-mono shrink-0 ml-2 transition-colors"
                  >
                    Select
                  </button>
                </div>
              ))}
            </div>
          )}
        </div>
      </div>
    </div>
  )
}
