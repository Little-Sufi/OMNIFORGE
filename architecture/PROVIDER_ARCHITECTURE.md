# OMNIFORGE — Provider Architecture & Model Abstraction Layer

> **Document Version:** 1.0.0  
> **Status:** Final Architectural Specification  
> **Target Subsystem:** `packages/ai-engine`  
> **Core Principle:** Strict Provider Independence & Model Routing Decoupling  

---

## 1. Design Philosophy

The AI Model Engine in OMNIFORGE is engineered to guarantee zero vendor lock-in and complete decoupling from the agent execution layer. Model providers—whether local daemons like Ollama and LM Studio or cloud APIs such as Anthropic, OpenAI, and Google—differ substantially in wire protocols, function calling representations, token limits, and rate limiting behaviors.

OMNIFORGE resolves this through a three-tier model architecture:
1. **Provider Layer:** Represents physical or remote connection targets, manages authentication credentials, network timeouts, proxies, and connection health.
2. **Adapter Layer:** Normalizes heterogeneous payloads (OpenAI JSON tools vs. Anthropic XML blocks vs. Gemini tool declarations) into a unified internal representation.
3. **Routing & Vault Layer:** Directs incoming inference requests to the optimal model based on cost, context length, active rate limits, and fallback policies, automatically rotating across multiple API keys.

```mermaid
flowchart TD
    subgraph ClientReq["Agent / Task Request"]
        Prompt["Standardized Inference Request<br/>(Messages, Tools, Budget)"]
    end

    subgraph RoutingTier["Model Routing & Governance"]
        Router["Model Router (Rule Engine)"]
        KeyVault["Multi-Key Vault & Rate Limiter"]
        CircuitBreaker["Circuit Breaker & Fallback Chain"]
    end

    subgraph AdapterTier["Unified Model Adapters"]
        AdapterBase["BaseModelAdapter (Abstract Contract)"]
        OllamaAdapt["OllamaAdapter (Localhost)"]
        LMStudioAdapt["LMStudioAdapter (Localhost)"]
        OpenAIAdapt["OpenAICompatibleAdapter"]
        AnthropicAdapt["AnthropicAdapter"]
        GoogleAdapt["GoogleGeminiAdapter"]
    end

    subgraph Endpoints["Model Execution Endpoints"]
        LocalGPU["Local Silicon (Ollama / LM Studio)"]
        CloudAPI["Cloud Providers (OpenAI, Anthropic, Google)"]
    end

    Prompt --> Router
    Router --> KeyVault
    KeyVault --> CircuitBreaker
    CircuitBreaker --> AdapterBase
    AdapterBase --> OllamaAdapt & LMStudioAdapt & OpenAIAdapt & AnthropicAdapt & GoogleAdapt
    OllamaAdapt & LMStudioAdapt --> LocalGPU
    OpenAIAdapt & AnthropicAdapt & GoogleAdapt --> CloudAPI
```

---

## 2. Core Python Abstract Interfaces

### 2.1 Standardized Data Contracts

```python
from dataclasses import dataclass, field
from enum import Enum
from typing import Any, AsyncGenerator, Dict, List, Optional, Union

class Role(str, Enum):
    SYSTEM = "system"
    USER = "user"
    ASSISTANT = "assistant"
    TOOL = "tool"

@dataclass
class ToolDefinition:
    name: str
    description: str
    parameters_schema: Dict[str, Any]  # JSON Schema specification

@dataclass
class ToolCall:
    id: str
    name: str
    arguments: Dict[str, Any]

@dataclass
class Message:
    role: Role
    content: str
    name: Optional[str] = None
    tool_calls: Optional[List[ToolCall]] = None
    tool_call_id: Optional[str] = None

@dataclass
class StreamChunk:
    delta_text: str = ""
    thought_delta: str = ""
    tool_calls: Optional[List[ToolCall]] = None
    is_finish: bool = False
    finish_reason: Optional[str] = None
    input_tokens: int = 0
    output_tokens: int = 0

@dataclass
class ModelCapabilities:
    context_window: int
    max_output_tokens: int
    supports_tools: bool
    supports_vision: bool
    supports_streaming: bool
    supports_json_schema: bool
```

### 2.2 Abstract Provider (`BaseProvider`)

