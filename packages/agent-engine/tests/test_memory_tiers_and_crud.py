"""
Unit tests for the 8 Memory Tiers, Technical Decision Records (ADRs),
semantic search, and CRUD lifecycle operations.
"""

from omniforge_engine.memory import (
    MemoryManager,
    MemoryScope,
    MemoryTier,
)


def test_eight_memory_tiers_storage():
    manager = MemoryManager()

    # 1. Conversation
    m1 = manager.store_memory(MemoryTier.CONVERSATION, "User requested SQLite vector persistence.", title="Session Turn 1")
    # 2. Project
    m2 = manager.store_memory(MemoryTier.PROJECT, "OMNIFORGE is an autonomous developer workspace.", title="Project Vision")
    # 3. Repository
    m3 = manager.store_memory(MemoryTier.REPOSITORY, "Core loop lives in packages/agent-engine/omniforge_engine/engine.", title="Engine Location")
    # 4. Agent Specific
    m4 = manager.store_memory(MemoryTier.AGENT_SPECIFIC, "Prefer atomic commits for every completed sub-ticket.", title="Backend Dev Rule", agent_role="backend_developer")
    # 5. Shared Swarm
    m5 = manager.store_memory(MemoryTier.SHARED_SWARM, "FileLockManager acquired lock for package.json.", title="Lock Acquired")
    # 6. Technical Decision
    adr = manager.record_adr(
        title="Use SQLite for Local Vector Persistence",
        context="We need a reliable local embedded database without external daemon dependencies.",
        decision="Use Python's built-in SQLite engine with JSON vector serialization.",
        consequences=["Zero external dependencies", "Fully compatible with Windows and Linux"],
        author="Software Architect",
    )
    # 7. Task History
    m7 = manager.store_memory(MemoryTier.TASK_HISTORY, "Step 4 (Implement) passed all unit tests.", title="Stage 4 Outcome")
    # 8. User Instructions
    m8 = manager.store_memory(MemoryTier.USER_INSTRUCTIONS, "Always format Markdown responses cleanly and provide file links.", title="Formatting Instruction")

    assert m1.tier == MemoryTier.CONVERSATION
    assert m2.tier == MemoryTier.PROJECT
    assert m3.tier == MemoryTier.REPOSITORY
    assert m4.tier == MemoryTier.AGENT_SPECIFIC
    assert m5.tier == MemoryTier.SHARED_SWARM
    assert adr.title == "Use SQLite for Local Vector Persistence"
    assert m7.tier == MemoryTier.TASK_HISTORY
    assert m8.tier == MemoryTier.USER_INSTRUCTIONS

    # Check tier inspection
    project_memories = manager.inspect_tier(MemoryTier.PROJECT)
    assert len(project_memories) == 1
    assert project_memories[0].title == "Project Vision"

    adrs = manager.list_adrs()
    assert len(adrs) == 1
    assert adrs[0].author == "Software Architect"


def test_memory_secret_redaction_on_store():
    manager = MemoryManager()
    entry = manager.store_memory(
        MemoryTier.PROJECT,
        "Connected cloud service using key sk-proj-1234567890abcdef1234567890abcdef and DB postgres://user:secretpw123@host:5432/db",
        title="Service Configuration",
    )

    assert entry.has_redactions is True
    assert "sk-proj-" not in entry.content
    assert "secretpw123" not in entry.content
    assert "[REDACTED_OPENAI_API_KEY]" in entry.content
    assert "[REDACTED_PASSWORD]" in entry.content


def test_memory_crud_lifecycle():
    manager = MemoryManager()

    # Create
    entry = manager.store_memory(
        MemoryTier.USER_INSTRUCTIONS,
        "Use Tailwind CSS for frontend styling.",
        title="CSS Framework",
        scope_id="proj-alpha",
    )
    assert manager.get_memory(entry.memory_id) is not None

    # Semantic Search
    results = manager.search_memory("styling and CSS rules", scope_id="proj-alpha")
    assert len(results) >= 1
    assert results[0].entry.memory_id == entry.memory_id

    # Edit
    updated = manager.edit_memory(
        entry.memory_id,
        updated_content="Use Tailwind CSS and Lucide icons for all frontend components.",
        updated_title="UI & CSS Framework",
    )
    assert updated is not None
    assert updated.title == "UI & CSS Framework"
    assert "Lucide icons" in updated.content

    # Context retrieval for prompts
    prompt_ctx = manager.retrieve_context_for_prompt("frontend UI components", scope_id="proj-alpha")
    assert "Project Instructions" in prompt_ctx
    assert "Tailwind CSS and Lucide icons" in prompt_ctx

    # Delete
    deleted = manager.delete_memory(entry.memory_id)
    assert deleted is True
    assert manager.get_memory(entry.memory_id) is None
    assert len(manager.inspect_tier(MemoryTier.USER_INSTRUCTIONS, scope_id="proj-alpha")) == 0
