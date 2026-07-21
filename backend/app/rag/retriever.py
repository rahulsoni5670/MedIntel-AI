"""
app/rag/retriever.py
--------------------
Performs semantic similarity search against the ChromaDB collection.

Single responsibility: given a query embedding, return the top-K most
similar document chunks with their metadata and similarity scores.

This module depends on:
  - EmbeddingService  (embedder.py)  — query vectorisation
  - VectorStoreService (vector_store.py) — ChromaDB query execution

It does NOT perform LLM inference, answer generation, or any I/O beyond
interacting with the vector database.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass, field

from chromadb import Collection

from app.core.config import Settings
from app.rag.embedder import EmbeddingService
from app.rag.vector_store import VectorStoreService, _get_chroma_client

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------

_DEFAULT_TOP_K: int = 5
_MIN_TOP_K: int = 1
_MAX_TOP_K: int = 20


# ---------------------------------------------------------------------------
# Data transfer objects
# ---------------------------------------------------------------------------


@dataclass(frozen=True, slots=True)
class RetrievedChunk:
    """A single chunk returned from the vector similarity search.

    Attributes:
        chunk_id:        ChromaDB record ID (``{document_id}_chunk_{n}``).
        text:            The raw chunk text stored during ingestion.
        similarity:      Cosine similarity score in [0, 1]; higher is more relevant.
        document_id:     UUID of the source document.
        filename:        Original filename of the source document.
        page_number:     1-indexed page number within the source PDF.
        chunk_index:     0-indexed position of this chunk in the document.
        char_count:      Length of the chunk text in characters.
    """

    chunk_id: str
    text: str
    similarity: float
    document_id: str
    filename: str
    page_number: int
    chunk_index: int
    char_count: int

    def __post_init__(self) -> None:
        # Clamp similarity to [0, 1] — ChromaDB can occasionally return
        # very small negative values due to floating-point imprecision.
        object.__setattr__(
            self,
            "similarity",
            max(0.0, min(1.0, self.similarity)),
        )


@dataclass(frozen=True, slots=True)
class RetrievalResult:
    """Aggregated result of a semantic similarity search.

    Attributes:
        query:       The original user question.
        top_k:       Number of results requested.
        total_in_db: Total chunks currently stored in the collection.
        chunks:      Ordered list of retrieved chunks (most similar first).
    """

    query: str
    top_k: int
    total_in_db: int
    chunks: list[RetrievedChunk] = field(default_factory=list)

    @property
    def count(self) -> int:
        """Number of chunks actually returned (may be less than top_k)."""
        return len(self.chunks)


# ---------------------------------------------------------------------------
# Retriever service
# ---------------------------------------------------------------------------


class RetrieverService:
    """Embeds a query and retrieves the top-K semantically similar chunks.

    Design notes:
    - Queries are embedded using the BGE query-prefix convention (handled by
      ``EmbeddingService.embed_query``).
    - ChromaDB distance metric is cosine; distances are converted to
      similarity scores via ``similarity = 1 - distance``.
    - If the collection is empty the method returns an empty result rather
      than raising, so the caller can return a graceful "no results" response.

    Args:
        settings:          Application settings.
        embedding_service: Pre-constructed EmbeddingService (injected).
        vector_store:      Pre-constructed VectorStoreService (injected).
    """

    def __init__(
        self,
        settings: Settings,
        embedding_service: EmbeddingService,
        vector_store: VectorStoreService,
    ) -> None:
        self._settings = settings
        self._embedding_service = embedding_service
        self._vector_store = vector_store

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def retrieve(
        self,
        query: str,
        top_k: int = _DEFAULT_TOP_K,
    ) -> RetrievalResult:
        """Embed ``query`` and return the ``top_k`` most similar chunks.

        Args:
            query:  The user''s natural-language question. Must be non-empty.
            top_k:  Number of results to return. Clamped to
                    [``_MIN_TOP_K``, ``_MAX_TOP_K``].

        Returns:
            A :class:`RetrievalResult` containing ranked :class:`RetrievedChunk`
            objects, ordered from most to least similar.

        Raises:
            ValueError: If ``query`` is blank.
            RuntimeError: If ChromaDB or the embedding model raises an
                          unrecoverable error.
        """
        query = query.strip()
        if not query:
            raise ValueError("Query must not be empty.")

        top_k = max(_MIN_TOP_K, min(_MAX_TOP_K, top_k))

        # ---- Guard: nothing to search if the collection is empty ----
        total_in_db = self._vector_store.collection_count()
        if total_in_db == 0:
            logger.warning("Retrieval called but the vector collection is empty.")
            return RetrievalResult(
                query=query,
                top_k=top_k,
                total_in_db=0,
                chunks=[],
            )

        # ---- Step 1: Embed the query ----
        logger.info("Embedding query (len=%d chars)", len(query))
        try:
            query_embedding: list[float] = self._embedding_service.embed_query(query)
        except Exception as exc:
            logger.error("Query embedding failed: %s", exc, exc_info=True)
            raise RuntimeError(f"Failed to embed query: {exc}") from exc

        # ---- Step 2: Similarity search in ChromaDB ----
        # Limit n_results to what is actually available to avoid ChromaDB errors
        n_results = min(top_k, total_in_db)

        logger.info(
            "Querying ChromaDB: top_k=%d, collection_size=%d",
            n_results,
            total_in_db,
        )

        try:
            collection: Collection = self._vector_store._get_or_create_collection()
            raw = collection.query(
                query_embeddings=[query_embedding],
                n_results=n_results,
                include=["documents", "metadatas", "distances"],
            )
        except Exception as exc:
            logger.error("ChromaDB query failed: %s", exc, exc_info=True)
            raise RuntimeError(f"Vector similarity search failed: {exc}") from exc

        # ---- Step 3: Parse ChromaDB response ----
        # ChromaDB returns lists-of-lists (one inner list per query vector).
        ids: list[str] = raw["ids"][0]
        documents: list[str] = raw["documents"][0]
        metadatas: list[dict] = raw["metadatas"][0]
        # distances are cosine distances in [0, 2]; convert to similarity [0, 1]
        distances: list[float] = raw["distances"][0]

        chunks: list[RetrievedChunk] = []
        for chunk_id, text, meta, distance in zip(ids, documents, metadatas, distances):
            similarity = 1.0 - (distance / 2.0)  # map [0,2] → [0,1]
            chunks.append(
                RetrievedChunk(
                    chunk_id=chunk_id,
                    text=text,
                    similarity=similarity,
                    document_id=str(meta.get("document_id", "")),
                    filename=str(meta.get("filename", "")),
                    page_number=int(meta.get("page_number", 0)),
                    chunk_index=int(meta.get("chunk_index", 0)),
                    char_count=int(meta.get("char_count", len(text))),
                )
            )

        # Results are already ranked by ChromaDB (nearest first)
        result = RetrievalResult(
            query=query,
            top_k=top_k,
            total_in_db=total_in_db,
            chunks=chunks,
        )

        logger.info(
            "Retrieval complete: %d/%d chunks returned for query %r",
            result.count,
            top_k,
            query[:60],
        )
        return result
