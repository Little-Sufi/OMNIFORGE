# OMNIFORGE — Comprehensive Database Schema Specification

> **Document Version:** 1.0.0  
> **Status:** Final Schema Architecture  
> **Primary Storage Engine:** SQLite 3 (WAL Mode Enabled)  
> **Optional Storage Engine:** PostgreSQL 15+ (Enterprise Server Deployment)  
> **Vector Extension:** `sqlite-vss` / SQLite Vector Extensibility or PGVector  

---

## 1. Storage Architecture Overview

OMNIFORGE follows a dual-storage paradigm:
1. **Relational Meta-Store:** Houses structured configuration, credentials, project metadata, conversations, agent state machines, tool audits, and plugin registries. The default implementation is an embedded SQLite 3 database operating in Write-Ahead Logging (`WAL`) mode with synchronous level set to `NORMAL` and memory-mapped I/O (`mmap_size = 268435456` / 256MB). This guarantees high-throughput concurrent reads and microsecond write latencies without external database management overhead.
2. **Vector Index Store:** Handles semantic vector embeddings for codebase chunks, documentation, and conversational retrieval. In local desktop mode, this is achieved via SQLite virtual tables (`sqlite-vss` / vector BLOBs with hierarchical clustering). In PostgreSQL enterprise deployments, standard `pgvector` indexes (`HNSW` / `IVFFlat`) are utilized.

---

## 2. Entity-Relationship Model

```mermaid
erDiagram
    PROJECTS ||--o{ FILES : contains
    PROJECTS ||--o{ CONVERSATIONS : scopes
    PROJECTS ||--o{ VECTOR_EMBEDDINGS : indexes

    PROVIDERS ||--o{ API_KEYS : authenticates_with
    PROVIDERS ||--o{ MODELS : exposes
    MODELS ||--o{ MODEL_ROUTING_RULES : routes_to

    CONVERSATIONS ||--o{ MESSAGES : records
    CONVERSATIONS ||--o{ AGENT_INSTANCES : executes

    AGENTS ||--o{ AGENT_INSTANCES : instantiates
    AGENTS ||--o{ SWARM_MEMBERS : participates_in
    SWARMS ||--o{ SWARM_MEMBERS : groups

    AGENT_INSTANCES ||--o{ EXECUTION_LOGS : generates
    AGENT_INSTANCES ||--o{ AGENT_INSTANCES : spawns_child

    PLUGINS ||--o{ PLUGIN_HOOKS : registers
    MCP_SERVERS ||--o{ TOOL_DEFINITIONS : discovers
    CONNECTORS ||--o{ TOOL_DEFINITIONS : provides
    FILES ||--o{ VECTOR_EMBEDDINGS : chunks_into
```

---

## 3. Core Database Tables (DDL Specifications)

The following Data Definition Language (DDL) statements are written in fully compliant SQLite syntax. All foreign keys enforce referential integrity with cascading updates and deletes where appropriate.

### 3.1 AI Provider & Model Management

