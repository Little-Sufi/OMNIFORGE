"""
Data models and typed contracts for the OMNIFORGE Persistent Memory Subsystem.
"""

from __future__ import annotations

import time
import uuid
from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Dict, List, Optional


class MemoryTier(str, Enum):
    """The 8 specialized memory tiers in OMNIFORGE."""
    CONVERSATION = "conversation"
    PROJECT = "project"
    REPOSITORY = "repository"
    AGENT_SPECIFIC = "agent_specific"
    SHARED_SWARM = "shared_swarm"
    TECHNICAL_DECISION = "technical_decision"
    TASK_HISTORY = "task_history"
    USER_INSTRUCTIONS = "user_instructions"


class MemoryScope(str, Enum):
    """Scoping boundaries for stored knowledge."""
    GLOBAL = "global"
    PROJECT = "project"
    AGENT = "agent"
    CONVERSATION = "conversation"


@dataclass
class TechnicalDecisionRecord:
    """Architectural Decision Record (ADR)."""
    adr_id: str = field(default_factory=lambda: f"ADR-{uuid.uuid4().hex[:6].upper()}")
    title: str = ""
    status: str = "accepted"  # "proposed", "accepted", "deprecated", "superseded"
    context: str = ""
    decision: str = ""
    consequences: List[str] = field(default_factory=list)
    author: str = "Software Architect"
    timestamp: float = field(default_factory=time.time)
    tags: List[str] = field(default_factory=list)


@dataclass
class MemoryEntry:
    """Core memory unit stored across any of the 8 memory tiers."""
    memory_id: str = field(default_factory=lambda: f"mem-{uuid.uuid4().hex[:8]}")
    tier: MemoryTier = MemoryTier.PROJECT
    scope: MemoryScope = MemoryScope.PROJECT
    scope_id: str = "default-project"
    title: str = ""
    content: str = ""
    summary: str = ""
    embedding: Optional[List[float]] = None
    metadata: Dict[str, Any] = field(default_factory=dict)
    agent_role: Optional[str] = None
    created_at: float = field(default_factory=time.time)
    updated_at: float = field(default_factory=time.time)
    has_redactions: bool = False
    redacted_patterns: List[str] = field(default_factory=list)


@dataclass
class VectorDocument:
    """Document representation stored in the vector database."""
    id: str
    vector: List[float]
    text: str
    metadata: Dict[str, Any] = field(default_factory=dict)


@dataclass
class SearchResult:
    """Result of a semantic or hybrid memory search."""
    entry: MemoryEntry
    similarity: float
    match_reason: str = "vector_similarity"


@dataclass
class SecretRedactionResult:
    """Outcome of secret scanning and redaction before persistence."""
    sanitized_text: str
    redactions_count: int
    detected_types: List[str] = field(default_factory=list)
