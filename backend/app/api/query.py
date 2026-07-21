"""
app/api/query.py
----------------
FastAPI router exposing the semantic retrieval endpoint.

POST /api/v1/query
    1. Validates the incoming query request.
    2. Embeds the query via EmbeddingService (BGE query prefix applied).
    3. Searches ChromaDB for the top-K most similar chunks.
    4. Returns a ranked list of chunks with full provenance metadata.

No LLM inference, no answer generation, no streaming, no chat history.
All dependencies are injected via FastAPI''s Depends() mechanism.
"""

from __future__ import annotations

import logging
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field

from app.core.config import Settings, get_settings
from app.rag.embedder import EmbeddingService
from app.rag.retriever import (
    RetrievalResult,
    RetrievedChunk,
    RetrieverService,
    _DEFAULT_TOP_K,
    _MAX_TOP_K,
    _MIN_TOP_K,
)
from app.rag.vector_store import VectorStoreService

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/v1", tags=["Retrieval"])


# ---------------------------------------------------------------------------
# Request schema
# ---------------------------------------------------------------------------


class QueryRequest(BaseModel):
    """Payload for a semantic similarity search request."""

    query: str = Field(
        ...,
        min_length=3,
        max_length=1024,
        description="Natural-language question to search the knowledge base with.",
        examples=["What are the side effects of metformin?"],
    )
    top_k: int = Field(
        default=_DEFAULT_TOP_K,
        ge=_MIN_TOP_K,
        le=_MAX_TOP_K,
        description=(
            f"Number of chunks to return. "
            f"Must be between {_MIN_TOP_K} and {_MAX_TOP_K}. "
            f"Defaults to {_DEFAULT_TOP_K}."
        ),
    )


# ---------------------------------------------------------------------------
# Response schemas
# ---------------------------------------------------------------------------


class ChunkResult(BaseModel):
    """A single retrieved document chunk with provenance metadata."""

    chunk_id: str = Field(
        ...,
        description="Unique ChromaDB record ID for this chunk.",
    )
    text: str = Field(
        ...,
        description="The raw text content of the chunk.",
    )
    similarity: float = Field(
        ...,
        ge=0.0,
        le=1.0,
        description=(
            "Cosine similarity score in [0, 1]. "
            "Higher values indicate a closer semantic match."
        ),
    )
    document_id: str = Field(
        ...,
        description="UUID of the source document this chunk was extracted from.",
    )
    filename: str = Field(
        ...,
        description="Original filename of the source PDF.",
    )
    page_number: int = Field(
        ...,
        ge=0,
        description="1-indexed page number within the source PDF (0 = unknown).",
    )
    chunk_index: int = Field(
        ...,
        ge=0,
        description="0-indexed position of this chunk within its source document.",
    )
    char_count: int = Field(
        ...,
        ge=0,
        description="Length of the chunk text in characters.",
    )

    @classmethod
    def from_retrieved_chunk(cls, chunk: RetrievedChunk) -> "ChunkResult":
        """Convert a domain :class:`RetrievedChunk` to an API response object."""
        return cls(
            chunk_id=chunk.chunk_id,
            text=chunk.text,
            similarity=round(chunk.similarity, 6),
            document_id=chunk.document_id,
            filename=chunk.filename,
            page_number=chunk.page_number,
            chunk_index=chunk.chunk_index,
            char_count=chunk.char_count,
        )


class QueryResponse(BaseModel):
    """Full response payload for a semantic retrieval request."""

    query: str = Field(..., description="The original query string as received.")
    top_k_requested: int = Field(
        ...,
        description="Number of results that were requested.",
    )
    results_returned: int = Field(
        ...,
        description="Actual number of chunks returned (may be less than top_k_requested).",
    )
    total_chunks_in_db: int = Field(
        ...,
        description="Total number of chunks currently indexed in the knowledge base.",
    )
    results: list[ChunkResult] = Field(
        ...,
        description="Ranked list of matching chunks, most similar first.",
    )

    @classmethod
    def from_retrieval_result(cls, result: RetrievalResult) -> "QueryResponse":
        """Convert a domain :class:`RetrievalResult` to an API response object."""
        return cls(
            query=result.query,
            top_k_requested=result.top_k,
            results_returned=result.count,
            total_chunks_in_db=result.total_in_db,
            results=[ChunkResult.from_retrieved_chunk(c) for c in result.chunks],
        )


# ---------------------------------------------------------------------------
# Dependency providers
# ---------------------------------------------------------------------------


def get_embedding_service(
    settings: Annotated[Settings, Depends(get_settings)],
) -> EmbeddingService:
    """Dependency: EmbeddingService — model loading is cached at module level."""
    return EmbeddingService(settings=settings)


def get_vector_store(
    settings: Annotated[Settings, Depends(get_settings)],
) -> VectorStoreService:
    """Dependency: VectorStoreService connected to the configured ChromaDB."""
    return VectorStoreService(settings=settings)


def get_retriever_service(
    settings: Annotated[Settings, Depends(get_settings)],
    embedding_service: Annotated[EmbeddingService, Depends(get_embedding_service)],
    vector_store: Annotated[VectorStoreService, Depends(get_vector_store)],
) -> RetrieverService:
    """Dependency: RetrieverService — composed from its two collaborators."""
    return RetrieverService(
        settings=settings,
        embedding_service=embedding_service,
        vector_store=vector_store,
    )


# ---------------------------------------------------------------------------
# Endpoint
# ---------------------------------------------------------------------------


@router.post(
    "/query",
    response_model=QueryResponse,
    status_code=status.HTTP_200_OK,
    summary="Semantic similarity search over the knowledge base",
    description=(
        "Submit a natural-language question. "
        "The server embeds it using BAAI/bge-small-en-v1.5 (with the BGE "
        "query instruction prefix) and returns the top-K most semantically "
        "similar chunks from ChromaDB, ranked by cosine similarity. "
        "No LLM generation is performed."
    ),
)
async def query_knowledge_base(
    body: QueryRequest,
    retriever: Annotated[RetrieverService, Depends(get_retriever_service)],
) -> QueryResponse:
    """Return the top-K chunks most semantically similar to the user''s query."""

    logger.info(
        "Query received: %r  top_k=%d",
        body.query[:80],
        body.top_k,
    )

    try:
        result: RetrievalResult = retriever.retrieve(
            query=body.query,
            top_k=body.top_k,
        )
    except ValueError as exc:
        # Invalid query input (empty string etc.)
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc),
        ) from exc
    except RuntimeError as exc:
        # Embedding or ChromaDB failure
        logger.error("Retrieval failed: %s", exc, exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Retrieval failed due to an internal error. Please try again.",
        ) from exc

    response = QueryResponse.from_retrieval_result(result)

    logger.info(
        "Query served: %d results returned (db_size=%d)",
        response.results_returned,
        response.total_chunks_in_db,
    )
    return response
