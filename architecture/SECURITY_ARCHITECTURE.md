# OMNIFORGE — Comprehensive Security Architecture & Threat Model

> **Document Version:** 1.0.0  
> **Status:** Final Architectural Specification  
> **Target Subsystem:** `packages/security`  
> **Core Principle:** Defense-in-Depth, Least Privilege & Secure by Default  

---

## 1. Threat Model & Risk Analysis

Autonomous software engineering environments possess unique security threat vectors: unlike standard developer tools, autonomous AI agents execute shell commands, edit source files, install dependencies, and browse the web with limited human oversight. 

```mermaid
flowchart TD
    subgraph ThreatVectors["Primary Threat Vectors"]
        T1["1. Indirect Prompt Injection<br/>(Malicious Readme / Web Content)"]
        T2["2. Malicious Code Generation<br/>(Destructive rm -rf, Reverse Shells)"]
        T3["3. Sensitive File Exfiltration<br/>(Access to ~/.ssh, ~/.aws, .env)"]
        T4["4. Third-Party Plugin Supply Chain<br/>(Tampered Manifests, Malicious Hooks)"]
        T5["5. API Credential Theft<br/>(Plaintext Keys in Memory or Logs)"]
    end

    subgraph DefenseTiers["OMNIFORGE Multi-Tier Defense Matrix"]
        D1["Content Sanitization & Prompt Boundary Isolation"]
        D2["Path Jailing & Filesystem Scope Guard"]
        D3["Command Risk Classifier & Interactive Confirmation"]
        D4["AES-256-GCM Vault & OS Keyring Integration"]
        D5["Process-Isolated Plugin Runtimes & Docker Sandboxing"]
    end

    T1 --> D1
    T2 --> D3
    T3 --> D2
    T4 --> D5
    T5 --> D4
```

### 1.1 Threat Severity Matrix

| Threat Category | Attack Vector | Potential Impact | Severity | Mitigation Strategy |
|-----------------|---------------|------------------|----------|---------------------|
| **Indirect Prompt Injection** | Malicious text in cloned repo or web search instructing agent to delete files or exfiltrate secrets. | Remote Code Execution (RCE) / Data Loss | **Critical** | Strict XML/Markdown prompt boundary isolation; tool output tagging; taint tracking on untrusted inputs. |
| **Path Traversal / Escape** | Agent instructed to read `../../.ssh/id_rsa` or `/etc/passwd`. | Unauthorized Secret Disclosure | **Critical** | Canonical path resolution; strict workspace root jailing; denial of symlink escapes. |
| **Destructive Command Execution** | Agent running `rm -rf /`, formatting drives, or killing host OS processes. | Irreversible Data Loss / OS Corruption | **Critical** | Three-tier command classification (Green/Yellow/Red); interactive user confirmation required for Red commands. |
| **Credential Exposure** | Plaintext API keys logged to disk, displayed in chat UI, or dumped in stack traces. | Financial Theft / Quota Hijacking | **High** | AES-256-GCM encryption at rest; keys wiped from RAM after use; automated log redactor filter. |
| **Malicious Plugin Extension** | Malicious plugin stealing workspace source code or injecting backdoors. | Supply Chain Compromise | **High** | Manifest permission declarations; process isolation; signature verification for plugin bundles. |

---

## 2. Filesystem & Path Jailing Architecture

Filesystem access represents the most critical surface area in an AI software engineering platform. OMNIFORGE enforces strict workspace encapsulation:

```mermaid
flowchart LR
    FileReq["Agent Requests File Path<br/>e.g. 'src/../secrets/.env'"] --> Canonicalize["Resolve Canonical Absolute Path<br/>os.path.realpath()"]
    
    Canonicalize --> PathCheck{"Is Target within<br/>Workspace Root?"}
    
    PathCheck -- No --> DenyOut["DENIED: Workspace Boundary Violation"]
    PathCheck -- Yes --> BlacklistCheck{"Matches Sensitive<br/>File Denylist?"}
    
    BlacklistCheck -- Yes (.git/config, .env) --> DenySensitive["DENIED: Protected Sensitive File"]
    BlacklistCheck -- No --> Allow["ALLOW: Forward to Execution Engine"]
```

### 2.1 Path Validation Algorithm
```python
import os
from pathlib import Path

class FilesystemSecurityGuard:
    def __init__(self, workspace_root: Path):
        self.workspace_root = workspace_root.resolve()
        self.protected_patterns = [
            ".git/config",
            ".git/credentials",
            ".env",
            "*.pem",
            "*.key",
            "id_rsa",
            "id_ed25519",
        ]

    def validate_path(self, target_path: str) -> Path:
        resolved_path = (self.workspace_root / target_path).resolve()

        # 1. Enforce workspace containment
        if not resolved_path.is_relative_to(self.workspace_root):
            raise PermissionError(f"Access Denied: Path '{target_path}' escapes workspace boundary.")

        # 2. Check protected file denylist
        for pattern in self.protected_patterns:
            if resolved_path.match(pattern):
                raise PermissionError(f"Access Denied: Path '{resolved_path.name}' matches protected file policy.")

        return resolved_path
```

---

## 3. Terminal Execution Sandboxing & Command Classifier

OMNIFORGE categorizes all terminal shell commands into a three-tier risk spectrum before execution:

