import os
import hashlib
import numpy as np
from pathlib import Path


class EmbeddingClient:
    """Embedding vector client with fallback to pseudo-vectors"""

    DIMENSIONS = 384

    def __init__(self, root: Path = None):
        self.root = Path(root) if root else Path(".")
        self._openai_client = None

    def _get_openai_client(self):
        if self._openai_client is None:
            try:
                from openai import OpenAI
                api_key = os.environ.get("OPENAI_API_KEY")
                if api_key:
                    self._openai_client = OpenAI(api_key=api_key)
            except ImportError:
                pass
        return self._openai_client

    def _pseudo_embed(self, text: str) -> np.ndarray:
        """Fallback: generate deterministic pseudo-embedding from text hash"""
        # Use multiple hash functions to generate pseudo-random vector
        vector = np.zeros(self.DIMENSIONS, dtype=np.float32)

        for i in range(self.DIMENSIONS):
            # Mix position with text hash
            h = hashlib.sha256(f"{text}:{i}".encode("utf-8")).digest()
            # Convert first 4 bytes to float in [-1, 1]
            val = int.from_bytes(h[:4], "big", signed=True) / (2**31)
            vector[i] = val

        # Normalize
        norm = np.linalg.norm(vector)
        if norm > 0:
            vector = vector / norm

        return vector

    def embed(self, text: str) -> np.ndarray:
        """Get embedding vector for text"""

        # Try OpenAI
        client = self._get_openai_client()
        if client:
            try:
                response = client.embeddings.create(
                    model="text-embedding-3-small",
                    input=text,
                )
                return np.array(response.data[0].embedding, dtype=np.float32)
            except Exception:
                pass

        # Fallback to pseudo-embedding
        return self._pseudo_embed(text)

    def similarity(self, vec1: np.ndarray, vec2: np.ndarray) -> float:
        """Calculate cosine similarity between two vectors"""
        if len(vec1) != len(vec2):
            return 0.0
        dot = np.dot(vec1, vec2)
        norm1 = np.linalg.norm(vec1)
        norm2 = np.linalg.norm(vec2)
        if norm1 == 0 or norm2 == 0:
            return 0.0
        return float(dot / (norm1 * norm2))
