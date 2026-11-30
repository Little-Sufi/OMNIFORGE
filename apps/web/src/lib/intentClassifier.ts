import { ConversationMode, UserIntent } from '../types'

export interface RoutingResult {
  intent: UserIntent
  confidence: number
  mode: ConversationMode
  fastPath: boolean
  allowedTools: string[]
  reasoning: string
  suggestedTools: string[]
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
  /^(analy[sz]e|scan|inspect|map|check|list|examine|review|audit|summarize|summarise)\s+(?:(?:the|this|my|current|active|opened)\s+)*(folder|directory|dir|project|repository|codebase|repo|workspace|files?)\b.*/i,
  /^(give\s+me\s+)?(an\s+)?overview\s+of\s+(?:(?:the|this|my|current|active)\s+)*(project|repo|codebase|folder|directory|files?)\b.*/i,
  /^what\s+(is\s+in(side)?|does)\s+(?:(?:the|this|my|current|active|opened)\s+)*(folder|directory|workspace|repo|project)\b.*/i,
  /^what\s+(dependencies|files|scripts)\s+(are\s+(used|here|in\s+this)|does\s+this\s+have)\b.*/i,
  /^(look|check|read|inspect)\s+(again|closer|closely|inside|these\s+files|the\s+files)\b.*/i,
  /^tell\s+me\s+.*(files?|folder|directory|purpose|used\s+for|scripts?)\b.*/i,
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
  if (/\b(cve-\d+|vulnerability|exploit|penetration|burp|wireshark|ghidra|vpn|port\s+scan|network\s+scan|security\s+scan)\b/i.test(lower)) {
    return { intent: 'SECURITY_ASSESSMENT', confidence: 0.88, reason: 'Security or VPN domain keywords detected' }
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
  activeModelName = 'OMNIFORGE',
  _activeFileName?: string | null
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
      reasoning: `Chat mode active. Pure conversational response. Zero tools executed. (${reason})`
    }
  }

  // Rule 2: Explicit GREETING and confident GENERAL_CONVERSATION take Fast Path cleanly!
  if (intent === 'GREETING' || (intent === 'GENERAL_CONVERSATION' && confidence >= 0.85)) {
    return {
      intent,
      confidence,
      mode,
      fastPath: true,
      allowedTools: [],
      suggestedTools: [],
      reasoning: `Conversational fast path. Zero tools, zero repo inspection. (${reason})`
    }
  }

  // Rule 3: Pure Questions & Technical Explanations (unless workspace inspection is explicitly requested)
  if (intent === 'QUESTION' || intent === 'TECHNICAL_EXPLANATION') {
    const lower = prompt.toLowerCase()
    const needsWorkspace =
      lower.includes('this repo') ||
      lower.includes('this project') ||
      lower.includes('in our code') ||
      lower.includes('workspace') ||
      lower.includes('file')
    if (!needsWorkspace) {
      return {
        intent,
        confidence,
        mode,
        fastPath: true,
        allowedTools: [],
        suggestedTools: [],
        reasoning: `Conceptual question answered directly by ${activeModelName}. (${reason})`
      }
    }
  }

  // Rule 4: Unrestricted / Autonomous Full Cline Coding Mode
  if (mode === 'unrestricted' || mode === 'autonomous') {
    const tools = [
      'list_files',
      'read_file',
      'write_to_file',
      'replace_in_file',
      'search_files',
      'execute_command',
      'git_diff',
      'web_fetch',
      'attempt_completion'
    ]
    return {
      intent,
      confidence,
      mode,
      fastPath: false,
      allowedTools: tools,
      suggestedTools: tools,
      reasoning: `${mode.toUpperCase()} Cline agent pipeline active (${intent}). (${reason})`
    }
  }

  // Rule 5: Assisted Mode (Targeted Tools Only)
  let allowedTools: string[] = ['list_files', 'read_file', 'search_files']

  if (intent === 'CODE_ANALYSIS') {
    allowedTools = ['read_file', 'search_files', 'list_files']
  } else if (intent === 'DEBUGGING') {
    allowedTools = ['read_file', 'search_files', 'replace_in_file', 'execute_command']
  } else if (intent === 'TOOL_EXECUTION') {
    allowedTools = ['execute_command']
  } else if (intent === 'SECURITY_ASSESSMENT') {
    allowedTools = ['read_file', 'search_files', 'execute_command']
  } else if (intent === 'MULTI_STEP_AUTONOMOUS_TASK' || intent === 'CODE_GENERATION' || intent === 'CODE_MODIFICATION') {
    allowedTools = ['read_file', 'write_to_file', 'replace_in_file', 'execute_command']
  }

  return {
    intent,
    confidence,
    mode,
    fastPath: false,
    allowedTools,
    suggestedTools: allowedTools.slice(0, 3),
    reasoning: `Assisted execution for ${intent}. Allowed tools: [${allowedTools.join(', ')}]. (${reason})`
  }
}
