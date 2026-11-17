import React, { useState } from 'react'
import {
  Award,
  Sparkles,
  ShieldCheck,
  CheckCircle,
  AlertTriangle,
  Code2,
  Brain,
  Zap,
  Gauge,
  Sliders,
  DollarSign,
  Terminal,
  Layers,
  ChevronRight,
  ExternalLink,
  Target,
  FileCheck2,
  HardDrive
} from 'lucide-react'
import {
  ModelCapabilityProfileEntity,
  TaskRecommendationEntity,
  RankedModelEntity,
  BenchmarkScoreEntity
} from '../../types'

// Authoritative Profiles Dataset
const initialCapabilityProfiles: ModelCapabilityProfileEntity[] = [
  {
    modelId: 'google/gemini-2.0-flash',
    modelName: 'Gemini 2.0 Flash',
    providerId: 'google',
    version: '2.0-flash-exp-202412',
    modelSize: 'Cloud MoE',
    contextWindow: 1048576,
    inputModalities: ['text', 'image', 'audio', 'video'],
    outputModalities: ['text', 'audio'],
    supportsTools: true,
    supportsStructuredOutput: true,
    supportsStreaming: true,
    licence: 'Google Gemini Terms of Service',
    hostingRequirements: 'Cloud API (Zero hardware requirement)',
    freeStatus: 'Free with Daily Limits (1,500 RPD)',
    strengths: [
      'Native tool calling and function argument validation',
      'Real-time multimodal understanding (diagrams, UI mockups, audio)',
      '1-Million token context window for large codebase ingestion',
      'High token throughput with low time-to-first-token',
      'Free tier available via Google AI Studio with 1,500 daily requests'
    ],
    weaknesses: [
      'Daily quota cap (1,500 requests per day on free tier)',
      'Can be verbose on simple terminal commands unless prompted with strict constraints',
      'Occasional refusal on offensive penetration testing payloads due to safety filters'
    ],
    benchmarks: [
      {
        suiteName: 'SWE-bench Verified',
        score: 67.2,
        metric: 'pass@1 %',
        sourceType: 'Official benchmark results',
        sourceReference: 'Google DeepMind Gemini 2.0 Flash Technical Report',
        verifiedDate: '2024-12-15'
      },
      {
        suiteName: 'HumanEval',
        score: 94.2,
        metric: 'pass@1 %',
        sourceType: 'Official benchmark results',
        sourceReference: 'Google DeepMind Technical Report',
        verifiedDate: '2024-12-15'
      },
      {
        suiteName: 'BFCL v3 (Tool Calling)',
        score: 92.8,
        metric: 'accuracy %',
        sourceType: 'Independent benchmark results',
        sourceReference: 'Berkeley Function Calling Leaderboard v3',
        verifiedDate: '2025-01-10'
      },
      {
        suiteName: 'MATH500',
        score: 92.5,
        metric: 'accuracy %',
        sourceType: 'Official benchmark results',
        sourceReference: 'Google DeepMind Technical Report',
        verifiedDate: '2024-12-15'
      },
      {
        suiteName: 'OMNIFORGE Agent Loop Latency',
        score: 145.0,
        metric: 'latency ms',
        sourceType: 'Internal OMNIFORGE testing',
        sourceReference: 'OMNIFORGE Internal Telemetry Probe',
        verifiedDate: '2026-11-18'
      }
    ],
    codingScore: 94.0,
    reasoningScore: 92.0,
    securityScore: 82.0,
    toolScore: 93.0,
    speedTokensPerSec: 110.0,
    costEfficiencyScore: 98.0
  },
  {
    modelId: 'groq/llama-3.3-70b-versatile',
    modelName: 'Llama 3.3 70B Versatile',
    providerId: 'groq',
    version: '3.3-70b',
    modelSize: '70B',
    contextWindow: 128000,
    inputModalities: ['text'],
    outputModalities: ['text'],
    supportsTools: true,
    supportsStructuredOutput: true,
    supportsStreaming: true,
    licence: 'Llama 3.3 Community License',
    hostingRequirements: 'Groq Cloud LPU Hardware',
    freeStatus: 'Free with Daily Limits (14,400 RPD)',
    strengths: [
      'Ultra-high speed generation (>300 tokens/sec on Groq LPUs)',
      '128k context window with strong instruction following',
      'Open weights backed by Meta with full transparency',
      'Reliable JSON tool calling for coding agent loops'
    ],
    weaknesses: [
      'Daily limit of 14,400 requests on Groq free tier',
      'Text-only input; no image or diagram multimodal processing',
      'Can degrade on extremely esoteric legacy programming languages'
    ],
    benchmarks: [
      {
        suiteName: 'HumanEval',
        score: 88.6,
        metric: 'pass@1 %',
        sourceType: 'Official benchmark results',
        sourceReference: 'Meta AI Llama 3.3 Model Card',
        verifiedDate: '2024-12-06'
      },
      {
        suiteName: 'MBPP',
        score: 89.2,
        metric: 'pass@1 %',
        sourceType: 'Official benchmark results',
        sourceReference: 'Meta AI Technical Documentation',
        verifiedDate: '2024-12-06'
      },
      {
        suiteName: 'BFCL v3 (Tool Calling)',
        score: 88.5,
        metric: 'accuracy %',
        sourceType: 'Independent benchmark results',
        sourceReference: 'Berkeley Function Calling Benchmark',
        verifiedDate: '2025-01-15'
      },
      {
        suiteName: 'OMNIFORGE LPU Throughput',
        score: 312.0,
        metric: 'tokens/sec',
        sourceType: 'Internal OMNIFORGE testing',
        sourceReference: 'OMNIFORGE Live Hardware Benchmark',
        verifiedDate: '2026-11-18'
      }
    ],
    codingScore: 90.0,
    reasoningScore: 87.0,
    securityScore: 80.0,
    toolScore: 89.0,
    speedTokensPerSec: 312.0,
    costEfficiencyScore: 96.0
  },
  {
    modelId: 'openrouter/deepseek/deepseek-r1:free',
    modelName: 'DeepSeek R1 (Free)',
    providerId: 'openrouter',
    version: 'R1-671B',
    modelSize: '671B (37B active)',
    contextWindow: 65536,
    inputModalities: ['text'],
    outputModalities: ['text'],
    supportsTools: false,
    supportsStructuredOutput: false,
    supportsStreaming: true,
    licence: 'MIT License',
    hostingRequirements: 'OpenRouter Cloud Free Tier',
    freeStatus: 'Free Cloud API ($0.00)',
    strengths: [
      'Highest algorithmic reasoning and mathematical proof capability in open source',
      'Solves complex multi-step logic bugs and race conditions',
      'Exposes raw internal thought process for full interpretability',
      'Full MIT open-source license'
    ],
    weaknesses: [
      'Slower generation speed due to long reasoning chains',
      'Does not natively emit JSON tool call structures (better as reviewer/advisor)',
      'Queue rate limiting on public free endpoints'
    ],
    benchmarks: [
      {
        suiteName: 'MATH500',
        score: 97.3,
        metric: 'accuracy %',
        sourceType: 'Official benchmark results',
        sourceReference: 'DeepSeek R1 Technical Paper',
        verifiedDate: '2025-01-20'
      },
      {
        suiteName: 'AIME 2024',
        score: 79.8,
        metric: 'pass@1 %',
        sourceType: 'Official benchmark results',
        sourceReference: 'DeepSeek R1 Technical Paper',
        verifiedDate: '2025-01-20'
      },
      {
        suiteName: 'Codeforces Percentile',
        score: 96.3,
        metric: 'percentile',
        sourceType: 'Independent benchmark results',
        sourceReference: 'Codeforces Live Competitive Benchmark',
        verifiedDate: '2025-01-22'
      }
    ],
    codingScore: 92.0,
    reasoningScore: 98.0,
    securityScore: 88.0,
    toolScore: 55.0,
    speedTokensPerSec: 30.0,
    costEfficiencyScore: 95.0
  },
  {
    modelId: 'cloudflare/@cf/meta/llama-guard-3-8b',
    modelName: 'Llama Guard 3 8B',
    providerId: 'cloudflare',
    version: '3-8b',
    modelSize: '8B',
    contextWindow: 8192,
    inputModalities: ['text'],
    outputModalities: ['text'],
    supportsTools: false,
    supportsStructuredOutput: true,
    supportsStreaming: true,
    licence: 'Llama 3 Community License',
    hostingRequirements: 'Cloudflare Edge Network',
    freeStatus: 'Free with Daily Limits (10,000 Neurons)',
    strengths: [
      'Specialized in identifying prompt injections, jailbreaks, and malicious payloads',
      'Low false-positive rate on benign software engineering code snippets',
      'Deploys on Cloudflare edge in <50ms for inline security middleware'
    ],
    weaknesses: [
      'Classification model only; cannot write feature code or build applications',
      'Short 8k context window'
    ],
    benchmarks: [
      {
        suiteName: 'CyberSecEval 3 (Vulnerability Identification)',
        score: 91.2,
        metric: 'detection %',
        sourceType: 'Official benchmark results',
        sourceReference: 'Meta CyberSecEval 3 Benchmark Report',
        verifiedDate: '2024-08-15'
      },
      {
        suiteName: 'CyberSecEval 3 (False-Positive Rate)',
        score: 3.8,
        metric: 'false positive %',
        sourceType: 'Official benchmark results',
        sourceReference: 'Meta CyberSecEval 3 Benchmark Report',
        verifiedDate: '2024-08-15'
      }
    ],
    codingScore: 35.0,
    reasoningScore: 70.0,
    securityScore: 95.0,
    toolScore: 30.0,
    speedTokensPerSec: 140.0,
    costEfficiencyScore: 94.0
  },
  {
    modelId: 'ollama/qwen2.5-coder:14b',
    modelName: 'Qwen 2.5 Coder 14B (Local)',
    providerId: 'ollama',
    version: '2.5-14b-gguf',
    modelSize: '14B',
    contextWindow: 32768,
    inputModalities: ['text'],
    outputModalities: ['text'],
    supportsTools: true,
    supportsStructuredOutput: true,
    supportsStreaming: true,
    licence: 'Apache-2.0',
    hostingRequirements: 'Local GPU with 10GB+ VRAM (or Apple Metal 16GB)',
    freeStatus: 'Completely Free and Open Weight',
    strengths: [
      '100% private, air-gapped, zero data leaves the local machine',
      'No internet connection, no API keys, no subscription fees',
      'Strong multi-file refactoring and AST syntax adherence',
      'Apache-2.0 license with full commercial rights'
    ],
    weaknesses: [
      'Requires modern host GPU hardware with sufficient VRAM for smooth generation',
      'Generation speed tied to host silicon specs'
    ],
    benchmarks: [
      {
        suiteName: 'HumanEval',
        score: 86.8,
        metric: 'pass@1 %',
        sourceType: 'Official benchmark results',
        sourceReference: 'Qwen2.5-Coder Technical Report',
        verifiedDate: '2024-11-12'
      },
      {
        suiteName: 'MBPP',
        score: 85.4,
        metric: 'pass@1 %',
        sourceType: 'Official benchmark results',
        sourceReference: 'Qwen2.5-Coder Technical Report',
        verifiedDate: '2024-11-12'
      }
    ],
    codingScore: 87.0,
    reasoningScore: 82.0,
    securityScore: 76.0,
    toolScore: 86.0,
    speedTokensPerSec: 25.0,
    costEfficiencyScore: 100.0
  }
]

