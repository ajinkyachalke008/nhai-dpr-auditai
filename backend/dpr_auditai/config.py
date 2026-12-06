"""Runtime configuration with local-first security and zero external AI egress defaults."""

from __future__ import annotations

import base64
import hashlib
import os
from functools import lru_cache
from pathlib import Path

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


_DEFAULT_BACKEND_DIR = Path(__file__).resolve().parents[1]
_DEFAULT_SQLITE_PATH = _DEFAULT_BACKEND_DIR / "dpr_auditai_local.db"


class Settings(BaseSettings):
    """Application settings loaded from environment or `.env`."""

    model_config = SettingsConfigDict(
        env_prefix="DPR_AUDITAI_",
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_name: str = "DPR-AuditAI"
    environment: str = "development"
    database_url: str = Field(
        default=f"sqlite+aiosqlite:///{_DEFAULT_SQLITE_PATH.as_posix()}"
    )
    vault_root: Path = Field(default=_DEFAULT_BACKEND_DIR / "vault_data")

    # Local-first cryptographic material (override via env in production)
    jwt_secret: str = Field(
        default_factory=lambda: os.environ.get(
            "DPR_AUDITAI_JWT_SECRET",
            "dev-local-only-jwt-secret-change-in-prod-32bytes",
        )
    )
    jwt_algorithm: str = "HS256"
    access_token_minutes: int = 15
    refresh_token_days: int = 7

    # 32-byte base64 KEK; if unset in dev, deterministically derived for local demo persistence
    vault_kek_b64: str = Field(
        default_factory=lambda: base64.urlsafe_b64encode(
            hashlib.sha256(b"dpr-auditai-local-dev-kek-v1").digest()
        ).decode("ascii")
    )

    # Security & AI egress boundaries
    no_external_ai: bool = True
    enable_local_narration: bool = False
    ollama_base_url: str = "http://127.0.0.1:11434"

    # Upload & extraction bounds aligned to NH-753B Drive dataset (656 MB ZIP, 373 MB PDF)
    max_zip_compressed_bytes: int = 1024 * 1024 * 1024  # 1 GB
    max_zip_uncompressed_bytes: int = 2 * 1024 * 1024 * 1024  # 2 GB
    max_single_file_bytes: int = 512 * 1024 * 1024  # 512 MB
    max_file_count: int = 500
    max_zip_ratio: float = 20.0

    # CORS origins for local Next.js dev server
    cors_origins: list[str] = Field(
        default_factory=lambda: ["http://localhost:3000", "http://127.0.0.1:3000"]
    )

    def kek_bytes(self) -> bytes:
        raw = base64.urlsafe_b64decode(self.vault_kek_b64.encode("ascii"))
        if len(raw) != 32:
            raise ValueError("vault_kek_b64 must decode to exactly 32 bytes for AES-256-GCM")
        return raw


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return Settings()
