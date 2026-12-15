"""Versioned, per-page OCR layouts shared by indexing and preview."""
import gzip
import json
import os
import re
import shutil
import tempfile
import threading
import weakref
import zlib
from pathlib import Path

from app.config import settings
from app.schemas.rag_schema import OcrPageLayoutResponse
from app.services.rag.storage.base import sanitize_course_key

OCR_LAYOUT_VERSION = 1
_ocr_cpu_semaphore = threading.Semaphore(max(1, settings.ocr_max_concurrency))
_guard = threading.Lock()
_inflight_locks = weakref.WeakValueDictionary()


def _course(course_id):
    return settings.resolved_ocr_layout_cache_dir / sanitize_course_key(course_id)


def _directory(course_id, digest):
    if not re.fullmatch("[0-9a-f]{64}", digest):
        raise ValueError("Invalid SHA-256")
    return _course(course_id) / digest


def load_ocr_page_layout(course_id, content_sha256, page):
    directory = _directory(course_id, content_sha256)
    try:
        manifest = json.loads((directory / "manifest.json").read_bytes())
        if manifest["version"] != OCR_LAYOUT_VERSION:
            return None
        payload = gzip.decompress((directory / f"page_{page:04d}.json.gz").read_bytes())
        data = json.loads(payload)
        if data["version"] == OCR_LAYOUT_VERSION and data["page"] == page:
            return OcrPageLayoutResponse.model_validate(data).model_dump()
    except (OSError, KeyError, TypeError, ValueError, EOFError, zlib.error):
        pass
    return None


def _write(path: Path, data: bytes):
    with tempfile.NamedTemporaryFile(dir=path.parent, suffix=".tmp", delete=False) as handle:
        tmp = Path(handle.name)
    try:
        tmp.write_bytes(data)
        os.replace(tmp, path)
    finally:
        tmp.unlink(missing_ok=True)


def save_ocr_page_layout(course_id, content_sha256, page, layout):
    directory = _directory(course_id, content_sha256)
    directory.mkdir(parents=True, exist_ok=True)
    data = OcrPageLayoutResponse.model_validate(dict(layout, version=OCR_LAYOUT_VERSION, page=page))
    _write(directory / f"page_{page:04d}.json.gz", gzip.compress(data.model_dump_json().encode()))
    _write(directory / "manifest.json", json.dumps({"version": OCR_LAYOUT_VERSION}).encode())


def get_or_compute_ocr_page_layout(course_id, digest, page, compute):
    key = (_directory(course_id, digest), page)
    with _guard:
        lock = _inflight_locks.setdefault(key, threading.Lock())
    with lock:
        cached = load_ocr_page_layout(course_id, digest, page)
        if cached is not None:
            return dict(cached, cached=True)
        layout = compute()
        save_ocr_page_layout(course_id, digest, page, layout)
        return dict(layout, cached=False, version=OCR_LAYOUT_VERSION)


def delete_document_ocr_cache(course_id, content_sha256):
    shutil.rmtree(_directory(course_id, content_sha256), ignore_errors=True)


def delete_course_ocr_cache(course_id):
    shutil.rmtree(_course(course_id), ignore_errors=True)


def rename_course_ocr_cache(old_code, new_code):
    old, new = _course(old_code), _course(new_code)
    if old != new and old.is_dir():
        new.mkdir(parents=True, exist_ok=True)
        for folder in old.iterdir():
            if not (new / folder.name).exists():
                folder.rename(new / folder.name)
        delete_course_ocr_cache(old_code)


def prune_unused_course_ocr_caches(course_id, active_hashes):
    removed = 0
    for folder in _course(course_id).glob("*"):
        if re.fullmatch("[0-9a-f]{64}", folder.name) and folder.name not in active_hashes:
            delete_document_ocr_cache(course_id, folder.name)
            removed += 1
    return removed
