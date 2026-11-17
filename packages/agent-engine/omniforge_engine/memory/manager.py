"""
Central Memory Manager orchestrating all 8 memory tiers,
semantic vector search, secret sanitization, context retrieval, and CRUD operations.
"""

from __future__ import annotations

import logging
import time
import uuid
from typing import Any, Dict, List, Optional, Tuple

from .code_indexer import CodeSemanticIndexer
from .embedding import EmbeddingEngine, SemanticEmbeddingGenerator
from .security import SecretSanitizer
from .types import (
    MemoryEntry,
    MemoryScope,
    MemoryTier,
    SearchResult,
    TechnicalDecisionRecord,
    VectorDocument,
)
from .vector_store import InMemoryVectorStore, SQLiteVectorStore, VectorStore

logger = logging.getLogger("omniforge.memory.manager")


class MemoryManager:
    """
    Unified manager for OMNIFORGE persistent memory subsystem:
    - 8 Memory Tiers.
    - Scope boundaries (Global, Project, Agent, Conversation).
    - Secret sanitization guard.
    - Full CRUD controls (Store, Inspect, Edit, Delete).
    - Semantic & Hybrid Vector Search.
    - Technical Decision Record (ADR) tracking.
    """

    def __init__(
        self,
        vector_store: Optional[VectorStore] = None,
        embedding_engine: Optional[EmbeddingEngine] = None,
        db_path: Optional[str] = None,
    ):
        if vector_store:
            self.vector_store = vector_store
        elif db_path:
            self.vector_store = SQLiteVectorStore(db_path)
        else:
            self.vector_store = InMemoryVectorStore()

        self.embedding_engine = embedding_engine or SemanticEmbeddingGenerator()
        self.code_indexer = CodeSemanticIndexer(self.vector_store, self.embedding_engine)

        # In-memory index of MemoryEntries keyed by memory_id
        self._entries: Dict[str, MemoryEntry] = {}
        # Technical Decision Records
        self._adrs: Dict[str, TechnicalDecisionRecord] = {}

    def store_memory(
        self,
        tier: MemoryTier,
        content: str,
        title: Optional[str] = None,
        scope: MemoryScope = MemoryScope.PROJECT,
        scope_id: str = "default-project",
        metadata: Optional[Dict[str, Any]] = None,
        agent_role: Optional[str] = None,
    ) -> MemoryEntry:
        """
        Stores a memory entry across any tier with automatic secret redaction
        and vector embedding generation.
        """
        # 1. Sanitize credentials / sensitive secrets
        sanitized_res = SecretSanitizer.sanitize(content)
        clean_content = sanitized_res.sanitized_text

        mem_id = f"mem-{tier.value[:4]}-{uuid.uuid4().hex[:8]}"
        t_now = time.time()
        title_str = title or f"{tier.value.replace('_', ' ').title()} Entry"

        # 2. Generate vector embedding
        vec = self.embedding_engine.embed_text(f"{title_str}\n{clean_content}")

        meta = dict(metadata or {})
        meta.update({
            "tier": tier.value,
            "scope": scope.value,
            "scope_id": scope_id,
            "agent_role": agent_role or "system",
        })

        entry = MemoryEntry(
            memory_id=mem_id,
            tier=tier,
            scope=scope,
            scope_id=scope_id,
            title=title_str,
            content=clean_content,
            summary=clean_content[:160] + ("..." if len(clean_content) > 160 else ""),
            embedding=vec,
            metadata=meta,
            agent_role=agent_role,
            created_at=t_now,
            updated_at=t_now,
            has_redactions=sanitized_res.redactions_count > 0,
            redacted_patterns=sanitized_res.detected_types,
        )

        self._entries[mem_id] = entry

        # 3. Insert into Vector Store
        vec_doc = VectorDocument(
            id=mem_id,
            vector=vec,
            text=f"{title_str}\n{clean_content}",
            metadata=meta,
        )
        self.vector_store.add_documents([vec_doc])

        logger.debug(f"Stored memory '{mem_id}' in tier '{tier.value}' (redactions: {sanitized_res.redactions_count})")
        return entry

    def record_adr(
        self,
        title: str,
        context: str,
        decision: str,
        consequences: Optional[List[str]] = None,
        author: str = "Software Architect",
        tags: Optional[List[str]] = None,
        scope_id: str = "default-project",
    ) -> TechnicalDecisionRecord:
        """Records an Architectural Decision Record (ADR) into technical decision memory."""
        adr = TechnicalDecisionRecord(
            title=title,
            context=context,
            decision=decision,
            consequences=consequences or [],
            author=author,
            tags=tags or [],
        )
        self._adrs[adr.adr_id] = adr

        # Also store as searchable memory entry
        adr_content = (
            f"ADR: {title}\n"
            f"Status: {adr.status} | Author: {author}\n"
            f"Context: {context}\n"
            f"Decision: {decision}\n"
            f"Consequences: {', '.join(adr.consequences)}"
        )

        self.store_memory(
            tier=MemoryTier.TECHNICAL_DECISION,
            title=f"ADR: {title}",
            content=adr_content,
            scope=MemoryScope.PROJECT,
            scope_id=scope_id,
            metadata={"adr_id": adr.adr_id, "status": adr.status, "tags": adr.tags},
            agent_role=author,
        )

        return adr

    def get_memory(self, memory_id: str) -> Optional[MemoryEntry]:
        """Retrieves a single memory entry by ID."""
        return self._entries.get(memory_id)

    def search_memory(
        self,
        query: str,
        tier: Optional[MemoryTier] = None,
        scope: Optional[MemoryScope] = None,
        scope_id: Optional[str] = None,
        top_k: int = 5,
    ) -> List[SearchResult]:
        """
        Executes semantic vector search across memory entries
        with optional tier and scope filtering.
        """
        query_vec = self.embedding_engine.embed_text(query)

        filter_meta: Dict[str, Any] = {}
        if tier:
            filter_meta["tier"] = tier.value
        if scope:
            filter_meta["scope"] = scope.value
        if scope_id:
            filter_meta["scope_id"] = scope_id

        raw_results = self.vector_store.search(
            query_vector=query_vec,
            top_k=top_k * 2,
            filter_metadata=filter_meta if filter_meta else None,
        )

        search_results: List[SearchResult] = []
        for doc, sim in raw_results:
            entry = self._entries.get(doc.id)
            if entry:
                search_results.append(
                    SearchResult(entry=entry, similarity=sim, match_reason="semantic_vector_similarity")
                )

        search_results.sort(key=lambda x: x.similarity, reverse=True)
        return search_results[:top_k]

    def inspect_tier(
        self,
        tier: MemoryTier,
        scope_id: Optional[str] = None,
    ) -> List[MemoryEntry]:
        """Returns all memory entries stored under a given tier."""
        entries = [
            e for e in self._entries.values()
            if e.tier == tier and (scope_id is None or e.scope_id == scope_id)
        ]
        entries.sort(key=lambda x: x.updated_at, reverse=True)
        return entries

    def list_adrs(self) -> List[TechnicalDecisionRecord]:
        """Returns all Technical Decision Records."""
        adrs = list(self._adrs.values())
        adrs.sort(key=lambda x: x.timestamp, reverse=True)
        return adrs

    def edit_memory(
        self,
        memory_id: str,
        updated_content: Optional[str] = None,
        updated_title: Optional[str] = None,
        updated_metadata: Optional[Dict[str, Any]] = None,
    ) -> Optional[MemoryEntry]:
        """Updates an existing memory entry and refreshes its vector embedding."""
        entry = self._entries.get(memory_id)
        if not entry:
            return None

        if updated_title:
            entry.title = updated_title

        if updated_content is not None:
            # Re-sanitize on edit
            sanitized = SecretSanitizer.sanitize(updated_content)
            entry.content = sanitized.sanitized_text
            entry.summary = entry.content[:160] + ("..." if len(entry.content) > 160 else "")
            entry.has_redactions = sanitized.redactions_count > 0
            entry.redacted_patterns = sanitized.detected_types

            # Re-embed
            vec = self.embedding_engine.embed_text(f"{entry.title}\n{entry.content}")
            entry.embedding = vec

        if updated_metadata:
            entry.metadata.update(updated_metadata)

        entry.updated_at = time.time()

        # Update in vector store
        if entry.embedding:
            self.vector_store.update(
                VectorDocument(
                    id=entry.memory_id,
                    vector=entry.embedding,
                    text=f"{entry.title}\n{entry.content}",
                    metadata=entry.metadata,
                )
            )

        return entry

    def delete_memory(self, memory_id: str) -> bool:
        """Permanently deletes a memory entry from both index and vector store."""
        if memory_id in self._entries:
            del self._entries[memory_id]
            self.vector_store.delete([memory_id])
            return True
        return False

    def clear_tier(self, tier: MemoryTier, scope_id: Optional[str] = None) -> int:
        """Purges all entries from a specific memory tier."""
        to_delete = [
            e.memory_id for e in self._entries.values()
            if e.tier == tier and (scope_id is None or e.scope_id == scope_id)
        ]
        for mid in to_delete:
            self.delete_memory(mid)
        return len(to_delete)

    def clear_scope(self, scope: MemoryScope, scope_id: str) -> int:
        """Purges all memories belonging to a scope (e.g. project reset or conversation reset)."""
        to_delete = [
            e.memory_id for e in self._entries.values()
            if e.scope == scope and e.scope_id == scope_id
        ]
        for mid in to_delete:
            self.delete_memory(mid)
        return len(to_delete)

    def retrieve_context_for_prompt(
        self,
        query: str,
        scope_id: str = "default-project",
        max_tokens: int = 1500,
    ) -> str:
        """
        Synthesizes relevant user instructions, active ADRs, and repository
        knowledge into an injected context string for LLM prompts.
        """
        sections: List[str] = []

        # 1. User instructions for project
        user_insts = self.inspect_tier(MemoryTier.USER_INSTRUCTIONS, scope_id=scope_id)
        if user_insts:
            sections.append("### Project Instructions & Guidelines:")
            for ui in user_insts[:3]:
                sections.append(f"- {ui.title}: {ui.content[:200]}")

        # 2. Semantic search for technical decisions and repo knowledge
        search_res = self.search_memory(query, scope_id=scope_id, top_k=4)
        if search_res:
            sections.append("\n### Relevant Architectural & Repository Context:")
            for r in search_res:
                sections.append(f"[{r.entry.tier.value.upper()}] {r.entry.title} (similarity: {r.similarity:.2f}):")
                sections.append(f"  {r.entry.content[:250]}...")

        return "\n".join(sections)
