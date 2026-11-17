"""
Unit tests for Vector Database abstractions: InMemoryVectorStore and SQLiteVectorStore.
"""

from omniforge_engine.memory import (
    InMemoryVectorStore,
    SQLiteVectorStore,
    VectorDocument,
    cosine_similarity,
)


def test_cosine_similarity():
    v1 = [1.0, 0.0, 0.0]
    v2 = [1.0, 0.0, 0.0]
    v3 = [0.0, 1.0, 0.0]

    assert abs(cosine_similarity(v1, v2) - 1.0) < 1e-6
    assert abs(cosine_similarity(v1, v3) - 0.0) < 1e-6


def test_in_memory_vector_store():
    store = InMemoryVectorStore()

    doc1 = VectorDocument(id="doc-1", vector=[1.0, 0.0], text="FastAPI routes", metadata={"category": "api"})
    doc2 = VectorDocument(id="doc-2", vector=[0.0, 1.0], text="React hooks", metadata={"category": "ui"})
    store.add_documents([doc1, doc2])

    assert store.count() == 2

    # Query closest to doc1
    results = store.search(query_vector=[0.9, 0.1], top_k=1)
    assert len(results) == 1
    assert results[0][0].id == "doc-1"
    assert results[0][1] > 0.8

    # Query with metadata filter
    filtered = store.search(query_vector=[1.0, 0.0], top_k=5, filter_metadata={"category": "ui"})
    assert len(filtered) == 1
    assert filtered[0][0].id == "doc-2"

    # Delete
    deleted = store.delete(["doc-1"])
    assert deleted == 1
    assert store.count() == 1
    assert store.get("doc-1") is None


def test_sqlite_vector_store(tmp_path):
    db_file = str(tmp_path / "test_vectors.db")
    store = SQLiteVectorStore(db_file)

    doc1 = VectorDocument(id="sql-1", vector=[0.5, 0.5, 0.0], text="Database schemas", metadata={"tier": "db"})
    doc2 = VectorDocument(id="sql-2", vector=[0.0, 0.0, 1.0], text="CSS Flexbox styles", metadata={"tier": "css"})
    store.add_documents([doc1, doc2])

    assert store.count() == 2

    # Search
    res = store.search(query_vector=[0.6, 0.4, 0.0], top_k=1)
    assert len(res) == 1
    assert res[0][0].id == "sql-1"

    # Update
    updated = store.update(VectorDocument(id="sql-1", vector=[0.5, 0.5, 0.0], text="PostgreSQL schemas", metadata={"tier": "db"}))
    assert updated is True
    fetched = store.get("sql-1")
    assert fetched.text == "PostgreSQL schemas"

    # Delete
    deleted = store.delete(["sql-2"])
    assert deleted == 1
    assert store.count() == 1

    store.close()