```python
from abc import ABC, abstractmethod

class BaseProvider(ABC):
    """Represents a remote or local AI service endpoint."""

    def __init__(self, provider_id: str, name: str, base_url: str, config: Dict[str, Any]):
        self.provider_id = provider_id
        self.name = name
        self.base_url = base_url
        self.config = config
        self._is_available: bool = False

    @abstractmethod
    async def initialize(self) -> None:
        """Verify network connectivity and validate credentials."""
        pass

    @abstractmethod
    async def health_check(self) -> bool:
        """Return True if the endpoint is reachable and responding."""
        pass

    @abstractmethod
    async def discover_models(self) -> List[str]:
        """Query the provider to return currently active model IDs."""
        pass

    @property
    def is_available(self) -> bool:
        return self._is_available
```

### 2.3 Abstract Model Adapter (`BaseModelAdapter`)

```python
class BaseModelAdapter(ABC):
    """Standardizes request formulation and response streaming across models."""

    def __init__(self, provider: BaseProvider, model_id: str, capabilities: ModelCapabilities):
        self.provider = provider
        self.model_id = model_id
        self.capabilities = capabilities

    @abstractmethod
    async def generate_stream(
        self,
        messages: List[Message],
        tools: Optional[List[ToolDefinition]] = None,
        temperature: float = 0.2,
        max_tokens: Optional[int] = None,
        api_key: Optional[str] = None,
    ) -> AsyncGenerator[StreamChunk, None]:
        """Stream normalized response tokens and tool calls from the model."""
        pass

    @abstractmethod
    def count_tokens(self, messages: List[Message]) -> int:
        """Estimate or accurately calculate token count for the given message list."""
        pass
```

---

## 3. Built-In Provider Adapters

### 3.1 Local Offline Adapters

#### `OllamaAdapter`
- **Target Endpoint:** Default `http://127.0.0.1:11434`.
- **Protocol:** Asynchronous HTTP/JSON over `httpx`.
- **Streaming:** Consumes `/api/chat` newline-delimited JSON stream.
- **Tool Calling:** Formats tool definitions into Ollama's schema and decodes JSON-serialized function calls.
- **Offline Guarantee:** 100% functional without internet access. Automatically detects models installed locally via `ollama list`.

#### `LMStudioAdapter`
- **Target Endpoint:** Default `http://127.0.0.1:1234/v1`.
- **Protocol:** Standard OpenAI-compatible REST API.
- **Streaming:** Server-Sent Events (SSE) `/v1/chat/completions`.
- **Offline Guarantee:** 100% local inference on Apple Silicon (MLX/Metal) or Windows/Linux (CUDA/ROCm).

### 3.2 Cloud & Enterprise Adapters

#### `OpenAICompatibleAdapter`
- **Targets:** OpenAI (GPT-4o, o1, o3-mini), Groq, DeepSeek, Together AI, Mistral, vLLM, TensorRT-LLM, OpenRouter.
- **Features:** Standard JSON Schema tool definitions, parallel tool calling parsing, and unified SSE handling.

#### `AnthropicAdapter`
- **Targets:** Claude 3.5 Sonnet, Claude 3.5 Haiku, Claude 3 Opus.
- **Protocol:** Anthropic Messages API (`/v1/messages`).
- **Features:** Direct support for `thinking` blocks (extended reasoning tokens), native tool call definitions, and caching control flags (`prompt_caching`).

#### `GoogleGeminiAdapter`
- **Targets:** Gemini 1.5 Pro, Gemini 1.5 Flash, Gemini 2.0 Flash.
- **Protocol:** Google GenAI REST / RPC API.
- **Features:** Native multimodal token streaming, large context window (up to 2M tokens), structured output modes.

---

## 4. Multi-Key Vault & Rate-Limit Management

OMNIFORGE addresses enterprise rate limiting (`HTTP 429 Too Many Requests`) and organization quota partitioning through an active Key Vault:

```mermaid
flowchart TD
    Req["Request for Provider: Anthropic"] --> Selector["Key Vault Selector"]
    
    subgraph KeyPool["Active Key Pool (Provider: Anthropic)"]
        K1["Key A: Org Production<br/>(RPM: 85%, TPM: 40%)"]
        K2["Key B: Team Backup<br/>(RPM: 10%, TPM: 15%)"]
        K3["Key C: Personal Fallback<br/>(Status: Cool-down 429)"]
    end

    Selector -->|Evaluate Usage & RPM| K2
    K2 -->|Execute Request| RemoteAPI["Anthropic Cloud API"]
    
    RemoteAPI -- "Success (200 OK)" --> UpdateCounters["Update Token Usage Metrics"]
    RemoteAPI -- "HTTP 429 Quota Exceeded" --> Penalty["Apply Penalty & Cool-down to Key<br/>Auto-Retry with Key A"]
```

