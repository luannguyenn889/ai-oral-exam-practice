"""Chuyển đổi tài liệu Office (.docx, .pptx) sang PDF qua LibreOffice Headless (cache SHA-256 + giới hạn đồng thời)."""

from __future__ import annotations

import hashlib
import os
import re
import shutil
import subprocess
import tempfile
import threading
import weakref
from pathlib import Path
from typing import Optional

from app.config import settings
from app.services.rag.embeddings import normalize_course_id

OFFICE_PREVIEW_EXTENSIONS = frozenset({".docx", ".pptx"})
_SHA256_RE = re.compile(r"^[0-9a-f]{64}$")

_conversion_locks_guard = threading.Lock()
_conversion_locks: weakref.WeakValueDictionary[str, threading.Lock] = weakref.WeakValueDictionary()

_semaphore_guard = threading.Lock()
_process_semaphore_limit: int = 0
_process_semaphore: Optional[threading.Semaphore] = None


class LibreOfficeUnavailableError(RuntimeError):
    """Ném ra khi máy chủ chưa cài LibreOffice (`soffice`)."""


class LibreOfficeBusyError(RuntimeError):
    """Ném ra khi hàng đợi chuyển đổi LibreOffice đang bận vượt quá thời gian chờ."""


def _get_lock_for_key(key: str) -> threading.Lock:
    with _conversion_locks_guard:
        lock = _conversion_locks.get(key)
        if lock is None:
            lock = threading.Lock()
            _conversion_locks[key] = lock
        return lock


def _get_process_semaphore() -> threading.Semaphore:
    global _process_semaphore, _process_semaphore_limit
    desired = max(1, int(getattr(settings, "office_preview_max_concurrency", 1) or 1))
    with _semaphore_guard:
        if _process_semaphore is None or _process_semaphore_limit != desired:
            _process_semaphore = threading.Semaphore(desired)
            _process_semaphore_limit = desired
        return _process_semaphore


def find_libreoffice_cmd() -> Optional[str]:
    """Tìm đường dẫn thực thi LibreOffice (`soffice`) trên Windows, Linux hoặc macOS."""
    env_cmd = (os.environ.get("LIBREOFFICE_CMD") or "").strip()
    if env_cmd and Path(env_cmd).is_file():
        return env_cmd

    for cmd in ("soffice", "libreoffice"):
        found = shutil.which(cmd)
        if found:
            return found

    candidates = (
        r"C:\Program Files\LibreOffice\program\soffice.exe",
        r"C:\Program Files (x86)\LibreOffice\program\soffice.exe",
        "/usr/bin/soffice",
        "/usr/bin/libreoffice",
        "/Applications/LibreOffice.app/Contents/MacOS/soffice",
    )
    for candidate in candidates:
        if Path(candidate).is_file():
            return candidate
    return None


def is_office_preview_supported(ext: str) -> bool:
    return (ext or "").strip().lower() in OFFICE_PREVIEW_EXTENSIONS


def _preview_cache_root() -> Path:
    return settings.resolved_office_preview_cache_dir


def _preview_cache_dir(course_id: str) -> Path:
    norm_course = normalize_course_id(course_id)
    safe_course = (
        "".join(c for c in norm_course if c.isalnum() or c in ("-", "_")) or "default"
    )
    return _preview_cache_root() / safe_course


