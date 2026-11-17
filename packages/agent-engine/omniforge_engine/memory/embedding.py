"""
Embedding generation engine for semantic search and vector indexing.
Provides local deterministic semantic embeddings and external adapter hooks.
"""

from __future__ import annotations

import hashlib
import math
import re
from abc import ABC, abstractmethod
from typing import List


class EmbeddingEngine(ABC):
    """Abstract interface for embedding generation."""

    @abstractmethod
    def embed_text(self, text: str) -> List[float]:
        """Generates a normalized dense vector embedding for the given text."""
        pass

    @abstractmethod
    def embed_batch(self, texts: List[str]) -> List[List[float]]:
        """Generates embeddings for a batch of text strings."""
        pass


class SemanticEmbeddingGenerator(EmbeddingEngine):
    """
    Built-in semantic embedding generator using subword n-grams,
    positional weighting, and L2 unit-sphere projection.
    Provides fast, deterministic, offline vectorization with 0 external dependencies.
    """

    def __init__(self, dimensions: int = 128):
        self.dimensions = dimensions

    def embed_text(self, text: str) -> List[float]:
        """Converts text into a normalized embedding vector."""
        if not text or not text.strip():
            return [0.0] * self.dimensions

        vec = [0.0] * self.dimensions
        tokens = self._tokenize(text)
        if not tokens:
            return [0.0] * self.dimensions

        # Hash word tokens, character n-grams, and bi-grams into dimension bins
        for idx, token in enumerate(tokens):
            weight = 1.0 + (1.0 / (idx + 1))  # Early tokens receive higher salience

            # Word hash
            h_word = int(hashlib.md5(token.encode("utf-8")).hexdigest(), 16)
            vec[h_word % self.dimensions] += weight * 2.0

            # Subword 3-grams
            if len(token) > 3:
                for i in range(len(token) - 2):
                    sub = token[i : i + 3]
                    h_sub = int(hashlib.md5(sub.encode("utf-8")).hexdigest(), 16)
                    vec[h_sub % self.dimensions] += weight * 0.5

        # Bi-grams for phrase semantics
        for i in range(len(tokens) - 1):
            bigram = f"{tokens[i]}_{tokens[i+1]}"
            h_bi = int(hashlib.md5(bigram.encode("utf-8")).hexdigest(), 16)
            vec[h_bi % self.dimensions] += 1.5

        # L2 Normalization (unit length)
        norm = math.sqrt(sum(x * x for x in vec))
        if norm > 1e-9:
            vec = [x / norm for x in vec]

        return vec

    def embed_batch(self, texts: List[str]) -> List[List[float]]:
        return [self.embed_text(t) for t in texts]

    def _tokenize(self, text: str) -> List[str]:
        cleaned = re.sub(r"[^\w\s_]", " ", text.lower())
        return [t for t in cleaned.split() if len(t) > 1]


def cosine_similarity(vec_a: List[float], vec_b: List[float]) -> float:
    """Calculates cosine similarity between two float vectors."""
    if len(vec_a) != len(vec_b):
        raise ValueError("Vector dimensions must match for cosine similarity.")

    dot = sum(a * b for a, b in zip(vec_a, vec_b))
    norm_a = math.sqrt(sum(a * a for a in vec_a))
    norm_b = math.sqrt(sum(b * b for b in vec_b))

    if norm_a < 1e-9 or norm_b < 1e-9:
        return 0.0

    sim = dot / (norm_a * norm_b)
    # Clamp numerical precision
    return max(-1.0, min(1.0, sim))
