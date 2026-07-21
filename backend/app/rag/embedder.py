"""
app/rag/embedder.py
-------------------
Wraps the sentence-transformers library to generate dense vector embeddings
using the BAAI/bge-small-en-v1.5 model.

Single responsibility: convert text → float vectors.
The model is loaded once and cached for the lifetime of the process.
"""

from __future__ import annotations

import logging
from functools import lru_cache
from typing import Final

import numpy as np
from numpy.typing import NDArray
from sentence_transformers import SentenceTransformer

from app.core.config import Settings

logger = logging.getLogger(__name__)

# BGE models perform better when queries are prefixed with this instruction.
# For document chunks (passage encoding) no prefix is needed.
BGE_QUERY_PREFIX: Final[str] = "Represent this sentence for searching relevant passages: "


# ---------------------------------------------------------------------------
# Model loader (singleton via lru_cache)
# ---------------------------------------------------------------------------


@lru_cache(maxsize=1)
def _load_model(model_name: str, device: str) -> SentenceTransformer:
    """Load and cache the SentenceTransformer model.

    The ``@lru_cache`` ensures the heavyweight model initialisation happens
    exactly once per process, regardless of how many requests arrive.
    """
    logger.info("Loading embedding model '%s' on device '%s'…", model_name, device)
    model = SentenceTransformer(model_name, device=device)
    logger.info(
        "Embedding model ready (dimension=%d)", model.get_sentence_embedding_dimension()
    )
    return model


# ---------------------------------------------------------------------------
# Embedder service
# ---------------------------------------------------------------------------


class EmbeddingService:
    """Generates sentence embeddings for document chunks and queries.

    Args:
        settings: Application settings (injected via FastAPI dependency).
    """

    def __init__(self, settings: Settings) -> None:
        self._model_name = settings.embedding_model_name
        self._device = settings.embedding_device
        self._batch_size = settings.embedding_batch_size

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def embed_chunks(self, texts: list[str]) -> list[list[float]]:
        """Generate embeddings for a list of document chunk texts.

        Args:
            texts: Non-empty list of text strings to embed.

        Returns:
            List of float vectors, one per input text.

        Raises:
            ValueError: If ``texts`` is empty.
        """
        if not texts:
            raise ValueError("Cannot embed an empty list of texts.")

        model = self._get_model()

        logger.info(
            "Embedding %d chunks (batch_size=%d, model='%s')",
            len(texts),
            self._batch_size,
            self._model_name,
        )

        # BGE passage encoding — no prefix for document chunks
        embeddings: NDArray[np.float32] = model.encode(
            texts,
            batch_size=self._batch_size,
            show_progress_bar=False,
            normalize_embeddings=True,   # L2-normalised for cosine similarity
            convert_to_numpy=True,
        )

        logger.debug("Embedding shape: %s", embeddings.shape)
        return embeddings.tolist()

    def embed_query(self, query: str) -> list[float]:
        """Generate a single embedding for a user query.

        Applies the BGE query instruction prefix for optimal retrieval quality.

        Args:
            query: The user''s natural-language question.

        Returns:
            A single float vector.
        """
        model = self._get_model()
        prefixed = f"{BGE_QUERY_PREFIX}{query}"
        embedding: NDArray[np.float32] = model.encode(
            [prefixed],
            normalize_embeddings=True,
            convert_to_numpy=True,
        )
        return embedding[0].tolist()

    @property
    def embedding_dimension(self) -> int:
        """Dimensionality of the embedding vectors produced by this model."""
        return self._get_model().get_sentence_embedding_dimension()

    # ------------------------------------------------------------------
    # Private helpers
    # ------------------------------------------------------------------

    def _get_model(self) -> SentenceTransformer:
        """Return the (lazily loaded, cached) SentenceTransformer model."""
        return _load_model(self._model_name, self._device)
