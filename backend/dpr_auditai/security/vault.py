"""Per-project AES-256-GCM DEK/KEK encrypted artifact vault with byte-range streaming."""

from __future__ import annotations

import os
import shutil
import uuid
from pathlib import Path
from typing import Optional

from cryptography.hazmat.primitives.ciphers.aead import AESGCM

from ..config import get_settings


class VaultService:
    """Encrypts, stores, range-reads, and crypto-shreds DPR documents per project."""

    CHUNK_SIZE = 1024 * 1024  # 1 MiB plaintext chunk size for bounded range reads

    def __init__(self, vault_root: Optional[Path] = None, kek: Optional[bytes] = None):
        cfg = get_settings()
        self.vault_root = Path(vault_root or cfg.vault_root)
        self._kek = kek if kek is not None else cfg.kek_bytes()
        if len(self._kek) != 32:
            raise ValueError("KEK must be 32 bytes for AES-256-GCM")

    def generate_wrapped_dek(self, project_id: uuid.UUID) -> bytes:
        """Generate a fresh 256-bit DEK and wrap it with the local KEK (nonce || ciphertext)."""
        dek = AESGCM.generate_key(bit_length=256)
        nonce = os.urandom(12)
        aes = AESGCM(self._kek)
        ct = aes.encrypt(nonce, dek, str(project_id).encode("utf-8"))
        return nonce + ct

    def unwrap_dek(self, project_id: uuid.UUID, wrapped_dek: bytes) -> bytes:
        if not wrapped_dek or len(wrapped_dek) < 28:
            raise ValueError("Invalid or shredded DEK")
        nonce, ct = wrapped_dek[:12], wrapped_dek[12:]
        aes = AESGCM(self._kek)
        return aes.decrypt(nonce, ct, str(project_id).encode("utf-8"))

    def _blob_path(self, uri: str) -> Path:
        base = self.vault_root.resolve()
        candidate = (base / uri).resolve()
        if os.path.commonpath([str(base), str(candidate)]) != str(base):
            raise ValueError("Vault path traversal blocked")
        return candidate

    def encrypt_blob(
        self,
        project_id: uuid.UUID,
        wrapped_dek: bytes,
        document_id: uuid.UUID,
        plaintext: bytes,
    ) -> str:
        """Encrypt document bytes into chunked AES-256-GCM framing and return relative URI."""
        dek = self.unwrap_dek(project_id, wrapped_dek)
        aes = AESGCM(dek)
        rel_uri = f"{project_id}/{document_id}.enc"
        out_path = self._blob_path(rel_uri)
        out_path.parent.mkdir(parents=True, exist_ok=True)

        # Format: magic(4) | chunk_size(4) | total_plain_len(8) | [nonce(12) | ct_len(4) | ct]...
        with open(out_path, "wb") as fh:
            fh.write(b"DPV1")
            fh.write(self.CHUNK_SIZE.to_bytes(4, "big"))
            fh.write(len(plaintext).to_bytes(8, "big"))
            if not plaintext:
                nonce = os.urandom(12)
                ct = aes.encrypt(nonce, b"", f"{project_id}:{document_id}:0".encode("utf-8"))
                fh.write(nonce)
                fh.write(len(ct).to_bytes(4, "big"))
                fh.write(ct)
            else:
                for idx, start in enumerate(range(0, len(plaintext), self.CHUNK_SIZE)):
                    chunk = plaintext[start : start + self.CHUNK_SIZE]
                    nonce = os.urandom(12)
                    ct = aes.encrypt(nonce, chunk, f"{project_id}:{document_id}:{idx}".encode("utf-8"))
                    fh.write(nonce)
                    fh.write(len(ct).to_bytes(4, "big"))
                    fh.write(ct)
        return rel_uri

    def decrypt_all(self, project_id: uuid.UUID, wrapped_dek: bytes, uri: str) -> bytes:
        total_len = self.plaintext_size(uri)
        if total_len == 0:
            return b""
        return self.stream_range(project_id, wrapped_dek, uri, 0, total_len - 1)

    def plaintext_size(self, uri: str) -> int:
        path = self._blob_path(uri)
        with open(path, "rb") as fh:
            header = fh.read(16)
            if len(header) != 16 or header[:4] != b"DPV1":
                raise ValueError("Corrupt encrypted vault header")
            return int.from_bytes(header[8:16], "big")

    def stream_range(
        self,
        project_id: uuid.UUID,
        wrapped_dek: bytes,
        uri: str,
        start: int,
        end: int,
    ) -> bytes:
        """Decrypt only the chunks overlapping [start, end] inclusive (for HTTP 206 streaming)."""
        dek = self.unwrap_dek(project_id, wrapped_dek)
        aes = AESGCM(dek)
        doc_id_str = Path(uri).stem
        path = self._blob_path(uri)
        with open(path, "rb") as fh:
            header = fh.read(16)
            if len(header) != 16 or header[:4] != b"DPV1":
                raise ValueError("Corrupt encrypted vault header")
            chunk_size = int.from_bytes(header[4:8], "big")
            total_len = int.from_bytes(header[8:16], "big")
            if total_len == 0:
                return b""
            if start < 0 or end >= total_len or start > end:
                raise ValueError(f"Invalid byte range {start}-{end} for size {total_len}")

            first_chunk = start // chunk_size
            last_chunk = end // chunk_size
            parts: list[bytes] = []
            idx = 0
            while True:
                nonce = fh.read(12)
                if not nonce:
                    break
                ct_len = int.from_bytes(fh.read(4), "big")
                if idx < first_chunk:
                    fh.seek(ct_len, os.SEEK_CUR)
                    idx += 1
                    continue
                if idx > last_chunk:
                    break
                ct = fh.read(ct_len)
                plain_chunk = aes.decrypt(nonce, ct, f"{project_id}:{doc_id_str}:{idx}".encode("utf-8"))
                c_start = idx * chunk_size
                s_off = max(0, start - c_start)
                e_off = min(len(plain_chunk), end - c_start + 1)
                parts.append(plain_chunk[s_off:e_off])
                idx += 1
            return b"".join(parts)

    def crypto_shred(self, project_id: uuid.UUID) -> None:
        """Delete encrypted project directory from disk (DEK is wiped in DB row)."""
        proj_dir = (self.vault_root.resolve() / str(project_id)).resolve()
        if os.path.commonpath([str(self.vault_root.resolve()), str(proj_dir)]) != str(self.vault_root.resolve()):
            raise ValueError("Unsafe vault directory")
        if proj_dir.exists():
            shutil.rmtree(proj_dir, ignore_errors=False)
