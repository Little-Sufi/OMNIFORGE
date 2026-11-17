# OMNIFORGE — Security Architecture & Vulnerability Policy

> **Document Version:** 2.0.0  
> **Status:** Active Security Specification  
> **Classification:** Public  

---

## 1. Security Philosophy & Threat Model

Autonomous AI software engineering platforms execute generated code, modify filesystems, and interact with network services. Left unrestricted, autonomous agents introduce severe systemic risks:

1. **Path Traversal & Filesystem Poisoning:** Malicious or hallucinated agent actions targeting sensitive host files outside the project workspace (e.g., `~/.ssh/id_rsa`, `/etc/shadow`, `C:\Windows\System32`).
2. **Arbitrary Command Injection:** Insecure shell execution resulting in destructive commands (`rm -rf /`, formatting volumes, privilege escalation via `sudo`).
3. **Credential & Secret Exfiltration:** Accidental ingestion or leakage of API keys, database credentials, or OAuth tokens into vector databases, public LLM prompts, or execution logs.
4. **Server-Side Request Forgery (SSRF):** Browser automation and connector agents querying internal cloud metadata endpoints (`http://169.254.169.254`) or local network services.
5. **Untrusted Plugin Code Execution:** Third-party extensions executing malicious payloads within the agent runtime.

OMNIFORGE resolves these threats through a multi-layered **Defense-in-Depth** security architecture.

---

## 2. Five Layers of Defense-in-Depth

```mermaid
flowchart TD
    AgentAction["Agent Action Request"] --> L1["Layer 1: FilesystemGuard (Path Jailing)"]
    L1 --> L2["Layer 2: CommandRiskClassifier (Tier 0-3 Classification)"]
    L2 --> L3["Layer 3: SecretSanitizer (Automated Redaction)"]
    L3 --> L4["Layer 4: Plugin Sandbox Boundary"]
    L4 --> L5["Layer 5: Browser & Connector SSRF Guard"]
    L5 --> SafeExecution["Safe Sandboxed Execution"]
```

### 2.1 Layer 1: Filesystem Guard (`FilesystemGuard`)
Every file read, write, edit, and deletion passes through `FilesystemGuard` in `omniforge_engine.security`:
- **Canonical Path Resolution:** Resolves real filesystem paths using `os.path.realpath()` to defeat relative traversals (`../../../etc/passwd`).
- **Symlink Traversal Prevention:** Rejects symlinks that resolve outside the designated workspace root jail.
- **Null-Byte & Format Poisoning:** Validates string encoding and rejects null-byte injections.
- **Strict Confinement:** Any path resolving outside `OMNIFORGE_WORKSPACE_ROOT` immediately raises a `FilesystemAccessDeniedError` and triggers an audit log alert.

### 2.2 Layer 2: Command Risk Classifier (`CommandRiskClassifier`)
Terminal commands dispatched by agents are classified into four risk tiers prior to execution:

| Risk Tier | Classification | Sample Commands | Default Security Action |
|-----------|----------------|-----------------|-------------------------|
| **Tier 0** | Read-Only Inspection | `git status`, `git diff`, `ls`, `dir`, `cat`, `grep`, `pwd` | Auto-Approved & Logged |
| **Tier 1** | Safe Build & Test | `npm test`, `pytest`, `cargo check`, `go test`, `tsc --noEmit` | Auto-Approved & Monitored |
| **Tier 2** | Modifying Operations | `pip install`, `npm install`, `docker build`, `git checkout -b` | Execution with Resource Limits |
| **Tier 3** | High-Risk / Destructive | `rm -rf`, `sudo`, `dd`, `format`, `curl | sh`, `chmod -R 777` | **Hard Halt:** Requires Explicit User Confirmation |

### 2.3 Layer 3: Secret Sanitizer (`SecretSanitizer`)
All data destined for disk logs, vector embeddings, memory inspection views, or LLM inference contexts is pre-processed by `SecretSanitizer`:
- **API Keys:** Redacts Anthropic (`sk-ant-...`), OpenAI (`sk-...`), Google AI (`AIza...`), GitHub tokens (`ghp_...`, `github_pat_...`), and Hugging Face tokens.
- **Cryptographic Keys:** Automatically scrubs RSA/ECDSA/OpenSSH private key blocks.
- **Database URIs:** Strips embedded passwords from PostgreSQL, MySQL, and MongoDB connection strings (e.g., `postgres://user:***@host:5432/db`).
- **JSON Web Tokens (JWT):** Identifies and masks standard three-part JWT signatures.

### 2.4 Layer 4: Plugin Sandbox Isolation (`PluginContext`)
Third-party plugins execute within restricted scopes governed by their manifests:
- **Capability Grants:** Plugins must explicitly declare required capabilities (`network`, `filesystem:read`, `filesystem:write`, `terminal`).
- **Restricted Global Scope:** Plugins cannot access underlying system environment variables or arbitrary disk paths outside their assigned plugin directory.

### 2.5 Layer 5: Browser Automation & SSRF Protection
The Playwright-based `BrowserEngine` and universal connectors enforce strict network boundaries:
- **Origin Validation:** Blocks requests targeting local loopbacks (`127.0.0.1`, `localhost`, `::1`) or cloud metadata endpoints (`169.254.169.254`) unless explicitly toggled in development mode.
- **File Protocol Rejection:** Navigation to `file://` URLs is strictly prohibited.
- **Isolated Browser Profiles:** Browser sessions run with isolated cookies and storage partitions, preventing session leakage between agent tasks.

---

## 3. Credential Storage & Key Vault Security

- **Zero Plaintext Storage:** API keys and connector secrets are never saved in plaintext files or source repositories.
- **Hardware-Backed Encryption:** In desktop deployment mode, keys are encrypted using AES-256-GCM with master keys stored in the OS-native credential manager (Windows Credential Manager, macOS Keychain, Linux Secret Service).
- **Environment Fallback:** In server or headless deployments, keys can be injected via standard environment variables, which are scrubbed from process listings.

---

## 4. Vulnerability Disclosure Policy

We take security vulnerabilities seriously and adhere to coordinated vulnerability disclosure.

### 4.1 Reporting a Vulnerability
If you discover a security vulnerability in OMNIFORGE:
1. **Do NOT open a public GitHub issue.**
2. Send an email to **`security@omniforge.dev`** with:
   - A detailed description of the vulnerability.
   - Step-by-step reproduction instructions or proof-of-concept (PoC).
   - Affected versions, OS, and architectural components.
   - Your contact information for coordination.

### 4.2 Security Response Timeline
- **Initial Triage:** Within **24 hours** of receipt.
- **Vulnerability Assessment:** Within **48 hours** with severity scoring (CVSS v3.1).
- **Patch & Advisory:** Critical vulnerabilities are prioritized for resolution within **72 hours**.
- **Public Disclosure:** Coordinated release and CVE assignment following patch availability.

---

## 5. Security Advisory History

| Advisory ID | Date | Affected Component | Severity | Description | Resolution |
|-------------|------|--------------------|----------|-------------|------------|
| OF-SEC-2026-001 | 2026-11-17 | SecretSanitizer | Low | Regex boundary edge case for URI passwords | Broadened regex patterns |
| OF-SEC-2026-002 | 2026-11-17 | FilesystemGuard | Low | Windows drive letter canonicalization | Canonical path normalization |
