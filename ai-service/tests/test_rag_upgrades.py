"""Kiểm thử toàn bộ các nâng cấp RAG (A1-A4, B1-B6, C, D, E) & bộ đo đánh giá."""

import sys
import tempfile
import threading
import time
import zipfile
from pathlib import Path
from unittest.mock import patch

from fastapi import HTTPException

AI_SERVICE_ROOT = Path(__file__).resolve().parents[1]
if str(AI_SERVICE_ROOT) not in sys.path:
    sys.path.insert(0, str(AI_SERVICE_ROOT))

from app.config import settings  # noqa: E402
from app.routers import rag  # noqa: E402
from app.schemas.eval_schema import EvaluationRequest, RagConfig, RubricCriterionInput  # noqa: E402
from app.services import grading_service, rag_service  # noqa: E402
from app.services.rag import embeddings as rag_embeddings  # noqa: E402
from app.services.rag import eval_metrics, store as rag_store, suggest as rag_suggest  # noqa: E402


class _MemoryCollection:
    def __init__(self) -> None:
        self.items: dict[str, dict[str, object]] = {}

    def get(self, where=None, include=None):
        where = where or {}
        target_course = where.get("course_id")
        ids, docs, metas = [], [], []
        for cid, entry in self.items.items():
            meta = entry["metadata"]
            if target_course is None or meta.get("course_id") == target_course:
                ids.append(cid)
                docs.append(entry["document"])
                metas.append(meta)
        res = {"ids": ids}
        if include and "documents" in include:
            res["documents"] = docs
        if include and "metadatas" in include:
            res["metadatas"] = metas
        return res

    def upsert(self, ids, documents, metadatas, embeddings=None) -> None:
        for cid, doc, meta in zip(ids, documents, metadatas):
            self.items[cid] = {"document": doc, "metadata": dict(meta)}

    def delete(self, ids=None, where=None) -> None:
        for cid in ids or []:
            self.items.pop(cid, None)


def _create_sample_pptx(path: Path) -> None:
    content_types = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
        '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
        '<Default Extension="xml" ContentType="application/xml"/>'
        "</Types>"
    )
    slide1 = (
        '<p:sld xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main" '
        'xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main">'
        "<p:cSld><p:spTree>"
        '<p:sp><p:nvSpPr><p:nvPr><p:ph type="title"/></p:nvPr></p:nvSpPr>'
        "<p:txBody><a:p><a:r><a:t>Mô hình Agile và Scrum</a:t></a:r></a:p></p:txBody></p:sp>"
        "<p:sp><p:nvSpPr><p:nvPr/></p:nvSpPr><p:txBody>"
        "<a:p><a:r><a:t>Agile tập trung vào chuyển giao lặp tăng trưởng và phản hồi nhanh với thay đổi yêu cầu khách hàng.</a:t></a:r></a:p>"
        "</p:txBody></p:sp>"
        "</p:spTree></p:cSld></p:sld>"
    )
    rels1 = (
        '<?xml version="1.0" encoding="UTF-8"?>'
        '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
        '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/notesSlide" Target="../notesSlides/notesSlide1.xml"/>'
        "</Relationships>"
    )
    notes1 = (
        '<p:notes xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main" '
        'xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main">'
        "<p:cSld><p:spTree><p:sp><p:txBody>"
        "<a:p><a:r><a:t>Nhấn mạnh sự khác biệt giữa Sprint Planning và Daily Standup.</a:t></a:r></a:p>"
        "</p:txBody></p:sp></p:spTree></p:cSld></p:notes>"
    )
    with zipfile.ZipFile(path, "w") as zf:
        zf.writestr("[Content_Types].xml", content_types)
        zf.writestr("ppt/slides/slide1.xml", slide1)
        zf.writestr("ppt/slides/_rels/slide1.xml.rels", rels1)
        zf.writestr("ppt/notesSlides/notesSlide1.xml", notes1)


def test_defaults_and_onnx_safety() -> None:
    assert settings.embedding_provider == "e5-small"
    assert settings.reranker_provider == "bge-m3"
    assert rag_service.normalize_course_id("it2030") == "IT2030"
    assert rag_service.normalize_course_id("default") == "default"

    def _boom_find_spec(name: str):
        raise ModuleNotFoundError("No module named 'optimum'")

    with patch.object(rag_embeddings.importlib.util, "find_spec", side_effect=_boom_find_spec):
        assert rag_embeddings._can_use_onnx_backend() is False


