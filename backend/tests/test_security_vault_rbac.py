"""Tests for Argon2id/JWT auth, 4-role RBAC, AES-256-GCM DEK vault, and NO_EXTERNAL_AI guard."""

from __future__ import annotations

import uuid

import pytest
from fastapi import HTTPException

from dpr_auditai.config import Settings
from dpr_auditai.security.auth import (
    create_access_token,
    create_refresh_token,
    decode_token,
    hash_password,
    verify_password,
)
from dpr_auditai.security.egress_guard import ExternalAIEgressError, assert_no_external_ai_egress
from dpr_auditai.security.rbac import require_role
from dpr_auditai.security.vault import VaultService


def test_argon2id_and_jwt_roundtrip() -> None:
    h = hash_password("SecureNHAI#2026")
    assert verify_password("SecureNHAI#2026", h) is True
    assert verify_password("wrong-pass", h) is False

    uid = uuid.uuid4()
    tok = create_access_token(uid, "ro@nhai.gov.in", "RO", "reviewing_officer")
    claims = decode_token(tok, expected_type="access")
    assert claims["sub"] == str(uid)
    assert claims["role"] == "reviewing_officer"

    rtok = create_refresh_token(uid)
    rclaims = decode_token(rtok, expected_type="refresh")
    assert rclaims["sub"] == str(uid)


def test_rbac_role_boundaries() -> None:
    with pytest.raises(HTTPException) as exc:
        require_role("reviewer", ("reviewing_officer", "admin"))
    assert exc.value.status_code == 403
    require_role("reviewing_officer", ("reviewing_officer", "admin"))
    require_role("admin", ("reviewing_officer", "admin"))


def test_vault_encrypt_range_stream_and_crypto_shred(tmp_path) -> None:
    vault = VaultService(vault_root=tmp_path)
    pid = uuid.uuid4()
    did = uuid.uuid4()
    wrapped_dek = vault.generate_wrapped_dek(pid)

    payload = (b"%PDF-1.7 NH-753B SAMPLE " * 120_000)  # >2.5 MB spanning multiple 1 MiB chunks
    uri = vault.encrypt_blob(pid, wrapped_dek, did, payload)
    raw_on_disk = (tmp_path / uri).read_bytes()
    assert b"%PDF-1.7" not in raw_on_disk

    assert vault.plaintext_size(uri) == len(payload)
    # Cross-chunk HTTP 206 byte-range read
    start, end = 1_048_500, 1_048_700
    assert vault.stream_range(pid, wrapped_dek, uri, start, end) == payload[start : end + 1]
    assert vault.decrypt_all(pid, wrapped_dek, uri) == payload

    vault.crypto_shred(pid)
    assert not (tmp_path / uri).exists()


def test_egress_guard_blocks_external_ai(monkeypatch) -> None:
    cfg = Settings(no_external_ai=False)
    with pytest.raises(ExternalAIEgressError):
        assert_no_external_ai_egress(cfg)

    cfg_local = Settings(no_external_ai=True, enable_local_narration=True)
    with pytest.raises(ExternalAIEgressError):
        assert_no_external_ai_egress(cfg_local, candidate_url="https://api.openai.com/v1")

    monkeypatch.setenv("OPENAI_API_KEY", "sk-test-secret")
    with pytest.raises(ExternalAIEgressError):
        assert_no_external_ai_egress(cfg_local)
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    assert_no_external_ai_egress(cfg_local)
