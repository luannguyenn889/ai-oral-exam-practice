"""Cấu hình dùng chung cho bộ kiểm thử pytest của AI Service.

Mặc định ép `document_storage_mode="local"` trong quá trình chạy unit test để tránh
các test cũ ghi/xóa nhầm lên bucket Cloudflare R2 thật khi máy dev có sẵn `.env`.
Các test chuyên biệt cho R2 (`test_r2_document_storage.py`) sẽ tiêm FakeR2S3Client riêng.
"""

from __future__ import annotations

import pytest

from app.config import settings
from app.routers import rag_access
from app.services.rag.document_storage import reset_document_storage


@pytest.fixture(autouse=True)
def _isolate_document_storage_for_tests(monkeypatch, tmp_path):
    monkeypatch.setattr(settings, "document_storage_mode", "local")
    monkeypatch.setattr(settings, "chroma_db_dir", str(tmp_path / "chroma_db"))
    monkeypatch.setattr(settings, "ocr_layout_cache_dir", str(tmp_path / "ocr"))
    reset_document_storage(None)
    yield
    reset_document_storage(None)


@pytest.fixture(autouse=True)
def _stub_ai_gateway(monkeypatch):
    async def authorize(request):
        return "instructor"

    monkeypatch.setattr(rag_access, "require_ai_access", authorize)
