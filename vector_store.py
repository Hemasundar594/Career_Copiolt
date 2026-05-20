import json
from pathlib import Path
from typing import Any

import faiss
import numpy as np
from sentence_transformers import SentenceTransformer

from config import EMBEDDING_MODEL, VECTOR_INDEX_PATH


class VectorMemory:
    def __init__(self, base_path: Path = VECTOR_INDEX_PATH, model_name: str = EMBEDDING_MODEL):
        self.base_path = base_path
        self.base_path.mkdir(parents=True, exist_ok=True)
        self.metadata_path = self.base_path / "metadata.jsonl"
        self.index_path = self.base_path / "faiss.index"
        self.model = SentenceTransformer(model_name)
        self.dim = self.model.get_sentence_embedding_dimension()
        self.index = self._load_index()

    def _load_index(self):
        if self.index_path.exists():
            return faiss.read_index(str(self.index_path))
        return faiss.IndexFlatIP(self.dim)

    def add(self, kind: str, text: str, metadata: dict[str, Any] | None = None) -> None:
        embedding = self.model.encode([text], normalize_embeddings=True).astype(np.float32)
        self.index.add(embedding)
        faiss.write_index(self.index, str(self.index_path))
        record = {"kind": kind, "text": text[:4000], "metadata": metadata or {}}
        with self.metadata_path.open("a", encoding="utf-8") as fh:
            fh.write(json.dumps(record) + "\n")

    def search(self, query: str, k: int = 5) -> list[dict[str, Any]]:
        if self.index.ntotal == 0 or not self.metadata_path.exists():
            return []
        embedding = self.model.encode([query], normalize_embeddings=True).astype(np.float32)
        scores, ids = self.index.search(embedding, k)
        records = [json.loads(line) for line in self.metadata_path.read_text(encoding="utf-8").splitlines()]
        results = []
        for score, idx in zip(scores[0], ids[0]):
            if idx >= 0 and idx < len(records):
                results.append({**records[idx], "score": float(score)})
        return results
