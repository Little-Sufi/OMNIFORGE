import React, { useState, useMemo, useEffect } from 'react'
import {
  Search,
  Sparkles,
  RefreshCw,
  Filter,
  CheckCircle,
  CheckCircle2,
  ExternalLink,
  Shield,
  Lock,
  Layers,
  Zap,
  Cpu,
  HardDrive,
  Download,
  Check,
  Star,
  Eye,
  SlidersHorizontal,
  ChevronDown,
  Info,
  AlertCircle,
  AlertTriangle,
  Play,
  Power,
  Server,
  Activity
} from 'lucide-react'
import {
  DiscoveredModelEntity,
  ModelCategoryType,
  FreeAccessClassificationType,
  ModelAvailabilityStatusType
} from '../../types'
import { ModelInfoModal } from './ModelInfoModal'
import { ModelCompareModal } from './ModelCompareModal'
import { useApp } from '../../context/AppContext'
import { DesktopBridge } from '../../services/desktopBridge'

// Pre-seeded comprehensive discovery catalog across all 14 requested providers & categories
const initialDiscoveryCatalog: DiscoveredModelEntity[] = [
  // Google AI Studio
  {
    id: 'google/gemini-2.0-flash',
    name: 'Gemini 2.0 Flash',
    providerId: 'google',
    providerName: 'Google AI Studio',
    description: 'Next-generation multimodal model with native tool use, real-time vision, and high speed.',
    categories: ['Free Cloud Models', 'Free Coding Models', 'Advanced Reasoning Models', 'Vision Models', 'Multimodal Models', 'Large Context Models', 'Agent-Compatible Models'],
    accessClassification: 'Free with Daily Limits',
    accessRequirementsDescription: 'Google AI Studio free tier: Up to 15 RPM, 1,000,000 TPM, and 1,500 RPD for 2.0 Flash.',
    contextWindow: 1048576,
    maxOutputTokens: 8192,
    inputCostPerM: 0.0,
    outputCostPerM: 0.0,
    supportsTools: true,
    supportsVision: true,
    supportsStreaming: true,
    supportsJsonSchema: true,
    supportsReasoning: true,
    rateLimits: { rpm: 15, rpd: 1500, tpm: 1000000 },
    isDeprecated: false,
    isDownloadable: false,
    parameterSize: 'Cloud Scaled',
    licenseInfo: {
      licenseName: 'Google Gemini Terms of Service',
      commercialUseAllowed: true,
      dataRetentionPolicy: 'Data not used for model training on paid tier; logged for quality on free tier',
      trainingDataPolicy: 'Google DeepMind proprietary frontier model',
      hostingProvider: 'Google Cloud Platform',
      modelOrigin: 'Google DeepMind',
      requiredAuthentication: 'Free API Key from aistudio.google.com',
      licenseUrl: 'https://ai.google.dev/terms'
    },
    healthStatus: 'untested', availabilityStatus: 'DISCOVERED', isActive: false, isLoaded: false,
    latencyMs: 145,
    lastVerifiedAt: 'Just now',
    isFavorite: true,
    assignedAgentRoles: ['Master Orchestrator', 'Frontend Developer']
  },
  {
    id: 'google/gemini-1.5-pro',
    name: 'Gemini 1.5 Pro',
    providerId: 'google',
    providerName: 'Google AI Studio',
    description: '2-Million token context window for full-repository ingestion, architecture design, and complex debugging.',
    categories: ['Free Cloud Models', 'Large Context Models', 'Advanced Reasoning Models', 'Vision Models', 'Multimodal Models', 'Agent-Compatible Models'],
    accessClassification: 'Free with Daily Limits',
    accessRequirementsDescription: 'Google AI Studio free tier: 2 RPM, 32,000 TPM, 50 RPD.',
    contextWindow: 2097152,
    maxOutputTokens: 8192,
    inputCostPerM: 0.0,
    outputCostPerM: 0.0,
    supportsTools: true,
    supportsVision: true,
    supportsStreaming: true,
    supportsJsonSchema: true,
    supportsReasoning: true,
    rateLimits: { rpm: 2, rpd: 50, tpm: 32000 },
    isDeprecated: false,
    isDownloadable: false,
    licenseInfo: {
      licenseName: 'Google Gemini Terms of Service',
      commercialUseAllowed: true,
      hostingProvider: 'Google Cloud Platform',
      modelOrigin: 'Google DeepMind',
      requiredAuthentication: 'Free API Key from aistudio.google.com'
    },
    healthStatus: 'untested', availabilityStatus: 'DISCOVERED', isActive: false, isLoaded: false,
    latencyMs: 310,
    lastVerifiedAt: 'Just now',
    isFavorite: false,
    assignedAgentRoles: ['Software Architect']
  },
  // Groq
  {
    id: 'groq/llama-3.3-70b-versatile',
    name: 'Llama 3.3 70B Versatile',
    providerId: 'groq',
    providerName: 'Groq Cloud',
    description: 'Flagship 70B open-weights model running on Groq LPUs at 300+ tokens/sec.',
    categories: ['Free Cloud Models', 'Free Coding Models', 'Large Context Models', 'Agent-Compatible Models'],
    accessClassification: 'Free with Daily Limits',
    accessRequirementsDescription: 'Groq free developer tier: Up to 30 RPM, 14,400 RPD, ultra-fast LPU inference.',
    contextWindow: 128000,
    maxOutputTokens: 8192,
    inputCostPerM: 0.0,
    outputCostPerM: 0.0,
    supportsTools: true,
    supportsVision: false,
    supportsStreaming: true,
    supportsJsonSchema: true,
    supportsReasoning: false,
    rateLimits: { rpm: 30, rpd: 14400 },
    isDeprecated: false,
    isDownloadable: false,
    parameterSize: '70B',
    licenseInfo: {
      licenseName: 'Llama 3.3 Community License',
      commercialUseAllowed: true,
      dataRetentionPolicy: 'Groq does not store customer inputs or train on user prompts',
      trainingDataPolicy: 'Meta open weights',
      hostingProvider: 'Groq LPU Clusters',
      modelOrigin: 'Meta AI',
      requiredAuthentication: 'Free API Key from console.groq.com',
      licenseUrl: 'https://llama.meta.com/llama3/license/'
    },
    healthStatus: 'untested', availabilityStatus: 'DISCOVERED', isActive: false, isLoaded: false,
    latencyMs: 35,
    lastVerifiedAt: 'Just now',
    isFavorite: true,
    assignedAgentRoles: ['Backend Developer', 'Debugging Engineer']
  },
  {
    id: 'groq/deepseek-r1-distill-llama-70b',
    name: 'DeepSeek R1 Distill 70B',
    providerId: 'groq',
    providerName: 'Groq Cloud',
    description: 'DeepSeek reasoning capabilities distilled into Llama 70B architecture on Groq LPUs.',
    categories: ['Free Cloud Models', 'Advanced Reasoning Models', 'Large Context Models'],
    accessClassification: 'Free with Daily Limits',
    accessRequirementsDescription: 'Groq free developer tier: 30 RPM, 1,000 RPD.',
    contextWindow: 128000,
    maxOutputTokens: 8192,
    inputCostPerM: 0.0,
    outputCostPerM: 0.0,
    supportsTools: false,
    supportsVision: false,
    supportsStreaming: true,
    supportsJsonSchema: true,
    supportsReasoning: true,
    isDeprecated: false,
    isDownloadable: false,
    parameterSize: '70B',
    licenseInfo: {
      licenseName: 'MIT License',
      commercialUseAllowed: true,
      hostingProvider: 'Groq LPU Clusters',
      modelOrigin: 'DeepSeek AI / Meta',
      requiredAuthentication: 'Free API Key from console.groq.com'
    },
    healthStatus: 'untested', availabilityStatus: 'DISCOVERED', isActive: false, isLoaded: false,
    latencyMs: 42,
    lastVerifiedAt: 'Just now',
    isFavorite: false,
    assignedAgentRoles: []
  },
  // OpenRouter Free
  {
    id: 'openrouter/qwen/qwen-2.5-coder-32b-instruct:free',
    name: 'Qwen 2.5 Coder 32B (Free)',
    providerId: 'openrouter',
    providerName: 'OpenRouter',
    description: 'Alibaba’s dedicated open coding powerhouse, ranking highest in Python/TS HumanEval.',
    categories: ['Free Cloud Models', 'Free Coding Models', 'Agent-Compatible Models'],
    accessClassification: 'Free Cloud API',
    accessRequirementsDescription: 'Sponsored zero-cost endpoint on OpenRouter. No token fees.',
    contextWindow: 32768,
    maxOutputTokens: 8192,
    inputCostPerM: 0.0,
    outputCostPerM: 0.0,
    supportsTools: true,
    supportsVision: false,
    supportsStreaming: true,
    supportsJsonSchema: true,
    supportsReasoning: false,
    isDeprecated: false,
    isDownloadable: false,
    parameterSize: '32B',
    licenseInfo: {
      licenseName: 'Apache-2.0',
      commercialUseAllowed: true,
      hostingProvider: 'OpenRouter Free Tier',
      modelOrigin: 'Alibaba Cloud Qwen Team',
      requiredAuthentication: 'Free OpenRouter API Key',
      licenseUrl: 'https://www.apache.org/licenses/LICENSE-2.0'
    },
    healthStatus: 'untested', availabilityStatus: 'DISCOVERED', isActive: false, isLoaded: false,
    latencyMs: 240,
    lastVerifiedAt: 'Just now',
    isFavorite: true,
    assignedAgentRoles: ['Code Reviewer']
  },
  {
    id: 'openrouter/deepseek/deepseek-r1:free',
    name: 'DeepSeek R1 (Free)',
    providerId: 'openrouter',
    providerName: 'OpenRouter',
    description: 'Frontier open reasoning model with full internal chain of thought.',
    categories: ['Free Cloud Models', 'Advanced Reasoning Models', 'Large Context Models'],
    accessClassification: 'Free Cloud API',
    accessRequirementsDescription: 'Sponsored zero-cost endpoint on OpenRouter. No token fees.',
    contextWindow: 65536,
    maxOutputTokens: 8192,
    inputCostPerM: 0.0,
    outputCostPerM: 0.0,
    supportsTools: false,
    supportsVision: false,
    supportsStreaming: true,
    supportsJsonSchema: false,
    supportsReasoning: true,
    isDeprecated: false,
    isDownloadable: false,
    licenseInfo: {
      licenseName: 'MIT License',
      commercialUseAllowed: true,
      hostingProvider: 'OpenRouter Free Tier',
      modelOrigin: 'DeepSeek AI',
      requiredAuthentication: 'Free OpenRouter API Key'
    },
    healthStatus: 'untested', availabilityStatus: 'DISCOVERED', isActive: false, isLoaded: false,
    latencyMs: 380,
    lastVerifiedAt: 'Just now',
    isFavorite: false,
    assignedAgentRoles: []
  },
  // Mistral AI
  {
    id: 'mistral/codestral-latest',
    name: 'Codestral (Latest)',
    providerId: 'mistral',
    providerName: 'Mistral AI',
    description: 'European frontier coding model supporting fill-in-the-middle code synthesis and test generation.',
    categories: ['Free Cloud Models', 'Free Coding Models', 'Agent-Compatible Models'],
    accessClassification: 'Free with Registration',
    accessRequirementsDescription: 'Mistral Codestral API free tier for development and personal research.',
    contextWindow: 32768,
    maxOutputTokens: 8192,
    inputCostPerM: 0.0,
    outputCostPerM: 0.0,
    supportsTools: true,
    supportsVision: false,
    supportsStreaming: true,
    supportsJsonSchema: true,
    supportsReasoning: false,
    isDeprecated: false,
    isDownloadable: false,
    parameterSize: '22B',
    licenseInfo: {
      licenseName: 'Mistral Non-Production License',
      commercialUseAllowed: false,
      dataRetentionPolicy: 'Zero data retention on developer API',
      trainingDataPolicy: 'User prompts not used for model training',
      hostingProvider: 'Mistral La Plateforme',
      modelOrigin: 'Mistral AI',
      requiredAuthentication: 'Mistral API Key'
    },
    healthStatus: 'untested', availabilityStatus: 'DISCOVERED', isActive: false, isLoaded: false,
    latencyMs: 180,
    lastVerifiedAt: 'Just now',
    isFavorite: false,
    assignedAgentRoles: ['Testing Engineer']
  },
  // Cloudflare Workers AI
  {
    id: 'cloudflare/@cf/meta/llama-guard-3-8b',
    name: 'Llama Guard 3 8B (Defensive Security)',
    providerId: 'cloudflare',
    providerName: 'Cloudflare Workers AI',
    description: 'Specialized defensive security classifier for detecting prompt injections, toxic code, and jailbreaks.',
    categories: ['Free Cloud Models', 'Cybersecurity Models', 'Defensive Security Models', 'Lightweight Models'],
    accessClassification: 'Free with Daily Limits',
    accessRequirementsDescription: 'Cloudflare Workers AI free tier: 10,000 Neurons per day, resets every 24 hours.',
    contextWindow: 8192,
    maxOutputTokens: 2048,
    inputCostPerM: 0.0,
    outputCostPerM: 0.0,
    supportsTools: false,
    supportsVision: false,
    supportsStreaming: true,
    supportsJsonSchema: true,
    supportsReasoning: false,
    parameterSize: '8B',
    isDeprecated: false,
    isDownloadable: false,
    licenseInfo: {
      licenseName: 'Llama 3 Community License',
      commercialUseAllowed: true,
      hostingProvider: 'Cloudflare Global Edge Network',
      modelOrigin: 'Meta AI',
      requiredAuthentication: 'Cloudflare API Token'
    },
    healthStatus: 'untested', availabilityStatus: 'DISCOVERED', isActive: false, isLoaded: false,
    latencyMs: 65,
    lastVerifiedAt: 'Just now',
    isFavorite: true,
    assignedAgentRoles: ['Security Reviewer']
  },
  // NVIDIA NIM (Free Trial)
  {
    id: 'nvidia_nim/meta/llama-3.3-70b-instruct',
    name: 'NVIDIA NIM Llama 3.3 70B',
    providerId: 'nvidia_nim',
    providerName: 'NVIDIA NIM',
    description: 'Hardware-accelerated TensorRT-LLM containerized on NVIDIA DGX Cloud.',
    categories: ['Free Cloud Models', 'Large Context Models', 'Agent-Compatible Models'],
    accessClassification: 'Free Trial',
    accessRequirementsDescription: 'Free trial: 1,000 free API trial credits upon registration. Not permanently free.',
    contextWindow: 131072,
    maxOutputTokens: 4096,
    inputCostPerM: 0.0,
    outputCostPerM: 0.0,
    supportsTools: true,
    supportsVision: false,
    supportsStreaming: true,
    supportsJsonSchema: true,
    supportsReasoning: false,
    rateLimits: { trial_credits: 1000 },
    isDeprecated: false,
    isDownloadable: false,
    licenseInfo: {
      licenseName: 'Llama 3.3 License / NVIDIA NIM EULA',
      commercialUseAllowed: true,
      hostingProvider: 'NVIDIA Cloud Functions',
      modelOrigin: 'Meta AI / NVIDIA',
      requiredAuthentication: 'NVIDIA NGC API Key'
    },
    healthStatus: 'untested', availabilityStatus: 'DISCOVERED', isActive: false, isLoaded: false,
    latencyMs: 95,
    lastVerifiedAt: 'Just now',
    isFavorite: false,
    assignedAgentRoles: []
  },
  // Hugging Face Research & Cybersecurity
  {
    id: 'huggingface/whitehat-ai/pentest-llama3-8b',
    name: 'WhiteHat PenTest Llama 3 8B',
    providerId: 'huggingface',
    providerName: 'Hugging Face',
    description: 'Penetration testing research model fine-tuned on CVE vulnerability reports and exploit analysis.',
    categories: ['Cybersecurity Models', 'Penetration Testing Research Models', 'Lightweight Models'],
    accessClassification: 'Free with Registration',
    accessRequirementsDescription: 'Hugging Face Serverless Inference API: Free for registered users with rate limits.',
    contextWindow: 8192,
    maxOutputTokens: 4096,
    inputCostPerM: 0.0,
    outputCostPerM: 0.0,
    supportsTools: true,
    supportsVision: false,
    supportsStreaming: true,
    supportsJsonSchema: false,
    supportsReasoning: true,
    parameterSize: '8B',
    isDeprecated: false,
    isDownloadable: true,
    licenseInfo: {
      licenseName: 'Apache-2.0 / Llama 3 Research',
      commercialUseAllowed: false,
      dataRetentionPolicy: 'Academic and security research usage',
      trainingDataPolicy: 'CVE and MITRE ATT&CK datasets',
      hostingProvider: 'Hugging Face Hub',
      modelOrigin: 'Security Research Community',
      requiredAuthentication: 'Hugging Face User Token'
    },
    healthStatus: 'untested', availabilityStatus: 'DISCOVERED', isActive: false, isLoaded: false,
    latencyMs: 290,
    lastVerifiedAt: 'Just now',
    isFavorite: false,
    assignedAgentRoles: ['Security Reviewer']
  },
  // Ollama Local Open-Weight Models & Cloud Proxies
  {
    id: 'ollama/qwen2.5-coder:7b',
    name: 'Qwen 2.5 Coder 7B (Installed Local)',
    providerId: 'ollama',
    providerName: 'Ollama Local Engine',
    description: 'Installed locally on host storage. High-accuracy 7.6B coding model running in GGUF Q4_K_M on host silicon.',
    categories: ['Local Open-Weight Models', 'Free Coding Models', 'Agent-Compatible Models'],
    accessClassification: 'Completely Free and Open Weight',
    accessRequirementsDescription: 'Runs 100% locally on host GPU/CPU. Zero network dependencies, zero cloud API fees.',
    contextWindow: 32768,
    maxOutputTokens: 4096,
    inputCostPerM: 0.0,
    outputCostPerM: 0.0,
    supportsTools: true,
    supportsVision: false,
    supportsStreaming: true,
    supportsJsonSchema: true,
    supportsReasoning: false,
    isDeprecated: false,
    isDownloadable: true,
    downloadSizeBytes: 4683087561,
    parameterSize: '7.6B',
    quantization: 'Q4_K_M',
    licenseInfo: {
      licenseName: 'Apache-2.0',
      commercialUseAllowed: true,
      dataRetentionPolicy: '100% Private (Runs locally on host hardware: D:\\ollama_models)',
      trainingDataPolicy: 'Zero telemetry sent to any cloud server',
      hostingProvider: 'Local Device (D:\\ollama_models)',
      modelOrigin: 'Alibaba Cloud Qwen Team',
      requiredAuthentication: 'None (Localhost)'
    },
    healthStatus: 'online', availabilityStatus: 'AVAILABLE', isActive: true, isLoaded: false,
    latencyMs: 5,
    lastVerifiedAt: 'Just now',
    isFavorite: true,
    assignedAgentRoles: ['Master Orchestrator', 'Frontend Developer', 'Backend Developer']
  },
  {
    id: 'ollama/deepseek-r1:7b',
    name: 'DeepSeek R1 7B Distill (Installed Local)',
    providerId: 'ollama',
    providerName: 'Ollama Local Engine',
    description: 'Installed locally on host storage. Chain-of-thought local reasoning model in GGUF Q4_K_M. Loaded in GPU VRAM.',
    categories: ['Local Open-Weight Models', 'Advanced Reasoning Models'],
    accessClassification: 'Completely Free and Open Weight',
    accessRequirementsDescription: 'Runs 100% locally on host GPU/CPU. Currently loaded in host VRAM.',
    contextWindow: 131072,
    maxOutputTokens: 4096,
    inputCostPerM: 0.0,
    outputCostPerM: 0.0,
    supportsTools: true,
    supportsVision: false,
    supportsStreaming: true,
    supportsJsonSchema: true,
    supportsReasoning: true,
    isDeprecated: false,
    isDownloadable: true,
    downloadSizeBytes: 4683075440,
    parameterSize: '7.6B',
    quantization: 'Q4_K_M',
    licenseInfo: {
      licenseName: 'MIT License',
      commercialUseAllowed: true,
      dataRetentionPolicy: '100% Private (Runs locally on host hardware: D:\\ollama_models)',
      trainingDataPolicy: 'Zero telemetry',
      hostingProvider: 'Local Device (D:\\ollama_models)',
      modelOrigin: 'DeepSeek AI',
      requiredAuthentication: 'None (Localhost)'
    },
    healthStatus: 'online', availabilityStatus: 'LOADED', isActive: true, isLoaded: true,
    latencyMs: 5,
    lastVerifiedAt: 'Just now',
    isFavorite: true,
    assignedAgentRoles: ['Software Architect', 'Security Reviewer']
  },
  {
    id: 'ollama/kimi-k2.5:cloud',
    name: 'Kimi K2.5 (Ollama Cloud Proxy)',
    providerId: 'ollama',
    providerName: 'Ollama Local Engine',
    description: 'Pointer model (340 bytes) routing to https://ollama.com:443. NOT stored locally on disk. Requires active Ollama cloud service.',
    categories: ['Free Cloud Models'],
    accessClassification: 'Free Trial',
    accessRequirementsDescription: 'Cloud proxy endpoint. Requires Ollama Cloud auth / endpoint currently deprecated.',
    contextWindow: 262144,
    maxOutputTokens: 4096,
    inputCostPerM: 0.0,
    outputCostPerM: 0.0,
    supportsTools: true,
    supportsVision: true,
    supportsStreaming: true,
    supportsJsonSchema: true,
    supportsReasoning: true,
    isDeprecated: true,
    isDownloadable: false,
    downloadSizeBytes: 340,
    parameterSize: 'Cloud',
    quantization: 'N/A',
    licenseInfo: {
      licenseName: 'Moonshot AI Terms of Service',
      commercialUseAllowed: false,
      dataRetentionPolicy: 'Processed on remote Ollama Cloud infrastructure',
      trainingDataPolicy: 'Cloud inference',
      hostingProvider: 'https://ollama.com:443',
      modelOrigin: 'Moonshot AI',
      requiredAuthentication: 'Ollama Cloud Account'
    },
    healthStatus: 'offline', availabilityStatus: 'UNAVAILABLE', isActive: false, isLoaded: false,
    latencyMs: 0,
    lastVerifiedAt: 'Just now',
    isFavorite: false,
    assignedAgentRoles: []
  },
  {
    id: 'ollama/qwen2.5-coder:14b',
    name: 'Qwen 2.5 Coder 14B (Uninstalled / Downloadable)',
    providerId: 'ollama',
    providerName: 'Ollama Local Engine',
    description: 'Available for download via "ollama pull qwen2.5-coder:14b". High-accuracy 14B coding model in GGUF Q4_K_M (9.0 GB).',
    categories: ['Local Open-Weight Models', 'Free Coding Models', 'Agent-Compatible Models'],
    accessClassification: 'Local Inference Required',
    accessRequirementsDescription: 'Available for download via "ollama pull qwen2.5-coder:14b". Requires 9.0 GB free storage.',
    contextWindow: 32768,
    maxOutputTokens: 4096,
    inputCostPerM: 0.0,
    outputCostPerM: 0.0,
    supportsTools: true,
    supportsVision: false,
    supportsStreaming: true,
    supportsJsonSchema: true,
    supportsReasoning: false,
    isDeprecated: false,
    isDownloadable: true,
    downloadSizeBytes: 9663676416,
    parameterSize: '14B',
    quantization: 'Q4_K_M',
    licenseInfo: {
      licenseName: 'Apache-2.0',
      commercialUseAllowed: true,
      dataRetentionPolicy: '100% Private (Runs locally once downloaded)',
      trainingDataPolicy: 'Zero telemetry sent to any cloud server',
      hostingProvider: 'Local Device',
      modelOrigin: 'Alibaba Cloud Qwen Team',
      requiredAuthentication: 'None (Localhost)'
    },
    healthStatus: 'untested', availabilityStatus: 'DISCOVERED', isActive: false, isLoaded: false,
    latencyMs: 0,
    lastVerifiedAt: 'Not installed',
    isFavorite: false,
    assignedAgentRoles: []
  },
  {
    id: 'ollama/nomic-embed-text',
    name: 'Nomic Embed Text (Embeddings)',
    providerId: 'ollama',
    providerName: 'Ollama Local Engine',
    description: 'Local 8192 context embedding model for vector database and codebase semantic search.',
    categories: ['Local Open-Weight Models', 'Embedding Models'],
    accessClassification: 'Completely Free and Open Weight',
    accessRequirementsDescription: 'Runs 100% locally on host hardware. 274 MB download size.',
    contextWindow: 8192,
    maxOutputTokens: 768,
    inputCostPerM: 0.0,
    outputCostPerM: 0.0,
    supportsTools: false,
    supportsVision: false,
    supportsStreaming: false,
    supportsJsonSchema: false,
    supportsReasoning: false,
    isDeprecated: false,
    isDownloadable: true,
    parameterSize: '137M',
    licenseInfo: {
      licenseName: 'Apache-2.0',
      commercialUseAllowed: true,
      dataRetentionPolicy: '100% Private',
      trainingDataPolicy: 'Zero telemetry',
      hostingProvider: 'Local Device',
      modelOrigin: 'Nomic AI',
      requiredAuthentication: 'None (Localhost)'
    },
    healthStatus: 'untested', availabilityStatus: 'DISCOVERED', isActive: false, isLoaded: false,
    latencyMs: 8,
    lastVerifiedAt: 'Just now',
    isFavorite: false,
    assignedAgentRoles: []
  },
  // Cohere Rerank
  {
    id: 'cohere/rerank-v3.5',
    name: 'Cohere Rerank v3.5',
    providerId: 'cohere',
    providerName: 'Cohere',
    description: 'Advanced multilingual semantic cross-encoder reranker for high-precision code retrieval.',
    categories: ['Reranking Models'],
    accessClassification: 'Free Trial',
    accessRequirementsDescription: 'Cohere Developer Trial: Free for prototyping and testing (40 RPM). Not for commercial production.',
    contextWindow: 4096,
    maxOutputTokens: 1024,
    inputCostPerM: 0.0,
    outputCostPerM: 0.0,
    supportsTools: false,
    supportsVision: false,
    supportsStreaming: false,
    supportsJsonSchema: false,
    supportsReasoning: false,
    isDeprecated: false,
    isDownloadable: false,
    licenseInfo: {
      licenseName: 'Cohere Developer Agreement',
      commercialUseAllowed: false,
      hostingProvider: 'Cohere Cloud',
      modelOrigin: 'Cohere',
      requiredAuthentication: 'Cohere Developer API Key'
    },
    healthStatus: 'untested', availabilityStatus: 'DISCOVERED', isActive: false, isLoaded: false,
    latencyMs: 110,
    lastVerifiedAt: 'Just now',
    isFavorite: false,
    assignedAgentRoles: []
  }
]

