import React from 'react'
import { GitMerge, Play, Plus, Clock, CheckCircle2 } from 'lucide-react'

export const WorkflowsView: React.FC = () => {
  const workflows = [
    {
      id: 'wf_bug_fix',
      title: 'Autonomous Bug Reproduction & Fix',
      description: 'Decomposes reported issue, runs test suite to reproduce failure, edits source code, verifies test passes.',
      stages: ['Reproduce', 'Synthesize Fix', 'Run Tests', 'Stage Git Commit'],
      estimatedTime: '2-4 mins'
    },
    {
      id: 'wf_refactor',
      title: 'Monorepo Architectural Migration',
      description: 'Extracts legacy code into packages/, updates import paths, runs mypy and tsc across entire workspace.',
      stages: ['AST Scan', 'Package Scaffolding', 'AST Rewrite', 'Typecheck'],
      estimatedTime: '5-10 mins'
    },
    {
      id: 'wf_pr_review',
      title: 'Consensus PR Code Review',
      description: 'Adversarial multi-agent review between Claude and o1, validating security boundaries and edge cases.',
      stages: ['Diff Ingestion', 'Security Audit', 'Consensus Rating', 'Summary Post'],
      estimatedTime: '1-2 mins'
    }
  ]

  return (
    <div className="flex-1 h-full overflow-y-auto p-6 bg-[#090a0d] space-y-6 text-zinc-200">
      <div className="flex items-center justify-between border-b border-[#1f2430] pb-4">
        <div>
          <h1 className="text-xl font-bold text-zinc-100 flex items-center space-x-2">
            <GitMerge className="w-5 h-5 text-cyan-400" />
            <span>Autonomous Engineering Workflows</span>
          </h1>
          <p className="text-xs text-zinc-400 mt-1">
            Pre-configured autonomous recipes orchestrating multi-agent pipelines for common engineering goals.
          </p>
        </div>

        <button className="px-3 py-1.5 rounded-lg bg-cyan-500 hover:bg-cyan-400 text-black font-semibold text-xs flex items-center space-x-1.5 shadow-glow-cyan">
          <Plus className="w-3.5 h-3.5" />
          <span>New Workflow Recipe</span>
        </button>
      </div>

      <div className="space-y-4">
        {workflows.map(wf => (
          <div
            key={wf.id}
            className="p-4 rounded-lg bg-[#0e1015] border border-[#1f2430] space-y-3 hover:border-zinc-700 transition-colors"
          >
            <div className="flex items-center justify-between">
              <span className="font-bold text-sm text-zinc-100">{wf.title}</span>
              <span className="text-[10px] text-zinc-500 font-mono">Est: {wf.estimatedTime}</span>
            </div>

            <p className="text-xs text-zinc-400">{wf.description}</p>

            <div className="flex items-center space-x-2 pt-1">
              {wf.stages.map((stage, idx) => (
                <React.Fragment key={stage}>
                  <span className="px-2 py-1 rounded bg-zinc-900 border border-zinc-800 text-[10px] font-mono text-cyan-300">
                    {stage}
                  </span>
                  {idx < wf.stages.length - 1 && <span className="text-zinc-600 text-xs">➔</span>}
                </React.Fragment>
              ))}
            </div>

            <div className="pt-2 border-t border-zinc-800/80 flex items-center justify-end">
              <button className="px-3 py-1 rounded bg-cyan-500 hover:bg-cyan-400 text-black font-semibold text-xs flex items-center space-x-1 shadow-glow-cyan">
                <Play className="w-3 h-3 fill-black" />
                <span>Execute Workflow</span>
              </button>
            </div>
          </div>
        ))}
      </div>
    </div>
  )
}
