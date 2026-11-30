import React, { useState } from 'react'
import { ExternalLink, Globe, RefreshCw, Search, Send, Sparkles } from 'lucide-react'
import { useApp } from '../../context/AppContext'
import { DesktopBridge } from '../../services/desktopBridge'

interface FetchResult {
  success: boolean
  url?: string
  status_code?: number
  title?: string
  content_type?: string
  text_excerpt?: string
  links?: Array<{ href: string; text: string }>
  latency_ms?: number
  error?: string
}

export const BrowserResearchView: React.FC = () => {
  const { activeModel, sendMessage, setActiveNav } = useApp()
  const [urlInput, setUrlInput] = useState('https://little-sufi.github.io/OMNIFORGE/')
  const [queryInput, setQueryInput] = useState('')
  const [loading, setLoading] = useState(false)
  const [result, setResult] = useState<FetchResult | null>(null)
  const [aiSummary, setAiSummary] = useState<string | null>(null)
  const [summarizing, setSummarizing] = useState(false)

  const handleFetchUrl = async (targetUrl?: string) => {
    const clean = (targetUrl ?? urlInput).trim()
    if (!clean) return
    setUrlInput(clean)
    setLoading(true)
    setAiSummary(null)
    try {
      const res = await DesktopBridge.sidecarFetch('/api/browser/fetch', {
        method: 'POST',
        body: JSON.stringify({ url: clean })
      })
      setResult(await res.json())
    } catch (err: any) {
      setResult({ success: false, url: clean, error: err?.message || 'Fetch error' })
    } finally {
      setLoading(false)
    }
  }

  const handleWebSearch = async () => {
    const q = queryInput.trim()
    if (!q) return
    setLoading(true)
    setAiSummary(null)
    try {
      const res = await DesktopBridge.sidecarFetch('/api/browser/fetch', {
        method: 'POST',
        body: JSON.stringify({ query: q })
      })
      setResult(await res.json())
    } catch (err: any) {
      setResult({ success: false, error: err?.message || 'Search error' })
    } finally {
      setLoading(false)
    }
  }

  const handleSummarizeWithAI = async () => {
    if (!result?.text_excerpt) return
    setSummarizing(true)
    try {
      const res = await DesktopBridge.sidecarFetch('/api/free-cloud/test', {
        method: 'POST',
        body: JSON.stringify({
          model_id: activeModel.id,
          prompt: `Summarize the key factual contents of this fetched webpage (${result.url}) in bullet points:\n\n${result.text_excerpt.slice(0, 4000)}`
        })
      })
      const data = await res.json()
      setAiSummary(data.response || data.error || 'No summary returned.')
    } catch (err: any) {
      setAiSummary(err?.message || 'Failed to summarize.')
    } finally {
      setSummarizing(false)
    }
  }

  return (
    <div className="flex-1 h-full overflow-y-auto p-6 bg-[#090a0d] space-y-5 text-zinc-200">
      <div className="border-b border-[#1f2430] pb-4">
        <h1 className="text-xl font-bold text-zinc-100 flex items-center space-x-2">
          <Globe className="w-5 h-5 text-cyan-400" />
          <span>Live Web Browser Fetch & Research Engine</span>
        </h1>
        <p className="text-xs text-zinc-400 mt-1">
          Fetches live web pages, DOM titles, extracted links, and DuckDuckGo search results server-side without CORS restrictions.
        </p>
      </div>

      {/* Controls */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-3">
        <div className="flex space-x-2">
          <input
            type="text"
            value={urlInput}
            onChange={e => setUrlInput(e.target.value)}
            onKeyDown={e => e.key === 'Enter' && void handleFetchUrl()}
            placeholder="https://example.com"
            className="flex-1 px-3 py-2 rounded-lg bg-zinc-900 border border-zinc-800 text-xs font-mono text-zinc-200 outline-none focus:border-cyan-500"
          />
          <button
            onClick={() => void handleFetchUrl()}
            disabled={loading}
            className="px-4 py-2 rounded-lg bg-cyan-500 hover:bg-cyan-400 text-black font-semibold text-xs flex items-center space-x-1.5"
          >
            <RefreshCw className={`w-3.5 h-3.5 ${loading ? 'animate-spin' : ''}`} />
            <span>Fetch URL</span>
          </button>
        </div>

        <div className="flex space-x-2">
          <input
            type="text"
            value={queryInput}
            onChange={e => setQueryInput(e.target.value)}
            onKeyDown={e => e.key === 'Enter' && void handleWebSearch()}
            placeholder="Search web via DuckDuckGo HTML..."
            className="flex-1 px-3 py-2 rounded-lg bg-zinc-900 border border-zinc-800 text-xs text-zinc-200 outline-none focus:border-cyan-500"
          />
          <button
            onClick={() => void handleWebSearch()}
            disabled={loading || !queryInput.trim()}
            className="px-4 py-2 rounded-lg bg-zinc-800 hover:bg-zinc-700 border border-zinc-700 text-zinc-100 text-xs font-semibold flex items-center space-x-1.5"
          >
            <Search className="w-3.5 h-3.5 text-cyan-400" />
            <span>Web Search</span>
          </button>
        </div>
      </div>

      {/* Output */}
      {result && (
        <div className="space-y-4">
          <div className="p-4 rounded-xl bg-[#0e1015] border border-[#1f2430] space-y-3">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <div className="space-y-0.5 min-w-0">
                <div className="font-semibold text-sm text-zinc-100 truncate">{result.title || result.url}</div>
                <div className="text-[11px] font-mono text-zinc-400 truncate">
                  {result.url} · HTTP {result.status_code ?? 'ERR'} · {result.latency_ms ?? 0} ms
                </div>
              </div>
              <div className="flex items-center space-x-2">
                {result.text_excerpt && (
                  <>
                    <button
                      onClick={() => void handleSummarizeWithAI()}
                      disabled={summarizing}
                      className="px-3 py-1.5 rounded-lg bg-purple-950/70 hover:bg-purple-900/70 border border-purple-700/60 text-purple-200 text-xs font-mono flex items-center space-x-1"
                    >
                      <Sparkles className="w-3.5 h-3.5" />
                      <span>{summarizing ? 'Summarizing...' : 'Summarize with AI'}</span>
                    </button>
                    <button
                      onClick={() => {
                        setActiveNav('workspace')
                        void sendMessage(`Analyze the content from ${result.url}:\n\n${result.text_excerpt?.slice(0, 3000)}`)
                      }}
                      className="px-3 py-1.5 rounded-lg bg-cyan-950 hover:bg-cyan-900 border border-cyan-700/60 text-cyan-300 text-xs font-mono flex items-center space-x-1"
                    >
                      <Send className="w-3.5 h-3.5" />
                      <span>Send to Chat</span>
                    </button>
                  </>
                )}
              </div>
            </div>

            {result.error && (
              <div className="p-2.5 rounded bg-red-950/50 border border-red-800/60 text-red-300 text-xs font-mono">
                {result.error}
              </div>
            )}

            {aiSummary && (
              <div className="p-3 rounded-lg bg-purple-950/20 border border-purple-800/40 text-xs text-zinc-200 whitespace-pre-wrap">
                {aiSummary}
              </div>
            )}

            {result.text_excerpt && (
              <pre className="p-3 rounded-lg bg-black/50 border border-zinc-800 text-xs font-mono text-zinc-300 whitespace-pre-wrap max-h-72 overflow-y-auto">
                {result.text_excerpt}
              </pre>
            )}
          </div>

          {result.links && result.links.length > 0 && (
            <div className="p-4 rounded-xl bg-[#0e1015] border border-[#1f2430] space-y-2">
              <div className="text-xs font-mono text-zinc-400">EXTRACTED LINKS ({result.links.length})</div>
              <div className="grid grid-cols-1 md:grid-cols-2 gap-2 max-h-60 overflow-y-auto">
                {result.links.map((lk, idx) => (
                  <button
                    key={idx}
                    onClick={() => void handleFetchUrl(lk.href)}
                    className="p-2 rounded bg-zinc-900/70 hover:bg-zinc-800 border border-zinc-800 text-left text-xs flex items-center justify-between space-x-2"
                  >
                    <span className="truncate text-cyan-300 font-mono">{lk.text || lk.href}</span>
                    <ExternalLink className="w-3 h-3 text-zinc-500 shrink-0" />
                  </button>
                ))}
              </div>
            </div>
          )}
        </div>
      )}
    </div>
  )
}
