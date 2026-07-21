"""
app/rag/vector_store.py
-----------------------
Manages interactions with ChromaDB: collection creation, document upsert,
and (future) similarity search.

Single responsibility: vector database I/O.
All embedding generation happens in embedder.py; this module only persists
and retrieves pre-computed vectors.
"""

from __future__ import annotations

import logging
from functools import lru_cache

import chromadb
from chromadb import Collection
from chromadb.config import Settings as ChromaSettings

from app.core.config import Settings
from app.rag.chunker import TextChunk

logger = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# ChromaDB client singleton
# ---------------------------------------------------------------------------


@lru_cache(maxsize=1)
def _get_chroma_client(persist_directory: str) -> chromadb.PersistentClient:
    """Initialise and cache a persistent ChromaDB client.

    Args:
        persist_directory: Absolute path string to the ChromaDB storage dir.

    Returns:
        A configured :class:`chromadb.PersistentClient` instance.
    """
    logger.info("Initialising ChromaDB client at: %s", persist_directory)
    client = chromadb.PersistentClient(
        path=persist_directory,
        settings=ChromaSettings(anonymized_telemetry=False),
    )
    logger.info("ChromaDB client ready.")
    return client


# ---------------------------------------------------------------------------
# Vector store service
# ---------------------------------------------------------------------------


class VectorStoreService:
    """Provides upsert and collection-management operations on ChromaDB.

    Args:
        settings: Application settings (injected by FastAPI dependency).
    """

    def __init__(self, settings: Settings) -> None:
        self._persist_dir = str(settings.vector_db_dir)
        self._collection_name = settings.chroma_collection_name

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def upsert_chunks(
        self,
        chunks: list[TextChunk],
        embeddings: list[list[float]],
        document_id: str,
        filename: str,
    ) -> int:
        """Persist text chunks and their embeddings into ChromaDB.

        Each chunk is stored with:
        - A deterministic ID: ``{document_id}_chunk_{chunk_index}``
        - Its embedding vector
        - Its raw text (document)
        - Metadata (document_id, filename, page_number, chunk_index, char_count)

        If a chunk ID already exists in the collection it is updated in-place
        (upsert semantics) — safe for re-processing the same document.

        Args:
            chunks:      Ordered list of text chunks.
            embeddings:  Corresponding list of embedding vectors (same length).
            document_id: Unique identifier for the source document (e.g. UUID).
            filename:    Original filename for metadata.

        Returns:
            Number of chunks actually upserted.

        Raises:
            ValueError: If ``chunks`` and ``embeddings`` have different lengths.
        """
        if len(chunks) != len(embeddings):
            raise ValueError(
                f"Mismatch: {len(chunks)} chunks but {len(embeddings)} embeddings."
            )

        if not chunks:
            logger.warning("upsert_chunks called with empty chunk list — nothing to store.")
            return 0

        collection = self._get_or_create_collection()

        ids: list[str] = []
        documents: list[str] = []
        metadatas: list[dict[str, str | int]] = []

        for chunk in chunks:
            chunk_id = f"{document_id}_chunk_{chunk.chunk_index}"
            ids.append(chunk_id)
            documents.append(chunk.text)
            metadatas.append(chunk.to_metadata(document_id=document_id, filename=filename))

        logger.info(
            "Upserting %d chunks for document '%s' into collection '%s'",
            len(ids),
            filename,
            self._collection_name,
        )

        collection.upsert(
            ids=ids,
            embeddings=embeddings,
            documents=documents,
            metadatas=metadatas,
        )

        logger.info("Upsert complete: %d chunks stored.", len(ids))
        return len(ids)

    def delete_document(self, document_id: str) -> None:
        """Remove all chunks belonging to a document from the collection.

        Args:
            document_id: The document identifier used when upserting.
        """
        collection = self._get_or_create_collection()
        collection.delete(where={"document_id": {"$eq": document_id}})
        logger.info("Deleted all chunks for document_id='%s'", document_id)

    def collection_count(self) -> int:
        """Return the total number of chunks currently in the collection."""
        return self._get_or_create_collection().count()

    # ------------------------------------------------------------------
    # Private helpers
    # ------------------------------------------------------------------

    def _get_or_create_collection(self) -> Collection:
        """Retrieve the target ChromaDB collection, creating it if absent."""
        client = _get_chroma_client(self._persist_dir)
        collection = client.get_or_create_collection(
            name=self._collection_name,
            metadata={"hnsw:space": "cosine"},  # Use cosine distance for BGE vectors
        )
        return collection