```sql
-- AI Provider Configuration
CREATE TABLE IF NOT EXISTS providers (
    id TEXT PRIMARY KEY,                       -- e.g., 'prov_openai', 'prov_ollama', 'prov_anthropic'
    name TEXT NOT NULL UNIQUE,                 -- Human-readable name (e.g., 'OpenAI Cloud', 'Ollama Local')
    provider_type TEXT NOT NULL,               -- 'ollama', 'lmstudio', 'openai_compatible', 'anthropic', 'google'
    base_url TEXT NOT NULL,                    -- API base endpoint (e.g., 'http://localhost:11434', 'https://api.openai.com/v1')
    is_active INTEGER NOT NULL DEFAULT 1,      -- 1 = Enabled, 0 = Disabled
    is_local INTEGER NOT NULL DEFAULT 0,       -- 1 = Localhost/Offline, 0 = Remote Cloud
    settings_json TEXT DEFAULT '{}',           -- Custom provider headers, timeout configs, proxy settings
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP
);

-- Multi-Key Vault per Provider
CREATE TABLE IF NOT EXISTS api_keys (
    id TEXT PRIMARY KEY,
    provider_id TEXT NOT NULL REFERENCES providers(id) ON DELETE CASCADE,
    label TEXT NOT NULL,                       -- e.g., 'Personal Tier-1', 'Org Enterprise Secondary'
    key_ciphertext BLOB NOT NULL,              -- AES-256-GCM encrypted key payload
    key_nonce BLOB NOT NULL,                   -- 12-byte initialization vector / nonce
    key_tag BLOB NOT NULL,                     -- 16-byte authentication tag
    key_hash TEXT NOT NULL,                    -- SHA-256 fingerprint for deduplication
    is_active INTEGER NOT NULL DEFAULT 1,
    priority INTEGER NOT NULL DEFAULT 10,      -- Priority rank for rotation
    rate_limit_rpm INTEGER DEFAULT NULL,       -- Requests per minute ceiling (NULL = unlimited)
    rate_limit_tpm INTEGER DEFAULT NULL,       -- Tokens per minute ceiling (NULL = unlimited)
    current_rpm_counter INTEGER DEFAULT 0,
    current_tpm_counter INTEGER DEFAULT 0,
    window_reset_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    last_used_at DATETIME DEFAULT NULL,
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP
);

-- Available Models Registry
CREATE TABLE IF NOT EXISTS models (
    id TEXT PRIMARY KEY,                       -- e.g., 'mod_claude_35_sonnet', 'mod_deepseek_r1_local'
    provider_id TEXT NOT NULL REFERENCES providers(id) ON DELETE CASCADE,
    model_identifier TEXT NOT NULL,            -- Raw provider model ID (e.g., 'claude-3-5-sonnet-20241022')
    display_name TEXT NOT NULL,
    context_window INTEGER NOT NULL,           -- Maximum input/output context length in tokens
    max_output_tokens INTEGER DEFAULT 4096,
    supports_tools INTEGER NOT NULL DEFAULT 1, -- Function calling capability
    supports_vision INTEGER NOT NULL DEFAULT 0,
    supports_streaming INTEGER NOT NULL DEFAULT 1,
    cost_per_million_input REAL DEFAULT 0.0,   -- USD pricing for usage tracking
    cost_per_million_output REAL DEFAULT 0.0,
    is_active INTEGER NOT NULL DEFAULT 1,
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP
);

-- Model Routing & Fallback Rules
CREATE TABLE IF NOT EXISTS model_routing_rules (
    id TEXT PRIMARY KEY,
    rule_name TEXT NOT NULL UNIQUE,
    priority INTEGER NOT NULL DEFAULT 100,     -- Evaluation order (lower executes first)
    condition_expression TEXT NOT NULL,        -- JSON or Python predicate (e.g., '{"task_type": "code_refactor", "min_context": 32000}')
    target_model_id TEXT NOT NULL REFERENCES models(id) ON DELETE RESTRICT,
    fallback_model_id TEXT REFERENCES models(id) ON DELETE SET NULL,
    is_active INTEGER NOT NULL DEFAULT 1,
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP
);
```

### 3.2 Projects & File Indexing

```sql
-- Tracked Workspaces
CREATE TABLE IF NOT EXISTS projects (
    id TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    root_path TEXT NOT NULL UNIQUE,            -- Canonical filesystem absolute path
    default_branch TEXT DEFAULT 'main',
    settings_json TEXT DEFAULT '{}',           -- Exclude paths, custom build commands, lint targets
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP
);

-- Project File Metadata & AST Cache
CREATE TABLE IF NOT EXISTS files (
    id TEXT PRIMARY KEY,
    project_id TEXT NOT NULL REFERENCES projects(id) ON DELETE CASCADE,
    relative_path TEXT NOT NULL,               -- Path relative to workspace root (e.g., 'src/api/auth.py')
    content_hash TEXT NOT NULL,                -- SHA-256 hash of file content
    file_size_bytes INTEGER NOT NULL,
    mime_type TEXT DEFAULT 'text/plain',
    language TEXT DEFAULT 'unknown',
    is_binary INTEGER NOT NULL DEFAULT 0,
    last_indexed_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    UNIQUE(project_id, relative_path)
);
```

