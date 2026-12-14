from __future__ import annotations

import numpy as np

from .ingest import Chunk


class VectorStore:
    def __init__(self, llm, batch_size: int = 64):
        self.llm = llm
        self.batch_size = batch_size
        self.chunks: list[Chunk] = []
        self._by_id: dict[str, Chunk] = {}
        self.matrix: np.ndarray | None = None

    @staticmethod
    def _normalize(m: np.ndarray) -> np.ndarray:
        norms = np.linalg.norm(m, axis=-1, keepdims=True)
        return m / np.maximum(norms, 1e-12)

    def add(self, chunks: list[Chunk]) -> None:
        if not chunks:
            return
        batches = [
            self.llm.embed([c.text for c in chunks[i : i + self.batch_size]])
            for i in range(0, len(chunks), self.batch_size)
        ]
        new = self._normalize(np.vstack(batches).astype(np.float32))
        self.matrix = new if self.matrix is None else np.vstack([self.matrix, new])
        self.chunks.extend(chunks)
        self._by_id.update({c.id: c for c in chunks})

    def search(self, query: str, k: int = 6) -> list[tuple[Chunk, float]]:
        if self.matrix is None:
            return []
        q = self._normalize(np.asarray(self.llm.embed([query])[0], dtype=np.float32))
        scores = self.matrix @ q
        top = np.argsort(-scores)[:k]
        return [(self.chunks[i], float(scores[i])) for i in top]

    def get(self, chunk_id: str) -> Chunk | None:
        return self._by_id.get(chunk_id)

    def __len__(self) -> int:
        return len(self.chunks)
