import React from 'react'
import { Bot, Plus, ShieldCheck, Cpu, Terminal, Sparkles, CheckCircle2, Sliders } from 'lucide-react'
import { useApp } from '../../context/AppContext'

export const AgentsView: React.FC = () => {
  const { agents } = useApp()

  const archetypes = [
    {
      name: 'CodingAgent',
      role: 'Code Synthesis & File Refactoring',
      description: 'Generates and rewrites code files, executes AST block replacements, enforces project conventions.',
      tools: ['read_file', 'write_file', 'edit_file', 'list_directory'],
      modelTier: 'Claude 3.5 Sonnet / GPT-4o',
      status: 'active'
    },
    {
      name: 'PlannerAgent',
      role: 'Task Decomposition & Architecture',
      description: 'Splits complex user instructions into structured dependency DAGs, verifies specifications.',
      tools: ['read_file', 'search_codebase', 'evaluate_dependencies'],
      modelTier: 'DeepSeek-R1 / o3-mini',
      status: 'active'
    },
    {
      name: 'ReviewAgent',
      role: 'AST Analysis & Security Auditor',
      description: 'Verifies code diffs against linters, checks vulnerability patterns, verifies test passes.',
      tools: ['read_file', 'run_linter', 'git_diff'],
      modelTier: 'Claude 3.5 Sonnet / o1',
      status: 'active'
    },
    {
      name: 'TerminalAgent',
      role: 'Sandboxed Shell Execution & Test Supervisor',
      description: 'Runs CLI commands within the path-jailed PTY environment, captures test outputs, diagnoses stack traces.',
      tools: ['run_command', 'read_terminal_output', 'kill_process'],
      modelTier: 'Active Local Coder / Pollinations Free',
      status: 'active'
    },
    {
      name: 'BrowserAgent',
      role: 'Playwright Web Application Inspector',
      description: 'Drives headless Chromium sessions to verify web app renders, captures DOM snapshots, logs network requests.',
      tools: ['playwright_navigate', 'click', 'type', 'screenshot'],
      modelTier: 'Gemini 1.5 Pro / GPT-4o Vision',
      status: 'active'
    },
    {
      name: 'ResearchAgent',
      role: 'Codebase Vector Search & Docs Summarizer',
      description: 'Executes cosine similarity lookups over codebase chunks, parses package documentation.',
      tools: ['search_vector_index', 'find_references'],
      modelTier: 'Local Embeddings + Ollama Llama 3',
      status: 'active'
    }
  ]

  return (
    <div className="flex-1 h-full overflow-y-auto p-6 bg-[#090a0d] space-y-6 text-zinc-200">
      <div className="flex items-center justify-between border-b border-[#1f2430] pb-4">
        <div>
          <h1 className="text-xl font-bold text-zinc-100 flex items-center space-x-2">
            <Bot className="w-5 h-5 text-cyan-400" />
            <span>Agent Archetypes & Roster</span>
          </h1>
          <p className="text-xs text-zinc-400 mt-1">
            Specialized autonomous agents operating with explicit roles, tool bindings, and state machines.
          </p>
        </div>

        <button className="px-3 py-1.5 rounded-lg bg-cyan-500 hover:bg-cyan-400 text-black font-semibold text-xs flex items-center space-x-1.5 shadow-glow-cyan">
          <Plus className="w-3.5 h-3.5" />
          <span>Create Custom Agent</span>
        </button>
      </div>

      <div className="grid grid-cols-2 gap-4">
        {archetypes.map(agent => (
          <div
            key={agent.name}
            className="p-4 rounded-lg bg-[#0e1015] border border-[#1f2430] hover:border-zinc-700 transition-colors space-y-3"
          >
            <div className="flex items-center justify-between">
              <div className="flex items-center space-x-2">
                <span className="font-bold text-sm text-zinc-100 font-mono">{agent.name}</span>
                <span className="text-[10px] text-zinc-400 font-mono">• {agent.role}</span>
              </div>
              <span className="text-[10px] px-2 py-0.5 rounded bg-emerald-950 text-emerald-400 border border-emerald-800 font-mono">
                BUILT-IN
              </span>
            </div>

            <p className="text-xs text-zinc-400 leading-relaxed">{agent.description}</p>

            <div className="space-y-1.5 text-xs font-mono">
              <div className="text-[11px] text-zinc-500">ASSIGNED TOOLS:</div>
              <div className="flex flex-wrap gap-1">
                {agent.tools.map(tool => (
                  <span
                    key={tool}
                    className="px-1.5 py-0.5 rounded bg-zinc-900 border border-zinc-800 text-[10px] text-cyan-400"
                  >
                    {tool}
                  </span>
                ))}
              </div>
            </div>

            <div className="pt-2 border-t border-zinc-800/80 flex items-center justify-between text-xs text-zinc-500 font-mono">
              <span>Model: {agent.modelTier}</span>
              <button className="text-cyan-400 hover:text-cyan-300 flex items-center space-x-1">
                <Sliders className="w-3 h-3" />
                <span>Configure</span>
              </button>
            </div>
          </div>
        ))}
      </div>
    </div>
  )
}