def test_vietnamese_bm25_tokenization_and_provider_chunk_sizing() -> None:
    tokens = rag_service.tokenize_text("Kiểm thử phần mềm Client-Server và micro-services")
    assert "kiểm" in tokens and "kiem" in tokens
    assert "client-server" in tokens and "client" in tokens and "server" in tokens

    long_prose = ("Kiểm thử đơn vị xác minh từng hàm riêng lẻ theo đặc tả chi tiết.\n") * 25
    chunks_local = rag_service.chunk_text(
        long_prose, source_name="unit.txt", course_id="IT2030", embedding_provider="local"
    )
    chunks_e5 = rag_service.chunk_text(
        long_prose, source_name="unit.txt", course_id="IT2030", embedding_provider="e5-small"
    )
    assert max(len(c["text"]) for c in chunks_local) <= 460
    assert max(len(c["text"]) for c in chunks_e5) <= 800
    assert len(chunks_local) > len(chunks_e5)


def test_pptx_subfolder_resolution_and_fault_tolerant_indexing() -> None:
    orig_docs = settings.documents_dir
    fake_coll = _MemoryCollection()
    with tempfile.TemporaryDirectory(prefix="rag_upgrade_test_", ignore_cleanup_errors=True) as tmp:
        docs_root = Path(tmp) / "documents"
        docs_root.mkdir(parents=True, exist_ok=True)
        settings.documents_dir = str(docs_root)
        rag_service.invalidate_bm25_cache(clear_empty_cache=True)

        try:
            course_dir = docs_root / "IT9001"
            sub_dir = course_dir / "chuong1"
            sub_dir.mkdir(parents=True, exist_ok=True)
            pptx_path = sub_dir / "bai1.pptx"
            _create_sample_pptx(pptx_path)

            # File corrupt .docx nằm cùng thư mục vẫn không được làm hỏng việc index bai1.pptx
            corrupt_docx = course_dir / "hong.docx"
            corrupt_docx.write_bytes(b"not-a-valid-zip-docx")

            with (
                patch.object(rag_store, "get_chroma_collection", return_value=fake_coll),
                patch.object(
                    rag_store,
                    "embed_texts",
                    side_effect=lambda texts, task="document", provider=None, progress_callback=None: [
                        [0.25] * 8 for _ in texts
                    ],
                ),
            ):
                res = rag_store.index_documents(course_id="it9001", force_reindex=True)
                assert res["total_files"] == 2
                assert res["total_chunks"] >= 1
                assert len(res["warnings"]) == 1 and "hong.docx" in res["warnings"][0]

                # Xác nhận subfolder preview/download/path traversal guard
                prev = rag.preview_course_document("IT9001", "chuong1/bai1.pptx")
                assert "Agile tập trung" in str(prev["content"])
                assert "Sprint Planning" in str(prev["content"])

                try:
                    rag.preview_course_document("IT9001", "../../etc/passwd")
                    raise AssertionError("Expected HTTPException on path traversal")
                except HTTPException as exc:
                    assert exc.status_code == 400

                # Ghi đè bai1.pptx thành rỗng -> chunk cũ bị xóa khỏi fake_coll (B2)
                empty_txt = sub_dir / "note.txt"
                empty_txt.write_text("Nội dung hợp lệ đủ dài để tạo ít nhất một chunk kiểm thử lưu trữ RAG môn học phần mềm.", encoding="utf-8")
                rag_store.index_documents(course_id="IT9001")
                assert any("chuong1/note.txt" in cid for cid in fake_coll.items)

                empty_txt.write_text("", encoding="utf-8")
                res_after_empty = rag_store.index_documents(course_id="IT9001")
                assert not any("chuong1/note.txt" in cid for cid in fake_coll.items)
                assert res_after_empty["removed_chunks"] >= 1
        finally:
            rag_service.invalidate_bm25_cache(clear_empty_cache=True)
            settings.documents_dir = orig_docs


