import React, { useState } from 'react'
import { Check, Copy, FileCode, Play, Terminal } from 'lucide-react'

export interface ChatTypographySettings {
  fontFamily: 'inter' | 'jetbrains' | 'fira' | 'system' | 'serif'
  fontSizePx: number
  codeFontSizePx: number
  lineHeight: number
  letterSpacingEm: number
  ligatures: boolean
  compact: boolean
}

export const DEFAULT_CHAT_TYPOGRAPHY: ChatTypographySettings = {
  fontFamily: 'inter',
  fontSizePx: 13.5,
  codeFontSizePx: 12,
  lineHeight: 1.6,
  letterSpacingEm: 0,
  ligatures: true,
  compact: false
}

export function resolveFontFamilyCss(key: ChatTypographySettings['fontFamily']): string {
  switch (key) {
    case 'jetbrains':
      return "'JetBrains Mono', ui-monospace, SFMono-Regular, Menlo, monospace"
    case 'fira':
      return "'Fira Code', 'JetBrains Mono', ui-monospace, monospace"
    case 'serif':
      return "Georgia, Cambria, 'Times New Roman', serif"
    case 'system':
      return "system-ui, -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif"
    default:
      return "'Inter', system-ui, -apple-system, sans-serif"
  }
}

interface RichMessageBodyProps {
  content: string
  typography: ChatTypographySettings
  hasActiveFile: boolean
  onApplyCode?: (code: string) => void
  onRunCommand?: (cmd: string) => void
}

interface BlockSegment {
  kind: 'text' | 'code'
  lang?: string
  content: string
}

function parseSegments(raw: string): BlockSegment[] {
  const segments: BlockSegment[] = []
  const regex = /```([a-zA-Z0-9_+-]*)\n?([\s\S]*?)```/g
  let lastIndex = 0
  let match: RegExpExecArray | null

  while ((match = regex.exec(raw)) !== null) {
    if (match.index > lastIndex) {
      segments.push({ kind: 'text', content: raw.slice(lastIndex, match.index) })
    }
    segments.push({
      kind: 'code',
      lang: (match[1] || 'text').toLowerCase(),
      content: match[2].replace(/\n$/, '')
    })
    lastIndex = regex.lastIndex
  }

  if (lastIndex < raw.length) {
    segments.push({ kind: 'text', content: raw.slice(lastIndex) })
  }
  return segments
}

