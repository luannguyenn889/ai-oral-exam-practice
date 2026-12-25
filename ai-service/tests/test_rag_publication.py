from types import SimpleNamespace

import chromadb
from fastapi.testclient import TestClient

from app.config import settings
from app.main import app
from app.routers import rag_access
from app.services.grading_citations import resolve_error_citations
from app.services.rag import indexer, pdf_extractor, store
from app.services.rag.index_manifest import active_where

_authorize = rag_access.require_ai_access
_require_bearer = rag_access.require_bearer_header


def test_status_rechecks_access_after_backend_failure(monkeypatch, caplog):
    monkeypatch.setattr(rag_access, "require_bearer_header", _require_bearer)
    monkeypatch.setattr(rag_access, "require_ai_access", _authorize)
    rag_access.clear_ai_access_cache()
    replies = iter([None, 404, 403, 200])

    def authorize(url, **kwargs):
        assert kwargs["params"] == {"operation": "read", "course": "IT"}
        status = next(replies)
        if status is None:
            raise rag_access.requests.Timeout("sensitive-error-text")
        response = rag_access.requests.Response()
        response.status_code = status
        response._content = b'{"role":"instructor","userId":"u1"}'
        return response

    from app.services import rag_service
    monkeypatch.setattr(rag_access.requests, "get", authorize)
    monkeypatch.setattr(rag_service, "get_rag_status", lambda **kw: {
        "course_id": kw["course_id"], "status": "ready", "total_chunks": 1,
        "total_files": 1, "files": ["test.pdf"], "embedding_model": "test",
        "reranker_model": "test", "hybrid_bm25_active": False,
        "search_modes_available": [], "features": [],
    })
    client = TestClient(app)
    try:
        for expected in (503, 503, 403, 200):
            response = client.get("/ai/rag/status?course_id=IT&embedding_provider=local",
                                  headers={"Authorization": "Bearer private-test-token"})
            assert response.status_code == expected
        assert "error=Timeout" in caplog.text
        assert "backend_status=404" in caplog.text
        assert "private-test-token" not in caplog.text
        assert "sensitive-error-text" not in caplog.text
    finally:
        rag_access.clear_ai_access_cache()


def test_search_scope_and_job_writes_require_authorization(monkeypatch):
    monkeypatch.setattr(rag_access, "require_bearer_header", _require_bearer)
    monkeypatch.setattr(rag_access, "require_ai_access", _authorize)
    rag_access.clear_ai_access_cache()
    calls = []

    def authorize(url, **kwargs):
        calls.append(kwargs["params"])
        return SimpleNamespace(
            status_code=403, raise_for_status=lambda: None,
        )

    monkeypatch.setattr(rag_access.requests, "get", authorize)
    client = TestClient(app)
    response = client.post("/ai/rag/search", json={"course_id": "CNPM", "query_text": "Kiểm thử"})
    assert response.status_code == 401
    assert not calls

    response = client.post(
        "/ai/rag/index/start",
        json={"course_id": "CNPM"}, headers={"Authorization": "Bearer test-token"},
    )
    assert response.status_code == 403
    assert calls == [{"operation": "write", "course": "CNPM"}]


def test_chat_uses_the_role_returned_by_the_application_server(monkeypatch):
    from app.routers import rag

    monkeypatch.setattr(rag_access, "require_bearer_header", _require_bearer)
    monkeypatch.setattr(rag_access, "require_ai_access", _authorize)
    rag_access.clear_ai_access_cache()
    monkeypatch.setattr(rag_access.requests, "get", lambda *args, **kwargs: SimpleNamespace(
        status_code=200, raise_for_status=lambda: None, json=lambda: {"role": "instructor"},
    ))
    captured = []

    def chat(**kwargs):
        captured.append(kwargs["user_role"])
        return {"reply": "Gợi ý ôn tập.", "llm_model": "mock"}

    monkeypatch.setattr(rag, "chat_with_rag_assistant", chat)
    response = TestClient(app).post(
        "/ai/rag/chat", json={"message": "Gợi ý ôn tập"},
        headers={"Authorization": "Bearer test-token"},
    )
    assert response.status_code == 200
    assert captured == ["instructor"]


