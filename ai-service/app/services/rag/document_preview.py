"""Trích xuất nội dung xem trước văn bản cho tài liệu giáo trình kèm RAM LRU + Disk gzip cache (tái sử dụng từ RAG ingest)."""

from __future__ import annotations

from collections import OrderedDict
import gzip
import hashlib
import os
from pathlib import Path
import re
import shutil
import tempfile
import threading
from typing import Optional

from app.config import settings
from app.services import rag_service
from app.services.rag.document_storage import ALLOWED_DOCUMENT_EXTENSIONS, StoredDocument
from app.services.rag.embeddings import normalize_course_id
from app.services.rag.office_preview import (
    find_libreoffice_cmd,
    get_cached_office_pdf,
    is_office_preview_supported,
)

_SHA256_RE = re.compile(r"^[0-9a-f]{64}$")

_PREVIEW_CACHE_LOCK = threading.Lock()
_PREVIEW_CACHE: OrderedDict[
    tuple[str, str, str, int, Optional[int], int],
    tuple[str, Optional[int], Optional[int]],
] = OrderedDict()
_PREVIEW_CACHE_MAX = 32


def _text_cache_course_dir(course_id: str) -> Path:
    norm_course = normalize_course_id(course_id)
    safe_course = (
        "".join(c for c in norm_course if c.isalnum() or c in ("-", "_")) or "default"
    )
    return settings.resolved_text_preview_cache_dir / safe_course


def _text_cache_file(course_id: str, content_sha256: str) -> Optional[Path]:
    digest = (content_sha256 or "").strip().lower()
    if not _SHA256_RE.fullmatch(digest):
        return None
    return _text_cache_course_dir(course_id) / f"{digest}.txt.gz"


def load_extracted_text_cache(course_id: str, content_sha256: Optional[str]) -> Optional[str]:
    """Đọc văn bản đã trích xuất (được lưu từ bước RAG ingest hoặc lần preview trước)."""
    if not content_sha256:
        return None
    cache_file = _text_cache_file(course_id, content_sha256)
    if cache_file is None or not cache_file.is_file():
        return None
    try:
        return gzip.decompress(cache_file.read_bytes()).decode("utf-8")
    except (OSError, EOFError, UnicodeDecodeError):
        return None


def save_extracted_text_cache(course_id: str, content_sha256: Optional[str], text: str) -> None:
    """Lưu nén văn bản đã trích xuất lên đĩa (ghi atomic) để Preview tái sử dụng ngay mà không phải parse lại."""
    if not content_sha256 or not text:
        return
    cache_file = _text_cache_file(course_id, content_sha256)
    if cache_file is None:
        return
    cache_file.parent.mkdir(parents=True, exist_ok=True)
    compressed = gzip.compress(text.encode("utf-8"), compresslevel=4)
    tmp_path: Optional[Path] = None
    try:
        with tempfile.NamedTemporaryFile(dir=cache_file.parent, suffix=".tmp", delete=False) as handle:
            tmp_path = Path(handle.name)
            handle.write(compressed)
        os.replace(tmp_path, cache_file)
    finally:
        if tmp_path is not None:
            tmp_path.unlink(missing_ok=True)


def invalidate_text_preview_cache(course_id: str, content_sha256: Optional[str] = None) -> None:
    """Xóa cache văn bản trên đĩa và RAM của 1 tài liệu hoặc cả học phần."""
    norm_course = normalize_course_id(course_id)
    with _PREVIEW_CACHE_LOCK:
        _PREVIEW_CACHE.clear()
    course_dir = _text_cache_course_dir(norm_course)
    if not course_dir.is_dir():
        return
    if not content_sha256:
        shutil.rmtree(course_dir, ignore_errors=True)
        return
    cache_file = _text_cache_file(norm_course, content_sha256)
    if cache_file is not None:
        try:
            cache_file.unlink(missing_ok=True)
        except OSError:
            pass


def prune_unused_text_preview_caches(course_id: str, active_hashes: set[str]) -> int:
    course_dir = _text_cache_course_dir(course_id)
    if not course_dir.is_dir():
        return 0
    removed = 0
    for item in course_dir.glob("*.txt.gz"):
        digest = item.name[:-7].lower()
        if _SHA256_RE.fullmatch(digest) and digest not in active_hashes:
            try:
                item.unlink(missing_ok=True)
                removed += 1
            except OSError:
                pass
    return removed


