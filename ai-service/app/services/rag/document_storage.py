"""Facade & factory quản lý instance DocumentStorage hiện hành (Cloudflare R2 chính + Local fallback)."""

from __future__ import annotations

import threading
from typing import Any, Optional

from app.config import settings
from app.services.rag.storage import (
    ALLOWED_DOCUMENT_EXTENSIONS,
    DOCUMENT_MEDIA_TYPES,
    DocumentStorage,
    LocalDocumentStorage,
    R2DocumentStorage,
    StoredDocument,
    normalize_relative_path,
    sanitize_course_key,
)

_storage_lock = threading.Lock()
_storage_instance: Optional[DocumentStorage] = None
_storage_signature: Optional[tuple[Any, ...]] = None


def _current_storage_signature() -> tuple[Any, ...]:
    return (
        (settings.document_storage_mode or "auto").strip().lower(),
        (settings.r2_account_id or "").strip(),
        (settings.r2_access_key_id or "").strip(),
        (settings.r2_secret_access_key or "").strip(),
        (settings.r2_bucket or "").strip(),
        (settings.r2_documents_prefix or "").strip(),
        int(settings.r2_presign_minutes or 60),
        str(settings.resolved_documents_cache_dir),
    )


def _create_r2_storage() -> R2DocumentStorage:
    return R2DocumentStorage(
        account_id=settings.r2_account_id,
        access_key_id=settings.r2_access_key_id,
        secret_access_key=settings.r2_secret_access_key,
        bucket=settings.r2_bucket,
        documents_prefix=settings.r2_documents_prefix,
        presign_minutes=settings.r2_presign_minutes,
        cache_root=settings.resolved_documents_cache_dir,
    )


def get_document_storage() -> DocumentStorage:
    """Trả về instance DocumentStorage hiện hành (tự khởi tạo lại nếu cấu hình thay đổi)."""
    global _storage_instance, _storage_signature
    sig = _current_storage_signature()
    with _storage_lock:
        if _storage_instance is not None and _storage_signature == sig:
            return _storage_instance

        mode = sig[0]
        if mode == "local":
            _storage_instance = LocalDocumentStorage()
        elif mode == "r2":
            if not settings.is_r2_configured:
                raise RuntimeError(
                    "DOCUMENT_STORAGE_MODE=r2 nhưng thiếu cấu hình R2_ACCOUNT_ID, "
                    "R2_ACCESS_KEY_ID, R2_SECRET_ACCESS_KEY hoặc R2_BUCKET."
                )
            _storage_instance = _create_r2_storage()
        else:
            _storage_instance = _create_r2_storage() if settings.is_r2_configured else LocalDocumentStorage()

        _storage_signature = sig
        return _storage_instance


def reset_document_storage(override: Optional[DocumentStorage] = None) -> None:
    """Đặt lại hoặc tiêm instance DocumentStorage (phục vụ unit test)."""
    global _storage_instance, _storage_signature
    with _storage_lock:
        _storage_instance = override
        _storage_signature = _current_storage_signature() if override is not None else None


__all__ = [
    "ALLOWED_DOCUMENT_EXTENSIONS",
    "DOCUMENT_MEDIA_TYPES",
    "DocumentStorage",
    "LocalDocumentStorage",
    "R2DocumentStorage",
    "StoredDocument",
    "get_document_storage",
    "normalize_relative_path",
    "reset_document_storage",
    "sanitize_course_key",
]
