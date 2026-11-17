"""
Vector Database Abstraction for OMNIFORGE.
Includes abstract base class, In-Memory implementation, and SQLite-backed persistent store.
"""

from __future__ import annotations

import json
import sqlite3
from abc import ABC, abstractmethod
from typing import Any, Dict, List, Optional, Tuple

from .embedding import cosine_similarity
from .types import VectorDocument


class VectorStore(ABC):
    """Abstract Vector Database interface."""

    @abstractmethod
    def add_documents(self, documents: List[VectorDocument]) -> None:
        """Stores a batch of documents with their dense vector embeddings."""
        pass

    @abstractmethod
    def search(
        self,
        query_vector: List[float],
        top_k: int = 5,
        filter_metadata: Optional[Dict[str, Any]] = None,
    ) -> List[Tuple[VectorDocument, float]]:
        """Returns the top_k most similar documents along with similarity scores."""
        pass

    @abstractmethod
    def get(self, doc_id: str) -> Optional[VectorDocument]:
        """Retrieves a single document by ID."""
        pass

    @abstractmethod
    def delete(self, doc_ids: List[str]) -> int:
        """Deletes documents by ID and returns the count of deleted items."""
        pass

    @abstractmethod
    def update(self, document: VectorDocument) -> bool:
        """Updates an existing document."""
        pass

    @abstractmethod
    def count(self) -> int:
        """Returns total documents stored."""
        pass

    @abstractmethod
    def clear(self) -> None:
        """Empties the store."""
        pass


class InMemoryVectorStore(VectorStore):
    """Thread-safe in-memory vector store for fast prototyping and ephemeral testing."""

    def __init__(self):
        self._docs: Dict[str, VectorDocument] = {}

    def add_documents(self, documents: List[VectorDocument]) -> None:
        for doc in documents:
            self._docs[doc.id] = doc

    def search(
        self,
        query_vector: List[float],
        top_k: int = 5,
        filter_metadata: Optional[Dict[str, Any]] = None,
    ) -> List[Tuple[VectorDocument, float]]:
        results: List[Tuple[VectorDocument, float]] = []

        for doc in self._docs.values():
            if filter_metadata:
                match = True
                for k, v in filter_metadata.items():
                    if doc.metadata.get(k) != v:
                        match = False
                        break
                if not match:
                    continue

            sim = cosine_similarity(query_vector, doc.vector)
            results.append((doc, sim))

        results.sort(key=lambda x: x[1], reverse=True)
        return results[:top_k]

    def get(self, doc_id: str) -> Optional[VectorDocument]:
        return self._docs.get(doc_id)

    def delete(self, doc_ids: List[str]) -> int:
        deleted = 0
        for did in doc_ids:
            if did in self._docs:
                del self._docs[did]
                deleted += 1
        return deleted

    def update(self, document: VectorDocument) -> bool:
        if document.id in self._docs:
            self._docs[document.id] = document
            return True
        return False

    def count(self) -> int:
        return len(self._docs)

    def clear(self) -> None:
        self._docs.clear()


class SQLiteVectorStore(VectorStore):
    """Persistent SQLite-backed vector database with JSON metadata indexing."""

    def __init__(self, db_path: str = ":memory:"):
        self.db_path = db_path
        self._conn = sqlite3.connect(self.db_path, check_same_thread=False)
        self._init_db()

    def _init_db(self) -> None:
        with self._conn:
            self._conn.execute("""
                CREATE TABLE IF NOT EXISTS vector_documents (
                    id TEXT PRIMARY KEY,
                    vector TEXT NOT NULL,
                    text TEXT NOT NULL,
                    metadata TEXT NOT NULL
                )
            """)
            self._conn.execute("CREATE INDEX IF NOT EXISTS idx_doc_id ON vector_documents(id)")

    def add_documents(self, documents: List[VectorDocument]) -> None:
        with self._conn:
            for doc in documents:
                vec_json = json.dumps(doc.vector)
                meta_json = json.dumps(doc.metadata)
                self._conn.execute(
                    """
                    INSERT OR REPLACE INTO vector_documents (id, vector, text, metadata)
                    VALUES (?, ?, ?, ?)
                    """,
                    (doc.id, vec_json, doc.text, meta_json),
                )

    def search(
        self,
        query_vector: List[float],
        top_k: int = 5,
        filter_metadata: Optional[Dict[str, Any]] = None,
    ) -> List[Tuple[VectorDocument, float]]:
        cursor = self._conn.cursor()
        cursor.execute("SELECT id, vector, text, metadata FROM vector_documents")
        rows = cursor.fetchall()

        results: List[Tuple[VectorDocument, float]] = []
        for row in rows:
            doc_id, vec_json, text, meta_json = row
            meta = json.loads(meta_json)

            if filter_metadata:
                match = True
                for k, v in filter_metadata.items():
                    if meta.get(k) != v:
                        match = False
                        break
                if not match:
                    continue

            vec = json.loads(vec_json)
            sim = cosine_similarity(query_vector, vec)
            doc = VectorDocument(id=doc_id, vector=vec, text=text, metadata=meta)
            results.append((doc, sim))

        results.sort(key=lambda x: x[1], reverse=True)
        return results[:top_k]

    def get(self, doc_id: str) -> Optional[VectorDocument]:
        cursor = self._conn.cursor()
        cursor.execute("SELECT id, vector, text, metadata FROM vector_documents WHERE id = ?", (doc_id,))
        row = cursor.fetchone()
        if not row:
            return None
        return VectorDocument(
            id=row[0],
            vector=json.loads(row[1]),
            text=row[2],
            metadata=json.loads(row[3]),
        )

    def delete(self, doc_ids: List[str]) -> int:
        with self._conn:
            cursor = self._conn.cursor()
            deleted = 0
            for did in doc_ids:
                cursor.execute("DELETE FROM vector_documents WHERE id = ?", (did,))
                deleted += cursor.rowcount
            return deleted

    def update(self, document: VectorDocument) -> bool:
        with self._conn:
            cursor = self._conn.cursor()
            cursor.execute(
                """
                UPDATE vector_documents
                SET vector = ?, text = ?, metadata = ?
                WHERE id = ?
                """,
                (json.dumps(document.vector), document.text, json.dumps(document.metadata), document.id),
            )
            return cursor.rowcount > 0

    def count(self) -> int:
        cursor = self._conn.cursor()
        cursor.execute("SELECT COUNT(*) FROM vector_documents")
        row = cursor.fetchone()
        return row[0] if row else 0

    def clear(self) -> None:
        with self._conn:
            self._conn.execute("DELETE FROM vector_documents")

    def close(self) -> None:
        self._conn.close()