def test_secondary_query_grading_suggest_warnings_and_eval_metrics() -> None:
    captured: list[dict[str, object]] = []

    def _fake_query(**kwargs):
        captured.append(kwargs)
        return [
            {
                "id": "IT2030::doc.pdf_chunk_1",
                "text": "Waterfall gồm 5 giai đoạn tuần tự.",
                "expanded_text": "Chương 2 > 2.1 Waterfall\nWaterfall gồm 5 giai đoạn tuần tự.",
                "source": "doc.pdf",
                "page_start": 14,
                "page_end": 15,
                "retrieved_by": "hybrid",
                "dense_sim": 0.85,
                "rrf_score": 0.032,
            }
        ]

    with patch.object(rag_service, "query_relevant_chunks", side_effect=_fake_query):
        grading_service.evaluate_oral_answer(
            EvaluationRequest(
                session_id="s1",
                course_id="IT2030",
                question="Trình bày mô hình Waterfall?",
                reference_answer="Gồm 5 giai đoạn tuần tự.",
                transcript="À dạ thưa thầy theo em nhớ Waterfall có năm bước...",
                rubric=[
                    RubricCriterionInput(criterion_id="c1", name="Nội dung", max_score=10.0)
                ],
                rag_config=RagConfig(enabled=True),
                llm_model="mock",
            )
        )
        assert len(captured) == 1
        assert captured[0]["query_text"] == "Trình bày mô hình Waterfall?"
        assert "5 giai đoạn tuần tự" in str(captured[0]["secondary_query"])
        assert "năm bước" not in str(captured[0]["secondary_query"])
        assert captured[0]["expand_neighbors"] is True

    # format_rag_context không chứa rác điểm Cosine/RRF nội bộ, có Trang/Slide
    formatted = rag_store.format_rag_context(
        [
            {
                "source": "doc.pdf",
                "page_start": 14,
                "page_end": 15,
                "text": "Waterfall gồm 5 giai đoạn tuần tự.",
                "dense_sim": 0.85,
                "rrf_score": 0.032,
            }
        ]
    )
    assert "Trang/Slide: 14-15" in formatted
    assert "Cosine:" not in formatted and "RRF:" not in formatted

    # suggest.py bề mặt cảnh báo khi query_relevant_chunks lỗi (B6)
    with (
        patch.object(rag_suggest, "query_relevant_chunks", side_effect=RuntimeError("Chroma lock error")),
        patch.object(rag_suggest, "has_gemini_api_key", return_value=False),
    ):
        sug = rag_suggest.suggest_reference_answer(
            course_id="IT2030",
            question="Phân biệt hộp đen và hộp trắng?",
            llm_model="mock",
        )
        assert len(sug["warnings"]) == 1
        assert "Chroma lock error" in sug["warnings"][0]

    # Benchmark metrics
    metrics = eval_metrics.evaluate_retrieval_benchmark(
        cases=[{"query": "Waterfall", "expected_terms": ["Waterfall", "tuần tự"]}],
        retriever=lambda q: [] if "phở" in q else [{"text": "Waterfall gồm các pha tuần tự", "noise_score": 0.0}],
        k=3,
        off_topic_queries=["cách nấu phở"],
    )
    assert metrics["recall_at_k"] == 1.0
    assert metrics["mrr_at_k"] == 1.0
    assert metrics["noise_rate_at_k"] == 0.0
    assert metrics["off_topic_rejection_rate"] == 1.0


def test_cooperative_job_cancellation() -> None:
    started = threading.Event()

    def _slow_index(**kwargs):
        cancel_ev = kwargs.get("cancel_event")
        started.set()
        for _ in range(50):
            if cancel_ev is not None and cancel_ev.wait(0.05):
                raise rag_embeddings.IndexingCancelledError("Cancelled in test")
        return {
            "course_id": "IT9999",
            "status": "empty",
            "total_files": 0,
            "added_or_updated_chunks": 0,
            "removed_chunks": 0,
            "total_chunks": 0,
            "embedding_model": "intfloat/multilingual-e5-small",
            "chunking_strategy": "recursive",
            "warnings": [],
        }

    with patch("app.services.rag.jobs.index_documents", side_effect=_slow_index):
        job = rag_service.start_index_job(course_id="IT9999")
        assert started.wait(timeout=2.0)
        cancel_res = rag.cancel_index_job_endpoint(job["job_id"])
        assert cancel_res.job_id == job["job_id"]
        for _ in range(30):
            snap = rag_service.get_index_job(job["job_id"])
            if snap and snap["status"] == "cancelled":
                break
            time.sleep(0.05)
        final_snap = rag_service.get_index_job(job["job_id"])
        assert final_snap is not None and final_snap["status"] == "cancelled"


