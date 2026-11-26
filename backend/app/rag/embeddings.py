"""Text embeddings for the career knowledge base (ADR 0006).

`get_embedder()` returns the configured backend:
  - "fastembed" (default): sentence-transformers/all-MiniLM-L6-v2 run through ONNX.
    Same model as the design, without PyTorch. Downloads ~90 MB on first use.
  - "hash": a deterministic bag-of-words hashing embedder. No downloads, no
    meaning; only for tests and offline development.
All vectors are L2-normalised, so cosine similarity == dot product.
"""

import hashlib
import math
import re
from functools import lru_cache
from typing import Protocol

from app.core.config import get_settings

DIM = 384


class Embedder(Protocol):
    dim: int

    def embed(self, texts: list[str]) -> list[list[float]]: ...


class FastEmbedEmbedder:
    dim = DIM

    def __init__(self, model_name: str):
        from fastembed import TextEmbedding  # heavy import, only when actually used

        self._model = TextEmbedding(model_name=model_name)

    def embed(self, texts: list[str]) -> list[list[float]]:
        if not texts:
            return []
        return [vec.tolist() for vec in self._model.embed(texts)]


class HashEmbedder:
    """Feature-hashing of word unigrams + bigrams. Similar words → similar vectors only
    when they share tokens. Good enough to exercise retrieval code in tests."""

    dim = DIM
    _TOKEN = re.compile(r"[a-z0-9+#.]+")

    def embed(self, texts: list[str]) -> list[list[float]]:
        return [self._one(t) for t in texts]

    def _one(self, text: str) -> list[float]:
        vec = [0.0] * self.dim
        tokens = self._TOKEN.findall(text.lower())
        for feat in tokens + [f"{a} {b}" for a, b in zip(tokens, tokens[1:], strict=False)]:
            h = int.from_bytes(hashlib.blake2b(feat.encode(), digest_size=8).digest(), "big")
            vec[h % self.dim] += 1.0 if (h >> 63) & 1 else -1.0
        norm = math.sqrt(sum(v * v for v in vec)) or 1.0
        return [v / norm for v in vec]


@lru_cache
def get_embedder() -> Embedder:
    s = get_settings()
    if s.embedding_backend == "hash":
        return HashEmbedder()
    if s.embedding_backend == "fastembed":
        return FastEmbedEmbedder(s.embedding_model)
    raise ValueError(f"Unknown EMBEDDING_BACKEND {s.embedding_backend!r}")


def cosine(a: list[float], b: list[float]) -> float:
    return sum(x * y for x, y in zip(a, b, strict=True))
