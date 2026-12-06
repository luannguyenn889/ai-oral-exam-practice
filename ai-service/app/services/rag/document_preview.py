"""Trích xuất nội dung xem trước văn bản cho tài liệu giáo trình kèm LRU cache theo ETag/kích thước."""

from __future__ import annotations

from collections import OrderedDict
from pathlib import Path
import threading
from typing import Optional

from app.services import rag_service
from app.services.rag.document_storage import ALLOWED_DOCUMENT_EXTENSIONS, StoredDocument
from app.services.rag.office_preview import find_libreoffice_cmd, is_office_preview_supported

_PREVIEW_CACHE_LOCK = threading.Lock()
_PREVIEW_CACHE: OrderedDict[
    tuple[str, str, str, int, Optional[int], int],
    tuple[str, Optional[int], Optional[int]],
] = OrderedDict()
_PREVIEW_CACHE_MAX = 32


def build_document_text_preview(
    course_id: str,
    target_path: Path,
    stored_doc: StoredDocument,
    around_page: Optional[int] = None,
    page_radius: int = 3,
) -> dict[str, object]:
    """Đọc nội dung văn bản của tài liệu (có LRU cache theo storage/etag/size/page window)."""
    safe_name = stored_doc.relative_path
    ext = target_path.suffix.lower()
    if ext not in ALLOWED_DOCUMENT_EXTENSIONS:
        raise ValueError(f"Định dạng {ext or 'không rõ'} chưa hỗ trợ đọc trực tiếp.")

    stat = target_path.stat()
    effective_around = around_page if ext == ".pdf" else None
    effective_radius = page_radius if effective_around is not None else 0
    cache_key = (
        stored_doc.storage_backend,
        stored_doc.object_key or str(target_path),
        stored_doc.etag or str(int(stat.st_mtime_ns)),
        int(stat.st_size),
        effective_around,
        effective_radius,
    )

    pdf_preview_available = (ext == ".pdf") or (
        is_office_preview_supported(ext) and find_libreoffice_cmd() is not None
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
            }

    win_start: Optional[int] = None
    win_end: Optional[int] = None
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
    }
