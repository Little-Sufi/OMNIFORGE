import React, { useState } from 'react'
import {
  Wrench,
  Bug,
  ShieldAlert,
  ShieldCheck,
  CheckCircle2,
  XCircle,
  RotateCcw,
  Play,
  FileCode,
  Layers,
  ArrowRight,
  Database,
  Cpu,
  AlertTriangle,
  History,
  Lock,
  GitCommit,
  Check,
  Code2,
  ChevronRight,
  RefreshCw,
  Terminal,
  FileText
} from 'lucide-react'

export type ErrorCategory =
  | 'syntax_error'
  | 'runtime_exception'
  | 'dependency_conflict'
  | 'type_error'
  | 'build_failure'
  | 'database_error'
  | 'api_error'
  | 'configuration_error'
  | 'frontend_rendering_error'
  | 'test_failure'

interface SampleErrorCase {
  id: string
  title: string
  category: ErrorCategory
  file: string
  line: number
  logs: string
  rootCause: string
  confidence: number
  requiresApproval: boolean
  riskLevel: 'low' | 'medium' | 'high'
  originalCode: string
  patchedCode: string
  unifiedDiff: string
  testResult: string
}

const SAMPLE_ERROR_CASES: SampleErrorCase[] = [
  {
    id: 'case-runtime-div0',
    title: 'ZeroDivisionError in math_utils.py',
    category: 'runtime_exception',
    file: 'packages/agent-engine/math_utils.py',
    line: 14,
    logs: `Traceback (most recent call last):
  File "d:/OMNIFORGE/packages/agent-engine/math_utils.py", line 14, in calculate_ratio
    return total_tokens / elapsed_time
ZeroDivisionError: division by zero`,
    rootCause: 'elapsed_time parameter evaluated to 0.0 before ratio computation; missing defensive guard.',
    confidence: 0.94,
    requiresApproval: false,
    riskLevel: 'low',
    originalCode: `def calculate_ratio(total_tokens: int, elapsed_time: float) -> float:
    return total_tokens / elapsed_time`,
    patchedCode: `def calculate_ratio(total_tokens: int, elapsed_time: float) -> float:
    if elapsed_time <= 0:
        return 0.0
    return total_tokens / elapsed_time`,
    unifiedDiff: `--- a/packages/agent-engine/math_utils.py
+++ b/packages/agent-engine/math_utils.py
@@ -13,2 +13,4 @@
 def calculate_ratio(total_tokens: int, elapsed_time: float) -> float:
+    if elapsed_time <= 0:
+        return 0.0
     return total_tokens / elapsed_time`,
    testResult: 'PASSED packages/agent-engine/tests/test_math.py (4 passed in 0.02s)'
  },
  {
    id: 'case-syntax-ts',
    title: 'TS1005: Unexpected Token in auth.ts',
    category: 'syntax_error',
    file: 'apps/web/src/auth.ts',
    line: 28,
    logs: `src/auth.ts(28,12): error TS1005: ';' expected.
  28 |   const token = await verify(rawToken
     |               ^`,
    rootCause: 'Unclosed parenthesis on verify() call caused parsing failure in TypeScript compiler.',
    confidence: 0.98,
    requiresApproval: false,
    riskLevel: 'low',
    originalCode: `export async function getSession(rawToken: string) {
  const token = await verify(rawToken
  return token.sub
}`,
    patchedCode: `export async function getSession(rawToken: string) {
  const token = await verify(rawToken)
  return token.sub
}`,
    unifiedDiff: `--- a/apps/web/src/auth.ts
+++ b/apps/web/src/auth.ts
@@ -27,3 +27,3 @@
 export async function getSession(rawToken: string) {
-  const token = await verify(rawToken
+  const token = await verify(rawToken)
   return token.sub`,
    testResult: '✓ built in 142ms without diagnostic errors'
  },
  {
    id: 'case-database-migration',
    title: 'OperationalError: Missing column in users_table',
    category: 'database_error',
    file: 'db/migrations/004_add_tier.sql',
    line: 3,
    logs: `sqlite3.OperationalError: no such column: organization_tier in SELECT id, email, organization_tier FROM users;`,
    rootCause: 'Query referenced newly introduced organization_tier column before migration 004 ran.',
    confidence: 0.89,
    requiresApproval: true,
    riskLevel: 'high',
    originalCode: `CREATE TABLE IF NOT EXISTS users (
    id TEXT PRIMARY KEY,
    email TEXT UNIQUE
);`,
    patchedCode: `CREATE TABLE IF NOT EXISTS users (
    id TEXT PRIMARY KEY,
    email TEXT UNIQUE,
    organization_tier TEXT DEFAULT 'standard'
);`,
    unifiedDiff: `--- a/db/migrations/004_add_tier.sql
+++ b/db/migrations/004_add_tier.sql
@@ -2,3 +2,4 @@
 CREATE TABLE IF NOT EXISTS users (
     id TEXT PRIMARY KEY,
-    email TEXT UNIQUE
+    email TEXT UNIQUE,
+    organization_tier TEXT DEFAULT 'standard'
 );`,
    testResult: 'PASSED tests/test_db_migration.py (Database schema verified)'
  },
  {
    id: 'case-type-mismatch',
    title: 'TS2322: Type Mismatch in ModelConfig',
    category: 'type_error',
    file: 'packages/ai-engine/src/config.ts',
    line: 52,
    logs: `packages/ai-engine/src/config.ts:52:5 - error TS2322: Type 'string' is not assignable to type 'number'.
52   contextWindow: "128000"`,
    rootCause: 'String literal provided to integer contextWindow property in ModelConfig contract.',
    confidence: 0.95,
    requiresApproval: false,
    riskLevel: 'low',
    originalCode: `const geminiConfig: ModelConfig = {
  id: 'gemini-1.5-pro',
  contextWindow: "128000"
}`,
    patchedCode: `const geminiConfig: ModelConfig = {
  id: 'gemini-1.5-pro',
  contextWindow: 128000
}`,
    unifiedDiff: `--- a/packages/ai-engine/src/config.ts
+++ b/packages/ai-engine/src/config.ts
@@ -51,2 +51,2 @@
   id: 'gemini-1.5-pro',
-  contextWindow: "128000"
+  contextWindow: 128000`,
    testResult: 'tsc --noEmit passed cleanly (0 errors)'
  },
  {
    id: 'case-dependency-conflict',
    title: 'ModuleNotFoundError: No module named httpx',
    category: 'dependency_conflict',
    file: 'pyproject.toml',
    line: 12,
    logs: `ModuleNotFoundError: No module named 'httpx'
  File "omniforge_ai/adapters/openai_adapter.py", line 4, in <module>
    import httpx`,
    rootCause: 'Missing third-party runtime package dependency in project specification.',
    confidence: 0.92,
    requiresApproval: true,
    riskLevel: 'medium',
    originalCode: `dependencies = [
    "pydantic>=2.0",
]`,
    patchedCode: `dependencies = [
    "pydantic>=2.0",
    "httpx>=0.28.0",
]`,
    unifiedDiff: `--- a/pyproject.toml
+++ b/pyproject.toml
@@ -11,2 +11,3 @@
 dependencies = [
     "pydantic>=2.0",
+    "httpx>=0.28.0",
 ]`,
    testResult: 'pip check passed: dependencies satisfied'
  }
]