### 3.3 Conversations & Messages

```sql
-- Conversational Workspaces
CREATE TABLE IF NOT EXISTS conversations (
    id TEXT PRIMARY KEY,
    project_id TEXT NOT NULL REFERENCES projects(id) ON DELETE CASCADE,
    title TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'active',     -- 'active', 'archived', 'paused'
    metadata_json TEXT DEFAULT '{}',
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP
);

-- Full Message History
CREATE TABLE IF NOT EXISTS messages (
    id TEXT PRIMARY KEY,
    conversation_id TEXT NOT NULL REFERENCES conversations(id) ON DELETE CASCADE,
    parent_message_id TEXT REFERENCES messages(id) ON DELETE SET NULL,
    role TEXT NOT NULL,                        -- 'system', 'user', 'assistant', 'tool'
    content TEXT NOT NULL,                     -- Textual content or structured prompt
    model_id TEXT REFERENCES models(id) ON DELETE SET NULL,
    tokens_input INTEGER DEFAULT 0,
    tokens_output INTEGER DEFAULT 0,
    tool_calls_json TEXT DEFAULT NULL,         -- JSON array of requested tool calls
    tool_call_id TEXT DEFAULT NULL,            -- Associated tool call ID when role == 'tool'
    execution_duration_ms INTEGER DEFAULT 0,
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP
);
```

### 3.4 Agent Engine & Swarm Topologies

```sql
-- Agent Archetypes
CREATE TABLE IF NOT EXISTS agents (
    id TEXT PRIMARY KEY,                       -- e.g., 'agent_coding', 'agent_reviewer', 'agent_terminal'
    name TEXT NOT NULL UNIQUE,
    role_description TEXT NOT NULL,
    system_prompt_template TEXT NOT NULL,
    capabilities_json TEXT NOT NULL DEFAULT '[]', -- Array of capability tags (e.g., ['file_write', 'pty_exec'])
    default_model_id TEXT REFERENCES models(id) ON DELETE SET NULL,
    is_builtin INTEGER NOT NULL DEFAULT 1,     -- 1 = First-party, 0 = Custom user/plugin defined
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP
);

-- Active Agent Execution Instances
CREATE TABLE IF NOT EXISTS agent_instances (
    id TEXT PRIMARY KEY,
    agent_id TEXT NOT NULL REFERENCES agents(id) ON DELETE CASCADE,
    conversation_id TEXT NOT NULL REFERENCES conversations(id) ON DELETE CASCADE,
    parent_instance_id TEXT REFERENCES agent_instances(id) ON DELETE SET NULL,
    status TEXT NOT NULL DEFAULT 'initialized', -- 'initialized', 'planning', 'executing', 'waiting', 'completed', 'failed'
    current_goal TEXT NOT NULL,
    step_count INTEGER NOT NULL DEFAULT 0,
    memory_scratchpad_json TEXT DEFAULT '{}',  -- Transient context and blackboard notes
    allocated_token_budget INTEGER DEFAULT 100000,
    consumed_tokens INTEGER DEFAULT 0,
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP
);

-- Multi-Agent Swarms
CREATE TABLE IF NOT EXISTS swarms (
    id TEXT PRIMARY KEY,
    name TEXT NOT NULL UNIQUE,
    strategy TEXT NOT NULL,                    -- 'hierarchical', 'collaborative_pipeline', 'consensus_review', 'fan_out'
    max_parallel_agents INTEGER NOT NULL DEFAULT 4,
    configuration_json TEXT DEFAULT '{}',
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP
);

-- Swarm Membership Mapping
CREATE TABLE IF NOT EXISTS swarm_members (
    id TEXT PRIMARY KEY,
    swarm_id TEXT NOT NULL REFERENCES swarms(id) ON DELETE CASCADE,
    agent_id TEXT NOT NULL REFERENCES agents(id) ON DELETE CASCADE,
    assigned_role TEXT NOT NULL,               -- e.g., 'coordinator', 'worker', 'critic'
    execution_priority INTEGER NOT NULL DEFAULT 10,
    UNIQUE(swarm_id, agent_id)
);
```

