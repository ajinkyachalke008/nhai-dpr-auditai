"""Runtime guard blocking any external AI API configuration or egress."""

from __future__ import annotations

import os
from typing import Optional
from urllib.parse import urlparse

from ..config import Settings, get_settings

_FORBIDDEN_ENV_KEYS = (
    "OPENAI_API_KEY",
    "ANTHROPIC_API_KEY",
    "GEMINI_API_KEY",
    "GOOGLE_API_KEY",
    "AZURE_OPENAI_API_KEY",
    "COHERE_API_KEY",
    "MISTRAL_API_KEY",
)


class ExternalAIEgressError(RuntimeError):
    """Raised when configuration attempts to route NHAI DPR data to an external AI service."""


def assert_no_external_ai_egress(
    settings: Optional[Settings] = None,
    candidate_url: Optional[str] = None,
) -> None:
    cfg = settings or get_settings()
    if not cfg.no_external_ai:
        raise ExternalAIEgressError("DPR_AUDITAI_NO_EXTERNAL_AI must remain True for NHAI deployments")

    for key in _FORBIDDEN_ENV_KEYS:
        if os.environ.get(key, "").strip():
            # Only block when local narration or AI client usage is requested, or raise explicitly
            if cfg.enable_local_narration or candidate_url is not None:
                raise ExternalAIEgressError(f"Forbidden external AI credential '{key}' present under NO_EXTERNAL_AI")

    url_to_check = candidate_url or (cfg.ollama_base_url if cfg.enable_local_narration else None)
    if url_to_check:
        parsed = urlparse(url_to_check)
        host = (parsed.hostname or "").lower()
        if host not in ("127.0.0.1", "localhost", "::1", "ollama", "vllm"):
            raise ExternalAIEgressError(f"Non-local inference host '{host}' blocked under NO_EXTERNAL_AI")