export const AutonomousRepairView: React.FC = () => {
  const [selectedCase, setSelectedCase] = useState<SampleErrorCase>(SAMPLE_ERROR_CASES[0])
  const [workflowStep, setWorkflowStep] = useState<number>(0)
  const [isExecuting, setIsExecuting] = useState(false)
  const [awaitingApproval, setAwaitingApproval] = useState(false)
  const [attemptCount, setAttemptCount] = useState(1)
  const [maxAttempts, setMaxAttempts] = useState(3)
  const [historyLog, setHistoryLog] = useState<string[]>([])
  const [status, setStatus] = useState<'IDLE' | 'DIAGNOSING' | 'PATCHING' | 'AWAITING_APPROVAL' | 'RESOLVED' | 'ROLLED_BACK'>('IDLE')

  const resetWorkflow = () => {
    setWorkflowStep(0)
    setIsExecuting(false)
    setAwaitingApproval(false)
    setAttemptCount(1)
    setHistoryLog([])
    setStatus('IDLE')
  }

  const handleSelectCase = (c: SampleErrorCase) => {
    setSelectedCase(c)
    resetWorkflow()
  }

  const runAutonomousWorkflow = async () => {
    resetWorkflow()
    setIsExecuting(true)
    setStatus('DIAGNOSING')

    const log = (msg: string) => {
      const time = new Date().toLocaleTimeString()
      setHistoryLog(prev => [...prev, `[${time}] ${msg}`])
    }

    // Step 1: Detect
    setWorkflowStep(1)
    log(`Step 1: Error detected: [${selectedCase.category.toUpperCase()}] ${selectedCase.title}`)
    await new Promise(r => setTimeout(r, 400))

    // Step 2: Capture Logs
    setWorkflowStep(2)
    log(`Step 2: Raw terminal logs captured (${selectedCase.logs.length} bytes).`)
    await new Promise(r => setTimeout(r, 400))

    // Step 3: Analyze Stack Trace
    setWorkflowStep(3)
    log(`Step 3: Stack trace parsed. Deepest user frame: ${selectedCase.file}:${selectedCase.line}`)
    await new Promise(r => setTimeout(r, 450))

    // Step 4: Identify Relevant Source Files
    setWorkflowStep(4)
    log(`Step 4: Source files indexed: ${selectedCase.file}`)
    await new Promise(r => setTimeout(r, 400))

    // Step 5: Investigate Root Cause
    setWorkflowStep(5)
    log(`Step 5: Formulated hypothesis (${(selectedCase.confidence * 100).toFixed(0)}% confidence): ${selectedCase.rootCause}`)
    await new Promise(r => setTimeout(r, 500))

    // Step 6: Generate Candidate Fixes
    setWorkflowStep(6)
    log(`Step 6: Synthesized candidate patch with unified diff. Pre-flight syntax validation PASSED.`)
    await new Promise(r => setTimeout(r, 450))

    // Check Approval Gate
    if (selectedCase.requiresApproval) {
      setWorkflowStep(7)
      setStatus('AWAITING_APPROVAL')
      setAwaitingApproval(true)
      setIsExecuting(false)
      log(`Step 7: [GATE] High-risk / significant change detected (Risk: ${selectedCase.riskLevel}). Paused awaiting user approval.`)
      return
    }

    await applyPatchAndVerify(log)
  }

  const handleUserApprove = async () => {
    setAwaitingApproval(false)
    setIsExecuting(true)
    const log = (msg: string) => {
      const time = new Date().toLocaleTimeString()
      setHistoryLog(prev => [...prev, `[${time}] ${msg}`])
    }
    log(`User APPROVED high-risk patch. Proceeding with application...`)
    await applyPatchAndVerify(log)
  }

  const handleUserReject = () => {
    setAwaitingApproval(false)
    setIsExecuting(false)
    setStatus('ROLLED_BACK')
    const time = new Date().toLocaleTimeString()
    setHistoryLog(prev => [
      ...prev,
      `[${time}] User REJECTED candidate patch. Execution aborted without modifications.`
    ])
  }

  const applyPatchAndVerify = async (log: (msg: string) => void) => {
    // Step 7: Apply Controlled Patch
    setWorkflowStep(7)
    setStatus('PATCHING')
    log(`Step 7: Checkpoint created. Applying patch to ${selectedCase.file}...`)
    await new Promise(r => setTimeout(r, 500))

    // Step 8: Run Regression Tests
    setWorkflowStep(8)
    log(`Step 8: Executing regression test suite: ${selectedCase.testResult}...`)
    await new Promise(r => setTimeout(r, 600))

    // Step 9: Compare Results
    setWorkflowStep(9)
    log(`Step 9: Comparing test results against pre-repair error baseline. Original error is gone.`)
    await new Promise(r => setTimeout(r, 450))

    // Step 10: Accept or Roll Back
    setWorkflowStep(10)
    setStatus('RESOLVED')
    setIsExecuting(false)
    log(`Step 10: Regression verified! Patch ACCEPTED into working tree. Session completed.`)
  }

  const STEPS = [
    { num: 1, label: 'Detect Error' },
    { num: 2, label: 'Capture Logs' },
    { num: 3, label: 'Analyze Stack' },
    { num: 4, label: 'Identify Files' },
    { num: 5, label: 'Root Cause' },
    { num: 6, label: 'Candidate Patch' },
    { num: 7, label: 'Apply Patch' },
    { num: 8, label: 'Regression Test' },
    { num: 9, label: 'Compare Results' },
    { num: 10, label: 'Accept / Rollback' }
  ]

  return (
    <div className="flex-1 h-full overflow-y-auto p-6 bg-[#090a0d] space-y-6 text-zinc-200">
      {/* Header Banner */}
      <div className="flex items-center justify-between border-b border-[#1f2430] pb-4">
        <div>
          <h1 className="text-xl font-bold text-zinc-100 flex items-center space-x-2">
            <Wrench className="w-5 h-5 text-cyan-400" />
            <span>Autonomous Debugging & Repair Engine</span>
            <span className="text-[10px] px-2 py-0.5 rounded bg-cyan-950 text-cyan-400 border border-cyan-800 font-mono">
              10-STAGE REPAIR CYCLE
            </span>
          </h1>
          <p className="text-xs text-zinc-400 mt-1">
            Detects, diagnoses, synthesizes patches, executes regression tests, and guarantees rollback on failure.
          </p>
        </div>

        <div className="flex items-center space-x-3">
          <div className="text-right text-[11px] font-mono text-zinc-400">
            <div>Anti-Loop Guard: <span className="text-emerald-400 font-semibold">Active</span></div>
            <div>Max Attempts: <span className="text-cyan-400 font-semibold">{maxAttempts} attempts</span></div>
          </div>
        </div>
      </div>

      {/* Case Selector Strip */}
      <div className="space-y-2">
        <span className="text-xs font-semibold text-zinc-300 flex items-center space-x-1.5">
          <Bug className="w-3.5 h-3.5 text-amber-400" />
          <span>Select Error Scenario to Debug & Repair:</span>
        </span>

        <div className="grid grid-cols-2 md:grid-cols-5 gap-2">
          {SAMPLE_ERROR_CASES.map(c => {
            const isSelected = selectedCase.id === c.id
            return (
              <button
                key={c.id}
                onClick={() => handleSelectCase(c)}
                className={`p-2.5 rounded-lg border text-left flex flex-col justify-between transition-all ${
                  isSelected
                    ? 'bg-cyan-950/60 border-cyan-500/80 text-cyan-300 shadow-sm'
                    : 'bg-[#0e1015] border-[#1f2430] text-zinc-400 hover:border-zinc-700 hover:text-zinc-200'
                }`}
              >
                <div className="text-[11px] font-semibold truncate">{c.title}</div>
                <div className="flex items-center justify-between mt-2 pt-1 border-t border-zinc-800/60 text-[9px] font-mono">
                  <span className="uppercase text-zinc-400">{c.category.replace('_', ' ')}</span>
                  {c.requiresApproval ? (
                    <span className="text-rose-400">Gate: Req</span>
                  ) : (
                    <span className="text-emerald-400">Auto</span>
                  )}
                </div>
              </button>
            )
          })}
        </div>
      </div>

      {/* 10-Step Workflow Progress Bar */}
      <div className="p-4 rounded-xl bg-[#0c0e12] border border-[#1f2430] space-y-3">
        <div className="flex items-center justify-between">
          <span className="text-xs font-bold text-zinc-200 flex items-center space-x-2">
            <Layers className="w-4 h-4 text-cyan-400" />
            <span>Autonomous Execution Pipeline</span>
          </span>

          <div className="flex items-center space-x-2">
            <button
              onClick={runAutonomousWorkflow}
              disabled={isExecuting || awaitingApproval}
              className="px-3.5 py-1.5 rounded-lg bg-cyan-500 hover:bg-cyan-400 text-black font-semibold text-xs flex items-center space-x-1.5 shadow-glow-cyan transition-all disabled:opacity-50"
            >
              <Play className={`w-3.5 h-3.5 ${isExecuting ? 'animate-spin' : ''}`} />
              <span>{isExecuting ? 'Executing Repair...' : 'Start Autonomous Repair'}</span>
            </button>

            <button
              onClick={resetWorkflow}
              className="p-1.5 rounded-lg bg-zinc-800 hover:bg-zinc-700 text-zinc-400 transition-colors"
              title="Reset"
            >
              <RotateCcw className="w-3.5 h-3.5" />
            </button>
          </div>
        </div>

        {/* 10-Step Visual Flow */}
        <div className="grid grid-cols-5 md:grid-cols-10 gap-1.5 pt-1">
          {STEPS.map(s => {
            const isCompleted = workflowStep > s.num || (workflowStep === 10 && s.num === 10)
            const isCurrent = workflowStep === s.num && !isCompleted
            return (
              <div
                key={s.num}
                className={`p-2 rounded-lg border text-center flex flex-col justify-between transition-all ${
                  isCurrent
                    ? 'bg-cyan-950/80 border-cyan-400 text-cyan-300 animate-pulse'
                    : isCompleted
                    ? 'bg-emerald-950/40 border-emerald-800/80 text-emerald-300'
                    : 'bg-[#12151b] border-zinc-800/60 text-zinc-500'
                }`}
              >
                <div className="text-[10px] font-mono font-bold">
                  {isCompleted ? '✓' : s.num}
                </div>
                <div className="text-[9px] font-medium leading-tight mt-1 truncate">
                  {s.label}
                </div>
              </div>
            )
          })}
        </div>
      </div>

      {/* User Approval Gate Banner */}
      {awaitingApproval && (
        <div className="p-4 rounded-xl bg-gradient-to-r from-amber-950/60 via-red-950/40 to-zinc-900 border border-amber-600/70 space-y-3 animate-pulse">
          <div className="flex items-center space-x-2 text-amber-300 font-bold text-xs">
            <AlertTriangle className="w-4 h-4 text-amber-400" />
            <span>User Approval Required: High-Risk Modification Detected</span>
          </div>
          <p className="text-xs text-zinc-300 leading-relaxed">
            The candidate patch modifies sensitive schema or external dependencies in{' '}
            <code className="text-cyan-300 font-mono">{selectedCase.file}</code>.
            Inspect the proposed unified diff below before granting approval to execute and verify.
          </p>
          <div className="flex items-center space-x-3 pt-1">
            <button
              onClick={handleUserApprove}
              className="px-4 py-1.5 rounded-lg bg-emerald-500 hover:bg-emerald-400 text-black font-semibold text-xs flex items-center space-x-1.5 transition-colors"
            >
              <Check className="w-3.5 h-3.5" />
              <span>Approve Patch & Verify</span>
            </button>
            <button
              onClick={handleUserReject}
              className="px-4 py-1.5 rounded-lg bg-zinc-800 hover:bg-zinc-700 text-rose-300 font-medium text-xs flex items-center space-x-1.5 transition-colors"
            >
              <XCircle className="w-3.5 h-3.5" />
              <span>Reject & Roll Back</span>
            </button>
          </div>
        </div>
      )}

      {/* Main Workspace Split: Diagnostic Details vs Unified Diff */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
        {/* Left Column: Error Logs & Root Cause Analysis */}
        <div className="space-y-4">
          {/* Logs Card */}
          <div className="p-4 rounded-xl bg-[#0c0e12] border border-[#1f2430] space-y-2">
            <div className="flex items-center justify-between text-xs font-semibold text-zinc-200">
              <span className="flex items-center space-x-1.5">
                <Terminal className="w-3.5 h-3.5 text-cyan-400" />
                <span>Captured Error Logs</span>
              </span>
              <span className="text-[10px] text-zinc-400 font-mono">{selectedCase.file}:{selectedCase.line}</span>
            </div>
            <pre className="p-3 rounded-lg bg-[#07080a] border border-zinc-800/80 font-mono text-[11px] text-rose-300 whitespace-pre-wrap overflow-x-auto leading-relaxed">
              {selectedCase.logs}
            </pre>
          </div>

          {/* Root Cause Card */}
          <div className="p-4 rounded-xl bg-[#0c0e12] border border-[#1f2430] space-y-2">
            <div className="flex items-center justify-between text-xs font-semibold text-zinc-200">
              <span className="flex items-center space-x-1.5">
                <Cpu className="w-3.5 h-3.5 text-purple-400" />
                <span>Diagnosed Root Cause</span>
              </span>
              <span className="text-[10px] px-2 py-0.5 rounded bg-purple-950 text-purple-300 border border-purple-800 font-mono">
                {(selectedCase.confidence * 100).toFixed(0)}% CONFIDENCE
              </span>
            </div>
            <p className="text-xs text-zinc-300 leading-relaxed bg-[#07080a] p-3 rounded-lg border border-zinc-800/80">
              {selectedCase.rootCause}
            </p>
          </div>
        </div>

        {/* Right Column: Unified Diff & Test Verification */}
        <div className="space-y-4">
          {/* Unified Diff Preview */}
          <div className="p-4 rounded-xl bg-[#0c0e12] border border-[#1f2430] space-y-2">
            <div className="flex items-center justify-between text-xs font-semibold text-zinc-200">
              <span className="flex items-center space-x-1.5">
                <Code2 className="w-3.5 h-3.5 text-emerald-400" />
                <span>Candidate Patch (Unified Diff)</span>
              </span>
              <span className="text-[10px] text-zinc-400 font-mono">{selectedCase.file}</span>
            </div>
            <pre className="p-3 rounded-lg bg-[#07080a] border border-zinc-800/80 font-mono text-[11px] whitespace-pre-wrap overflow-x-auto leading-relaxed">
              {selectedCase.unifiedDiff.split('\n').map((line, idx) => (
                <div
                  key={idx}
                  className={
                    line.startsWith('+')
                      ? 'text-emerald-400 bg-emerald-950/20'
                      : line.startsWith('-')
                      ? 'text-rose-400 bg-rose-950/20'
                      : 'text-zinc-400'
                  }
                >
                  {line}
                </div>
              ))}
            </pre>
          </div>

          {/* Test & Verification Log */}
          <div className="p-4 rounded-xl bg-[#0c0e12] border border-[#1f2430] space-y-2">
            <div className="flex items-center justify-between text-xs font-semibold text-zinc-200">
              <span className="flex items-center space-x-1.5">
                <ShieldCheck className="w-3.5 h-3.5 text-cyan-400" />
                <span>Audit & Execution Log</span>
              </span>
              <span className="text-[10px] text-zinc-400 font-mono">
                Status: <span className="font-bold text-cyan-400">{status}</span>
              </span>
            </div>
            <div className="p-3 rounded-lg bg-[#07080a] border border-zinc-800/80 font-mono text-[10px] space-y-1 max-h-48 overflow-y-auto">
              {historyLog.length === 0 ? (
                <span className="text-zinc-600">Click "Start Autonomous Repair" to begin the 10-step lifecycle...</span>
              ) : (
                historyLog.map((log, idx) => (
                  <div key={idx} className="text-zinc-300">{log}</div>
                ))
              )}
            </div>
          </div>
        </div>
      </div>
    </div>
  )
}