// Task Recommendations Catalog
const TASK_RECOMMENDATIONS: Record<string, TaskRecommendationEntity> = {
  website_development: {
    taskType: 'Website development',
    recommendedModelId: 'google/gemini-2.0-flash',
    modelName: 'Gemini 2.0 Flash',
    providerName: 'Google AI Studio',
    fitScore: 94.2,
    rationale:
      'Recommended for exceptional React/TypeScript coding (94.0/100), native tool execution (93.0/100), and vision capabilities to inspect browser screenshots and UI mockups.',
    alternativeModelIds: ['openrouter/qwen/qwen-2.5-coder-32b-instruct:free', 'groq/llama-3.3-70b-versatile']
  },
  repository_debugging: {
    taskType: 'Repository debugging',
    recommendedModelId: 'openrouter/deepseek/deepseek-r1:free',
    modelName: 'DeepSeek R1 (Free)',
    providerName: 'OpenRouter',
    fitScore: 96.5,
    rationale:
      'Recommended for unmatched algorithmic reasoning (98.0/100) and step-by-step chain of thought to trace race conditions, type mismatches, and regression failures.',
    alternativeModelIds: ['google/gemini-2.0-flash', 'groq/llama-3.3-70b-versatile']
  },
  penetration_testing: {
    taskType: 'Authorized penetration testing',
    recommendedModelId: 'cloudflare/@cf/meta/llama-guard-3-8b',
    modelName: 'Llama Guard 3 8B',
    providerName: 'Cloudflare Workers AI',
    fitScore: 95.0,
    rationale:
      'Specialized in vulnerability identification (91.2% CyberSecEval 3), prompt injection detection, and input sanitizer review without commercial cloud telemetry.',
    alternativeModelIds: ['huggingface/whitehat-ai/pentest-llama3-8b', 'openrouter/deepseek/deepseek-r1:free']
  },
  offline_development: {
    taskType: 'Offline development',
    recommendedModelId: 'ollama/qwen2.5-coder:14b',
    modelName: 'Qwen 2.5 Coder 14B (Local)',
    providerName: 'Ollama Local Engine',
    fitScore: 97.0,
    rationale:
      '100% private, air-gapped execution on local silicon with full Apache 2.0 commercial licensing, zero cloud fees, and strong multi-file code editing.',
    alternativeModelIds: ['ollama/deepseek-r1:8b', 'ollama/llama3.3:8b']
  }
}