### 4.1 Key Storage & Cryptography
- Every API key is encrypted using **AES-256-GCM** before touching SQLite.
- The master encryption key is derived using **PBKDF2-HMAC-SHA256** (100,000 iterations) from an OS Keychain secret or a user-supplied master passphrase.
- Keys are decrypted strictly in memory at the moment of request dispatch and are scrubbed from process memory immediately after use.
- Keys are never output in logs, debug traces, or error messages.

### 4.2 Rotation Algorithms
1. **Weighted Round-Robin with Capacity Scoring:** Keys with lower utilization relative to their RPM/TPM limits receive higher selection weights.
2. **Adaptive Backoff on 429:** When a provider returns HTTP 429, the offending key is marked with a dynamic penalty duration (default: 60 seconds or parsed `Retry-After` header). The request is seamlessly retried using the next available key in the pool.

---

## 5. Intelligent Model Routing Engine

In multi-agent engineering workflows, using top-tier frontier models for trivial tasks (e.g., formatting a JSON string or listing files) is both cost-prohibitive and slow. The OMNIFORGE Model Router dynamically matches tasks to models:

```mermaid
flowchart LR
    Task["Task Requirements<br/>(Code Refactor, 45k Context)"] --> Router{"Model Router"}
    
    Router -->|High Reasoning Required| M1["Claude 3.5 Sonnet / o3-mini"]
    Router -->|Rapid Linting / Low Latency| M2["Local DeepSeek-Coder 7B"]
    Router -->|Massive Repo Context > 200k| M3["Gemini 1.5 Pro (2M Window)"]
    Router -->|Offline Detected| M4["Ollama Llama 3 8B"]
```

### 5.1 Routing Rules & Conditions
Routing rules are evaluated in priority order using structured predicates:
- `task_type`: `"architecture"`, `"code_generation"`, `"unit_test"`, `"lint"`, `"chat"`
- `context_token_estimate`: Target context length requirements
- `required_capabilities`: `["tools"]`, `["vision"]`, `["json_schema"]`
- `max_cost_threshold`: Ceiling on cost per 1M tokens
- `network_mode`: `"offline_only"`, `"prefer_local"`, `"allow_cloud"`

### 5.2 Circuit Breaker & Fallback Cascades
If a cloud provider experiences sustained outages (e.g., 3 consecutive network timeouts), the circuit breaker trips to `OPEN` status, immediately routing subsequent requests to local Ollama/LM Studio models without waiting for network timeouts.

---

## 6. Offline Operation & Graceful Degradation

OMNIFORGE continuously monitors connectivity to local and remote endpoints:
1. **Network Independence:** If the host machine disconnects from the internet, the router automatically restricts routing candidates to local providers (`is_local = 1`).
2. **Local Model Fallback:** Tasks configured for cloud models automatically degrade to the best available local model (e.g., falling back from `Claude 3.5 Sonnet` to `Ollama qwen2.5-coder:14b`).
3. **Capability Degradation Notification:** If a task requires capabilities unavailable locally (e.g., vision processing on a non-vision local model), OMNIFORGE alerts the user and requests instruction adjustments.

---

## 7. Provider Configuration Schema Example

```yaml
# config/providers.yaml
providers:
  - id: "prov_ollama_local"
    name: "Local Ollama"
    type: "ollama"
    base_url: "http://127.0.0.1:11434"
    is_local: true
    settings:
      timeout_seconds: 120
    models:
      - id: "qwen2.5-coder:14b"
        display_name: "Qwen 2.5 Coder 14B (Local)"
        context_window: 32768
        supports_tools: true

  - id: "prov_anthropic"
    name: "Anthropic Cloud"
    type: "anthropic"
    base_url: "https://api.anthropic.com/v1"
    is_local: false
    keys:
      - label: "Primary Org Key"
        env_ref: "ANTHROPIC_API_KEY"
        rate_limit_rpm: 50
    models:
      - id: "claude-3-5-sonnet-20241022"
        display_name: "Claude 3.5 Sonnet"
        context_window: 200000
        supports_tools: true
```

---

*End of PROVIDER_ARCHITECTURE.md*
