"""Cấu hình dùng chung cho bộ kiểm thử pytest của AI Service.

Mặc định ép `document_storage_mode="local"` trong quá trình chạy unit test để tránh
các test cũ ghi/xóa nhầm lên bucket Cloudflare R2 thật khi máy dev có sẵn `.env`.
Các test chuyên biệt cho R2 (`test_r2_document_storage.py`) sẽ tiêm FakeR2S3Client riêng.
"""

from __future__ import annotations

import pytest

from app.config import settings
from app.routers import rag_access
from app.services import rate_limit
from app.services.rag.document_storage import reset_document_storage


@pytest.fixture(autouse=True)
def _isolate_document_storage_for_tests(monkeypatch, tmp_path):
    monkeypatch.setattr(settings, "document_storage_mode", "local")
    monkeypatch.setattr(settings, "chroma_db_dir", str(tmp_path / "chroma_db"))
    monkeypatch.setattr(settings, "ocr_layout_cache_dir", str(tmp_path / "ocr"))
    monkeypatch.setattr(settings, "office_preview_cache_dir", str(tmp_path / "preview_cache"))
    monkeypatch.setattr(settings, "text_preview_cache_dir", str(tmp_path / "text_preview_cache"))
    reset_document_storage(None)
    yield
    reset_document_storage(None)


@pytest.fixture(autouse=True)
def _reset_rate_limits_for_tests():
    rate_limit.reset_rate_limits()
    yield
    rate_limit.reset_rate_limits()


@pytest.fixture(autouse=True)
def _stub_ai_gateway(monkeypatch):
    async def authorize(request):
        return "instructor"

    rag_access.clear_ai_access_cache()
    monkeypatch.setattr(rag_access, "require_bearer_header", lambda _request: "Bearer test-token")
    monkeypatch.setattr(rag_access, "require_ai_access", authorize)
    yield
    rag_access.clear_ai_access_cache()
