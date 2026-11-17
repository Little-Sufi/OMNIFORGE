"""
OMNIFORGE Persistent Memory Subsystem.
Provides 8-tier persistent memory, vector DB abstraction, semantic search,
secret sanitization, context compression, code indexing, and CRUD inspection controls.
"""

from .types import (
    MemoryEntry,
    MemoryScope,
    MemoryTier,
    SearchResult,
    SecretRedactionResult,
    TechnicalDecisionRecord,
    VectorDocument,
)
from .security import SecretSanitizer
from .embedding import (
    EmbeddingEngine,
    SemanticEmbeddingGenerator,
    cosine_similarity,
)
from .vector_store import (
    InMemoryVectorStore,
    SQLiteVectorStore,
    VectorStore,
)
from .compression import (
    ContextCompressor,
    ConversationSummarizer,
)
from .code_indexer import CodeSemanticIndexer
from .manager import MemoryManager

__all__ = [
    "CodeSemanticIndexer",
    "ContextCompressor",
    "ConversationSummarizer",
    "EmbeddingEngine",
    "InMemoryVectorStore",
    "MemoryEntry",
    "MemoryManager",
    "MemoryScope",
    "MemoryTier",
    "SearchResult",
    "SecretRedactionResult",
    "SecretSanitizer",
    "SemanticEmbeddingGenerator",
    "SQLiteVectorStore",
    "TechnicalDecisionRecord",
    "VectorDocument",
    "VectorStore",
    "cosine_similarity",
]
