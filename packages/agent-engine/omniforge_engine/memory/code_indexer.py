"""
Semantic Code Indexer for repository knowledge and context retrieval.
Chunks source code by classes, functions, and symbols, generating vector index entries.
"""

from __future__ import annotations

import os
import re
from typing import Any, Dict, List, Optional

from .embedding import EmbeddingEngine, SemanticEmbeddingGenerator
from .security import SecretSanitizer
from .types import MemoryEntry, MemoryScope, MemoryTier, VectorDocument
from .vector_store import VectorStore


class CodeSemanticIndexer:
    """
    Parses repository source files into semantic chunks, sanitizes secrets,
    generates vector embeddings, and stores them in repository memory.
    """

    SUPPORTED_EXTENSIONS = {
        ".py", ".ts", ".tsx", ".js", ".jsx", ".json", ".md", ".rs", ".go", ".sql", ".sh"
    }

    def __init__(
        self,
        vector_store: VectorStore,
        embedding_engine: Optional[EmbeddingEngine] = None,
    ):
        self.vector_store = vector_store
        self.embedding_engine = embedding_engine or SemanticEmbeddingGenerator()

    def index_file(
        self,
        file_path: str,
        content: str,
        project_id: str = "default-project",
    ) -> List[MemoryEntry]:
        """Chunks a single file and inserts semantic entries into vector store."""
        sanitized_res = SecretSanitizer.sanitize(content)
        clean_content = sanitized_res.sanitized_text

        chunks = self._chunk_code(file_path, clean_content)
        entries: List[MemoryEntry] = []
        vec_docs: List[VectorDocument] = []

        ext = os.path.splitext(file_path)[1].lower()

        for idx, (symbol, chunk_text) in enumerate(chunks):
            mem_id = f"repo-{os.path.basename(file_path)}-chunk-{idx}"
            vec = self.embedding_engine.embed_text(chunk_text)

            meta: Dict[str, Any] = {
                "file_path": file_path,
                "symbol": symbol,
                "extension": ext,
                "project_id": project_id,
                "tier": MemoryTier.REPOSITORY.value,
            }

            entry = MemoryEntry(
                memory_id=mem_id,
                tier=MemoryTier.REPOSITORY,
                scope=MemoryScope.PROJECT,
                scope_id=project_id,
                title=f"{os.path.basename(file_path)} :: {symbol}",
                content=chunk_text,
                summary=f"Symbol '{symbol}' in {file_path}",
                embedding=vec,
                metadata=meta,
                has_redactions=sanitized_res.redactions_count > 0,
                redacted_patterns=sanitized_res.detected_types,
            )
            entries.append(entry)

            vec_docs.append(
                VectorDocument(
                    id=mem_id,
                    vector=vec,
                    text=f"{file_path} {symbol}\n{chunk_text}",
                    metadata=meta,
                )
            )

        if vec_docs:
            self.vector_store.add_documents(vec_docs)

        return entries

    def _chunk_code(self, file_path: str, content: str) -> List[tuple[str, str]]:
        """Splits code into semantic chunks (functions/classes or blocks)."""
        lines = content.splitlines()
        if len(lines) <= 40:
            return [(os.path.basename(file_path), content)]

        chunks: List[tuple[str, str]] = []
        current_symbol = "top_level"
        current_lines: List[str] = []

        # Simple symbol boundary regex for Python / JS / TS
        symbol_pattern = re.compile(
            r"^\s*(class\s+([a-zA-Z0-9_]+)|def\s+([a-zA-Z0-9_]+)|function\s+([a-zA-Z0-9_]+)|const\s+([a-zA-Z0-9_]+)\s*=\s*(?:\([^)]*\)|async|\()|export\s+(?:default\s+)?(?:class|function|const)\s+([a-zA-Z0-9_]+))"
        )

        for line in lines:
            match = symbol_pattern.match(line)
            if match and len(current_lines) > 15:
                # Save previous chunk
                chunks.append((current_symbol, "\n".join(current_lines)))
                current_lines = [line]
                # Extract detected symbol name
                groups = [g for g in match.groups()[1:] if g]
                current_symbol = groups[0] if groups else "symbol"
            else:
                current_lines.append(line)

        if current_lines:
            chunks.append((current_symbol, "\n".join(current_lines)))

        return chunks