def rename_text_preview_cache(old_code: str, new_code: str) -> None:
    old_dir = _text_cache_course_dir(old_code)
    new_dir = _text_cache_course_dir(new_code)
    if old_dir == new_dir or not old_dir.is_dir():
        return
    new_dir.mkdir(parents=True, exist_ok=True)
    for item in old_dir.glob("*.txt.gz"):
        dest = new_dir / item.name
        if not dest.exists():
            try:
                item.rename(dest)
            except OSError:
                pass
    shutil.rmtree(old_dir, ignore_errors=True)


def _compute_local_sha256(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def build_document_text_preview(
    course_id: str,
    target_path: Path,
    stored_doc: StoredDocument,
    around_page: Optional[int] = None,
    page_radius: int = 3,
    content_sha256: Optional[str] = None,
) -> dict[str, object]:
    """Đọc nội dung văn bản của tài liệu (RAM LRU → Disk gzip cache từ ingest → Trích xuất trực tiếp)."""
    safe_name = stored_doc.relative_path
    ext = target_path.suffix.lower()
    if ext not in ALLOWED_DOCUMENT_EXTENSIONS:
        raise ValueError(f"Định dạng {ext or 'không rõ'} chưa hỗ trợ đọc trực tiếp.")

    stat = target_path.stat()
    digest = (content_sha256 or "").strip().lower()
    if not _SHA256_RE.fullmatch(digest):
        digest = _compute_local_sha256(target_path)

    effective_around = around_page if ext == ".pdf" else None
    effective_radius = page_radius if effective_around is not None else 0
    cache_key = (
        stored_doc.storage_backend,
        stored_doc.object_key or str(target_path),
        digest,
        int(stat.st_size),
        effective_around,
        effective_radius,
    )

    is_office = is_office_preview_supported(ext)
    pdf_preview_available = (ext == ".pdf") or (is_office and find_libreoffice_cmd() is not None)
    pdf_preview_cached = (ext == ".pdf") or (
        is_office and get_cached_office_pdf(course_id, digest) is not None
    )

    with _PREVIEW_CACHE_LOCK:
        cached = _PREVIEW_CACHE.get(cache_key)
        if cached is not None:
            _PREVIEW_CACHE.move_to_end(cache_key)
            content, win_start, win_end = cached
            return {
                "course_id": rag_service.normalize_course_id(course_id),
                "filename": safe_name,
                "size_bytes": stat.st_size,
                "total_chars": len(content),
                "content": content,
                "window_start_page": win_start,
                "window_end_page": win_end,
                "pdf_preview_available": pdf_preview_available,
                "pdf_preview_cached": pdf_preview_cached,
            }

    win_start: Optional[int] = None
    win_end: Optional[int] = None
    content: Optional[str] = None

    # Tái sử dụng văn bản đã trích xuất ở đĩa (từ quá trình RAG ingest hoặc lần mở trước)
    if effective_around is None:
        content = load_extracted_text_cache(course_id, digest)

    if content is None:
        if ext == ".docx":
            content = rag_service.extract_text_from_docx(str(target_path), raise_on_error=True)
        elif ext == ".pdf":
            if effective_around is not None:
                content, win_start, win_end = rag_service.extract_pdf_page_window(
                    str(target_path),
                    center_page=effective_around,
                    radius=effective_radius,
                )
            else:
                content = rag_service.extract_text_from_pdf(str(target_path))
        elif ext == ".pptx":
            content = rag_service.extract_text_from_pptx(str(target_path), raise_on_error=True)
        else:
            content = rag_service.extract_text_from_txt(str(target_path), raise_on_error=True)

        if effective_around is None and content:
            try:
                save_extracted_text_cache(course_id, digest, content)
            except OSError:
                pass

    with _PREVIEW_CACHE_LOCK:
        _PREVIEW_CACHE[cache_key] = (content, win_start, win_end)
        _PREVIEW_CACHE.move_to_end(cache_key)
        while len(_PREVIEW_CACHE) > _PREVIEW_CACHE_MAX:
            _PREVIEW_CACHE.popitem(last=False)

    return {
        "course_id": rag_service.normalize_course_id(course_id),
        "filename": safe_name,
        "size_bytes": stat.st_size,
        "total_chars": len(content),
        "content": content,
        "window_start_page": win_start,
        "window_end_page": win_end,
        "pdf_preview_available": pdf_preview_available,
        "pdf_preview_cached": pdf_preview_cached,
    }