def test_partial_upsert_keeps_previous_chunks_and_can_retry(monkeypatch, tmp_path):
    monkeypatch.setattr(settings, "documents_dir", str(tmp_path / "documents"))
    collection = chromadb.EphemeralClient().get_or_create_collection("publication_test")
    monkeypatch.setattr(store, "get_chroma_collection", lambda provider: collection)
    monkeypatch.setattr(store, "embed_texts", lambda texts, **kwargs: [[1.0, 0.0] for _ in texts])
    file = settings.course_documents_dir("CNPM") / "giaotrinh.txt"
    file.write_text("Kiểm thử phần mềm xác minh yêu cầu của hệ thống từ đặc tả kỹ thuật.", encoding="utf-8")
    assert indexer.index_documents("CNPM", embedding_provider="local")["status"] == "ready"
    collection_name = indexer.get_collection_name("local")

    def current():
        return collection.get(where=active_where("CNPM", collection_name), include=["documents"])["documents"]

    previous_text = current()
    file.write_text("Tích hợp liên tục chạy kiểm thử tự động mỗi khi mã nguồn được cập nhật.", encoding="utf-8")
    upsert = indexer._batched_collection_upsert

    def fail_after_first_write(collection, ids, texts, metadata, embeddings):
        upsert(collection, ids[:1], texts[:1], metadata[:1], embeddings[:1])
        assert current() == previous_text
        raise RuntimeError("temporary index failure")

    with monkeypatch.context() as patch:
        patch.setattr(indexer, "_batched_collection_upsert", fail_after_first_write)
        failed = indexer.index_documents("CNPM")
        assert failed["files"] == {"giaotrinh.txt": "stale"}
        assert current() == previous_text

    assert indexer.index_documents("CNPM")["files"] == {"giaotrinh.txt": "indexed"}
    assert len(current()) == 1 and "Tích hợp liên tục" in current()[0]


def test_quote_must_exist_in_the_referenced_passage():
    result = resolve_error_citations(
        [{"correction": "Kiến thức chuẩn", "ref_index": 1, "evidence_quote": "Câu ngoài tài liệu"}],
        [{"id": "c1", "text": "Một đoạn giáo trình", "source": "slides.pdf", "page_start": 4}],
    )
    assert result[0].ref_index is None
    assert result[0].evidence_quote == ""


def test_mixed_pdf_ocr_preserves_page_numbers(monkeypatch):
    def ocr(path, page_range, page_indices):
        assert page_range == (9, 11)
        assert page_indices == {10}
        return "trang scan", [(11, "trang scan")]

    monkeypatch.setattr(pdf_extractor, "_ocr_pdf_pages", ocr)
    assert pdf_extractor._fill_scanned_pages("sample.pdf", ["trang chữ", "", "trang cuối"], 9) == [
        "trang chữ", "trang scan", "trang cuối",
    ]


def test_benchmark_reports_each_retrieval_stage_and_gold_pages(monkeypatch):
    from scripts.scientific_eval import experiments

    calls = []

    def retrieve(**kwargs):
        calls.append((kwargs["search_mode"], kwargs["use_rerank"], kwargs["expand_bilingual"]))
        return [{"source": "giaotrinh.pdf", "page_start": 4, "page_end": 5, "text": "Kiểm thử"}]

    monkeypatch.setattr(experiments, "query_relevant_chunks", retrieve)
    monkeypatch.setattr(experiments, "compute_llm_judge_rag_metrics", lambda **kwargs: {
        "hit_rate": 1, "context_recall": 1, "context_precision": 1, "mrr": 1,
    })
    result = experiments.run_retrieval_mode_comparison([{
        "id": "q1", "question": "Kiểm thử là gì?", "gold_sources": [{"source": "giaotrinh.pdf", "page": 5}],
    }])
    assert calls == [
        ("dense", False, False), ("bm25", False, False), ("hybrid", False, False),
        ("hybrid", True, False), ("hybrid", True, True),
    ]
    assert result["summary"]["hybrid"]["gold_recall_at_k"] == 1
    assert result["summary"]["hybrid"]["retrieval_p95_ms"] >= 0
