"""
app/api/upload.py
-----------------
FastAPI router that exposes the document ingestion endpoint.

POST /api/v1/upload
    1. Validates the uploaded file is a PDF within the size limit.
    2. Saves it temporarily to the uploads directory.
    3. Extracts text via PDFService.
    4. Chunks text via RecursiveTextChunker.
    5. Generates embeddings via EmbeddingService.
    6. Persists chunks + vectors via VectorStoreService.
    7. Cleans up the temporary file.
    8. Returns a structured IngestionResponse.

All heavy dependencies are injected via FastAPI''s Depends() system so that
each component can be independently swapped or mocked in tests.
"""

from __future__ import annotations

import logging
import uuid
from pathlib import Path
from typing import Annotated

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile, status
from pydantic import BaseModel, Field

from app.core.config import Settings, get_settings
from app.rag.chunker import RecursiveTextChunker, TextChunk
from app.rag.embedder import EmbeddingService
from app.rag.vector_store import VectorStoreService
from app.services.pdf_service import PDFService

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/v1", tags=["Document Ingestion"])


# ---------------------------------------------------------------------------
# Response schema
# ---------------------------------------------------------------------------


class IngestionResponse(BaseModel):
    """Structured response returned after successful document ingestion."""

    filename: str = Field(..., description="Original name of the uploaded PDF")
    document_id: str = Field(..., description="Unique identifier assigned to this document")
    pages_processed: int = Field(..., description="Number of PDF pages with extractable text")
    chunks_created: int = Field(..., description="Number of text chunks stored in the vector DB")
    status: str = Field(..., description="Ingestion status message")


# ---------------------------------------------------------------------------
# Dependency providers
# ---------------------------------------------------------------------------


def get_pdf_service() -> PDFService:
    """Dependency: PDFService (stateless, cheap to construct)."""
    return PDFService()


def get_chunker(
    settings: Annotated[Settings, Depends(get_settings)],
) -> RecursiveTextChunker:
    """Dependency: RecursiveTextChunker configured from application settings."""
    return RecursiveTextChunker(
        chunk_size=settings.chunk_size,
        chunk_overlap=settings.chunk_overlap,
    )


def get_embedding_service(
    settings: Annotated[Settings, Depends(get_settings)],
) -> EmbeddingService:
    """Dependency: EmbeddingService (model loading is cached at module level)."""
    return EmbeddingService(settings=settings)


def get_vector_store(
    settings: Annotated[Settings, Depends(get_settings)],
) -> VectorStoreService:
    """Dependency: VectorStoreService connected to the configured ChromaDB."""
    return VectorStoreService(settings=settings)


# ---------------------------------------------------------------------------
# Endpoint
# ---------------------------------------------------------------------------


@router.post(
    "/upload",
    response_model=IngestionResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Ingest a PDF into the RAG knowledge base",
    description=(
        "Upload a PDF document. The server will extract text, chunk it, "
        "embed each chunk using BAAI/bge-small-en-v1.5, and store the "
        "results in ChromaDB. Returns ingestion metadata."
    ),
)
async def upload_document(
    file: Annotated[UploadFile, File(description="PDF file to ingest")],
    settings: Annotated[Settings, Depends(get_settings)],
    pdf_service: Annotated[PDFService, Depends(get_pdf_service)],
    chunker: Annotated[RecursiveTextChunker, Depends(get_chunker)],
    embedding_service: Annotated[EmbeddingService, Depends(get_embedding_service)],
    vector_store: Annotated[VectorStoreService, Depends(get_vector_store)],
) -> IngestionResponse:
    """Ingest a PDF document into the RAG knowledge base."""

    # ------------------------------------------------------------------
    # 1. Validate content type
    # ------------------------------------------------------------------
    if file.content_type not in {"application/pdf", "application/octet-stream"}:
        raise HTTPException(
            status_code=status.HTTP_415_UNSUPPORTED_MEDIA_TYPE,
            detail=f"Only PDF files are accepted. Received: {file.content_type!r}",
        )

    original_filename: str = file.filename or "unknown.pdf"
    if not original_filename.lower().endswith(".pdf"):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Uploaded file must have a .pdf extension.",
        )

    # ------------------------------------------------------------------
    # 2. Read & validate file size
    # ------------------------------------------------------------------
    raw_bytes: bytes = await file.read()
    if len(raw_bytes) > settings.max_upload_size_bytes:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail=(
                f"File size {len(raw_bytes) / 1_048_576:.2f} MB exceeds "
                f"the {settings.max_upload_size_mb} MB limit."
            ),
        )

    # ------------------------------------------------------------------
    # 3. Persist to a temporary file in the uploads directory
    # ------------------------------------------------------------------
    document_id: str = str(uuid.uuid4())
    safe_stem = Path(original_filename).stem[:64]  # guard against very long names
    tmp_path: Path = settings.uploads_dir / f"{document_id}_{safe_stem}.pdf"

    try:
        tmp_path.write_bytes(raw_bytes)
        logger.info(
            "Saved upload to temporary path: %s (%d bytes)",
            tmp_path.name,
            len(raw_bytes),
        )

        # ------------------------------------------------------------------
        # 4. Extract text from the PDF
        # ------------------------------------------------------------------
        try:
            extraction_result = pdf_service.extract(tmp_path)
        except (FileNotFoundError, ValueError, RuntimeError) as exc:
            logger.error("PDF extraction failed for '%s': %s", original_filename, exc)
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail=f"PDF extraction failed: {exc}",
            ) from exc

        non_empty_pages = extraction_result.non_empty_pages
        if not non_empty_pages:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail=(
                    "The uploaded PDF contains no extractable text. "
                    "It may be scanned or image-only."
                ),
            )

        # ------------------------------------------------------------------
        # 5. Chunk the extracted text
        # ------------------------------------------------------------------
        page_tuples: list[tuple[int, str]] = [
            (p.page_number, p.text) for p in non_empty_pages
        ]
        chunks: list[TextChunk] = chunker.chunk_document(page_tuples)

        if not chunks:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail="Chunking produced no usable segments from the extracted text.",
            )

        # ------------------------------------------------------------------
        # 6. Generate embeddings
        # ------------------------------------------------------------------
        chunk_texts: list[str] = [c.text for c in chunks]
        try:
            embeddings: list[list[float]] = embedding_service.embed_chunks(chunk_texts)
        except Exception as exc:
            logger.error("Embedding failed: %s", exc, exc_info=True)
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Embedding generation failed. Please try again.",
            ) from exc

        # ------------------------------------------------------------------
        # 7. Store in ChromaDB
        # ------------------------------------------------------------------
        try:
            stored_count: int = vector_store.upsert_chunks(
                chunks=chunks,
                embeddings=embeddings,
                document_id=document_id,
                filename=original_filename,
            )
        except Exception as exc:
            logger.error("ChromaDB upsert failed: %s", exc, exc_info=True)
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Failed to persist document to the vector store.",
            ) from exc

    finally:
        # ------------------------------------------------------------------
        # 8. Always clean up the temporary file
        # ------------------------------------------------------------------
        if tmp_path.exists():
            tmp_path.unlink()
            logger.debug("Cleaned up temporary file: %s", tmp_path.name)

    # ------------------------------------------------------------------
    # 9. Return structured response
    # ------------------------------------------------------------------
    logger.info(
        "Ingestion complete: document_id=%s, pages=%d, chunks=%d",
        document_id,
        len(non_empty_pages),
        stored_count,
    )

    return IngestionResponse(
        filename=original_filename,
        document_id=document_id,
        pages_processed=len(non_empty_pages),
        chunks_created=stored_count,
        status="success",
    )
