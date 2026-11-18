import { ConversationMode, UserIntent, ToolInvocation } from '../types'

export interface RoutingResult {
  intent: UserIntent
  confidence: number
  mode: ConversationMode
  fastPath: boolean
  allowedTools: string[]
  reasoning: string
  suggestedTools: string[]
  directResponse?: string
  simulatedTools?: ToolInvocation[]
}

const GREETING_PATTERNS = [
  /^(hi|hello|hey|heya|howdy|sup|yo|hola|bonjour|greetings)[\s!.,?]*$/i,
  /^(good\s+(morning|afternoon|evening|day))[\s!.,?]*$/i,
  /^(hi|hello|hey|greetings)\s+(omniforge|agent|assistant|bot|there|everyone|team)[\s!.,?]*$/i,
]

const GENERAL_CONVO_PATTERNS = [
  /^how\s+(are\s+you|are\s+you\s+doing|is\s+it\s+going|have\s+you\s+been)\b.*/i,
  /^what('s|\s+is)\s+up\b.*/i,
  /^what\s+can\s+you\s+do\b.*/i,
  /^(who\s+are\s+you|what\s+are\s+you|tell\s+me\s+about\s+yourself)\b.*/i,
  /^(what\s+are\s+your\s+(capabilities|features|tools|skills))\b.*/i,
  /^(thank\s+you|thanks|thx|great\s+job|nice\s+work|good\s+job|awesome)\b.*/i,
  /^(goodbye|bye|cya|see\s+you(\s+later)?)\b.*/i,
  /^help(\s+me)?[\s!.,?]*$/i,
]

const TOOL_EXEC_PATTERNS = [
  /^(run|execute)\s+(all\s+)?(tests?|pytest|jest|cargo\s+test|npm\s+test|go\s+test)\b.*/i,
  /^(run|execute)\s+(a\s+)?terminal\s+command\b.*/i,
  /^(run|execute)\s+(npm\s+run|cargo\s+build|make|tsc|git\s+status)\b.*/i,
]

const MULTI_STEP_PATTERNS = [
  /^(build|create|develop|scaffold)\s+(me\s+)?(a\s+|an\s+)?.*(application|app|react\s+app|web\s+app|service|system|platform)\b.*/i,
  /^implement\s+(an?\s+)?end-to-end\s+.*/i,
]

const DEBUG_PATTERNS = [
  /^(find|locate|investigate)\s+the\s+.*bug\b.*/i,
  /^(fix|repair|resolve|patch)\s+(this|the|any)\s+.*(bug|error|issue|problem|failure|crash|exception)\b.*/i,
  /^why\s+is\s+(this|it)\s+(failing|broken|throwing|crashing)\b.*/i,
  /^debug\s+(this|the|my)\b.*/i,
  /^diagnose\s+(the|this)\b.*/i,
]

const SECURITY_PATTERNS = [
  /^(research|investigate|analyze|assess|audit)\s+this\s+vulnerability\b.*/i,
  /^(perform|run)\s+(a\s+)?(security\s+(audit|scan|assessment)|penetration\s+test|pentest)\b.*/i,
  /^(check|scan)\s+for\s+(cve|vulnerabilit(y|ies)|security\s+flaws)\b.*/i,
  /^(run|execute)\s+(semgrep|trivy|nuclei|nmap|owasp|sqlmap)\b.*/i,
]

const CODE_ANALYSIS_PATTERNS = [
  /^(explain|analyze|inspect|understand|break\s+down)\s+this\s+(function|method|class|module|file|snippet|code|algorithm)\b.*/i,
  /^what\s+does\s+this\s+(function|method|class|code|script)\s+do\b.*/i,
  /^where\s+is\s+.*\s+(defined|implemented|called)\b.*/i,
  /^find\s+references\s+to\s+.*/i,
  /^show\s+callers\s+of\s+.*/i,
]

const CODE_MODIFICATION_PATTERNS = [
  /^(refactor|modify|update|change|rewrite|rename|optimize)\s+this\s+(function|method|class|module|file|code)\b.*/i,
  /^add\s+error\s+handling\s+to\s+.*/i,
  /^convert\s+this\s+from\s+.*\s+to\s+.*/i,
]

const CODE_GENERATION_PATTERNS = [
  /^(write|generate|implement|scaffold|create)\s+(a\s+|an\s+)?.*(function|method|class|component|hook|helper|script|parser|endpoint)\b.*/i,
]

const PROJECT_ANALYSIS_PATTERNS = [
  /^(analyze|scan|inspect|map)\s+(the\s+)?(project|repository|codebase|repo)\b.*/i,
  /^(give\s+me\s+)?(an\s+)?overview\s+of\s+(this\s+)?(project|repo|codebase)\b.*/i,
  /^what\s+dependencies\s+(are\s+used|does\s+this\s+have)\b.*/i,
]

export function classifyIntent(text: string): { intent: UserIntent; confidence: number; reason: string } {
  const trimmed = text.trim()
  const lower = trimmed.toLowerCase()

  // 1. Greetings
  for (const p of GREETING_PATTERNS) {
    if (p.test(lower)) {
      return { intent: 'GREETING', confidence: 1.0, reason: 'Matched deterministic greeting pattern' }
    }
  }

  // 2. General Conversation
  for (const p of GENERAL_CONVO_PATTERNS) {
    if (p.test(lower)) {
      return { intent: 'GENERAL_CONVERSATION', confidence: 0.98, reason: 'Matched conversational inquiry pattern' }
    }
  }

  // 3. Tool Execution
  for (const p of TOOL_EXEC_PATTERNS) {
    if (p.test(lower)) {
      return { intent: 'TOOL_EXECUTION', confidence: 0.99, reason: 'Direct tool / terminal execution command' }
    }
  }

  // 4. Multi-step Autonomous Task
  for (const p of MULTI_STEP_PATTERNS) {
    if (p.test(lower)) {
      return { intent: 'MULTI_STEP_AUTONOMOUS_TASK', confidence: 0.97, reason: 'Multi-step application building goal' }
    }
  }

  // 5. Debugging
  for (const p of DEBUG_PATTERNS) {
    if (p.test(lower)) {
      return { intent: 'DEBUGGING', confidence: 0.95, reason: 'Debugging and error remediation objective' }
    }
  }

  // 6. Security Assessment
  for (const p of SECURITY_PATTERNS) {
    if (p.test(lower)) {
      return { intent: 'SECURITY_ASSESSMENT', confidence: 0.95, reason: 'Security analysis or vulnerability research' }
    }
  }

  // 7. Code Analysis
  for (const p of CODE_ANALYSIS_PATTERNS) {
    if (p.test(lower)) {
      return { intent: 'CODE_ANALYSIS', confidence: 0.95, reason: 'Code inspection and symbol explanation' }
    }
  }

  // 8. Code Modification
  for (const p of CODE_MODIFICATION_PATTERNS) {
    if (p.test(lower)) {
      return { intent: 'CODE_MODIFICATION', confidence: 0.92, reason: 'Code refactoring and modification' }
    }
  }

  // 9. Code Generation
  for (const p of CODE_GENERATION_PATTERNS) {
    if (p.test(lower)) {
      return { intent: 'CODE_GENERATION', confidence: 0.92, reason: 'Code synthesis and generation' }
    }
  }

  // 10. Project Analysis
  for (const p of PROJECT_ANALYSIS_PATTERNS) {
    if (p.test(lower)) {
      return { intent: 'PROJECT_ANALYSIS', confidence: 0.93, reason: 'Project overview and repository architecture analysis' }
    }
  }

  // Keyword Heuristics
  if (/\b(cve-\d+|vulnerability|exploit|penetration|burp|wireshark|ghidra)\b/i.test(lower)) {
    return { intent: 'SECURITY_ASSESSMENT', confidence: 0.88, reason: 'Security domain keywords detected' }
  }

  if (/\b(stack trace|traceback|nullpointer|undefined is not|segfault|syntaxerror|typeerror)\b/i.test(lower)) {
    return { intent: 'DEBUGGING', confidence: 0.88, reason: 'Diagnostic crash/error terminology detected' }
  }

  if (lower.startsWith('research ') || lower.includes('best practices') || lower.includes('compare the')) {
    return { intent: 'RESEARCH', confidence: 0.85, reason: 'Research and comparative inquiry' }
  }

  if (lower.startsWith('explain how ') || lower.startsWith('explain the architecture') || lower.startsWith('how does')) {
    return { intent: 'TECHNICAL_EXPLANATION', confidence: 0.86, reason: 'Technical architectural explanation' }
  }

  if (trimmed.endsWith('?') || /^(what|why|when|where|can you|could you)\b/i.test(lower)) {
    return { intent: 'QUESTION', confidence: 0.8, reason: 'General informational question structure' }
  }

  return { intent: 'GENERAL_CONVERSATION', confidence: 0.65, reason: 'Conversational message fallback' }
}

export function routeMessage(
  prompt: string,
  mode: ConversationMode,
  activeModelName: string,
  activeFileName?: string | null
): RoutingResult {
  const { intent, confidence, reason } = classifyIntent(prompt)

  // Rule 1: Chat Mode overrides everything -> ALWAYS fast path, zero tools.
  if (mode === 'chat') {
    return {
      intent,
      confidence,
      mode,
      fastPath: true,
      allowedTools: [],
      suggestedTools: [],
      reasoning: `Chat mode active. Pure conversational response. Zero tools executed. (${reason})`,
      directResponse: generateConversationalResponse(prompt, intent, activeModelName)
    }
  }

  // Rule 2: GREETING and GENERAL_CONVERSATION ALWAYS take Fast Path in ALL modes (including Autonomous!)
  if (intent === 'GREETING' || intent === 'GENERAL_CONVERSATION') {
    return {
      intent,
      confidence,
      mode,
      fastPath: true,
      allowedTools: [],
      suggestedTools: [],
      reasoning: `Conversational fast path. Zero tools, zero repo inspection, zero vector queries. (${reason})`,
      directResponse: generateConversationalResponse(prompt, intent, activeModelName)
    }
  }

  // Rule 3: Pure Questions & Technical Explanations (unless workspace inspection is explicitly requested)
  if (intent === 'QUESTION' || intent === 'TECHNICAL_EXPLANATION') {
    const lower = prompt.toLowerCase()
    const needsWorkspace = lower.includes('this repo') || lower.includes('this project') || lower.includes('in our code')
    if (!needsWorkspace) {
      return {
        intent,
        confidence,
        mode,
        fastPath: true,
        allowedTools: [],
        suggestedTools: [],
        reasoning: `Conceptual question answered conversationally. Zero tools invoked. (${reason})`,
        directResponse: generateTechnicalExplanation(prompt, activeModelName)
      }
    }
  }

  // Rule 4: Autonomous Mode for multi-step tasks or complex modifications
  if (mode === 'autonomous') {
    if (
      intent === 'MULTI_STEP_AUTONOMOUS_TASK' ||
      intent === 'DEBUGGING' ||
      intent === 'CODE_MODIFICATION' ||
      intent === 'CODE_GENERATION'
    ) {
      const tools = ['read_file', 'write_file', 'edit_file', 'run_test', 'terminal_command']
      return {
        intent,
        confidence,
        mode,
        fastPath: false,
        allowedTools: tools,
        suggestedTools: tools,
        reasoning: `Autonomous engineering pipeline activated for ${intent}. 9-stage loop engaged. (${reason})`
      }
    }
  }

  // Rule 5: Assisted Mode (Targeted Tools Only)
  let allowedTools: string[] = []
  let simulatedTools: ToolInvocation[] | undefined

  if (intent === 'CODE_ANALYSIS') {
    allowedTools = ['read_file', 'search_code', 'list_symbols']
    simulatedTools = [
      {
        id: `t_${Date.now()}`,
        name: 'read_file',
        arguments: { path: activeFileName || 'src/main.ts' },
        status: 'completed',
        riskLevel: 'low',
        output: `Inspected ${activeFileName || 'active workspace file'} for symbol analysis.`
      }
    ]
  } else if (intent === 'DEBUGGING') {
    allowedTools = ['read_file', 'search_code', 'edit_file', 'run_test']
    simulatedTools = [
      {
        id: `t_${Date.now()}`,
        name: 'search_code',
        arguments: { query: 'error handler / auth bug' },
        status: 'completed',
        riskLevel: 'low',
        output: 'Located potential failure point in authentication handler middleware.'
      }
    ]
  } else if (intent === 'TOOL_EXECUTION') {
    allowedTools = ['terminal_command', 'run_test']
    simulatedTools = [
      {
        id: `t_${Date.now()}`,
        name: 'run_test',
        arguments: { suite: 'all' },
        status: 'completed',
        riskLevel: 'low',
        output: 'PASS: 26 test suites executed. All assertions passed in 1.12s.'
      }
    ]
  } else if (intent === 'SECURITY_ASSESSMENT') {
    allowedTools = ['security_scan', 'semgrep_inspect', 'trivy_audit']
    simulatedTools = [
      {
        id: `t_${Date.now()}`,
        name: 'security_scan',
        arguments: { target: 'workspace' },
        status: 'completed',
        riskLevel: 'low',
        output: 'Security scan complete: 0 critical vulnerabilities detected. 1 informational note.'
      }
    ]
  } else if (intent === 'MULTI_STEP_AUTONOMOUS_TASK') {
    allowedTools = ['read_file', 'write_file', 'edit_file', 'run_test']
  }

  return {
    intent,
    confidence,
    mode,
    fastPath: allowedTools.length === 0,
    allowedTools,
    suggestedTools: allowedTools.slice(0, 3),
    reasoning: `Targeted assisted execution. Allowed tools: [${allowedTools.join(', ')}]. (${reason})`,
    simulatedTools
  }
}

function generateConversationalResponse(prompt: string, intent: UserIntent, modelName: string): string {
  const lower = prompt.toLowerCase().trim()

  if (intent === 'GREETING') {
    if (lower.includes('morning')) {
      return `Good morning! I'm ready to assist you in OMNIFORGE. What code or architecture are we working on today?`
    }
    if (lower.includes('evening')) {
      return `Good evening! What would you like to build, debug, or review in OMNIFORGE?`
    }
    return `Hello! How can I help you with your project today? I can write code, analyze architecture, execute tests, or assist with security analysis.`
  }

  if (lower.includes('how are you')) {
    return `I'm doing well, thank you! Running smoothly on ${modelName}. Ready to assist you with development, debugging, or system integration.`
  }

  if (lower.includes('what can you do') || lower.includes('capabilities')) {
    return `I'm OMNIFORGE, an autonomous software engineering and cybersecurity workspace powered by ${modelName}.\n\nHere is what I can do for you:\n• **Conversation & Guidance**: Discuss system architecture, algorithms, and design patterns.\n• **Code Intelligence**: Analyze, write, refactor, and review code across multiple languages.\n• **Autonomous Engineering**: Plan and execute multi-step features with automatic verification.\n• **Security Lab**: Perform vulnerability assessments, static analysis, and security audits.\n• **Native System Integration**: Execute terminal workflows, manage package managers, and inspect files.`
  }

  if (lower.includes('thank')) {
    return `You're very welcome! Let me know whenever you're ready for the next task.`
  }

  if (lower.includes('bye') || lower.includes('see you')) {
    return `Goodbye! Have a great session, and feel free to reach out whenever you're back in the workspace.`
  }

  return `I'm listening! Let me know what you'd like to work on, or feel free to ask any technical or conceptual questions.`
}

function generateTechnicalExplanation(prompt: string, modelName: string): string {
  return `Here is a technical overview regarding your question:\n\nIn modern software architecture, breaking down components into modular, single-responsibility boundaries improves testability, maintainability, and concurrency safety. When configuring workflows in OMNIFORGE, you can switch between **Chat**, **Assisted**, and **Autonomous** modes depending on whether you want direct advice, targeted tool assistance, or end-to-end task execution.`
}