def test_phase1_rag_bugfixes() -> None:
    import math
    from types import SimpleNamespace
    from app.schemas.rag_schema import RagSearchRequest
    from app.services.rag import retriever as rag_retriever

    # 1. Default reranker enabled across grading, search, and status
    assert RagConfig().use_rerank is True
    assert RagSearchRequest(query_text="Waterfall là gì?").use_rerank is True
    fake_empty_coll = _MemoryCollection()
    with patch.object(rag_store, "get_chroma_collection", return_value=fake_empty_coll):
        st = rag_service.get_rag_status(course_id="EMPTY_STATUS_CHECK")
        assert st["reranker_enabled_by_default"] is True

    # 2. expand_neighbors works for >450-char chunks and avoids duplicating adjacent selected chunks
    long_prev = "[Chương 2 > 2.1 Waterfall]\n" + ("Nội dung mở đầu chi tiết về phân tích yêu cầu và đặc tả hệ thống. " * 11).strip()
    mid_1 = "[Chương 2 > 2.1 Waterfall]\nMô hình thác nước triển khai tuần tự qua năm giai đoạn chính thức."
    mid_2 = "[Chương 2 > 2.1 Waterfall]\nƯu điểm là dễ quản lý tiến độ nhưng khó thay đổi yêu cầu giữa chừng."
    long_next = "[Chương 2 > 2.1 Waterfall]\n" + ("Phần kết luận nêu ví dụ áp dụng mô hình thác nước cho hệ thống nhúng. " * 11).strip()
    assert len(long_prev) > 600 and len(long_next) > 600

    bm25_docs = [
        {"id": "c1", "source": "gt.pdf", "index": 1, "section_title": "Chương 2 > 2.1 Waterfall", "text": long_prev},
        {"id": "c2", "source": "gt.pdf", "index": 2, "section_title": "Chương 2 > 2.1 Waterfall", "text": mid_1},
        {"id": "c3", "source": "gt.pdf", "index": 3, "section_title": "Chương 2 > 2.1 Waterfall", "text": mid_2},
        {"id": "c4", "source": "gt.pdf", "index": 4, "section_title": "Chương 2 > 2.1 Waterfall", "text": long_next},
    ]
    selected = [
        {"id": "c2", "source": "gt.pdf", "index": 2, "section_title": "Chương 2 > 2.1 Waterfall", "text": mid_1, "page_start": 10, "page_end": 10},
        {"id": "c3", "source": "gt.pdf", "index": 3, "section_title": "Chương 2 > 2.1 Waterfall", "text": mid_2, "page_start": 10, "page_end": 11},
    ]
    with patch.object(rag_store, "get_bm25_index", return_value=(None, bm25_docs)):
        rag_retriever._attach_neighbor_context(selected, "IT2030", "e5-small")

    # c2 mở rộng về trước (c1 > 450 chars vẫn được trích), KHÔNG lặp c3; c3 mở rộng về sau (c4), KHÔNG lặp c2
    assert "expanded_text" in selected[0] and "phân tích yêu cầu" in selected[0]["expanded_text"]
    assert "Ưu điểm là dễ quản lý" not in selected[0]["expanded_text"]
    assert "expanded_text" in selected[1] and "hệ thống nhúng" in selected[1]["expanded_text"]
    assert "triển khai tuần tự" not in selected[1]["expanded_text"]

    # format_rag_context gộp c2 + c3 liền kề cùng mục thành 1 đoạn liên tục
    formatted = rag_retriever.format_rag_context(selected)
    assert formatted.count("Đoạn trích ") == 1
    assert "Trang/Slide: 10-11" in formatted
    assert "triển khai tuần tự" in formatted and "Ưu điểm là dễ quản lý" in formatted

    # 3. Semantic chunking adaptive threshold works with high-baseline E5-like similarities (> 0.62)
    topic_a = [
        f"Câu {i} mô tả chi tiết mô hình thác nước và quy trình nghiệm thu tài liệu theo từng pha cố định."
        for i in range(1, 7)
    ]
    topic_b = [
        f"Câu {i} phân tích kiểm thử hộp đen, phân vùng tương đương và kiểm thử giá trị biên cho giao diện."
        for i in range(7, 13)
    ]
    e5_prose = "Chương 2. Tổng hợp\n" + " ".join(topic_a + topic_b)

    def _e5_like_embed(texts, task="document", provider=None):
        # Cosine similarity intra-topic ~ 0.99, cross-topic ~ 0.72 (lớn hơn ngưỡng cứng 0.62 cũ!)
        return [[0.92, 0.39] if "thác nước" in t else [0.39, 0.92] for t in texts]

    with patch.object(rag_service, "embed_texts", side_effect=_e5_like_embed):
        sem_chunks = rag_service.chunk_text(
            e5_prose, source_name="e5_sem.txt", course_id="IT2030", strategy="semantic", embedding_provider="e5-small"
        )
    assert len(sem_chunks) == 2, f"Expected adaptive split into 2 chunks for E5 baseline, got {len(sem_chunks)}"
    assert "thác nước" in sem_chunks[0]["text"] and "hộp đen" not in sem_chunks[0]["text"]
    assert "hộp đen" in sem_chunks[1]["text"] and "thác nước" not in sem_chunks[1]["text"]

    # 4. Gemini embedding passes official task_type and L2-normalizes vectors
    captured_gemini_cfg: list[object] = []

    class _FakeModels:
        def embed_content(self, model, contents, config):
            captured_gemini_cfg.append(config)
            return SimpleNamespace(embeddings=[SimpleNamespace(values=[3.0, 4.0]) for _ in contents])

    fake_client = SimpleNamespace(models=_FakeModels())
    with (
        patch("app.services.gemini_client.get_gemini_api_keys", return_value=["fake-key"]),
        patch("app.services.gemini_client.run_with_gemini_client", side_effect=lambda fn, **kw: fn(fake_client)),
    ):
        vecs = rag_embeddings.embed_texts(["Kiểm thử hộp đen"], task="query", provider="gemini")
        assert len(vecs) == 1
        norm = math.sqrt(sum(v * v for v in vecs[0]))
        assert abs(norm - 1.0) < 1e-6
        assert abs(vecs[0][0] - 0.6) < 1e-6 and abs(vecs[0][1] - 0.8) < 1e-6
        assert getattr(captured_gemini_cfg[-1], "task_type", None) == "RETRIEVAL_QUERY"

    # 5. Indexer preserves old_ids when transient error happens during re-index
    orig_docs = settings.documents_dir
    coll_preserve = _MemoryCollection()
    with tempfile.TemporaryDirectory(prefix="rag_preserve_test_", ignore_cleanup_errors=True) as tmp:
        docs_root = Path(tmp) / "documents"
        course_dir = docs_root / "IT9002"
        course_dir.mkdir(parents=True, exist_ok=True)
        txt_file = course_dir / "stable.txt"
        txt_file.write_text(
            "Nội dung giáo trình gốc đã lập chỉ mục thành công trước đó và cần được bảo toàn khi lỗi tạm thời.",
            encoding="utf-8",
        )
        settings.documents_dir = str(docs_root)
        rag_service.invalidate_bm25_cache(clear_empty_cache=True)
        try:
            with (
                patch.object(rag_store, "get_chroma_collection", return_value=coll_preserve),
                patch.object(
                    rag_store,
                    "embed_texts",
                    side_effect=lambda texts, task="document", provider=None, progress_callback=None: [
                        [0.5] * 8 for _ in texts
                    ],
                ),
            ):
                res1 = rag_store.index_documents(course_id="IT9002", force_reindex=True)
                assert res1["total_chunks"] >= 1
                old_chunk_ids = set(coll_preserve.items.keys())

            # Sửa file để kích hoạt re-index nhưng mô phỏng lỗi tạm thời (429 / I/O) khi embed
            txt_file.write_text(
                "Nội dung cập nhật mới nhưng quá trình gọi Gemini Embedding bị lỗi 429 tạm thời.",
                encoding="utf-8",
            )
            with (
                patch.object(rag_store, "get_chroma_collection", return_value=coll_preserve),
                patch.object(rag_store, "embed_texts", side_effect=RuntimeError("429 RESOURCE_EXHAUSTED")),
            ):
                res2 = rag_store.index_documents(course_id="IT9002", force_reindex=False)
                assert len(res2["warnings"]) == 1
                assert set(coll_preserve.items.keys()) == old_chunk_ids
                assert res2["removed_chunks"] == 0
        finally:
            rag_service.invalidate_bm25_cache(clear_empty_cache=True)
            settings.documents_dir = orig_docs


