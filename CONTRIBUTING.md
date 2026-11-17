# Contributing to OMNIFORGE

Thank you for your interest in contributing to **OMNIFORGE**! As an open-source, vendor-independent platform, we welcome contributions from software engineers, security researchers, AI researchers, and frontend developers worldwide.

---

## 1. Development Principles & Code of Conduct

We hold OMNIFORGE to the highest engineering and architectural standards:

1. **Vendor Independence:** Never introduce tight coupling to a single proprietary model provider or closed API. Features must work with any compatible provider or local model.
2. **Local-First Compatibility:** Any new agent, tool, or engine feature must degrade gracefully and function when operating in offline/local LLM mode.
3. **Defense-in-Depth Security:** All filesystem modifications must pass through `FilesystemGuard`. Terminal executions must be classified via `CommandRiskClassifier`. Never bypass sandbox barriers.
4. **Zero-Fluff Testing:** Write rigorous unit and integration tests for every new feature. Never author hollow mocks that only assert trivial return values.

---

## 2. Monorepo Organization

OMNIFORGE is organized as a high-cohesion, low-coupling monorepo:

```
omniforge/
├── packages/
│   ├── ai-engine/       # Provider adapters, Multi-Key Vault, Model Router, Token Tracker
│   ├── agent-engine/    # 12 Swarm Agents, Self-Repair, 8-Tier Memory, Workflows, Browser
│   ├── connectors/      # Universal Connector SDK, 24 Connectors, MCP Client Subsystem
│   └── plugins/         # Plugin SDK, Sandbox Boundary, Marketplace Catalog, Lifecycle Manager
├── apps/
│   └── web/             # React 18, TypeScript, Monaco Editor, Tailwind CSS, Vite Studio
├── docs/                # Architectural Decision Records (ADRs) and diagrams
├── tests/               # End-to-end integration and swarm verification suites
└── .env.example         # Template configuration for local development
```

---

## 3. Local Development Setup

### 3.1 Python Backend Setup
```bash
# Clone the repository
git clone https://github.com/omniforge/omniforge.git
cd omniforge

# Create and activate Python virtual environment
python -m venv .venv

# Windows (PowerShell):
.venv\Scripts\Activate.ps1
# macOS / Linux:
source .venv/bin/activate

# Install all monorepo packages in editable mode
pip install -e packages/ai-engine
pip install -e packages/agent-engine
pip install -e packages/connectors
pip install -e packages/plugins

# Install Playwright browser dependencies
playwright install chromium
```

### 3.2 Frontend Studio Setup
```bash
cd apps/web
npm install
npm run build
cd ../..
```

---

## 4. Quality Standards & Testing

### 4.1 Running the Backend Test Suite
All 112+ tests across the four core packages must pass before submitting a pull request:

**Windows (PowerShell):**
```powershell
$env:PYTHONPATH="packages/ai-engine;packages/agent-engine;packages/connectors;packages/plugins"
python -m pytest packages/ai-engine/tests packages/agent-engine/tests packages/connectors/tests packages/plugins/tests -v
```

**macOS / Linux:**
```bash
PYTHONPATH="packages/ai-engine:packages/agent-engine:packages/connectors:packages/plugins" pytest -v
```

### 4.2 Frontend Verification & Type Checking
Verify that the TypeScript compiler produces zero errors and the production build completes cleanly:

```bash
cd apps/web
npm run build
```

---

## 5. Coding Guidelines

### 5.1 Python Backend
- **Type Annotations:** Enforce strict typing on all public methods and functions using `typing` (e.g., `Optional`, `Union`, `List`, `Dict`, `Tuple`, `Callable`).
- **Data Models:** Use Pydantic v2 `BaseModel` with explicit field validation and documentation strings.
- **Asynchronous Execution:** Use `async` / `await` for all I/O-bound operations (network requests, filesystem modifications, subprocess executions). Never block the main asyncio event loop with synchronous calls; delegate CPU-intensive operations to thread pools via `asyncio.to_thread`.
- **Error Handling:** Catch specific exceptions rather than bare `except Exception:`. Ensure errors logged to the `RepairEngine` contain structured stack traces and contextual metadata.

### 5.2 Frontend React & TypeScript
- **TypeScript Strictness:** No implicit `any`. All props, event handlers, and state variables must have explicit type declarations.
- **Component Design:** Follow the single-responsibility principle. Keep components modular, accessible, and themeable using Tailwind CSS and Radix UI primitives.
- **Icons & Assets:** Use Lucide React icons. Wrap SVG icons in descriptive spans or labels for accessibility and tooltip clarity.
- **State Synchronization:** Leverage Zustand for lightweight client state and WebSocket listeners for real-time telemetry and streaming events.

---

## 6. Git Workflow & Commit Conventions

We follow the [Conventional Commits](https://www.conventionalcommits.org/) specification:

### Branch Naming
- `feat/feature-name` (e.g., `feat/competitive-swarm-scoring`)
- `fix/bug-description` (e.g., `fix/path-jailing-symlink-bypass`)
- `docs/documentation-update` (e.g., `docs/mcp-integration-guide`)
- `refactor/subsystem-name` (e.g., `refactor/key-vault-backoff`)
- `test/test-suite-expansion` (e.g., `test/browser-session-regression`)

### Commit Messages
Format: `<type>(<scope>): <short description>`

Examples:
- `feat(swarm): implement competitive consensus scoring for code review`
- `fix(security): resolve canonical path traversal edge case in FilesystemGuard`
- `docs(api): document 14 visual workflow node schemas`
- `test(repair): add regression test for frontend React hydration failure`

---

## 7. Pull Request Checklist

Before opening a pull request, ensure the following steps have been executed:

- [ ] Repository is synced with the latest `main` branch.
- [ ] Backend test suite passes cleanly: `pytest` passes 112+ tests with 0 failures and 0 errors.
- [ ] Frontend builds cleanly: `npm run build` exits with code 0.
- [ ] No API keys, passwords, or personal credentials exist in code, configuration, or test fixtures.
- [ ] Any new feature is accompanied by corresponding unit/integration tests.
- [ ] Documentation has been updated (e.g., `API_DOCUMENTATION.md`, `ARCHITECTURE.md`).
- [ ] PR description clearly explains the **motivation**, **implementation details**, and **testing strategy**.
