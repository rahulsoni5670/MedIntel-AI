"""
app/core/config.py
------------------
Centralised application configuration via Pydantic BaseSettings.
All runtime parameters are read from environment variables or the .env file.
"""

from __future__ import annotations

import logging
from functools import lru_cache
from pathlib import Path

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Base directories (resolved relative to this file so they work from any CWD)
# ---------------------------------------------------------------------------
_BACKEND_DIR: Path = Path(__file__).resolve().parents[2]  # backend/


class Settings(BaseSettings):
    """Application settings.

    Values can be overridden via environment variables or a .env file placed
    in the backend/ directory.  Variable names are case-insensitive.
    """

    model_config = SettingsConfigDict(
        env_file=_BACKEND_DIR / ".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # ------------------------------------------------------------------
    # Application
    # ------------------------------------------------------------------
    app_name: str = Field(default="MedIntel AI", description="Human-readable app name")
    app_version: str = Field(default="0.1.0", description="Semantic version string")
    debug: bool = Field(default=False, description="Enable debug mode")
    log_level: str = Field(default="INFO", description="Python logging level")

    # ------------------------------------------------------------------
    # Paths
    # ------------------------------------------------------------------
    uploads_dir: Path = Field(
        default=_BACKEND_DIR / "uploads",
        description="Directory where uploaded PDFs are saved temporarily",
    )
    vector_db_dir: Path = Field(
        default=_BACKEND_DIR / "vector_db",
        description="Persistence directory for ChromaDB",
    )

    # ------------------------------------------------------------------
    # Chunking
    # ------------------------------------------------------------------
    chunk_size: int = Field(
        default=512,
        ge=64,
        le=4096,
        description="Maximum number of tokens/characters per chunk",
    )
    chunk_overlap: int = Field(
        default=64,
        ge=0,
        description="Number of overlapping characters between consecutive chunks",
    )

    # ------------------------------------------------------------------
    # Embedding model
    # ------------------------------------------------------------------
    embedding_model_name: str = Field(
        default="BAAI/bge-small-en-v1.5",
        description="HuggingFace sentence-transformers model identifier",
    )
    embedding_device: str = Field(
        default="cpu",
        description="Torch device for embedding inference (cpu | cuda | mps)",
    )
    embedding_batch_size: int = Field(
        default=32,
        ge=1,
        description="Number of chunks to embed in a single forward pass",
    )

    # ------------------------------------------------------------------
    # ChromaDB
    # ------------------------------------------------------------------
    chroma_collection_name: str = Field(
        default="medintel_documents",
        description="Name of the ChromaDB collection used for document chunks",
    )

     # ------------------------------------------------------------------
    # Groq LLM
    # ------------------------------------------------------------------
    groq_api_key: str = Field(
        default="",
        description="Groq API Key",
    )

    groq_model: str = Field(
        default="llama-3.3-70b-versatile",
        description="Groq model name",
    )

    llm_temperature: float = Field(
        default=0.1,
        ge=0.0,
        le=2.0,
        description="LLM sampling temperature",
    )

    llm_max_tokens: int = Field(
        default=1024,
        ge=1,
        description="Maximum number of tokens in the LLM response",
    )
    
    # ------------------------------------------------------------------
    # Upload constraints
    # ------------------------------------------------------------------
    max_upload_size_mb: int = Field(
        default=50,
        ge=1,
        description="Maximum allowed PDF upload size in megabytes",
    )

    # ------------------------------------------------------------------
    # Validators
    # ------------------------------------------------------------------
    @field_validator("uploads_dir", "vector_db_dir", mode="after")
    @classmethod
    def _ensure_directory_exists(cls, path: Path) -> Path:
        """Create the directory (and any parents) if it does not yet exist."""
        path.mkdir(parents=True, exist_ok=True)
        return path

    @field_validator("log_level", mode="before")
    @classmethod
    def _normalise_log_level(cls, value: str) -> str:
        normalised = value.upper()
        valid_levels = {"DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"}
        if normalised not in valid_levels:
            raise ValueError(f"log_level must be one of {valid_levels}")
        return normalised

    # ------------------------------------------------------------------
    # Derived properties
    # ------------------------------------------------------------------
    @property
    def max_upload_size_bytes(self) -> int:
        """Maximum upload size expressed in bytes."""
        return self.max_upload_size_mb * 1024 * 1024


@lru_cache(maxsize=1)

def get_settings() -> Settings:
    """Return the application settings singleton (cached after first call)."""
    print("Backend dir:", _BACKEND_DIR)
    print("Looking for .env:", _BACKEND_DIR / ".env")
    print("Exists:", (_BACKEND_DIR / ".env").exists())
    settings = Settings()
    logging.basicConfig(
        level=settings.log_level,
        format="%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
        datefmt="%Y-%m-%dT%H:%M:%S",
    )
    logger.debug("Settings loaded: %s", settings.model_dump())
    return settings


