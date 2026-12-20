"""Kiểm thử nâng cấp Document Preview: Semaphore LibreOffice, SHA-256 cache, Text cache, Range Request, Auth cache và Chunk offsets."""

from __future__ import annotations

import hashlib
import threading
import time
from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest
from fastapi.testclient import TestClient

from app.config import settings
from app.main import app
from app.routers import rag_access
from app.services.rag import chunking, document_preview, office_preview
from app.services.rag.document_storage import LocalDocumentStorage, reset_document_storage

_REAL_REQUIRE_AI_ACCESS = rag_access.require_ai_access
_REAL_REQUIRE_BEARER_HEADER = rag_access.require_bearer_header


def _configure_temp_dirs(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(settings, "documents_dir", str(tmp_path / "documents"))
    monkeypatch.setattr(settings, "office_preview_cache_dir", str(tmp_path / "preview_cache"))
    monkeypatch.setattr(settings, "text_preview_cache_dir", str(tmp_path / "text_preview_cache"))
    monkeypatch.setattr(settings, "document_storage_mode", "local")
    reset_document_storage(LocalDocumentStorage())
    document_preview.invalidate_text_preview_cache("CS101")


def test_office_preview_semaphore_limits_concurrency_and_caches_by_sha256(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
):
    _configure_temp_dirs(tmp_path, monkeypatch)
    monkeypatch.setattr(settings, "office_preview_max_concurrency", 1)
    monkeypatch.setattr(settings, "office_preview_queue_timeout_seconds", 5.0)
    monkeypatch.setattr(office_preview, "find_libreoffice_cmd", lambda: "/usr/bin/soffice")

    doc_a = tmp_path / "a.docx"
    doc_b = tmp_path / "b.docx"
    doc_a.write_bytes(b"docx-content-a")
    doc_b.write_bytes(b"docx-content-b")
    sha_a = hashlib.sha256(b"docx-content-a").hexdigest()
    sha_b = hashlib.sha256(b"docx-content-b").hexdigest()

    assert office_preview.get_cached_office_pdf("CS101", sha_a) is None

    active = 0
    peak_active = 0
    calls = 0
    counter_lock = threading.Lock()

    def fake_run(cmd, **kwargs):
        nonlocal active, peak_active, calls
        with counter_lock:
            active += 1
            calls += 1
            peak_active = max(peak_active, active)
        time.sleep(0.12)
        outdir = Path(cmd[cmd.index("--outdir") + 1])
        src = Path(cmd[-1])
        (outdir / f"{src.stem}.pdf").write_bytes(b"%PDF-1.4\n%fake\n")
        with counter_lock:
            active -= 1
        result = MagicMock()
        result.returncode = 0
        result.stdout = ""
        result.stderr = ""
        return result

    monkeypatch.setattr(office_preview.subprocess, "run", fake_run)

    outputs: list[Path] = []
    errors: list[Exception] = []

    def worker(src_path: Path, digest: str):
        try:
            outputs.append(office_preview.get_or_convert_office_pdf("CS101", src_path, content_sha256=digest))
        except Exception as exc:
            errors.append(exc)

    t1 = threading.Thread(target=worker, args=(doc_a, sha_a))
    t2 = threading.Thread(target=worker, args=(doc_b, sha_b))
    t1.start()
    t2.start()
    t1.join()
    t2.join()

    assert not errors
    assert len(outputs) == 2
    assert peak_active == 1
    assert calls == 2
    assert office_preview.get_cached_office_pdf("CS101", sha_a) is not None

    # Lần gọi lại dùng cache SHA-256, không chạy LibreOffice nữa
    cached_again = office_preview.get_or_convert_office_pdf("CS101", doc_a, content_sha256=sha_a)
    assert cached_again.is_file()
    assert calls == 2


def test_office_preview_busy_timeout_raises_busy_error(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
):
    _configure_temp_dirs(tmp_path, monkeypatch)
    monkeypatch.setattr(settings, "office_preview_max_concurrency", 1)
    monkeypatch.setattr(settings, "office_preview_queue_timeout_seconds", 0.5)
    monkeypatch.setattr(office_preview, "find_libreoffice_cmd", lambda: "/usr/bin/soffice")

    doc_a = tmp_path / "busy.docx"
    doc_a.write_bytes(b"busy-doc")
    sha_a = hashlib.sha256(b"busy-doc").hexdigest()

    sem = office_preview._get_process_semaphore()
    assert sem.acquire(blocking=False)
    try:
        with pytest.raises(office_preview.LibreOfficeBusyError):
            office_preview.get_or_convert_office_pdf("CS101", doc_a, content_sha256=sha_a)
    finally:
        sem.release()


def test_document_preview_reuses_persistent_text_cache_and_reports_pdf_cached(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
):
    _configure_temp_dirs(tmp_path, monkeypatch)
    monkeypatch.setattr(document_preview, "find_libreoffice_cmd", lambda: "/usr/bin/soffice")

    course_dir = settings.course_documents_dir("CS101")
    docx_file = course_dir / "BaiGiang.docx"
    docx_file.write_bytes(b"raw-docx-bytes")
    digest = hashlib.sha256(b"raw-docx-bytes").hexdigest()
    stored_doc = LocalDocumentStorage().stat_document("CS101", "BaiGiang.docx")
    assert stored_doc is not None

    # Giả lập ingest đã lưu text cache nén trên đĩa
    document_preview.save_extracted_text_cache("CS101", digest, "Noi dung giao trinh da trich xuat tu ingest.")

    with patch("app.services.rag_service.extract_text_from_docx") as mock_extract:
        res = document_preview.build_document_text_preview(
            course_id="CS101",
            target_path=docx_file,
            stored_doc=stored_doc,
            content_sha256=digest,
        )
        mock_extract.assert_not_called()

    assert res["content"] == "Noi dung giao trinh da trich xuat tu ingest."
    assert res["pdf_preview_available"] is True
    assert res["pdf_preview_cached"] is False

    # Khi tạo file PDF cache trên đĩa, pdf_preview_cached lập tức thành True
    pdf_cache_dir = settings.resolved_office_preview_cache_dir / "CS101"
    pdf_cache_dir.mkdir(parents=True, exist_ok=True)
    (pdf_cache_dir / f"{digest}.pdf").write_bytes(b"%PDF-1.4\n1 0 obj\n<<>>\nendobj\n")

    res_cached = document_preview.build_document_text_preview(
        course_id="CS101",
        target_path=docx_file,
        stored_doc=stored_doc,
        content_sha256=digest,
    )
    assert res_cached["pdf_preview_available"] is True
    assert res_cached["pdf_preview_cached"] is True


def test_chunk_text_attaches_char_offsets():
    raw_text = (
        "# Chuong 1: Co so du lieu quan he\n"
        "Mo hinh du lieu quan he bieu dien du lieu duoi dang cac bang hai chieu gom hang va cot. "
        "Moi bang co khoa chinh xac dinh duy nhat tung bo du lieu trong quan he.\n\n"
        "# Chuong 2: Chuan hoa du lieu\n"
        "Chuan hoa la qua trinh phan ra luoc do quan he nham giam thieu du thua du lieu va tranh cac di thuong cap nhat. "
        "Dang chuan 3NF yeu cau moi thuoc tinh khong khoa khong phu thuoc bac cau vao khoa chinh."
    )
    chunks = chunking.chunk_text(
        raw_text,
        source_name="CSDL.docx",
        course_id="CS101",
        strategy="recursive",
        embedding_provider="e5-small",
    )
    assert len(chunks) >= 2
    for ch in chunks:
        assert isinstance(ch.get("start_offset"), int)
        assert isinstance(ch.get("end_offset"), int)
        assert 0 <= ch["start_offset"] < ch["end_offset"] <= len(raw_text)
        extracted_slice = raw_text[ch["start_offset"] : ch["end_offset"]]
        body_first_words = chunking._strip_section_header(ch["text"]).split()[:4]
        assert " ".join(body_first_words) in extracted_slice


def test_http_range_head_and_busy_503(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    _configure_temp_dirs(tmp_path, monkeypatch)

    course_dir = settings.course_documents_dir("CS101")
    pdf_bytes = b"%PDF-1.4\n" + (b"0123456789ABCDEF" * 16)
    (course_dir / "sample.pdf").write_bytes(pdf_bytes)
    (course_dir / "busy.docx").write_bytes(b"fake-docx")

    client = TestClient(app)

    # 1. HEAD request hỗ trợ Range + ETag + Cache-Control private
    head_resp = client.head(
        "/ai/rag/documents/CS101/sample.pdf",
        headers={"Authorization": "Bearer good-token"},
    )
    assert head_resp.status_code == 200
    assert head_resp.headers.get("accept-ranges") == "bytes"
    assert head_resp.headers.get("etag")
    assert "private" in (head_resp.headers.get("cache-control") or "")

    # 2. Range GET trả 206 Partial Content
    range_resp = client.get(
        "/ai/rag/documents/CS101/sample.pdf",
        headers={"Authorization": "Bearer good-token", "Range": "bytes=0-31"},
    )
    assert range_resp.status_code == 206
    assert len(range_resp.content) == 32
    assert range_resp.content == pdf_bytes[:32]
    assert range_resp.headers.get("content-range") == f"bytes 0-31/{len(pdf_bytes)}"

    # 3. Preview PDF trả 503 + Retry-After khi LibreOffice bận
    with patch(
        "app.routers.rag_documents.get_or_convert_office_pdf",
        side_effect=office_preview.LibreOfficeBusyError("busy"),
    ):
        busy_resp = client.get(
            "/ai/rag/documents/CS101/busy.docx/preview-pdf",
            headers={"Authorization": "Bearer good-token"},
        )
    assert busy_resp.status_code == 503
    assert busy_resp.headers.get("retry-after") == "5"


def test_read_auth_cache_hits_for_read_and_skips_write_or_401(monkeypatch: pytest.MonkeyPatch):
    import asyncio
    from types import SimpleNamespace
    from fastapi import HTTPException

    monkeypatch.setattr(rag_access, "require_bearer_header", _REAL_REQUIRE_BEARER_HEADER)
    monkeypatch.setattr(rag_access, "require_ai_access", _REAL_REQUIRE_AI_ACCESS)
    rag_access.clear_ai_access_cache()
    monkeypatch.setattr(settings, "rag_auth_read_cache_ttl_seconds", 30)

    auth_calls = 0

    def fake_auth_get(url, params=None, headers=None, timeout=4, allow_redirects=False):
        nonlocal auth_calls
        auth_calls += 1
        resp = MagicMock()
        if headers.get("Authorization") == "Bearer bad-token":
            resp.status_code = 401
            return resp
        resp.status_code = 200
        resp.raise_for_status = lambda: None
        resp.json = lambda: {"role": "instructor", "userId": "u-1"}
        return resp

    monkeypatch.setattr(rag_access.requests, "get", fake_auth_get)

    def make_req(token: str, operation: str, course: str):
        return SimpleNamespace(
            headers={"Authorization": f"Bearer {token}"},
            state=SimpleNamespace(ai_operation=operation, ai_course=course, ai_user_id=""),
        )

    # Read 2 lần cùng token + course -> chỉ gọi Spring Boot 1 lần
    r1 = make_req("good-token", "read", "CS101")
    r2 = make_req("good-token", "read", "CS101")
    assert asyncio.run(_REAL_REQUIRE_AI_ACCESS(r1)) == "instructor"
    assert asyncio.run(_REAL_REQUIRE_AI_ACCESS(r2)) == "instructor"
    assert r2.state.ai_user_id == "u-1"
    assert auth_calls == 1

    # Write KHÔNG bao giờ dùng cache
    w1 = make_req("good-token", "write", "CS101")
    w2 = make_req("good-token", "write", "CS101")
    assert asyncio.run(_REAL_REQUIRE_AI_ACCESS(w1)) == "instructor"
    assert asyncio.run(_REAL_REQUIRE_AI_ACCESS(w2)) == "instructor"
    assert auth_calls == 3

    # 401 KHÔNG bao giờ được cache
    for _ in range(2):
        with pytest.raises(HTTPException) as exc_info:
            asyncio.run(_REAL_REQUIRE_AI_ACCESS(make_req("bad-token", "read", "CS101")))
        assert exc_info.value.status_code == 401
    assert auth_calls == 5

    rag_access.clear_ai_access_cache()


def test_locate_pdf_page_finds_exact_page_in_cached_docx_pdf(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
):
    import fitz

    _configure_temp_dirs(tmp_path, monkeypatch)
    course_dir = settings.course_documents_dir("CS101")
    docx_bytes = b"fake-large-docx-bytes"
    (course_dir / "Sommerville.docx").write_bytes(docx_bytes)
    digest = hashlib.sha256(docx_bytes).hexdigest()

    # Tạo bản PDF cache 6 trang trong preview_cache cho DOCX
    pdf_cache_dir = settings.resolved_office_preview_cache_dir / "CS101"
    pdf_cache_dir.mkdir(parents=True, exist_ok=True)
    cached_pdf = pdf_cache_dir / f"{digest}.pdf"

    doc = fitz.open()
    for idx in range(1, 7):
        page = doc.new_page()
        if idx == 5:
            page.insert_text(
                (72, 72),
                "Agile methods universally rely on an incremental approach to software specification.",
            )
        else:
            page.insert_text((72, 72), f"Chapter {idx}: General software engineering content page {idx}.")
    doc.save(str(cached_pdf))
    doc.close()

    client = TestClient(app)
    resp = client.post(
        "/ai/rag/documents/CS101/Sommerville.docx/locate-pdf-page",
        json={
            "excerpt": "[Chapter 5]\nAgile methods universally rely on an incremental approach to software specification.",
            "position_ratio": 0.78,
        },
        headers={"Authorization": "Bearer good-token"},
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["found"] is True
    assert body["page"] == 5
    assert body["total_pages"] == 6
    assert body["cached"] is True
