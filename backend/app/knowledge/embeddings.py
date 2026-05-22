from __future__ import annotations

import hashlib
import math

from app.core.config import Settings, get_settings
from app.core.logging import get_logger

logger = get_logger(__name__)


class LocalEmbeddingService:
    """
    Local embedding service with deterministic fallback.

    Primary target model is sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2. When the backend is forced to
    ``hash``, we skip model probing entirely and keep the deterministic hashing
    fallback for offline jobs.
    """

    def __init__(self, model_name: str, vector_dim: int = 1024, backend: str = "auto") -> None:
        self.model_name = model_name
        self.vector_dim = vector_dim
        self.backend = (backend or "auto").strip().lower()
        self._model = None
        self._model_load_attempted = False

    @property
    def embedding_model_name(self) -> str:
        """Return the logical embedding model identifier stored in the DB.

        The raw model name stays stable for the deterministic hash backend so we
        preserve the current corpus. The native backend gets a versioned suffix
        so we can backfill and query both spaces independently.
        """

        if self._load_model() is None:
            return self.model_name

        if self.backend == "hash":
            return self.model_name
        return f"{self.model_name}:native"

    @property
    def resolved_backend(self) -> str:
        if self._load_model() is None:
            return "hash"
        if self.backend == "hash":
            return "hash"
        return "native"

    @classmethod
    def from_settings(cls, settings: Settings | None = None) -> "LocalEmbeddingService":
        current = settings or get_settings()
        return cls(model_name=current.local_embedding_model, backend=current.local_embedding_backend)

    def _load_model(self):
        if self._model_load_attempted:
            return self._model
        self._model_load_attempted = True

        if self.backend == "hash":
            logger.info("embedding_model_hash_backend", model=self.model_name)
            self._model = None
            return None

        try:
            from sentence_transformers import SentenceTransformer  # type: ignore

            self._model = SentenceTransformer(self.model_name)
            logger.info("embedding_model_loaded", model=self.model_name)
        except Exception as exc:
            logger.warning("embedding_model_fallback", model=self.model_name, error=str(exc))
            self._model = None

        return self._model

    def has_native_model(self) -> bool:
        return self._load_model() is not None

    def _hash_embedding(self, text: str) -> list[float]:
        digest = hashlib.sha256(text.encode("utf-8")).digest()
        values: list[float] = []
        while len(values) < self.vector_dim:
            for byte in digest:
                values.append((byte / 255.0) * 2.0 - 1.0)
                if len(values) >= self.vector_dim:
                    break
            digest = hashlib.sha256(digest).digest()

        norm = math.sqrt(sum(item * item for item in values)) or 1.0
        return [item / norm for item in values]

    def _pad_or_trim(self, vector: list[float]) -> list[float]:
        if len(vector) < self.vector_dim:
            vector.extend([0.0] * (self.vector_dim - len(vector)))
        return vector[: self.vector_dim]

    def _encode_with_model(self, model, payload: str | list[str]):
        try:
            return model.encode(  # type: ignore[no-untyped-call]
                payload,
                batch_size=max(1, min(len(payload), 64)) if isinstance(payload, list) else None,
                convert_to_numpy=True,
                normalize_embeddings=True,
                show_progress_bar=False,
            )
        except TypeError:
            if isinstance(payload, list):
                try:
                    return model.encode(payload, normalize_embeddings=True)  # type: ignore[no-untyped-call]
                except TypeError:
                    return model.encode(payload)  # type: ignore[no-untyped-call]
            try:
                return model.encode(payload, normalize_embeddings=True)  # type: ignore[no-untyped-call]
            except TypeError:
                return model.encode(payload)  # type: ignore[no-untyped-call]

    def embed_texts(self, texts: list[str]) -> list[list[float]]:
        if not texts:
            return []

        model = self._load_model()
        if model is None:
            return [self._hash_embedding(text) for text in texts]

        encoded = self._encode_with_model(model, texts)
        raw_vectors = encoded.tolist() if hasattr(encoded, 'tolist') else encoded
        if not raw_vectors:
            return []
        if isinstance(raw_vectors[0], (int, float)):
            raw_vectors = [raw_vectors]
        return [self._pad_or_trim([float(item) for item in vector]) for vector in raw_vectors]

    def embed_text(self, text: str) -> list[float]:
        model = self._load_model()
        if model is None:
            return self._hash_embedding(text)

        vector = self._encode_with_model(model, text)
        raw_vector = vector.tolist() if hasattr(vector, 'tolist') else vector
        return self._pad_or_trim([float(item) for item in raw_vector])


def cosine_similarity(vec_a: list[float], vec_b: list[float]) -> float:
    if not vec_a or not vec_b:
        return 0.0
    size = min(len(vec_a), len(vec_b))
    dot = sum(vec_a[i] * vec_b[i] for i in range(size))
    return float(dot)