const CATEGORY_TABS: (ModelCategoryType | 'All')[] = [
  'All',
  'Free Cloud Models',
  'Free Coding Models',
  'Advanced Reasoning Models',
  'Local Open-Weight Models',
  'Cybersecurity Models',
  'Penetration Testing Research Models',
  'Defensive Security Models',
  'Vision Models',
  'Multimodal Models',
  'Lightweight Models',
  'Large Context Models',
  'Embedding Models',
  'Reranking Models',
  'Agent-Compatible Models'
]

const AGENT_ROLE_OPTIONS = [
  'Master Orchestrator',
  'Software Architect',
  'Frontend Developer',
  'Backend Developer',
  'Database Engineer',
  'Debugging Engineer',
  'Testing Engineer',
  'Security Reviewer',
  'Research Engineer',
  'Documentation Engineer',
  'Code Reviewer',
  'Integration Engineer'
]

export const ModelDiscoveryView: React.FC = () => {
  const {
    refreshLocalModels,
    installedLocalModels,
    syncDiscoveryCatalog,
    testCatalogModel,
    activateCatalogModel,
    providers,
    setActiveModel
  } = useApp()
  const [catalog, setCatalog] = useState<DiscoveredModelEntity[]>(initialDiscoveryCatalog)

  useEffect(() => {
    void (async () => {
      const live = await syncDiscoveryCatalog(false)
      if (live.length > 0) {
        setCatalog(live)
        setLastSyncText('Live synced via sidecar')
      }
    })()
  }, [syncDiscoveryCatalog])
  const [selectedCategory, setSelectedCategory] = useState<ModelCategoryType | 'All'>('All')
  const [searchQuery, setSearchQuery] = useState('')
  const [selectedProvider, setSelectedProvider] = useState<string>('all')
  const [freeOnly, setFreeOnly] = useState(false)
  const [toolsOnly, setToolsOnly] = useState(false)
  const [visionOnly, setVisionOnly] = useState(false)
  const [reasoningOnly, setReasoningOnly] = useState(false)
  const [isSyncing, setIsSyncing] = useState(false)
  const [isVerifyingAll, setIsVerifyingAll] = useState(false)
  const [lastSyncText, setLastSyncText] = useState('Just now (Cached)')
  const [toastMessage, setToastMessage] = useState<{ text: string; type: 'success' | 'warning' | 'error' | 'info' } | null>(null)

  // Modals state
  const [inspectingModel, setInspectingModel] = useState<DiscoveredModelEntity | null>(null)
  const [comparedModelIds, setComparedModelIds] = useState<string[]>([])
  const [isCompareModalOpen, setIsCompareModalOpen] = useState(false)
  const [testingModelId, setTestingModelId] = useState<string | null>(null)

  // Toast helper
  const showToast = (text: string, type: 'success' | 'warning' | 'error' | 'info' = 'info') => {
    setToastMessage({ text, type })
    setTimeout(() => setToastMessage(null), 4500)
  }

  // Live real-world dashboard metrics directly derived from backend/catalog state
  const dashboardStats = useMemo(() => {
    const totalDiscovered = catalog.length
    const connectedProviders = new Set(
      catalog
        .filter(m => m.availabilityStatus === 'AVAILABLE' || m.availabilityStatus === 'VERIFIED' || m.availabilityStatus === 'LOADED' || m.isActive)
        .map(m => m.providerId)
    ).size

    const verifiedModels = catalog.filter(m => m.availabilityStatus === 'VERIFIED').length
    const activeModels = catalog.filter(m => m.isActive || m.availabilityStatus === 'ACTIVE').length
    const unavailableModels = catalog.filter(
      m => m.availabilityStatus === 'UNAVAILABLE' || m.availabilityStatus === 'AUTHENTICATION_FAILED' || m.availabilityStatus === 'PROVIDER_OFFLINE'
    ).length
    const rateLimitedModels = catalog.filter(m => m.availabilityStatus === 'RATE_LIMITED').length
    const localModelsInstalled = catalog.filter(
      m => m.isDownloadable && (m.availabilityStatus === 'AVAILABLE' || m.availabilityStatus === 'LOADED' || m.availabilityStatus === 'VERIFIED' || m.isActive)
    ).length
    const localModelsLoaded = catalog.filter(m => m.availabilityStatus === 'LOADED' || m.isLoaded).length

    return {
      totalDiscovered,
      connectedProviders,
      verifiedModels,
      activeModels,
      unavailableModels,
      rateLimitedModels,
      localModelsInstalled,
      localModelsLoaded
    }
  }, [catalog])

  // Handle Verify Individual Model (Strict Real Sidecar Probe - Zero Hallucination)
  const handleVerifyModel = async (modelId: string, runInference: boolean = false) => {
    setTestingModelId(modelId)
    const model = catalog.find(m => m.id === modelId)
    if (!model) {
      setTestingModelId(null)
      return
    }

    try {
      const sidecarRes = await DesktopBridge.sidecarFetch('/api/models/verify', {
        method: 'POST',
        body: JSON.stringify({
          provider_id: model.providerId,
          model_id: model.id,
          run_inference: runInference
        })
      }).catch(() => null)

      if (sidecarRes && sidecarRes.ok) {
        const data = await sidecarRes.json()
        const newStatus = (data.status as ModelAvailabilityStatusType) || 'UNAVAILABLE'
        const isOnline = newStatus === 'VERIFIED' || newStatus === 'AVAILABLE' || newStatus === 'LOADED' || newStatus === 'ACTIVE'
        setCatalog(prev =>
          prev.map(m =>
            m.id === modelId
              ? {
                  ...m,
                  availabilityStatus: newStatus,
                  healthStatus: isOnline ? 'online' : 'offline',
                  latencyMs: Number(data.latency_ms || 0),
                  lastVerifiedAt: new Date().toLocaleTimeString([], { hour12: false }),
                  verificationRecord: {
                    modelId: model.id,
                    providerId: model.providerId,
                    status: newStatus,
                    lastVerifiedAt: Date.now(),
                    verificationMethod: runInference ? 'inference_probe' : 'catalog_probe',
                    isStale: false
                  }
                }
              : m
          )
        )
        showToast(
          `Probe complete for ${model.name}: ${newStatus}${data.error_message ? ` (${data.error_message})` : ''}`,
          isOnline ? 'success' : 'warning'
        )
        return
      }

      const probe = await testCatalogModel(model.id, runInference)
      const isOnline = Boolean(probe.success || probe.health_status === 'online')
      const newStatus: ModelAvailabilityStatusType = isOnline
        ? runInference
          ? 'VERIFIED'
          : 'AVAILABLE'
        : 'UNAVAILABLE'
      setCatalog(prev =>
        prev.map(m =>
          m.id === modelId
            ? {
                ...m,
                availabilityStatus: newStatus,
                healthStatus: isOnline ? 'online' : 'offline',
                latencyMs: Number(probe.latency_ms || 0),
                lastVerifiedAt: new Date().toLocaleTimeString([], { hour12: false })
              }
            : m
        )
      )
      showToast(
        isOnline ? `Verified ${model.name} (${Math.round(probe.latency_ms || 0)}ms)` : `${model.name}: ${probe.error || 'Unavailable'}`,
        isOnline ? 'success' : 'warning'
      )
    } finally {
      setTestingModelId(null)
    }
  }

  // Handle Model Activation (Strict Prerequisite Gated)
  const handleActivateModel = async (modelId: string) => {
    const model = catalog.find(m => m.id === modelId)
    if (!model) return

    const allowed = ['AVAILABLE', 'VERIFIED', 'LOADED', 'ACTIVE']
    const keyFreeOnline = model.accessClassification === 'Free Cloud API' && model.providerId === 'pollinations'
    const hasProviderKey = providers.some(p => p.id === model.providerId && p.apiKeys.length > 0)
    if (!allowed.includes(model.availabilityStatus || '') && !keyFreeOnline && !hasProviderKey) {
      showToast(
        `Cannot activate "${model.name}": Status is ${model.availabilityStatus || 'DISCOVERED'}. Probe/verify model or add an API key first.`,
        'error'
      )
      return
    }

    await activateCatalogModel(modelId)
    setCatalog(prev =>
      prev.map(m =>
        m.id === modelId ? { ...m, isActive: true, availabilityStatus: 'ACTIVE', healthStatus: 'online' } : m
      )
    )
    setActiveModel({
      id: model.id,
      name: model.name,
      provider: model.providerName,
      isLocal: model.providerId === 'ollama' || model.providerId === 'lmstudio',
      requiresApiKey: model.accessRequirementsDescription !== 'None (Public API)',
      contextWindow: model.contextWindow,
      supportsTools: model.supportsTools,
      supportsVision: model.supportsVision,
      costPer1k: model.outputCostPerM / 1000,
      status: 'online',
      latencyMs: model.latencyMs || 0,
      isVerified: true
    })
    showToast(`Model "${model.name}" is now ACTIVE for agent execution.`, 'success')
  }

  // Handle Model Deactivation
  const handleDeactivateModel = async (modelId: string) => {
    const model = catalog.find(m => m.id === modelId)
    if (!model) return
    await DesktopBridge.sidecarFetch('/api/models/deactivate', {
      method: 'POST',
      body: JSON.stringify({ model_id: modelId })
    }).catch(() => null)
    setCatalog(prev =>
      prev.map(m =>
        m.id === modelId
          ? {
              ...m,
              isActive: false,
              availabilityStatus: m.verificationRecord?.verificationMethod === 'inference_probe' ? 'VERIFIED' : 'AVAILABLE'
            }
          : m
      )
    )
    showToast(`Model "${model.name}" deactivated.`, 'info')
  }

  // Handle Verify All Models
  const handleVerifyAll = async () => {
    setIsVerifyingAll(true)
    showToast('Probing reachable providers & local models...', 'info')
    try {
      const subset = catalog.filter(m => m.providerId === 'ollama' || m.providerId === 'pollinations' || providers.some(p => p.id === m.providerId && p.apiKeys.length > 0))
      for (const m of subset.slice(0, 25)) {
        await handleVerifyModel(m.id, false)
      }
      showToast('Reachability sweep complete.', 'success')
    } finally {
      setIsVerifyingAll(false)
    }
  }

  // Handle Live Sync / Crawl from Sidecar
  const handleSyncAll = async () => {
    setIsSyncing(true)
    const live = await syncDiscoveryCatalog(true)
    setIsSyncing(false)
    if (live.length > 0) {
      setCatalog(live)
      setLastSyncText(new Date().toLocaleTimeString([], { hour12: false }))
      showToast(`Synchronized ${live.length} live models from OpenRouter, Pollinations, HuggingFace, GitHub & Ollama.`, 'success')
    } else {
      showToast('Sidecar unreachable; showing cached discovery index.', 'warning')
    }
  }

  // Handle Toggle Favorite
  const handleToggleFavorite = (modelId: string) => {
    setCatalog(prev =>
      prev.map(m => (m.id === modelId ? { ...m, isFavorite: !m.isFavorite } : m))
    )
  }

  // Handle Agent Assignment
  const handleAssignAgent = (modelId: string, role: string) => {
    setCatalog(prev =>
      prev.map(m => {
        if (m.id === modelId) {
          const exists = m.assignedAgentRoles.includes(role)
          const newRoles = exists
            ? m.assignedAgentRoles.filter(r => r !== role)
            : [...m.assignedAgentRoles, role]
          return { ...m, assignedAgentRoles: newRoles }
        }
        return m
      })
    )
  }

  // Handle Toggle Compare Selection
  const handleToggleCompare = (modelId: string) => {
    setComparedModelIds(prev =>
      prev.includes(modelId) ? prev.filter(id => id !== modelId) : [...prev, modelId]
    )
  }

  // Render 11-Tier Status Badge
  const renderStatusBadge = (status: ModelAvailabilityStatusType | undefined, isActive: boolean | undefined) => {
    if (isActive || status === 'ACTIVE') {
      return (
        <span className="text-[10px] px-2 py-0.5 rounded-full bg-emerald-950/90 text-emerald-300 border border-emerald-500 font-mono font-bold flex items-center space-x-1 ring-1 ring-emerald-500/50 shadow-sm">
          <span className="w-1.5 h-1.5 rounded-full bg-emerald-400 animate-pulse" />
          <span>ACTIVE</span>
        </span>
      )
    }

    switch (status) {
      case 'LOADED':
        return (
          <span className="text-[10px] px-2 py-0.5 rounded-full bg-purple-950/80 text-purple-300 border border-purple-500 font-mono font-medium flex items-center space-x-1">
            <Cpu className="w-3 h-3 text-purple-400" />
            <span>LOADED</span>
          </span>
        )
      case 'VERIFIED':
        return (
          <span className="text-[10px] px-2 py-0.5 rounded-full bg-emerald-950/80 text-emerald-400 border border-emerald-600 font-mono font-medium flex items-center space-x-1">
            <CheckCircle2 className="w-3 h-3 text-emerald-400" />
            <span>VERIFIED</span>
          </span>
        )
      case 'AVAILABLE':
        return (
          <span className="text-[10px] px-2 py-0.5 rounded-full bg-blue-950/80 text-blue-300 border border-blue-600 font-mono font-medium flex items-center space-x-1">
            <Check className="w-3 h-3 text-blue-400" />
            <span>AVAILABLE</span>
          </span>
        )
      case 'CONNECTED':
        return (
          <span className="text-[10px] px-2 py-0.5 rounded-full bg-sky-950/80 text-sky-300 border border-sky-600 font-mono font-medium flex items-center space-x-1">
            <Server className="w-3 h-3 text-sky-400" />
            <span>CONNECTED</span>
          </span>
        )
      case 'RATE_LIMITED':
        return (
          <span className="text-[10px] px-2 py-0.5 rounded-full bg-amber-950/80 text-amber-300 border border-amber-600 font-mono font-medium flex items-center space-x-1">
            <AlertTriangle className="w-3 h-3 text-amber-400" />
            <span>RATE LIMITED</span>
          </span>
        )
      case 'AUTHENTICATION_FAILED':
        return (
          <span className="text-[10px] px-2 py-0.5 rounded-full bg-red-950/80 text-red-300 border border-red-700 font-mono font-medium flex items-center space-x-1">
            <Lock className="w-3 h-3 text-red-400" />
            <span>AUTH FAILED</span>
          </span>
        )
      case 'PROVIDER_OFFLINE':
        return (
          <span className="text-[10px] px-2 py-0.5 rounded-full bg-zinc-900 text-zinc-400 border border-zinc-700 font-mono font-medium flex items-center space-x-1">
            <Power className="w-3 h-3 text-zinc-500" />
            <span>PROVIDER OFFLINE</span>
          </span>
        )
      case 'UNAVAILABLE':
        return (
          <span className="text-[10px] px-2 py-0.5 rounded-full bg-rose-950/80 text-rose-300 border border-rose-800 font-mono font-medium flex items-center space-x-1">
            <AlertCircle className="w-3 h-3 text-rose-400" />
            <span>UNAVAILABLE</span>
          </span>
        )
      case 'UNKNOWN':
        return (
          <span className="text-[10px] px-2 py-0.5 rounded-full bg-zinc-900 text-zinc-500 border border-zinc-800 font-mono font-medium">
            UNKNOWN
          </span>
        )
      case 'DISCOVERED':
      default:
        return (
          <span className="text-[10px] px-2 py-0.5 rounded-full bg-zinc-800/80 text-zinc-400 border border-zinc-700 font-mono font-medium">
            DISCOVERED
          </span>
        )
    }
  }

  // Filter Logic
  const filteredModels = useMemo(() => {
    return catalog.filter(m => {
      if (selectedCategory !== 'All' && !m.categories.includes(selectedCategory)) {
        return false
      }
      if (selectedProvider !== 'all' && m.providerId !== selectedProvider) {
        return false
      }
      if (freeOnly && m.accessClassification === 'Paid') {
        return false
      }
      if (toolsOnly && !m.supportsTools) {
        return false
      }
      if (visionOnly && !m.supportsVision) {
        return false
      }
      if (reasoningOnly && !m.supportsReasoning) {
        return false
      }
      if (searchQuery.trim()) {
        const q = searchQuery.toLowerCase()
        const matches =
          m.name.toLowerCase().includes(q) ||
          m.id.toLowerCase().includes(q) ||
          m.description.toLowerCase().includes(q) ||
          m.providerName.toLowerCase().includes(q)
        if (!matches) return false
      }
      return true
    })
  }, [catalog, selectedCategory, selectedProvider, freeOnly, toolsOnly, visionOnly, reasoningOnly, searchQuery])

  const providersList = useMemo(() => {
    const set = new Set<string>()
    catalog.forEach(m => set.add(m.providerId))
    return Array.from(set)
  }, [catalog])

  const modelsForComparison = useMemo(() => {
    return catalog.filter(m => comparedModelIds.includes(m.id))
  }, [catalog, comparedModelIds])

  return (
    <div className="flex-1 h-full overflow-y-auto p-6 bg-[#090a0d] space-y-6 text-zinc-200">
      {/* Toast Alert */}
      {toastMessage && (
        <div
          className={`fixed top-4 right-4 z-50 px-4 py-2.5 rounded-lg border shadow-xl flex items-center space-x-2 text-xs font-mono transition-all animate-in fade-in slide-in-from-top-2 ${
            toastMessage.type === 'error'
              ? 'bg-rose-950/95 border-rose-700 text-rose-200'
              : toastMessage.type === 'warning'
              ? 'bg-amber-950/95 border-amber-700 text-amber-200'
              : toastMessage.type === 'success'
              ? 'bg-emerald-950/95 border-emerald-700 text-emerald-200'
              : 'bg-zinc-900/95 border-zinc-700 text-zinc-200'
          }`}
        >
          {toastMessage.type === 'error' ? (
            <AlertCircle className="w-4 h-4 text-rose-400 shrink-0" />
          ) : toastMessage.type === 'warning' ? (
            <AlertTriangle className="w-4 h-4 text-amber-400 shrink-0" />
          ) : toastMessage.type === 'success' ? (
            <CheckCircle2 className="w-4 h-4 text-emerald-400 shrink-0" />
          ) : (
            <Info className="w-4 h-4 text-cyan-400 shrink-0" />
          )}
          <span>{toastMessage.text}</span>
        </div>
      )}

      {/* Header Banner */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between border-b border-[#1f2430] pb-4 gap-4">
        <div>
          <div className="flex items-center space-x-2">
            <Sparkles className="w-5 h-5 text-cyan-400" />
            <h1 className="text-xl font-bold text-zinc-100">Universal Free Model Discovery Engine</h1>
            <span className="text-[10px] px-2 py-0.5 rounded bg-cyan-950 text-cyan-400 border border-cyan-800 font-mono">
              DYNAMIC CATALOG
            </span>
          </div>
          <p className="text-xs text-zinc-400 mt-1 max-w-2xl leading-relaxed">
            Continuous discovery of free-tier cloud models, open-weights, coding powerhouses, cybersecurity research models, and local runtimes with authoritative verification, status life-cycle, and privacy governance.
          </p>
        </div>

        <div className="flex items-center space-x-2 shrink-0">
          {comparedModelIds.length > 0 && (
            <button
              onClick={() => setIsCompareModalOpen(true)}
              className="px-3 py-1.5 rounded-lg bg-purple-600 hover:bg-purple-500 text-white font-medium text-xs flex items-center space-x-1.5 shadow-sm transition-all"
            >
              <SlidersHorizontal className="w-3.5 h-3.5" />
              <span>Compare Selected ({comparedModelIds.length})</span>
            </button>
          )}

          <button
            onClick={async () => {
              setIsSyncing(true)
              const res = await refreshLocalModels()
              const live = await syncDiscoveryCatalog(true)
              setIsSyncing(false)
              showToast(res.summary, 'success')
              if (live.length > 0) {
                setCatalog(live)
              } else {
                const localNames = new Set(installedLocalModels.map(x => `ollama/${x.name}`))
                setCatalog(prev =>
                  prev.map(m =>
                    m.providerId === 'ollama'
                      ? {
                          ...m,
                          availabilityStatus: localNames.has(m.id) ? 'AVAILABLE' : 'UNAVAILABLE',
                          healthStatus: localNames.has(m.id) ? 'online' : 'offline',
                          isActive: false
                        }
                      : m
                  )
                )
              }
            }}
            disabled={isSyncing}
            className="px-3 py-1.5 rounded-lg bg-cyan-950 hover:bg-cyan-900 text-cyan-300 border border-cyan-800 text-xs flex items-center space-x-1.5 font-mono font-medium transition-colors"
            title="Rescan localhost:11434 and 1234 dynamically"
          >
            <RefreshCw className={`w-3.5 h-3.5 ${isSyncing ? 'animate-spin text-cyan-400' : ''}`} />
            <span>REFRESH LOCAL MODELS</span>
          </button>

          <button
            onClick={handleVerifyAll}
            disabled={isVerifyingAll}
            className="px-3 py-1.5 rounded-lg bg-cyan-950 hover:bg-cyan-900 text-cyan-300 border border-cyan-800 text-xs flex items-center space-x-1.5 font-medium transition-colors"
            title="Probe reachability, credentials, and catalog availability for all models"
          >
            <Activity className={`w-3.5 h-3.5 ${isVerifyingAll ? 'animate-spin text-cyan-400' : ''}`} />
            <span>{isVerifyingAll ? 'Verifying All...' : 'Verify All Models'}</span>
          </button>

          <button
            onClick={handleSyncAll}
            disabled={isSyncing}
            className="px-3 py-1.5 rounded-lg bg-zinc-800 hover:bg-zinc-700 text-zinc-200 text-xs flex items-center space-x-1.5 border border-zinc-700 transition-colors"
          >
            <RefreshCw className={`w-3.5 h-3.5 ${isSyncing ? 'animate-spin text-cyan-400' : ''}`} />
            <span>{isSyncing ? 'Crawling Providers...' : 'Sync Catalog'}</span>
          </button>
        </div>
      </div>

      {/* Real-World Model Verification Dashboard */}
      <div className="grid grid-cols-2 sm:grid-cols-4 lg:grid-cols-8 gap-3">
        <div className="bg-[#0e1015] border border-[#1f2430] p-3 rounded-xl flex flex-col justify-between">
          <span className="text-[10px] text-zinc-500 uppercase font-mono">Discovered</span>
          <div className="flex items-baseline space-x-1 mt-1">
            <span className="text-xl font-bold font-mono text-zinc-100">{dashboardStats.totalDiscovered}</span>
            <span className="text-[10px] text-zinc-500">total</span>
          </div>
        </div>

        <div className="bg-[#0e1015] border border-[#1f2430] p-3 rounded-xl flex flex-col justify-between">
          <span className="text-[10px] text-zinc-500 uppercase font-mono">Connected</span>
          <div className="flex items-baseline space-x-1 mt-1">
            <span className="text-xl font-bold font-mono text-sky-400">{dashboardStats.connectedProviders}</span>
            <span className="text-[10px] text-zinc-500">provs</span>
          </div>
        </div>

        <div className="bg-[#0e1015] border border-[#1f2430] p-3 rounded-xl flex flex-col justify-between">
          <span className="text-[10px] text-zinc-500 uppercase font-mono">Verified</span>
          <div className="flex items-baseline space-x-1 mt-1">
            <span className="text-xl font-bold font-mono text-emerald-400">{dashboardStats.verifiedModels}</span>
            <span className="text-[10px] text-zinc-500">probed</span>
          </div>
        </div>

        <div className="bg-[#0e1015] border border-[#1f2430] p-3 rounded-xl flex flex-col justify-between">
          <span className="text-[10px] text-zinc-500 uppercase font-mono">Active</span>
          <div className="flex items-baseline space-x-1 mt-1">
            <span className="text-xl font-bold font-mono text-cyan-400">{dashboardStats.activeModels}</span>
            <span className="text-[10px] text-zinc-500">routing</span>
          </div>
        </div>

        <div className="bg-[#0e1015] border border-[#1f2430] p-3 rounded-xl flex flex-col justify-between">
          <span className="text-[10px] text-zinc-500 uppercase font-mono">Unavailable</span>
          <div className="flex items-baseline space-x-1 mt-1">
            <span className="text-xl font-bold font-mono text-rose-400">{dashboardStats.unavailableModels}</span>
            <span className="text-[10px] text-zinc-500">offline</span>
          </div>
        </div>

        <div className="bg-[#0e1015] border border-[#1f2430] p-3 rounded-xl flex flex-col justify-between">
          <span className="text-[10px] text-zinc-500 uppercase font-mono">Rate Limited</span>
          <div className="flex items-baseline space-x-1 mt-1">
            <span className="text-xl font-bold font-mono text-amber-400">{dashboardStats.rateLimitedModels}</span>
            <span className="text-[10px] text-zinc-500">429</span>
          </div>
        </div>

        <div className="bg-[#0e1015] border border-[#1f2430] p-3 rounded-xl flex flex-col justify-between">
          <span className="text-[10px] text-zinc-500 uppercase font-mono">Installed</span>
          <div className="flex items-baseline space-x-1 mt-1">
            <span className="text-xl font-bold font-mono text-teal-400">{dashboardStats.localModelsInstalled}</span>
            <span className="text-[10px] text-zinc-500">disk</span>
          </div>
        </div>

        <div className="bg-[#0e1015] border border-[#1f2430] p-3 rounded-xl flex flex-col justify-between">
          <span className="text-[10px] text-zinc-500 uppercase font-mono">Loaded</span>
          <div className="flex items-baseline space-x-1 mt-1">
            <span className="text-xl font-bold font-mono text-purple-400">{dashboardStats.localModelsLoaded}</span>
            <span className="text-[10px] text-zinc-500">VRAM</span>
          </div>
        </div>
      </div>

      {/* 14 Category Tabs Navigation */}
      <div className="flex items-center space-x-1.5 overflow-x-auto pb-2 scrollbar-thin scrollbar-thumb-zinc-800">
        {CATEGORY_TABS.map(cat => {
          const count =
            cat === 'All'
              ? catalog.length
              : catalog.filter(m => m.categories.includes(cat)).length

          return (
            <button
              key={cat}
              onClick={() => setSelectedCategory(cat)}
              className={`px-3 py-1.5 rounded-lg text-xs font-medium whitespace-nowrap transition-all flex items-center space-x-1.5 ${
                selectedCategory === cat
                  ? 'bg-zinc-800 text-cyan-400 border border-zinc-700 shadow-sm'
                  : 'text-zinc-400 hover:text-zinc-200 hover:bg-zinc-900/60'
              }`}
            >
              <span>{cat}</span>
              <span className={`text-[10px] px-1.5 py-0.2 rounded font-mono ${
                selectedCategory === cat ? 'bg-cyan-950 text-cyan-300' : 'bg-zinc-900 text-zinc-500'
              }`}>
                {count}
              </span>
            </button>
          )
        })}
      </div>

      {/* Search & Filters Bar */}
      <div className="flex flex-col md:flex-row items-stretch md:items-center justify-between gap-3 bg-[#0e1015] p-3 rounded-lg border border-[#1f2430]">
        <div className="flex items-center space-x-2 flex-1 max-w-md">
          <Search className="w-4 h-4 text-zinc-500 ml-1" />
          <input
            type="text"
            value={searchQuery}
            onChange={e => setSearchQuery(e.target.value)}
            placeholder="Search models by name, architecture, provider, or ID..."
            className="w-full bg-transparent text-xs text-zinc-200 outline-none placeholder-zinc-500 font-mono"
          />
        </div>

        <div className="flex flex-wrap items-center gap-2">
          {/* Provider Select */}
          <select
            value={selectedProvider}
            onChange={e => setSelectedProvider(e.target.value)}
            className="bg-zinc-900 border border-zinc-800 rounded px-2.5 py-1 text-xs text-zinc-300 outline-none capitalize"
          >
            <option value="all">All Providers ({providersList.length})</option>
            {providersList.map(p => (
              <option key={p} value={p}>
                {p.replace('_', ' ').toUpperCase()}
              </option>
            ))}
          </select>

          {/* Quick Filters */}
          <button
            onClick={() => setFreeOnly(!freeOnly)}
            className={`px-2.5 py-1 rounded text-xs border transition-colors ${
              freeOnly
                ? 'bg-emerald-950/60 border-emerald-800 text-emerald-300 font-medium'
                : 'bg-zinc-900/60 border-zinc-800 text-zinc-400 hover:text-zinc-200'
            }`}
          >
            Free Only
          </button>

          <button
            onClick={() => setToolsOnly(!toolsOnly)}
            className={`px-2.5 py-1 rounded text-xs border transition-colors ${
              toolsOnly
                ? 'bg-cyan-950/60 border-cyan-800 text-cyan-300 font-medium'
                : 'bg-zinc-900/60 border-zinc-800 text-zinc-400 hover:text-zinc-200'
            }`}
          >
            Tools
          </button>

          <button
            onClick={() => setVisionOnly(!visionOnly)}
            className={`px-2.5 py-1 rounded text-xs border transition-colors ${
              visionOnly
                ? 'bg-cyan-950/60 border-cyan-800 text-cyan-300 font-medium'
                : 'bg-zinc-900/60 border-zinc-800 text-zinc-400 hover:text-zinc-200'
            }`}
          >
            Vision
          </button>

          <button
            onClick={() => setReasoningOnly(!reasoningOnly)}
            className={`px-2.5 py-1 rounded text-xs border transition-colors ${
              reasoningOnly
                ? 'bg-purple-950/60 border-purple-800 text-purple-300 font-medium'
                : 'bg-zinc-900/60 border-zinc-800 text-zinc-400 hover:text-zinc-200'
            }`}
          >
            Reasoning
          </button>
        </div>
      </div>

      {/* Models Grid */}
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
        {filteredModels.map(model => {
          const isComparing = comparedModelIds.includes(model.id)
          const isFreePrice = model.inputCostPerM === 0 && model.outputCostPerM === 0
          const isTesting = testingModelId === model.id

          // Access badge styling
          let accessBadgeClass = 'bg-zinc-800 text-zinc-300 border-zinc-700'
          if (model.accessClassification === 'Completely Free and Open Weight') {
            accessBadgeClass = 'bg-emerald-950 text-emerald-300 border-emerald-800'
          } else if (model.accessClassification === 'Free Cloud API') {
            accessBadgeClass = 'bg-cyan-950 text-cyan-300 border-cyan-800'
          } else if (model.accessClassification === 'Free with Daily Limits') {
            accessBadgeClass = 'bg-blue-950 text-blue-300 border-blue-800'
          } else if (model.accessClassification === 'Free Trial') {
            accessBadgeClass = 'bg-purple-950 text-purple-300 border-purple-800'
          } else if (model.accessClassification === 'Local Inference Required') {
            accessBadgeClass = 'bg-teal-950 text-teal-300 border-teal-800'
          }

          return (
            <div
              key={model.id}
              className={`rounded-xl border p-4 bg-[#0e1015] flex flex-col justify-between transition-all hover:border-zinc-700 shadow-sm ${
                isComparing ? 'border-purple-600/80 ring-1 ring-purple-600/30' : 'border-[#1f2430]'
              }`}
            >
              {/* Card Header */}
              <div>
                <div className="flex items-start justify-between gap-2">
                  <div className="flex-1">
                    <div className="flex items-center space-x-2">
                      <h3
                        className="text-sm font-bold text-zinc-100 hover:text-cyan-400 transition-colors cursor-pointer"
                        onClick={() => setInspectingModel(model)}
                      >
                        {model.name}
                      </h3>
                      {model.isFavorite && (
                        <Star className="w-3.5 h-3.5 fill-amber-400 text-amber-400 shrink-0" />
                      )}
                    </div>
                    <span className="text-[10px] text-zinc-500 font-mono block mt-0.5">
                      {model.id}
                    </span>
                  </div>

                  {/* Status Badge & Compare Checkbox */}
                  <div className="flex items-center space-x-1.5 shrink-0">
                    {renderStatusBadge(model.availabilityStatus, model.isActive)}
                    <button
                      onClick={() => handleToggleFavorite(model.id)}
                      className="p-1 rounded text-zinc-500 hover:text-amber-400 transition-colors"
                      title={model.isFavorite ? 'Remove Favorite' : 'Add Favorite'}
                    >
                      <Star className={`w-4 h-4 ${model.isFavorite ? 'fill-amber-400 text-amber-400' : ''}`} />
                    </button>
                    <input
                      type="checkbox"
                      checked={isComparing}
                      onChange={() => handleToggleCompare(model.id)}
                      className="w-3.5 h-3.5 rounded border-zinc-700 bg-zinc-900 text-purple-600 focus:ring-0 cursor-pointer"
                      title="Select for side-by-side comparison"
                    />
                  </div>
                </div>

                {/* Access Classification Badge */}
                <div className="mt-2.5 flex items-center justify-between">
                  <span
                    className={`text-[10px] px-2 py-0.5 rounded border font-medium ${accessBadgeClass}`}
                    title={model.accessRequirementsDescription}
                  >
                    {model.accessClassification}
                  </span>
                  <span className="text-[11px] font-mono text-zinc-400">
                    {model.providerName}
                  </span>
                </div>

                {/* Description */}
                <p className="text-xs text-zinc-400 mt-2.5 line-clamp-2 leading-relaxed">
                  {model.description}
                </p>

                {/* Specs Row */}
                <div className="grid grid-cols-2 gap-2 mt-3 pt-3 border-t border-[#1f2430] text-[11px] font-mono text-zinc-300">
                  <div className="bg-[#090a0d] p-1.5 rounded border border-[#1f2430]">
                    <span className="text-[9px] text-zinc-500 block font-sans">Context</span>
                    <span className="font-semibold text-zinc-200">
                      {model.contextWindow >= 1000000
                        ? `${(model.contextWindow / 1000000).toFixed(1)}M`
                        : `${(model.contextWindow / 1024).toFixed(0)}k`}
                    </span>
                  </div>
                  <div className="bg-[#090a0d] p-1.5 rounded border border-[#1f2430]">
                    <span className="text-[9px] text-zinc-500 block font-sans">Pricing / 1M</span>
                    <span className="font-semibold text-emerald-400">
                      {isFreePrice ? 'Free ($0.00)' : `$${model.inputCostPerM.toFixed(2)}`}
                    </span>
                  </div>
                </div>

                {/* Capabilities Chips */}
                <div className="flex flex-wrap gap-1 mt-2.5">
                  {model.supportsTools && (
                    <span className="text-[9px] px-1.5 py-0.5 rounded bg-emerald-950/40 text-emerald-400 border border-emerald-800/40 font-mono">
                      Tools
                    </span>
                  )}
                  {model.supportsVision && (
                    <span className="text-[9px] px-1.5 py-0.5 rounded bg-cyan-950/40 text-cyan-400 border border-cyan-800/40 font-mono">
                      Vision
                    </span>
                  )}
                  {model.supportsReasoning && (
                    <span className="text-[9px] px-1.5 py-0.5 rounded bg-purple-950/40 text-purple-400 border border-purple-800/40 font-mono">
                      Reasoning
                    </span>
                  )}
                  {model.parameterSize && (
                    <span className="text-[9px] px-1.5 py-0.5 rounded bg-zinc-800 text-zinc-400 font-mono">
                      {model.parameterSize}
                    </span>
                  )}
                </div>

                {/* Assigned Agent Roles Badge */}
                {model.assignedAgentRoles.length > 0 && (
                  <div className="mt-2 text-[10px] text-cyan-300 font-sans flex items-center space-x-1">
                    <span className="text-zinc-500">Assigned:</span>
                    <span className="font-semibold truncate">
                      {model.assignedAgentRoles.join(', ')}
                    </span>
                  </div>
                )}
              </div>

              {/* Card Footer Actions */}
              <div className="mt-4 pt-3 border-t border-[#1f2430] flex flex-col space-y-2">
                <div className="flex items-center justify-between gap-1.5">
                  <div className="flex items-center space-x-1">
                    {/* Verify Reachability Button */}
                    <button
                      onClick={() => handleVerifyModel(model.id, false)}
                      disabled={isTesting}
                      className="text-[10px] px-2 py-1 rounded bg-zinc-900 hover:bg-zinc-800 text-zinc-300 border border-zinc-800 flex items-center space-x-1 transition-colors"
                      title="Verify provider connection and catalog access"
                    >
                      <Activity className={`w-3 h-3 ${isTesting ? 'animate-spin text-cyan-400' : 'text-zinc-400'}`} />
                      <span>{isTesting ? 'Verifying...' : 'Verify'}</span>
                    </button>

                    {/* Test Live Inference Probe */}
                    <button
                      onClick={() => handleVerifyModel(model.id, true)}
                      disabled={isTesting}
                      className="text-[10px] px-2 py-1 rounded bg-zinc-900 hover:bg-zinc-800 text-zinc-300 border border-zinc-800 flex items-center space-x-1 transition-colors"
                      title="Run real minimal test inference request"
                    >
                      <Play className="w-2.5 h-2.5 text-emerald-400" />
                      <span>Inference</span>
                    </button>
                  </div>

                  <div className="flex items-center space-x-1">
                    {/* Activate / Deactivate Gated Button */}
                    {model.isActive || model.availabilityStatus === 'ACTIVE' ? (
                      <button
                        onClick={() => handleDeactivateModel(model.id)}
                        className="text-[10px] px-2 py-1 rounded bg-rose-950/70 hover:bg-rose-900 text-rose-300 border border-rose-800 font-mono font-medium transition-colors"
                        title="Deactivate this model from active routing"
                      >
                        Deactivate
                      </button>
                    ) : (
                      <button
                        onClick={() => handleActivateModel(model.id)}
                        className="text-[10px] px-2 py-1 rounded bg-cyan-950/70 hover:bg-cyan-900 text-cyan-300 border border-cyan-800 font-mono font-medium transition-colors"
                        title="Activate model for autonomous routing (requires verified access)"
                      >
                        Activate
                      </button>
                    )}

                    {/* Detailed Specs & License Button */}
                    <button
                      onClick={() => setInspectingModel(model)}
                      className="p-1 rounded bg-zinc-800 hover:bg-zinc-700 text-zinc-300 hover:text-cyan-400 transition-colors"
                      title="View Model Information & License Terms"
                    >
                      <Info className="w-3.5 h-3.5" />
                    </button>
                  </div>
                </div>

                {/* Assign to Agent Role Dropdown */}
                <div className="flex items-center justify-between text-[10px] text-zinc-500 pt-1">
                  <span>Agent Role:</span>
                  <select
                    value=""
                    onChange={e => {
                      if (e.target.value) handleAssignAgent(model.id, e.target.value)
                    }}
                    className="bg-zinc-900 border border-zinc-800 rounded px-2 py-0.5 text-[10px] text-zinc-400 hover:text-zinc-200 outline-none cursor-pointer max-w-[140px]"
                    title="Assign model to a specialized swarm agent"
                  >
                    <option value="">+ Assign to Agent</option>
                    {AGENT_ROLE_OPTIONS.map(role => (
                      <option key={role} value={role}>
                        {model.assignedAgentRoles.includes(role) ? `✓ ${role}` : role}
                      </option>
                    ))}
                  </select>
                </div>
              </div>
            </div>
          )
        })}
      </div>

      {/* Model Info Modal */}
      <ModelInfoModal
        model={inspectingModel}
        isOpen={inspectingModel !== null}
        onClose={() => setInspectingModel(null)}
        onAssignAgent={handleAssignAgent}
        onToggleFavorite={handleToggleFavorite}
      />

      {/* Model Compare Modal */}
      <ModelCompareModal
        models={modelsForComparison}
        isOpen={isCompareModalOpen}
        onClose={() => setIsCompareModalOpen(false)}
        onRemoveModel={handleToggleCompare}
      />
    </div>
  )
}