def _compute_file_sha256(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def _resolve_valid_sha256(content_sha256: Optional[str], source_path: Optional[Path] = None) -> str:
    candidate = (content_sha256 or "").strip().lower()
    if _SHA256_RE.fullmatch(candidate):
        return candidate
    if source_path is not None and source_path.is_file():
        return _compute_file_sha256(source_path)
    raise ValueError("Thiếu mã SHA-256 hợp lệ cho bộ đệm PDF Office.")


def _touch_cache_file(path: Path) -> None:
    try:
        os.utime(path, None)
    except OSError:
        pass


def get_cached_office_pdf(course_id: str, content_sha256: Optional[str]) -> Optional[Path]:
    """Kiểm tra nhanh O(1) xem bản PDF chuyển đổi đã tồn tại trên đĩa hay chưa (không gọi LibreOffice)."""
    digest = (content_sha256 or "").strip().lower()
    if not _SHA256_RE.fullmatch(digest):
        return None
    target_pdf = _preview_cache_dir(course_id) / f"{digest}.pdf"
    try:
        if target_pdf.is_file() and target_pdf.stat().st_size > 0:
            _touch_cache_file(target_pdf)
            return target_pdf
    except OSError:
        pass
    return None


def enforce_office_preview_cache_limit() -> int:
    """Giới hạn tổng dung lượng đĩa của thư mục preview_cache theo chính sách LRU (mtime cũ nhất xóa trước)."""
    max_mb = max(16, int(getattr(settings, "office_preview_cache_max_mb", 512) or 512))
    max_bytes = max_mb * 1024 * 1024
    root = _preview_cache_root()
    if not root.is_dir():
        return 0

    entries: list[tuple[float, int, Path]] = []
    total_bytes = 0
    for pdf_file in root.rglob("*.pdf"):
        if pdf_file.name.startswith(".tmp_"):
            continue
        try:
            st = pdf_file.stat()
            total_bytes += st.st_size
            entries.append((st.st_mtime, st.st_size, pdf_file))
        except OSError:
            continue

    if total_bytes <= max_bytes:
        return 0

    entries.sort(key=lambda item: item[0])
    removed = 0
    for _, size, pdf_file in entries:
        if total_bytes <= max_bytes:
            break
        try:
            pdf_file.unlink(missing_ok=True)
            total_bytes -= size
            removed += 1
        except OSError:
            continue
    return removed


def invalidate_office_preview_cache(
    course_id: str,
    source_path: Optional[Path] = None,
    content_sha256: Optional[str] = None,
) -> None:
    """Xóa PDF cache của 1 tệp (theo SHA-256 hoặc path) hoặc toàn bộ học phần."""
    cache_dir = _preview_cache_dir(course_id)
    if not cache_dir.is_dir():
        return
    if source_path is None and not content_sha256:
        shutil.rmtree(cache_dir, ignore_errors=True)
        return
    digest = (content_sha256 or "").strip().lower()
    if _SHA256_RE.fullmatch(digest):
        try:
            (cache_dir / f"{digest}.pdf").unlink(missing_ok=True)
        except OSError:
            pass
    if source_path is not None:
        legacy_prefix = hashlib.sha1(str(source_path.resolve()).encode("utf-8")).hexdigest()[:12] + "_"
        for item in cache_dir.glob(f"{legacy_prefix}*.pdf"):
            try:
                item.unlink(missing_ok=True)
            except OSError:
                pass


def prune_unused_office_preview_caches(course_id: str, active_hashes: set[str]) -> int:
    """Dọn các file PDF cache không còn thuộc tập SHA-256 hiện hành của học phần."""
    cache_dir = _preview_cache_dir(course_id)
    if not cache_dir.is_dir():
        return 0
    removed = 0
    for pdf_file in cache_dir.glob("*.pdf"):
        stem = pdf_file.stem.lower()
        if _SHA256_RE.fullmatch(stem) and stem not in active_hashes:
            try:
                pdf_file.unlink(missing_ok=True)
                removed += 1
            except OSError:
                pass
    return removed


def rename_office_preview_cache(old_code: str, new_code: str) -> None:
    old_dir = _preview_cache_dir(old_code)
    new_dir = _preview_cache_dir(new_code)
    if old_dir == new_dir or not old_dir.is_dir():
        return
    new_dir.mkdir(parents=True, exist_ok=True)
    for item in old_dir.glob("*.pdf"):
        dest = new_dir / item.name
        if not dest.exists():
            try:
                item.rename(dest)
            except OSError:
                pass
    shutil.rmtree(old_dir, ignore_errors=True)


def get_or_convert_office_pdf(
    course_id: str,
    source_path: Path,
    content_sha256: Optional[str] = None,
) -> Path:
    """Trả về đường dẫn file PDF cache (hoặc gọi LibreOffice theo Semaphore toàn cục rồi lưu cache SHA-256)."""
    ext = source_path.suffix.lower()
    if not is_office_preview_supported(ext):
        raise ValueError(f"Định dạng {ext} không cần chuyển đổi LibreOffice.")

    digest = _resolve_valid_sha256(content_sha256, source_path)
    cached = get_cached_office_pdf(course_id, digest)
    if cached is not None:
        return cached

    soffice = find_libreoffice_cmd()
    if not soffice:
        raise LibreOfficeUnavailableError(
            "Máy chủ chưa cài LibreOffice (`soffice`) để xem trước PDF cho file Office."
        )

    cache_dir = _preview_cache_dir(course_id)
    target_pdf = cache_dir / f"{digest}.pdf"

    file_lock = _get_lock_for_key(str(target_pdf))
    with file_lock:
        cached = get_cached_office_pdf(course_id, digest)
        if cached is not None:
            return cached

        semaphore = _get_process_semaphore()
        queue_timeout = max(0.5, float(getattr(settings, "office_preview_queue_timeout_seconds", 20.0) or 20.0))
        acquired = semaphore.acquire(timeout=queue_timeout)
        if not acquired:
            raise LibreOfficeBusyError(
                "Máy chủ đang chuyển đổi một tài liệu khác sang PDF. Vui lòng thử lại sau vài giây."
            )

        try:
            # Double-check sau khi nhận slot semaphore
            cached = get_cached_office_pdf(course_id, digest)
            if cached is not None:
                return cached

            cache_dir.mkdir(parents=True, exist_ok=True)
            with tempfile.TemporaryDirectory(prefix="lo_preview_") as tmp_dir:
                tmp_path = Path(tmp_dir)
                profile_dir = tmp_path / "profile"
                out_dir = tmp_path / "out"
                profile_dir.mkdir(parents=True, exist_ok=True)
                out_dir.mkdir(parents=True, exist_ok=True)

                cmd = [
                    soffice,
                    f"-env:UserInstallation={profile_dir.resolve().as_uri()}",
                    "--headless",
                    "--norestore",
                    "--nolockcheck",
                    "--nodefault",
                    "--nofirststartwizard",
                    "--convert-to",
                    "pdf",
                    "--outdir",
                    str(out_dir),
                    str(source_path.resolve()),
                ]
                proc = subprocess.run(
                    cmd,
                    capture_output=True,
                    text=True,
                    encoding="utf-8",
                    errors="replace",
                    timeout=90,
                )
                if proc.returncode != 0:
                    err_msg = (proc.stderr or proc.stdout or "").strip() or f"exit code {proc.returncode}"
                    raise RuntimeError(f"LibreOffice chuyển đổi PDF thất bại: {err_msg}")

                generated = out_dir / f"{source_path.stem}.pdf"
                if not generated.is_file():
                    pdf_candidates = list(out_dir.glob("*.pdf"))
                    if not pdf_candidates:
                        raise RuntimeError("LibreOffice không tạo ra tệp PDF đầu ra.")
                    generated = pdf_candidates[0]

                tmp_dest = cache_dir / f".tmp_{os.getpid()}_{threading.get_ident()}_{target_pdf.name}"
                shutil.copy2(generated, tmp_dest)
                os.replace(tmp_dest, target_pdf)
        finally:
            semaphore.release()

    enforce_office_preview_cache_limit()
    return target_pdf