def test_phase2_bilingual_expansion_diversity_and_hitl() -> None:
    from rank_bm25 import BM25Okapi
    from app.services.rag import query_expansion, retriever as rag_retriever

    # 1. Domain-agnostic corpus language detection & smart skip (không phụ thuộc bất kỳ ngành nào)
    vi_only_docs = [
        {"text": "Luật Doanh nghiệp quy định quyền và nghĩa vụ của cổ đông trong công ty cổ phần."}
    ]
    en_only_docs = [
        {"text": "Myocardial infarction occurs when coronary artery blood flow is obstructed."}
    ]
    mixed_docs = vi_only_docs + en_only_docs
    assert query_expansion.detect_corpus_languages(vi_only_docs) == {"vi"}
    assert query_expansion.detect_corpus_languages(en_only_docs) == {"en"}
    assert query_expansion.detect_corpus_languages(mixed_docs) == {"vi", "en"}

    # Cùng ngôn ngữ (truy vấn Việt trên kho thuần Việt) -> KHÔNG gọi LLM dịch thừa
    with patch.object(
        query_expansion,
        "_llm_translate_search_query",
        side_effect=AssertionError("Should not call LLM when corpus has only matching language"),
    ):
        assert (
            query_expansion.build_bilingual_query(
                "Quyền của cổ đông trong công ty cổ phần là gì?",
                corpus_languages={"vi"},
            )
            == ""
        )

    # Hai chiều Việt -> Anh và Anh -> Việt cho lĩnh vực bất kỳ (Y khoa / Kinh tế)
    with patch.object(
        query_expansion,
        "_llm_translate_search_query",
        side_effect=lambda q, tgt: (
            "myocardial infarction coronary artery obstruction"
            if tgt == "en"
            else "nhồi máu cơ tim tắc nghẽn động mạch vành"
        ),
    ):
        assert (
            "myocardial infarction"
            in query_expansion.build_bilingual_query(
                "Cơ chế gây nhồi máu cơ tim là gì?", corpus_languages={"en"}
            ).lower()
        )
        assert (
            "nhồi máu cơ tim"
            in query_expansion.build_bilingual_query(
                "What causes myocardial infarction?", corpus_languages={"vi"}
            ).lower()
        )

    # 2. Cross-lingual BM25 + Reranker fusion (ví dụ tài liệu Kinh tế/Y khoa tiếng Anh, câu hỏi tiếng Việt)
    en_docs = [
        {
            "id": "MED::cardio.pdf_chunk_1",
            "text": "[Chapter 4 > 4.1 Acute Coronary Syndrome] Myocardial infarction occurs when coronary artery blood flow is obstructed, causing ischemic tissue damage.",
            "source": "cardio.pdf",
            "course_id": "MED",
            "index": 1,
            "section_title": "Chapter 4 > 4.1 Acute Coronary Syndrome",
        },
        {
            "id": "MED::cardio.pdf_chunk_2",
            "text": "[Chapter 7 > 7.2 Pharmacology] Beta-blockers reduce heart rate and myocardial oxygen demand in patients with chronic hypertension.",
            "source": "cardio.pdf",
            "course_id": "MED",
            "index": 2,
            "section_title": "Chapter 7 > 7.2 Pharmacology",
        },
        {
            "id": "MED::cardio.pdf_chunk_3",
            "text": "[Chapter 12 > 12.1 Nutrition] Dietary fiber supports gastrointestinal motility and lipid metabolism across adult populations.",
            "source": "cardio.pdf",
            "course_id": "MED",
            "index": 3,
            "section_title": "Chapter 12 > 12.1 Nutrition",
        },
    ]
    bm25 = BM25Okapi([rag_service.tokenize_text(d["text"]) for d in en_docs])

    class _EmptyDenseColl:
        def get(self, where=None, include=None):
            return {"ids": [d["id"] for d in en_docs], "metadatas": [{"source": d["source"]} for d in en_docs]}

        def query(self, query_embeddings, n_results, where=None, include=None):
            return {"ids": [[]], "documents": [[]], "metadatas": [[]], "distances": [[]]}

    rerank_pairs_seen: list[list[str]] = []

    class _FakeReranker:
        def predict(self, pairs):
            rerank_pairs_seen.extend(pairs)
            return [0.85 for _ in pairs]

    rag_service.invalidate_bm25_cache(clear_empty_cache=True)
    with (
        patch.object(rag_store, "get_chroma_collection", return_value=_EmptyDenseColl()),
        patch.object(rag_store, "embed_texts", return_value=[[0.1] * 8]),
        patch.object(rag_store, "get_bm25_index", return_value=(bm25, en_docs)),
        patch.object(rag_store, "get_reranker_model", return_value=_FakeReranker()),
        patch.object(
            query_expansion,
            "_llm_translate_search_query",
            return_value="myocardial infarction coronary artery beta-blockers",
        ),
    ):
        results = rag_retriever.query_relevant_chunks(
            query_text="Trình bày cơ chế nhồi máu cơ tim và vai trò thuốc chẹn beta?",
            course_id="MED",
            top_k=4,
            search_mode="hybrid",
            use_rerank=True,
        )
    assert len(results) == 2
    assert any("myocardial infarction" in r["text"].lower() for r in results)
    assert any("beta-blockers" in r["text"].lower() for r in results)
    assert rerank_pairs_seen and "myocardial infarction" in rerank_pairs_seen[0][0].lower()

    # 3. Section diversity limits max 2 chunks from same section when other sections exist
    diverse_candidates = [
        {"id": "1", "source": "s.pdf", "section_title": "Sec A"},
        {"id": "2", "source": "s.pdf", "section_title": "Sec A"},
        {"id": "3", "source": "s.pdf", "section_title": "Sec A"},
        {"id": "4", "source": "s.pdf", "section_title": "Sec B"},
        {"id": "5", "source": "s.pdf", "section_title": "Sec C"},
    ]
    picked = rag_retriever._select_diverse_top_k(diverse_candidates, top_k=4, max_per_section=2)
    picked_ids = [c["id"] for c in picked]
    assert picked_ids == ["1", "2", "4", "5"]

    # 4. HITL selected_chunk_ids fetches directly from ChromaDB without re-running query_relevant_chunks
    hitl_coll = _MemoryCollection()
    hitl_coll.upsert(
        ids=["IT2030::doc.pdf_chunk_7"],
        documents=["[Chương 2] Mô hình thác nước phát triển tuần tự qua các pha cố định."],
        metadatas=[{"source": "doc.pdf", "course_id": "IT2030", "index": 7, "section_title": "Chương 2"}],
    )

    def _get_by_ids(ids=None, where=None, include=None):
        if ids is not None:
            res_ids, docs, metas = [], [], []
            for cid in ids:
                if cid in hitl_coll.items:
                    res_ids.append(cid)
                    docs.append(hitl_coll.items[cid]["document"])
                    metas.append(hitl_coll.items[cid]["metadata"])
            return {"ids": res_ids, "documents": docs, "metadatas": metas}
        return _MemoryCollection.get(hitl_coll, where=where, include=include)

    hitl_coll.get = _get_by_ids  # type: ignore[method-assign]
    with (
        patch.object(rag_suggest, "get_chroma_collection", return_value=hitl_coll),
        patch.object(rag_store, "get_bm25_index", return_value=(None, [])),
        patch.object(rag_suggest, "query_relevant_chunks", side_effect=AssertionError("Should not re-query RAG on HITL direct fetch")),
        patch.object(rag_suggest, "has_gemini_api_key", return_value=False),
    ):
        hitl_res = rag_suggest.suggest_reference_answer(
            course_id="IT2030",
            question="Trình bày mô hình thác nước?",
            selected_chunk_ids=["IT2030::doc.pdf_chunk_7"],
            llm_model="mock",
        )
        assert hitl_res["used_chunk_ids"] == ["IT2030::doc.pdf_chunk_7"]
        assert len(hitl_res["rag_references"]) == 1


if __name__ == "__main__":
    test_defaults_and_onnx_safety()
    test_vietnamese_bm25_tokenization_and_provider_chunk_sizing()
    test_pptx_subfolder_resolution_and_fault_tolerant_indexing()
    test_secondary_query_grading_suggest_warnings_and_eval_metrics()
    test_cooperative_job_cancellation()
    test_phase1_rag_bugfixes()
    test_phase2_bilingual_expansion_diversity_and_hitl()
    print(">>> ALL RAG UPGRADE TESTS PASSED! <<<")
