"""
app/rag/chunker.py
------------------
Splits raw document text into overlapping, semantically coherent chunks.

Single responsibility: text segmentation only.
No I/O, no embeddings, no database calls.
"""

from __future__ import annotations

import logging
import re
from dataclasses import dataclass, field

logger = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# Data transfer objects
# ---------------------------------------------------------------------------


@dataclass(frozen=True, slots=True)
class TextChunk:
    """A single text segment produced by the chunker."""

    chunk_index: int       # 0-indexed position within the document
    page_number: int       # Source page (1-indexed); 0 if spanning multiple pages
    text: str              # The chunk content
    char_count: int = field(init=False)

    def __post_init__(self) -> None:
        object.__setattr__(self, "char_count", len(self.text))

    def to_metadata(self, document_id: str, filename: str) -> dict[str, str | int]:
        """Return a ChromaDB-compatible metadata dictionary."""
        return {
            "document_id": document_id,
            "filename": filename,
            "chunk_index": self.chunk_index,
            "page_number": self.page_number,
            "char_count": self.char_count,
        }


# ---------------------------------------------------------------------------
# Chunker
# ---------------------------------------------------------------------------


class RecursiveTextChunker:
    """Character-level recursive chunker with configurable size and overlap.

    Algorithm:
    1. Split text on paragraph boundaries first (double newlines).
    2. If any paragraph exceeds ``chunk_size``, split further on sentence
       boundaries, then on word boundaries, then on raw characters.
    3. Merge small splits greedily until the ``chunk_size`` limit is reached,
       adding ``overlap`` characters from the tail of the previous chunk at
       the start of the next one.

    This mirrors the logic of LangChain's RecursiveCharacterTextSplitter
    but is implemented here without that dependency to keep the module lean
    and fully under our control.
    """

    _SEPARATORS: tuple[str, ...] = ("\n\n", "\n", ". ", "! ", "? ", " ", "")

    def __init__(self, chunk_size: int = 512, chunk_overlap: int = 64) -> None:
        if chunk_overlap >= chunk_size:
            raise ValueError(
                f"chunk_overlap ({chunk_overlap}) must be less than "
                f"chunk_size ({chunk_size})"
            )
        self.chunk_size = chunk_size
        self.chunk_overlap = chunk_overlap

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def chunk_page(self, text: str, page_number: int, start_index: int = 0) -> list[TextChunk]:
        """Split a single page''s text into chunks.

        Args:
            text:        Raw page text.
            page_number: Source page number (1-indexed).
            start_index: Global chunk index offset (for multi-page documents).

        Returns:
            Ordered list of :class:`TextChunk` objects.
        """
        raw_segments = self._split_text(text, self._SEPARATORS)
        merged = self._merge_segments(raw_segments)

        chunks: list[TextChunk] = []
        for local_idx, segment in enumerate(merged):
            stripped = segment.strip()
            if not stripped:
                continue
            chunks.append(
                TextChunk(
                    chunk_index=start_index + local_idx,
                    page_number=page_number,
                    text=stripped,
                )
            )

        logger.debug(
            "Page %d → %d chunks (chunk_size=%d, overlap=%d)",
            page_number,
            len(chunks),
            self.chunk_size,
            self.chunk_overlap,
        )
        return chunks

    def chunk_document(
        self,
        pages: list[tuple[int, str]],  # (page_number, text)
    ) -> list[TextChunk]:
        """Chunk an entire document represented as (page_number, text) pairs.

        Args:
            pages: Ordered list of ``(page_number, page_text)`` tuples.

        Returns:
            Flat list of all :class:`TextChunk` objects across the document.
        """
        all_chunks: list[TextChunk] = []
        for page_number, text in pages:
            page_chunks = self.chunk_page(
                text=text,
                page_number=page_number,
                start_index=len(all_chunks),
            )
            all_chunks.extend(page_chunks)

        logger.info("Document chunked into %d total chunks", len(all_chunks))
        return all_chunks

    # ------------------------------------------------------------------
    # Private helpers
    # ------------------------------------------------------------------

    def _split_text(self, text: str, separators: tuple[str, ...]) -> list[str]:
        """Recursively split text using the first separator that produces
        sub-segments smaller than ``chunk_size``."""
        for sep in separators:
            if sep == "":
                # Last resort: hard character split
                return [text[i: i + self.chunk_size] for i in range(0, len(text), self.chunk_size)]

            parts = re.split(re.escape(sep), text) if sep else list(text)
            if all(len(p) <= self.chunk_size for p in parts):
                return [p for p in parts if p]

            # Some parts still too large — recurse on them
            result: list[str] = []
            remaining_seps = separators[separators.index(sep) + 1:]
            for part in parts:
                if len(part) <= self.chunk_size:
                    result.append(part)
                else:
                    result.extend(self._split_text(part, remaining_seps))
            return result

        return [text]

    def _merge_segments(self, segments: list[str]) -> list[str]:
        """Greedily merge small segments into chunks up to ``chunk_size``,
        prepending overlap from the previous chunk."""
        if not segments:
            return []

        merged: list[str] = []
        current_parts: list[str] = []
        current_len = 0

        for seg in segments:
            seg_len = len(seg)
            if current_len + seg_len > self.chunk_size and current_parts:
                # Flush current chunk
                chunk_text = " ".join(current_parts)
                merged.append(chunk_text)
                # Carry overlap: take the tail of the flushed chunk
                overlap_text = chunk_text[-self.chunk_overlap:] if self.chunk_overlap else ""
                current_parts = [overlap_text, seg] if overlap_text else [seg]
                current_len = len(overlap_text) + seg_len
            else:
                current_parts.append(seg)
                current_len += seg_len

        if current_parts:
            merged.append(" ".join(current_parts))

        return merged
