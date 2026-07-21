"""
app/api/chat.py
----------------
FastAPI router exposing the RAG chat endpoint.

POST /api/v1/chat

Flow:
Question
    ↓
Retriever
    ↓
Top-K Chunks
    ↓
LLM
    ↓
Grounded Answer
"""

from __future__ import annotations

import logging
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field

from app.core.config import Settings, get_settings
from app.rag.embedder import EmbeddingService
from app.rag.retriever import RetrieverService
from app.rag.vector_store import VectorStoreService
from app.services.llm_service import LLMService

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/v1", tags=["Chat"])


# -------------------------------------------------------------------
# Request
# -------------------------------------------------------------------


class ChatRequest(BaseModel):
    query: str = Field(
        ...,
        min_length=3,
        max_length=1024,
        description="Question to ask the uploaded knowledge base.",
    )

    top_k: int = Field(
        default=5,
        ge=1,
        le=10,
        description="Number of chunks to retrieve.",
    )


# -------------------------------------------------------------------
# Response
# -------------------------------------------------------------------


class Source(BaseModel):
    filename: str
    page_number: int


class ChatResponse(BaseModel):
    answer: str
    sources: list[Source]


# -------------------------------------------------------------------
# Dependencies
# -------------------------------------------------------------------


def get_embedding_service(
    settings: Annotated[Settings, Depends(get_settings)],
) -> EmbeddingService:
    return EmbeddingService(settings=settings)


def get_vector_store(
    settings: Annotated[Settings, Depends(get_settings)],
) -> VectorStoreService:
    return VectorStoreService(settings=settings)


def get_retriever_service(
    settings: Annotated[Settings, Depends(get_settings)],
    embedding_service: Annotated[
        EmbeddingService,
        Depends(get_embedding_service),
    ],
    vector_store: Annotated[
        VectorStoreService,
        Depends(get_vector_store),
    ],
) -> RetrieverService:
    return RetrieverService(
        settings=settings,
        embedding_service=embedding_service,
        vector_store=vector_store,
    )


def get_llm_service(
    settings: Annotated[Settings, Depends(get_settings)],
) -> LLMService:
    return LLMService(settings=settings)


# -------------------------------------------------------------------
# Endpoint
# -------------------------------------------------------------------


@router.post(
    "/chat",
    response_model=ChatResponse,
    status_code=status.HTTP_200_OK,
    summary="Ask questions about uploaded documents",
)
async def chat(
    body: ChatRequest,
    retriever: Annotated[
        RetrieverService,
        Depends(get_retriever_service),
    ],
    llm: Annotated[
        LLMService,
        Depends(get_llm_service),
    ],
) -> ChatResponse:

    logger.info("Chat request: %s", body.query)

    try:

        retrieval = retriever.retrieve(
            query=body.query,
            top_k=body.top_k,
        )

        if retrieval.count == 0:
            return ChatResponse(
                answer="I couldn't find any relevant information in the uploaded documents.",
                sources=[],
            )

        context = "\n\n".join(
            chunk.text
            for chunk in retrieval.chunks
        )

        answer = llm.generate_answer(
            question=body.query,
            context=context,
        )

        seen = set()
        sources = []

        for chunk in retrieval.chunks:

            key = (
                chunk.filename,
                chunk.page_number,
            )

            if key not in seen:
                seen.add(key)

                sources.append(
                    Source(
                        filename=chunk.filename,
                        page_number=chunk.page_number,
                    )
                )

        return ChatResponse(
            answer=answer,
            sources=sources,
        )

    except Exception as exc:

        logger.exception(exc)

        raise HTTPException(
            status_code=500,
            detail="Failed to generate answer.",
        )
print("chat.py loaded")