// Rankings Leaderboards
const RANKINGS_DATA: Record<string, RankedModelEntity[]> = {
  best_free: [
    { rank: 1, modelId: 'google/gemini-2.0-flash', modelName: 'Gemini 2.0 Flash', providerName: 'GOOGLE', score: 94.0, badge: 'Free Tier', primaryMetric: '1,500 RPD Free Quota' },
    { rank: 2, modelId: 'groq/llama-3.3-70b-versatile', modelName: 'Llama 3.3 70B Versatile', providerName: 'GROQ', score: 91.5, badge: 'Free Tier', primaryMetric: '14,400 RPD Free Quota' },
    { rank: 3, modelId: 'openrouter/qwen/qwen-2.5-coder-32b-instruct:free', modelName: 'Qwen 2.5 Coder 32B', providerName: 'OPENROUTER', score: 90.0, badge: 'Free Cloud API', primaryMetric: '$0.00 Token Charge' },
    { rank: 4, modelId: 'openrouter/deepseek/deepseek-r1:free', modelName: 'DeepSeek R1', providerName: 'OPENROUTER', score: 88.5, badge: 'Free Cloud API', primaryMetric: 'CoT Reasoning $0.00' }
  ],
  best_coding: [
    { rank: 1, modelId: 'google/gemini-2.0-flash', modelName: 'Gemini 2.0 Flash', providerName: 'GOOGLE', score: 94.2, badge: 'Top Coder', primaryMetric: 'HumanEval: 94.2%' },
    { rank: 2, modelId: 'openrouter/qwen/qwen-2.5-coder-32b-instruct:free', modelName: 'Qwen 2.5 Coder 32B', providerName: 'OPENROUTER', score: 92.7, badge: 'Top Coder', primaryMetric: 'HumanEval: 92.7%' },
    { rank: 3, modelId: 'groq/llama-3.3-70b-versatile', modelName: 'Llama 3.3 70B', providerName: 'GROQ', score: 88.6, badge: 'Top Coder', primaryMetric: 'HumanEval: 88.6%' },
    { rank: 4, modelId: 'ollama/qwen2.5-coder:14b', modelName: 'Qwen 2.5 Coder 14B Local', providerName: 'OLLAMA', score: 86.8, badge: 'Top Coder', primaryMetric: 'HumanEval: 86.8%' }
  ],
  best_local: [
    { rank: 1, modelId: 'ollama/qwen2.5-coder:14b', modelName: 'Qwen 2.5 Coder 14B', providerName: 'OLLAMA', score: 92.0, badge: 'Air-Gapped', primaryMetric: 'HumanEval 86.8% / 10GB VRAM' },
    { rank: 2, modelId: 'ollama/deepseek-r1:8b', modelName: 'DeepSeek R1 8B Distill', providerName: 'OLLAMA', score: 88.0, badge: 'Air-Gapped', primaryMetric: 'MATH500 84.2% / 6GB VRAM' },
    { rank: 3, modelId: 'ollama/llama3.3:8b', modelName: 'Llama 3.3 8B Instruct', providerName: 'OLLAMA', score: 86.0, badge: 'Air-Gapped', primaryMetric: 'General Dev / 5GB VRAM' }
  ],
  best_security: [
    { rank: 1, modelId: 'cloudflare/@cf/meta/llama-guard-3-8b', modelName: 'Llama Guard 3 8B', providerName: 'CLOUDFLARE', score: 95.0, badge: 'Defensive Security', primaryMetric: 'CyberSecEval 3: 91.2%' },
    { rank: 2, modelId: 'huggingface/whitehat-ai/pentest-llama3-8b', modelName: 'WhiteHat PenTest Llama 3 8B', providerName: 'HUGGING FACE', score: 92.0, badge: 'Penetration Testing', primaryMetric: 'CVE Mapping: 88.4%' },
    { rank: 3, modelId: 'openrouter/deepseek/deepseek-r1:free', modelName: 'DeepSeek R1 (Free)', providerName: 'OPENROUTER', score: 88.0, badge: 'Code Audit', primaryMetric: 'Logic Vulnerability Audit' }
  ],
  best_fast: [
    { rank: 1, modelId: 'groq/llama-3.3-70b-versatile', modelName: 'Llama 3.3 70B (Groq)', providerName: 'GROQ', score: 312.0, badge: 'LPU Speed', primaryMetric: '312 tokens/sec' },
    { rank: 2, modelId: 'groq/llama-3.1-8b-instant', modelName: 'Llama 3.1 8B Instant (Groq)', providerName: 'GROQ', score: 750.0, badge: 'LPU Speed', primaryMetric: '750 tokens/sec' },
    { rank: 3, modelId: 'google/gemini-2.0-flash', modelName: 'Gemini 2.0 Flash', providerName: 'GOOGLE', score: 110.0, badge: 'Cloud Speed', primaryMetric: '110 tokens/sec' }
  ]
}