### 3.5 Extensibility, Plugins & Tooling

```sql
-- Plugin Manifest Registry
CREATE TABLE IF NOT EXISTS plugins (
    id TEXT PRIMARY KEY,
    name TEXT NOT NULL UNIQUE,
    version TEXT NOT NULL,
    author TEXT DEFAULT '',
    description TEXT DEFAULT '',
    is_enabled INTEGER NOT NULL DEFAULT 1,
    manifest_json TEXT NOT NULL,               -- Complete parsed plugin manifest
    installed_path TEXT NOT NULL,
    installed_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP
);

-- Registered Plugin Event Hooks
CREATE TABLE IF NOT EXISTS plugin_hooks (
    id TEXT PRIMARY KEY,
    plugin_id TEXT NOT NULL REFERENCES plugins(id) ON DELETE CASCADE,
    event_name TEXT NOT NULL,                  -- 'pre_tool_call', 'post_tool_call', 'on_file_edit', 'on_agent_init'
    handler_identifier TEXT NOT NULL,
    priority INTEGER NOT NULL DEFAULT 100
);

-- Universal Connectors
CREATE TABLE IF NOT EXISTS connectors (
    id TEXT PRIMARY KEY,
    name TEXT NOT NULL UNIQUE,
    connector_type TEXT NOT NULL,              -- 'git', 'docker', 'playwright', 'lsp'
    config_json TEXT DEFAULT '{}',
    is_active INTEGER NOT NULL DEFAULT 1,
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP
);

-- Model Context Protocol (MCP) Servers
CREATE TABLE IF NOT EXISTS mcp_servers (
    id TEXT PRIMARY KEY,
    name TEXT NOT NULL UNIQUE,
    transport_type TEXT NOT NULL,              -- 'stdio', 'sse'
    command_or_url TEXT NOT NULL,              -- Executable binary path or SSE endpoint URL
    args_json TEXT DEFAULT '[]',               -- Command line arguments array
    env_vars_json TEXT DEFAULT '{}',           -- Environment variables (encrypted credentials referenced)
    is_active INTEGER NOT NULL DEFAULT 1,
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP
);

-- Normalized Unified Tool Catalog
CREATE TABLE IF NOT EXISTS tool_definitions (
    id TEXT PRIMARY KEY,
    name TEXT NOT NULL UNIQUE,                 -- e.g., 'read_file', 'mcp_github_create_issue'
    source_type TEXT NOT NULL,                 -- 'builtin', 'mcp', 'plugin', 'connector'
    source_id TEXT NOT NULL,                   -- FK reference to connector/mcp/plugin id
    description TEXT NOT NULL,
    parameters_schema_json TEXT NOT NULL,      -- JSON Schema for tool parameters
    risk_level TEXT NOT NULL DEFAULT 'low',    -- 'read_only' (low), 'reversible_write' (medium), 'destructive_exec' (high)
    requires_user_approval INTEGER NOT NULL DEFAULT 0
);
```

### 3.6 Security & Execution Audit Logging

```sql
-- Immutable Execution Audit Trail
CREATE TABLE IF NOT EXISTS execution_logs (
    id TEXT PRIMARY KEY,
    conversation_id TEXT REFERENCES conversations(id) ON DELETE SET NULL,
    agent_instance_id TEXT REFERENCES agent_instances(id) ON DELETE SET NULL,
    tool_name TEXT NOT NULL,
    action_type TEXT NOT NULL,                 -- 'terminal_exec', 'file_write', 'file_delete', 'network_fetch'
    action_payload TEXT NOT NULL,              -- Full command string or file diff
    risk_level TEXT NOT NULL,                  -- 'low', 'medium', 'high'
    approved_by_user INTEGER NOT NULL,         -- 1 = Yes, 0 = Automatically allowed by policy
    exit_code INTEGER DEFAULT NULL,
    stdout_summary TEXT DEFAULT NULL,
    stderr_summary TEXT DEFAULT NULL,
    execution_duration_ms INTEGER NOT NULL,
    executed_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP
);
```

