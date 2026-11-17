"""
Unit tests for context compression, conversation summarization, and code semantic indexing.
"""

from omniforge_engine.memory import (
    CodeSemanticIndexer,
    ContextCompressor,
    ConversationSummarizer,
    InMemoryVectorStore,
    SemanticEmbeddingGenerator,
)


def test_context_compressor_logs():
    raw_logs = "\n".join([f"Line {i}: normal compilation step" for i in range(100)])
    raw_logs += "\nERROR: Uncaught exception in module loader\n"
    raw_logs += "\n".join([f"Line {i}: finishing build" for i in range(100, 150)])

    compressed = ContextCompressor.compress_logs(raw_logs, max_lines=40)
    lines = compressed.splitlines()

    assert len(lines) <= 60
    assert "... [truncated verbose output] ..." in compressed
    assert "ERROR: Uncaught exception" in compressed


def test_conversation_summarizer():
    messages = [
        {"role": "user", "content": "Let's implement persistent memory in packages/agent-engine/memory/manager.py."},
        {"role": "assistant", "content": "I have created the vector database abstraction and decided to use SQLite."},
        {"role": "user", "content": "Great, now write the unit tests."},
    ]

    summary = ConversationSummarizer.summarize(messages, project_name="OMNIFORGE")
    assert summary["user_requests_count"] == 2
    assert "packages/agent-engine/memory/manager.py" in summary["files_referenced"]
    assert len(summary["decisions_identified"]) >= 1


def test_code_semantic_indexer():
    sample_code = """
import os
import json

class DatabaseConnector:
    def __init__(self, uri: str):
        self.uri = uri

    def connect(self):
        print("Connecting to DB")

def query_user_records(user_id: int):
    # Retrieve user records
    return {"id": user_id, "name": "OmniUser"}
"""

    vector_store = InMemoryVectorStore()
    embedding_engine = SemanticEmbeddingGenerator()
    indexer = CodeSemanticIndexer(vector_store, embedding_engine)

    entries = indexer.index_file("src/db/connector.py", sample_code, project_id="test-proj")
    assert len(entries) >= 1
    assert vector_store.count() >= 1

    # Search for user query function
    q_vec = embedding_engine.embed_text("retrieve user records query")
    search_res = vector_store.search(q_vec, top_k=1)
    assert len(search_res) == 1
    assert "src/db/connector.py" in search_res[0][0].text
