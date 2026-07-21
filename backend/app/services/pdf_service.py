"""
app/services/pdf_service.py
---------------------------
Responsible for extracting structured text from PDF files using PyMuPDF (fitz).

Single responsibility: raw text extraction per page.
All I/O and parsing concerns live here; chunking and embedding are handled
by dedicated RAG modules.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass, field
from pathlib import Path

import fitz  # PyMuPDF

logger = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# Data transfer objects
# ---------------------------------------------------------------------------


@dataclass(frozen=True, slots=True)
class PageContent:
    """Represents the extracted text from a single PDF page."""

    page_number: int          # 1-indexed
    text: str                 # Raw extracted text (may be empty for image-only pages)
    char_count: int = field(init=False)

    def __post_init__(self) -> None:
        object.__setattr__(self, "char_count", len(self.text))

    @property
    def is_empty(self) -> bool:
        """Return True when the page contains no extractable text."""
        return self.char_count == 0


@dataclass(frozen=True, slots=True)
class ExtractionResult:
    """Aggregated extraction output for an entire PDF document."""

    filename: str
    total_pages: int
    pages: list[PageContent]

    @property
    def non_empty_pages(self) -> list[PageContent]:
        return [p for p in self.pages if not p.is_empty]

    @property
    def full_text(self) -> str:
        """Concatenation of all page texts, separated by form-feed characters."""
        return "\f".join(p.text for p in self.pages)


# ---------------------------------------------------------------------------
# Service
# ---------------------------------------------------------------------------


class PDFService:
    """Extracts page-level text from PDF documents via PyMuPDF.

    Design decisions:
    - Works with Path objects; no FastAPI / HTTP concerns here.
    - Raises descriptive exceptions on invalid input so the API layer can
      translate them into appropriate HTTP error responses.
    - Logs warnings for pages that yield no text (e.g. scanned images).
    """

    # Flags passed to page.get_text() for clean extraction
    _TEXT_FLAGS: int = (
        fitz.TEXT_PRESERVE_LIGATURES
        | fitz.TEXT_PRESERVE_WHITESPACE
        | fitz.TEXT_MEDIABOX_CLIP
    )

    def extract(self, pdf_path: Path) -> ExtractionResult:
        """Open a PDF file and extract text from every page.

        Args:
            pdf_path: Absolute or relative path to the PDF file.

        Returns:
            An :class:`ExtractionResult` containing per-page content.

        Raises:
            FileNotFoundError: If the file does not exist.
            ValueError: If the file is not a valid PDF or contains no pages.
            RuntimeError: If PyMuPDF raises an unrecoverable error.
        """
        if not pdf_path.exists():
            raise FileNotFoundError(f"PDF not found: {pdf_path}")

        if pdf_path.suffix.lower() != ".pdf":
            raise ValueError(f"Expected a .pdf file, got: {pdf_path.suffix!r}")

        logger.info("Extracting text from PDF: %s", pdf_path.name)

        try:
            doc: fitz.Document = fitz.open(str(pdf_path))
        except fitz.FileDataError as exc:
            raise ValueError(f"Cannot open PDF (file may be corrupted): {exc}") from exc

        if doc.page_count == 0:
            doc.close()
            raise ValueError(f"PDF has no pages: {pdf_path.name}")

        pages: list[PageContent] = []

        try:
            for page_index in range(doc.page_count):
                page: fitz.Page = doc[page_index]
                raw_text: str = page.get_text("text", flags=self._TEXT_FLAGS)
                cleaned_text: str = self._clean(raw_text)
                page_content = PageContent(
                    page_number=page_index + 1,
                    text=cleaned_text,
                )
                if page_content.is_empty:
                    logger.warning(
                        "Page %d of '%s' yielded no text (image-only or encrypted?)",
                        page_index + 1,
                        pdf_path.name,
                    )
                pages.append(page_content)
        finally:
            doc.close()

        result = ExtractionResult(
            filename=pdf_path.name,
            total_pages=len(pages),
            pages=pages,
        )

        logger.info(
            "Extraction complete: '%s' — %d/%d pages with text",
            pdf_path.name,
            len(result.non_empty_pages),
            result.total_pages,
        )
        return result

    # ------------------------------------------------------------------
    # Private helpers
    # ------------------------------------------------------------------

    @staticmethod
    def _clean(text: str) -> str:
        """Normalise whitespace while preserving paragraph structure."""
        if not text:
            return ""
        # Collapse runs of spaces / tabs on a single line
        lines = (line.strip() for line in text.splitlines())
        # Remove completely blank lines sequences > 1
        result_lines: list[str] = []
        blank_run = 0
        for line in lines:
            if not line:
                blank_run += 1
                if blank_run <= 1:
                    result_lines.append("")
            else:
                blank_run = 0
                result_lines.append(line)
        return "\n".join(result_lines).strip()