### 3.7 Vector Embeddings & App Settings

```sql
-- Semantic Codebase Embeddings
CREATE TABLE IF NOT EXISTS vector_embeddings (
    id TEXT PRIMARY KEY,
    project_id TEXT NOT NULL REFERENCES projects(id) ON DELETE CASCADE,
    file_id TEXT NOT NULL REFERENCES files(id) ON DELETE CASCADE,
    chunk_index INTEGER NOT NULL,
    start_line INTEGER NOT NULL,
    end_line INTEGER NOT NULL,
    content_chunk TEXT NOT NULL,
    embedding_blob BLOB NOT NULL,              -- Serialized float32 vector array
    embedding_model TEXT NOT NULL,             -- Model used (e.g., 'all-MiniLM-L6-v2', 'text-embedding-3-small')
    metadata_json TEXT DEFAULT '{}',           -- AST node type (class, function, docstring)
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    UNIQUE(file_id, chunk_index)
);

-- Global Key-Value Application Settings
CREATE TABLE IF NOT EXISTS settings (
    key TEXT PRIMARY KEY,
    value_json TEXT NOT NULL,
    description TEXT DEFAULT '',
    updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP
);

-- Schema Migration Version History
CREATE TABLE IF NOT EXISTS migrations (
    version INTEGER PRIMARY KEY,
    name TEXT NOT NULL,
    applied_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP
);
```

---

## 4. Performance Indexes

```sql
-- Fast lookup indexes for common relational queries
CREATE INDEX IF NOT EXISTS idx_api_keys_provider ON api_keys(provider_id);
CREATE INDEX IF NOT EXISTS idx_models_provider ON models(provider_id);
CREATE INDEX IF NOT EXISTS idx_files_project ON files(project_id);
CREATE INDEX IF NOT EXISTS idx_conversations_project ON conversations(project_id);
CREATE INDEX IF NOT EXISTS idx_messages_conversation ON messages(conversation_id, created_at);
CREATE INDEX IF NOT EXISTS idx_agent_instances_conv ON agent_instances(conversation_id);
CREATE INDEX IF NOT EXISTS idx_agent_instances_status ON agent_instances(status);
CREATE INDEX IF NOT EXISTS idx_execution_logs_conv ON execution_logs(conversation_id);
CREATE INDEX IF NOT EXISTS idx_vector_embeddings_project ON vector_embeddings(project_id);
CREATE INDEX IF NOT EXISTS idx_vector_embeddings_file ON vector_embeddings(file_id);
```

---

## 5. Vector Search Strategy

### 5.1 Local Engine: SQLite BLOB + `sqlite-vss`
- Embeddings are generated using either local ONNX models (e.g., `all-MiniLM-L6-v2`, 384 dimensions) or external embedding APIs.
- The `embedding_blob` column stores raw binary IEEE-754 32-bit floating point vectors (`struct.pack(f'{len(vec)}f', *vec)`).
- Fast cosine distance querying is executed either via the `sqlite-vss` virtual table extension or via memory-mapped NumPy dot products across candidate project files when SQLite extensions are not compiled into the host environment.

### 5.2 Enterprise Engine: PostgreSQL + `pgvector`
- In PostgreSQL deployments, the table uses native vector types:
  ```sql
  ALTER TABLE vector_embeddings ADD COLUMN embedding vector(384);
  CREATE INDEX ON vector_embeddings USING hnsw (embedding vector_cosine_ops);
  ```

---

## 6. Migration & Schema Evolution Strategy

- **Alembic / SQLite Pragmas:** All schema migrations are version-controlled using Alembic migrations in `omniforge.storage.migrations`.
- **Integrity Pragmas (Applied on every connection):**
  ```sql
  PRAGMA foreign_keys = ON;
  PRAGMA journal_mode = WAL;
  PRAGMA synchronous = NORMAL;
  PRAGMA cache_size = -64000;  -- 64MB cache
  PRAGMA temp_store = MEMORY;
  PRAGMA busy_timeout = 5000;  -- 5 second lock contention timeout
  ```

---

*End of DATABASE_SCHEMA.md*