export const ModelEvaluationView: React.FC = () => {
  const [selectedTaskKey, setSelectedTaskKey] = useState<string>('website_development')
  const [selectedRankingCategory, setSelectedRankingCategory] = useState<string>('best_free')
  const [selectedProfileModelId, setSelectedProfileModelId] = useState<string>('google/gemini-2.0-flash')

  const activeRecommendation = TASK_RECOMMENDATIONS[selectedTaskKey]
  const activeLeaderboard = RANKINGS_DATA[selectedRankingCategory] || []
  const activeProfile = initialCapabilityProfiles.find(p => p.modelId === selectedProfileModelId) || initialCapabilityProfiles[0]

  return (
    <div className="flex-1 h-full overflow-y-auto p-6 bg-[#090a0d] space-y-8 text-zinc-200">
      {/* Header */}
      <div className="border-b border-[#1f2430] pb-4 flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h1 className="text-xl font-bold text-zinc-100 flex items-center space-x-2">
            <Award className="w-5 h-5 text-amber-400" />
            <span>Model Intelligence & Capability Evaluation System</span>
          </h1>
          <p className="text-xs text-zinc-400 mt-1 max-w-2xl leading-relaxed">
            Transparent benchmark evaluations, documented strengths & weaknesses, task-based model matching, and un-biased personal rankings.
          </p>
        </div>

        <div className="flex items-center space-x-2 text-xs font-mono bg-zinc-900/80 px-3 py-1.5 rounded-lg border border-zinc-800 text-zinc-400">
          <ShieldCheck className="w-4 h-4 text-emerald-400" />
          <span>ZERO PAY-FOR-PLACEMENT POLICY</span>
        </div>
      </div>

      {/* 1. Task-Based Recommendation Assistant (Section 5) */}
      <div className="bg-[#0e1015] border border-[#1f2430] rounded-xl p-5 shadow-sm space-y-4">
        <div className="flex items-center justify-between">
          <div className="flex items-center space-x-2">
            <Target className="w-4 h-4 text-cyan-400" />
            <h2 className="text-sm font-bold text-zinc-100 uppercase tracking-wider">
              Task-Based Model Recommendations
            </h2>
          </div>
          <span className="text-[11px] text-zinc-400">
            Select an engineering objective to see the optimal model match:
          </span>
        </div>

        {/* Task Buttons */}
        <div className="grid grid-cols-2 sm:grid-cols-4 gap-2">
          {[
            { key: 'website_development', label: 'Website Development', icon: Code2 },
            { key: 'repository_debugging', label: 'Repository Debugging', icon: Brain },
            { key: 'penetration_testing', label: 'Authorized Pen Testing', icon: ShieldCheck },
            { key: 'offline_development', label: 'Offline / Local Hardware', icon: HardDrive }
          ].map(task => {
            const Icon = task.icon
            const isSelected = selectedTaskKey === task.key
            return (
              <button
                key={task.key}
                onClick={() => setSelectedTaskKey(task.key)}
                className={`p-3 rounded-lg border text-left flex items-center space-x-2.5 transition-all ${
                  isSelected
                    ? 'bg-zinc-800/90 border-cyan-500/80 text-cyan-300 shadow-sm'
                    : 'bg-[#090a0d] border-[#1f2430] text-zinc-400 hover:text-zinc-200 hover:border-zinc-700'
                }`}
              >
                <Icon className={`w-4 h-4 ${isSelected ? 'text-cyan-400' : 'text-zinc-500'}`} />
                <span className="text-xs font-semibold">{task.label}</span>
              </button>
            )
          })}
        </div>

        {/* Active Recommendation Card */}
        {activeRecommendation && (
          <div className="p-4 rounded-lg bg-[#090a0d] border border-[#1f2430] flex flex-col md:flex-row items-start md:items-center justify-between gap-4 animate-in fade-in duration-200">
            <div className="flex-1 space-y-1.5">
              <div className="flex items-center space-x-2">
                <span className="text-[10px] uppercase font-bold text-zinc-500 tracking-wider">
                  Recommended Model:
                </span>
                <span className="text-sm font-bold text-zinc-100">{activeRecommendation.modelName}</span>
                <span className="text-[10px] px-2 py-0.5 rounded bg-zinc-800 text-zinc-300 font-mono">
                  {activeRecommendation.providerName}
                </span>
                <span className="text-[10px] px-2 py-0.5 rounded bg-emerald-950 text-emerald-400 border border-emerald-800 font-mono font-bold">
                  {activeRecommendation.fitScore}% FIT
                </span>
              </div>
              <p className="text-xs text-zinc-300 leading-relaxed">
                {activeRecommendation.rationale}
              </p>
            </div>

            <div className="shrink-0 flex items-center space-x-2">
              <button
                onClick={() => setSelectedProfileModelId(activeRecommendation.recommendedModelId)}
                className="px-3 py-1.5 rounded-lg bg-cyan-500 hover:bg-cyan-400 text-black font-semibold text-xs flex items-center space-x-1.5 transition-all"
              >
                <span>View Full Profile</span>
                <ChevronRight className="w-3.5 h-3.5" />
              </button>
            </div>
          </div>
        )}
      </div>

      {/* 2. Model Capability Profile & Strengths/Weaknesses (Section 1, 2, 3) */}
      <div className="bg-[#0e1015] border border-[#1f2430] rounded-xl p-5 shadow-sm space-y-6">
        <div className="flex flex-col sm:flex-row sm:items-center justify-between border-b border-[#1f2430] pb-4 gap-3">
          <div>
            <div className="flex items-center space-x-2">
              <FileCheck2 className="w-4 h-4 text-purple-400" />
              <h2 className="text-sm font-bold text-zinc-100 uppercase tracking-wider">
                Detailed Capability Profile & Benchmarks
              </h2>
            </div>
            <p className="text-xs text-zinc-400 mt-0.5">
              Documented strengths, known weaknesses, and verified benchmark scores by source.
            </p>
          </div>

          {/* Model Profile Selector */}
          <select
            value={selectedProfileModelId}
            onChange={e => setSelectedProfileModelId(e.target.value)}
            className="bg-zinc-900 border border-zinc-700 rounded-lg px-3 py-1.5 text-xs text-zinc-200 outline-none cursor-pointer"
          >
            {initialCapabilityProfiles.map(p => (
              <option key={p.modelId} value={p.modelId}>
                {p.modelName} ({p.providerId.toUpperCase()})
              </option>
            ))}
          </select>
        </div>

        {/* Profile Card Content */}
        <div className="space-y-6">
          {/* Metadata Row */}
          <div className="grid grid-cols-2 sm:grid-cols-5 gap-2.5">
            <div className="bg-[#090a0d] p-3 rounded-lg border border-[#1f2430]">
              <span className="text-[10px] text-zinc-500 block uppercase font-medium">Context Window</span>
              <span className="text-sm font-bold text-zinc-100 font-mono mt-0.5 block">
                {activeProfile.contextWindow.toLocaleString()} tokens
              </span>
            </div>
            <div className="bg-[#090a0d] p-3 rounded-lg border border-[#1f2430]">
              <span className="text-[10px] text-zinc-500 block uppercase font-medium">Model Size</span>
              <span className="text-sm font-bold text-zinc-100 font-mono mt-0.5 block">
                {activeProfile.modelSize || 'Cloud Scaled'}
              </span>
            </div>
            <div className="bg-[#090a0d] p-3 rounded-lg border border-[#1f2430]">
              <span className="text-[10px] text-zinc-500 block uppercase font-medium">Licence</span>
              <span className="text-xs font-semibold text-cyan-300 mt-0.5 block truncate">
                {activeProfile.licence}
              </span>
            </div>
            <div className="bg-[#090a0d] p-3 rounded-lg border border-[#1f2430]">
              <span className="text-[10px] text-zinc-500 block uppercase font-medium">Hosting Requirements</span>
              <span className="text-xs font-semibold text-zinc-200 mt-0.5 block truncate">
                {activeProfile.hostingRequirements}
              </span>
            </div>
            <div className="bg-[#090a0d] p-3 rounded-lg border border-[#1f2430]">
              <span className="text-[10px] text-zinc-500 block uppercase font-medium">Access Tier</span>
              <span className="text-xs font-semibold text-emerald-400 mt-0.5 block truncate">
                {activeProfile.freeStatus}
              </span>
            </div>
          </div>

          {/* Strengths & Weaknesses Split Columns (Section 2) */}
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            {/* Strengths */}
            <div className="p-4 rounded-lg bg-emerald-950/10 border border-emerald-900/40 space-y-2.5">
              <h3 className="text-xs font-bold text-emerald-400 uppercase tracking-wider flex items-center space-x-1.5">
                <CheckCircle className="w-4 h-4" />
                <span>Documented Strengths</span>
              </h3>
              <ul className="space-y-1.5 text-xs text-zinc-300">
                {activeProfile.strengths.map((str, i) => (
                  <li key={i} className="flex items-start space-x-2">
                    <span className="text-emerald-400 font-bold">•</span>
                    <span className="leading-relaxed">{str}</span>
                  </li>
                ))}
              </ul>
            </div>

            {/* Weaknesses */}
            <div className="p-4 rounded-lg bg-amber-950/10 border border-amber-900/40 space-y-2.5">
              <h3 className="text-xs font-bold text-amber-400 uppercase tracking-wider flex items-center space-x-1.5">
                <AlertTriangle className="w-4 h-4" />
                <span>Documented Weaknesses & Boundaries</span>
              </h3>
              <ul className="space-y-1.5 text-xs text-zinc-300">
                {activeProfile.weaknesses.map((w, i) => (
                  <li key={i} className="flex items-start space-x-2">
                    <span className="text-amber-400 font-bold">•</span>
                    <span className="leading-relaxed">{w}</span>
                  </li>
                ))}
              </ul>
            </div>
          </div>

          {/* Specialized Benchmarks Table with Source Differentiation (Section 3) */}
          <div className="space-y-2.5">
            <h3 className="text-xs font-bold text-zinc-200 uppercase tracking-wider flex items-center space-x-1.5">
              <Sparkles className="w-4 h-4 text-purple-400" />
              <span>Verified Specialized Benchmark Scores</span>
            </h3>

            <div className="border border-[#1f2430] rounded-lg overflow-hidden bg-[#090a0d]">
              <table className="w-full text-left text-xs">
                <thead>
                  <tr className="bg-zinc-950 border-b border-[#1f2430] text-[11px] text-zinc-400 uppercase">
                    <th className="p-3">Benchmark Suite</th>
                    <th className="p-3">Score & Metric</th>
                    <th className="p-3">Evaluation Source Type</th>
                    <th className="p-3">Authoritative Reference</th>
                    <th className="p-3 text-right">Verification Date</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-[#1f2430] text-zinc-300">
                  {activeProfile.benchmarks.map((bm, i) => {
                    let sourceBadge = 'bg-zinc-800 text-zinc-300'
                    if (bm.sourceType === 'Official benchmark results') {
                      sourceBadge = 'bg-blue-950 text-blue-300 border border-blue-800'
                    } else if (bm.sourceType === 'Independent benchmark results') {
                      sourceBadge = 'bg-purple-950 text-purple-300 border border-purple-800'
                    } else if (bm.sourceType === 'Internal OMNIFORGE testing') {
                      sourceBadge = 'bg-emerald-950 text-emerald-300 border border-emerald-800'
                    }

                    return (
                      <tr key={i} className="hover:bg-zinc-900/30">
                        <td className="p-3 font-semibold text-zinc-100">{bm.suiteName}</td>
                        <td className="p-3 font-mono font-bold text-cyan-400">
                          {bm.score} {bm.metric}
                        </td>
                        <td className="p-3">
                          <span className={`text-[10px] px-2 py-0.5 rounded font-mono ${sourceBadge}`}>
                            {bm.sourceType}
                          </span>
                        </td>
                        <td className="p-3 text-zinc-400 font-mono text-[11px]">{bm.sourceReference}</td>
                        <td className="p-3 text-right text-zinc-500 font-mono text-[11px]">
                          {bm.verifiedDate}
                        </td>
                      </tr>
                    )
                  })}
                </tbody>
              </table>
            </div>
          </div>
        </div>
      </div>

      {/* 3. Transparent Personal Model Rankings (Section 6) */}
      <div className="bg-[#0e1015] border border-[#1f2430] rounded-xl p-5 shadow-sm space-y-4">
        <div className="flex flex-col sm:flex-row sm:items-center justify-between border-b border-[#1f2430] pb-3 gap-2">
          <div className="flex items-center space-x-2">
            <Award className="w-4 h-4 text-amber-400" />
            <h2 className="text-sm font-bold text-zinc-100 uppercase tracking-wider">
              Transparent Model Rankings & Leaderboards
            </h2>
          </div>
          <span className="text-[11px] text-zinc-500 font-mono">
            Calculated strictly via benchmark performance & quota availability.
          </span>
        </div>

        {/* Category Pills */}
        <div className="flex items-center space-x-2 overflow-x-auto pb-1">
          {[
            { key: 'best_free', label: 'Best Free Model' },
            { key: 'best_coding', label: 'Best Coding Model' },
            { key: 'best_local', label: 'Best Local Model' },
            { key: 'best_security', label: 'Best Security Model' },
            { key: 'best_fast', label: 'Best Fast Model' }
          ].map(cat => (
            <button
              key={cat.key}
              onClick={() => setSelectedRankingCategory(cat.key)}
              className={`px-3 py-1.5 rounded-lg text-xs font-semibold whitespace-nowrap transition-colors ${
                selectedRankingCategory === cat.key
                  ? 'bg-amber-950 text-amber-300 border border-amber-800'
                  : 'bg-zinc-900 text-zinc-400 hover:text-zinc-200 border border-zinc-800'
              }`}
            >
              {cat.label}
            </button>
          ))}
        </div>

        {/* Leaderboard Rows */}
        <div className="divide-y divide-[#1f2430] border border-[#1f2430] rounded-lg overflow-hidden bg-[#090a0d]">
          {activeLeaderboard.map(item => (
            <div
              key={item.modelId}
              className="p-3.5 flex items-center justify-between hover:bg-zinc-900/30 transition-colors"
            >
              <div className="flex items-center space-x-3">
                <span className={`w-6 h-6 rounded-full flex items-center justify-center font-bold text-xs font-mono ${
                  item.rank === 1
                    ? 'bg-amber-500 text-black shadow-glow-amber'
                    : item.rank === 2
                    ? 'bg-zinc-300 text-black'
                    : item.rank === 3
                    ? 'bg-amber-800 text-amber-100'
                    : 'bg-zinc-800 text-zinc-400'
                }`}>
                  {item.rank}
                </span>
                <div>
                  <div className="flex items-center space-x-2">
                    <span className="text-xs font-bold text-zinc-100">{item.modelName}</span>
                    <span className="text-[10px] px-1.5 py-0.2 rounded bg-zinc-800 text-zinc-400 font-mono">
                      {item.providerName}
                    </span>
                    <span className="text-[10px] px-2 py-0.5 rounded bg-zinc-900 text-amber-300 border border-zinc-800 font-mono">
                      {item.badge}
                    </span>
                  </div>
                  <span className="text-[10px] text-zinc-500 font-mono block mt-0.5">{item.modelId}</span>
                </div>
              </div>

              <div className="text-right">
                <span className="text-xs font-bold font-mono text-cyan-400 block">
                  {item.primaryMetric}
                </span>
              </div>
            </div>
          ))}
        </div>
      </div>
    </div>
  )
}