function renderInlineFormatted(text: string): React.ReactNode[] {
  const tokens = text.split(/(\*\*[^*]+\*\*|`[^`]+`)/g)
  return tokens.map((tok, i) => {
    if (tok.startsWith('**') && tok.endsWith('**') && tok.length > 4) {
      return (
        <strong key={i} className="font-semibold text-zinc-100">
          {tok.slice(2, -2)}
        </strong>
      )
    }
    if (tok.startsWith('`') && tok.endsWith('`') && tok.length > 2) {
      return (
        <code
          key={i}
          className="px-1.5 py-0.5 mx-0.5 rounded bg-zinc-800/90 border border-zinc-700/60 text-cyan-300 font-mono text-[0.9em]"
        >
          {tok.slice(1, -1)}
        </code>
      )
    }
    return <React.Fragment key={i}>{tok}</React.Fragment>
  })
}

export const RichMessageBody: React.FC<RichMessageBodyProps> = ({
  content,
  typography,
  hasActiveFile,
  onApplyCode,
  onRunCommand
}) => {
  const [copiedIdx, setCopiedIdx] = useState<number | null>(null)
  const segments = parseSegments(content)

  const handleCopy = (idx: number, text: string) => {
    void navigator.clipboard.writeText(text)
    setCopiedIdx(idx)
    setTimeout(() => setCopiedIdx(null), 1800)
  }

  return (
    <div
      style={{
        fontFamily: resolveFontFamilyCss(typography.fontFamily),
        fontSize: `${typography.fontSizePx}px`,
        lineHeight: typography.lineHeight,
        letterSpacing: `${typography.letterSpacingEm}em`,
        fontVariantLigatures: typography.ligatures ? 'normal' : 'none'
      }}
      className="space-y-2.5 text-zinc-200 break-words"
    >
      {segments.map((seg, idx) => {
        if (seg.kind === 'code') {
          const isShell = ['bash', 'sh', 'zsh', 'powershell', 'pwsh', 'cmd', 'shell'].includes(seg.lang || '')
          return (
            <div
              key={idx}
              className="rounded-xl border border-[#232938] bg-[#07090e] overflow-hidden shadow-lg my-2"
            >
              <div className="px-3 py-1.5 bg-[#0e121a] border-b border-[#1d2230] flex items-center justify-between text-[10px] font-mono text-zinc-400">
                <div className="flex items-center space-x-1.5">
                  {isShell ? (
                    <Terminal className="w-3 h-3 text-emerald-400" />
                  ) : (
                    <FileCode className="w-3 h-3 text-cyan-400" />
                  )}
                  <span className="uppercase tracking-wider text-zinc-300">{seg.lang || 'code'}</span>
                </div>
                <div className="flex items-center space-x-1.5">
                  <button
                    type="button"
                    onClick={() => handleCopy(idx, seg.content)}
                    className="px-2 py-0.5 rounded bg-zinc-800/80 hover:bg-zinc-700 text-zinc-300 flex items-center space-x-1 transition-colors"
                  >
                    {copiedIdx === idx ? <Check className="w-3 h-3 text-emerald-400" /> : <Copy className="w-3 h-3" />}
                    <span>{copiedIdx === idx ? 'Copied' : 'Copy'}</span>
                  </button>
                  {hasActiveFile && !isShell && onApplyCode && (
                    <button
                      type="button"
                      onClick={() => onApplyCode(seg.content)}
                      className="px-2 py-0.5 rounded bg-cyan-500/15 hover:bg-cyan-500/25 border border-cyan-500/30 text-cyan-300 transition-colors"
                    >
                      Apply to Editor
                    </button>
                  )}
                  {isShell && onRunCommand && (
                    <button
                      type="button"
                      onClick={() => onRunCommand(seg.content)}
                      className="px-2 py-0.5 rounded bg-emerald-500/15 hover:bg-emerald-500/25 border border-emerald-500/30 text-emerald-300 flex items-center space-x-1 transition-colors"
                    >
                      <Play className="w-2.5 h-2.5" />
                      <span>Run</span>
                    </button>
                  )}
                </div>
              </div>
              <pre
                style={{
                  fontFamily: "'JetBrains Mono', 'Fira Code', monospace",
                  fontSize: `${typography.codeFontSizePx}px`,
                  fontVariantLigatures: typography.ligatures ? 'normal' : 'none'
                }}
                className="p-3 overflow-x-auto text-zinc-100 leading-relaxed"
              >
                <code>{seg.content}</code>
              </pre>
            </div>
          )
        }

        const lines = seg.content.split('\n')
        return (
          <div key={idx} className="space-y-1">
            {lines.map((line, lIdx) => {
              const trimmed = line.trim()
              if (!trimmed) return <div key={lIdx} className="h-1" />
              if (trimmed.startsWith('### ')) {
                return (
                  <h4 key={lIdx} className="text-cyan-300 font-semibold pt-1.5 text-[1.04em]">
                    {renderInlineFormatted(trimmed.slice(4))}
                  </h4>
                )
              }
              if (trimmed.startsWith('## ')) {
                return (
                  <h3 key={lIdx} className="text-zinc-100 font-bold pt-2 text-[1.1em] border-b border-zinc-800/60 pb-0.5">
                    {renderInlineFormatted(trimmed.slice(3))}
                  </h3>
                )
              }
              if (trimmed.startsWith('# ')) {
                return (
                  <h2 key={lIdx} className="text-zinc-50 font-bold pt-2 text-[1.18em]">
                    {renderInlineFormatted(trimmed.slice(2))}
                  </h2>
                )
              }
              if (/^[-*•]\s+/.test(trimmed)) {
                return (
                  <div key={lIdx} className="flex items-start space-x-2 pl-2">
                    <span className="text-cyan-400 mt-1 text-[0.75em]">●</span>
                    <div className="flex-1">{renderInlineFormatted(trimmed.replace(/^[-*•]\s+/, ''))}</div>
                  </div>
                )
              }
              if (/^\d+\.\s+/.test(trimmed)) {
                const numMatch = trimmed.match(/^(\d+\.)\s+(.*)$/)
                return (
                  <div key={lIdx} className="flex items-start space-x-2 pl-2">
                    <span className="text-indigo-400 font-mono font-semibold text-[0.9em]">{numMatch?.[1]}</span>
                    <div className="flex-1">{renderInlineFormatted(numMatch?.[2] || trimmed)}</div>
                  </div>
                )
              }
              return <p key={lIdx}>{renderInlineFormatted(line)}</p>
            })}
          </div>
        )
      })}
    </div>
  )
}
