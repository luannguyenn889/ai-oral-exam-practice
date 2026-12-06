"""Package lưu trữ tài liệu giáo trình RAG (Cloudflare R2 + Local fallback)."""

from app.services.rag.storage.base import (
    ALLOWED_DOCUMENT_EXTENSIONS,
    DOCUMENT_MEDIA_TYPES,
    DocumentStorage,
    StoredDocument,
    compute_sha256_bytes,
    compute_sha256_file,
    is_supported_document,
    normalize_relative_path,
    sanitize_course_key,
    trim_slashes,
)
from app.services.rag.storage.local_storage import LocalDocumentStorage
from app.services.rag.storage.r2_storage import R2DocumentStorage

__all__ = [
    "ALLOWED_DOCUMENT_EXTENSIONS",
    "DOCUMENT_MEDIA_TYPES",
    "DocumentStorage",
    "LocalDocumentStorage",
    "R2DocumentStorage",
    "StoredDocument",
    "compute_sha256_bytes",
    "compute_sha256_file",
    "is_supported_document",
    "normalize_relative_path",
    "sanitize_course_key",
    "trim_slashes",
]
