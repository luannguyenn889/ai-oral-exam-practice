"""Chuyển đổi tài liệu Office (.docx, .pptx) sang PDF qua LibreOffice Headless để xem trước (có cache theo mtime/size)."""

from __future__ import annotations

import hashlib
import os
import shutil
import subprocess
import tempfile
import threading
from pathlib import Path
from typing import Optional

from app.config import settings
from app.services.rag.embeddings import normalize_course_id

OFFICE_PREVIEW_EXTENSIONS = frozenset({".docx", ".pptx"})

_conversion_locks_guard = threading.Lock()
_conversion_locks: dict[str, threading.Lock] = {}


class LibreOfficeUnavailableError(RuntimeError):
    """Ném ra khi máy chủ chưa cài LibreOffice (`soffice`)."""


def _get_lock_for_key(key: str) -> threading.Lock:
    with _conversion_locks_guard:
        lock = _conversion_locks.get(key)
        if lock is None:
            lock = threading.Lock()
            _conversion_locks[key] = lock
        return lock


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


def _preview_cache_dir(course_id: str) -> Path:
    norm_course = normalize_course_id(course_id)
    safe_course = (
        "".join(c for c in norm_course if c.isalnum() or c in ("-", "_")) or "default"
    )
    return settings.resolved_documents_dir.parent / "preview_cache" / safe_course


def _cache_file_prefix(source_path: Path) -> str:
    digest = hashlib.sha1(str(source_path.resolve()).encode("utf-8")).hexdigest()[:12]
    return f"{digest}_"


def invalidate_office_preview_cache(course_id: str, source_path: Optional[Path] = None) -> None:
    """Xóa PDF cache của 1 tệp (hoặc toàn bộ học phần) khi tài liệu bị xóa/cập nhật."""
    cache_dir = _preview_cache_dir(course_id)
    if not cache_dir.is_dir():
        return
    if source_path is None:
        shutil.rmtree(cache_dir, ignore_errors=True)
        return
    prefix = _cache_file_prefix(source_path)
    for item in cache_dir.glob(f"{prefix}*.pdf"):
        try:
            item.unlink()
        except OSError:
            pass


def get_or_convert_office_pdf(course_id: str, source_path: Path) -> Path:
    """Trả về đường dẫn file PDF cache (hoặc gọi LibreOffice chuyển đổi rồi lưu cache)."""
    ext = source_path.suffix.lower()
    if not is_office_preview_supported(ext):
        raise ValueError(f"Định dạng {ext} không cần chuyển đổi LibreOffice.")

    soffice = find_libreoffice_cmd()
    if not soffice:
        raise LibreOfficeUnavailableError(
            "Máy chủ chưa cài LibreOffice (`soffice`) để xem trước PDF cho file Office."
        )

    stat = source_path.stat()
    cache_dir = _preview_cache_dir(course_id)
    prefix = _cache_file_prefix(source_path)
    target_pdf = cache_dir / f"{prefix}{int(stat.st_size)}_{int(stat.st_mtime_ns)}.pdf"
    if target_pdf.is_file() and target_pdf.stat().st_size > 0:
        return target_pdf

    lock = _get_lock_for_key(str(target_pdf))
    with lock:
        if target_pdf.is_file() and target_pdf.stat().st_size > 0:
            return target_pdf

        cache_dir.mkdir(parents=True, exist_ok=True)
        for stale in cache_dir.glob(f"{prefix}*.pdf"):
            if stale != target_pdf:
                try:
                    stale.unlink()
                except OSError:
                    pass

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

    return target_pdf