```mermaid
stateDiagram-v2
    [*] --> EVALUATE_COMMAND
    
    EVALUATE_COMMAND --> GREEN_TIER : Safe Read-Only (ls, git status, cat)
    EVALUATE_COMMAND --> YELLOW_TIER : Standard Build/Test (npm test, cargo build)
    EVALUATE_COMMAND --> RED_TIER : Destructive / Mutation (rm, kill, sudo, curl)

    GREEN_TIER --> AUTO_EXECUTE : Always Allowed
    YELLOW_TIER --> AUTO_EXECUTE : Allowed in Autonomous Mode
    
    RED_TIER --> PROMPT_USER : Halt Agent Loop
    PROMPT_USER --> AUTO_EXECUTE : User Clicks 'Approve'
    PROMPT_USER --> REJECT_AGENT : User Clicks 'Deny'

    AUTO_EXECUTE --> LOG_AUDIT
    REJECT_AGENT --> LOG_AUDIT
    LOG_AUDIT --> [*]
```

### 3.1 Command Classification Rules

- **Green Tier (Low Risk - Automatic Execution):**
  - Read-only inspection: `ls`, `dir`, `pwd`, `cat`, `type`, `head`, `tail`, `grep`, `findstr`, `echo`.
  - Git queries: `git status`, `git diff`, `git log`, `git branch`.
- **Yellow Tier (Medium Risk - Policy Governed):**
  - Package builds and tests: `npm test`, `pytest`, `cargo check`, `go test`, `mvn test`.
  - Local linter tools: `eslint`, `ruff`, `mypy`, `black`.
  - Workspace file mutations: `git add`, `touch`, `mkdir`.
- **Red Tier (High Risk - Mandatory Interactive User Grant):**
  - Destructive filesystem commands: `rm`, `del`, `rmdir`, `unlink`, `shred`.
  - Privilege escalation: `sudo`, `su`, `runas`, `chmod +x`, `chown`.
  - Unrestricted network transfer: `curl`, `wget`, `nc`, `ssh`, `scp`.
  - System process management: `kill`, `pkill`, `taskkill`, `shutdown`, `reboot`.

---

## 4. API Key Security & Cryptographic Storage

### 4.1 Cryptographic Implementation (AES-256-GCM)
API credentials stored in the database are encrypted at rest using AES-256 in Galois/Counter Mode (GCM), providing both confidentiality and cryptographic integrity verification:

```python
import os
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

class SecretVault:
    def __init__(self, master_key: bytes):
        assert len(master_key) == 32, "Master key must be exactly 256 bits (32 bytes)."
        self.aesgcm = AESGCM(master_key)

    def encrypt_secret(self, plaintext_secret: str) -> tuple[bytes, bytes]:
        """Returns (nonce, ciphertext_with_tag)"""
        nonce = os.urandom(12)  # 96-bit standard GCM nonce
        ciphertext = self.aesgcm.encrypt(nonce, plaintext_secret.encode("utf-8"), None)
        return nonce, ciphertext

    def decrypt_secret(self, nonce: bytes, ciphertext: bytes) -> str:
        decrypted_bytes = self.aesgcm.decrypt(nonce, ciphertext, None)
        return decrypted_bytes.decode("utf-8")
```

### 4.2 Hardware Keyring Integration
On desktop installations, the master encryption key is never saved to disk. It is stored and retrieved on-the-fly via native OS secure credential stores:
- **Windows:** Windows Credential Manager (`DPAPI` via Rust keyring crate)
- **macOS:** Apple Keychain Services (`Security.framework`)
- **Linux:** Secret Service API / Freedesktop Keyring / Kernel Keyutils

---

## 5. Plugin Sandboxing & Capability-Based Access

Third-party plugins must declare required capabilities in their manifest. OMNIFORGE enforces capability-based access control (CBAC):

```json
{
  "id": "com.example.git-visualizer",
  "name": "Git Graph Visualizer",
  "version": "1.0.0",
  "permissions": {
    "filesystem": {
      "read": ["src/**", "tests/**"],
      "write": []
    },
    "terminal": {
      "allowed_commands": ["git log --oneline --graph"]
    },
    "network": {
      "allowed_domains": []
    }
  }
}
```

Any attempt by a plugin to invoke a tool, write to a directory, or issue a network call not explicitly declared in its manifest is rejected immediately by the Plugin Security Guard.

---

## 6. Network Security & Inter-Process Authentication

1. **Loopback Only:** The FastAPI backend binds exclusively to `127.0.0.1` or a private Unix domain socket by default, preventing remote network access.
2. **Mutual Ephemeral Token Authentication:** During desktop startup, the Tauri supervisor generates an ephemeral cryptographically secure 256-bit token passed to the FastAPI child process via environment variables. Every WebSocket and REST request from the React frontend must include this Bearer token.
3. **Strict Content Security Policy (CSP):** The Tauri webview enforces a rigid CSP prohibiting external script evaluation (`unsafe-eval` denied) and restricting network connections strictly to the authenticated localhost backend port.

---

## 7. Tamper-Evident Audit Logging

Every security-sensitive operation is logged to an immutable SQLite append-only audit trail:
- Full command string executed and executing agent instance ID.
- Exact timestamp and process exit code.
- User approval state (`auto_approved_by_policy` vs. `explicitly_confirmed_by_user`).
- Hash of file contents before and after modification for instant rollbacks.

---

## 8. Security Checklist by Roadmap Phase

- [ ] **Phase 0:** Tauri OS Keychain integration, loopback token authentication, and basic path jailing.
- [ ] **Phase 1:** AES-256-GCM secret vault, Green/Yellow/Red terminal command classifier, and automated audit logging.
- [ ] **Phase 2:** Plugin capability verification and MCP server stdio isolation.
- [ ] **Phase 3:** Docker workspace isolation container and automated AST-based prompt injection detection.
- [ ] **Phase 4:** Formal third-party penetration testing, code signing, and binary notarization.

---

*End of SECURITY_ARCHITECTURE.md*
