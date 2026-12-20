"""Bộ kiểm thử tích hợp tự động cho AI Service (Integration & Unit Tests).

Nhiệm vụ:
- Kiểm tra trạng thái sức khỏe và cấu hình API key (/ai/health).
- Kiểm tra hàm clean_oral_query (lọc từ đệm nói miệng) và thuật toán chia nhỏ tài liệu (chunk_text, get_clean_overlap).
- Kiểm tra pipeline lập chỉ mục giáo trình vào ChromaDB và BM25 cho học phần IT2030.
- Kiểm tra tìm kiếm giáo trình Hybrid RAG (Dense + BM25 + RRF) đảm bảo trả đúng đoạn trích dẫn và điểm số.
- Kiểm tra pipeline nhận dạng giọng nói STT (Mock provider) và bước hiệu đính thuật ngữ CNTT bằng Gemini.
- Kiểm tra toàn trình endpoint chấm điểm (/ai/evaluations): gửi câu hỏi, rubric, transcript -> kiểm tra định dạng JSON và điểm số.
"""

import hashlib
import math
import uuid

import chromadb
import pytest
from fastapi.testclient import TestClient
import requests

from app.config import settings
from app.main import app
from app.routers import rag_access
from app.services import rag_service, rate_limit, stt_service
from app.services.rag import question_generator as rag_question_generator
from app.services.rag import store as rag_store
from app.services.rag import suggest as rag_suggest
from app.services.rag.document_storage import LocalDocumentStorage, reset_document_storage

client = TestClient(app)
_REAL_REQUIRE_BEARER_HEADER = rag_access.require_bearer_header
_REAL_REQUIRE_AI_ACCESS = rag_access.require_ai_access

_SAMPLE_RAG_TEXTBOOK = (
    "# Chương 1: Xác minh (Verification) và Thẩm định (Validation)\n"
    "Verification (Xác minh) là quá trình kiểm tra xem phần mềm có được xây dựng đúng theo tài liệu đặc tả yêu cầu "
    "và thiết kế kỹ thuật hay không. Các kỹ thuật xác minh thường bao gồm duyệt mã nguồn, kiểm tra tĩnh và phân tích thiết kế "
    "nhằm phát hiện lỗi sớm trước khi chạy chương trình.\n\n"
    "Validation (Thẩm định) là quá trình đánh giá phần mềm trong hoặc cuối giai đoạn phát triển để đảm bảo sản phẩm "
    "đáp ứng đúng nhu cầu thực tế và kỳ vọng của người dùng cuối. Thẩm định thường thực hiện thông qua kiểm thử động, "
    "kiểm thử chấp nhận người dùng (UAT) và chạy thử nghiệm trên kịch bản nghiệp vụ thực tế.\n\n"
    "# Chương 2: Kiểm thử hộp đen và Kiểm thử hộp trắng\n"
    "Kiểm thử phần mềm gồm hai nhóm phương pháp cơ bản là kiểm thử hộp đen (Black-box Testing) và kiểm thử hộp trắng "
    "(White-box Testing). Kiểm thử hộp đen tập trung vào đầu vào và đầu ra dựa trên đặc tả chức năng mà không cần biết "
    "cấu trúc mã nguồn bên trong, sử dụng kỹ thuật phân vùng tương đương và phân tích giá trị biên.\n\n"
    "Kiểm thử hộp trắng kiểm tra trực tiếp cấu trúc bên trong của mã nguồn, luồng điều khiển và các nhánh rẽ điều kiện. "
    "Mục tiêu của kiểm thử hộp trắng là đạt độ bao phủ câu lệnh, độ bao phủ nhánh và độ bao phủ đường dẫn để phát hiện "
    "các lỗi logic ẩn sâu trong thuật toán.\n\n"
    "# Chương 3: Kiểm thử hồi quy và Quy trình phát triển phần mềm\n"
    "Kiểm thử hồi quy (Regression Testing) được thực hiện sau mỗi lần sửa lỗi hoặc bổ sung tính năng nhằm chắc chắn rằng "
    "những thay đổi mới không làm hỏng các chức năng đã hoạt động ổn định trước đó. Trong quy trình Agile và Scrum, "
    "kiểm thử hồi quy tự động giúp đội ngũ bàn giao sản phẩm liên tục qua từng Sprint.\n\n"
    "Mô hình thác nước (Waterfall) triển khai phần mềm theo các pha tuần tự gồm phân tích yêu cầu, thiết kế hệ thống, "
    "lập trình, kiểm thử và bảo trì. Ngược lại, các phương pháp linh hoạt như Agile nhấn mạnh phản hồi sớm từ khách hàng, "
    "phát triển lặp tăng trưởng và thích ứng nhanh với thay đổi yêu cầu trong kiểm thử phần mềm.\n"
)


def _fake_embed_texts(texts: list[str], **_kwargs) -> list[list[float]]:
    """Sinh vector 16 chiều tất định mô phỏng thang cosine kiểu E5 (khớp từ khóa > 0.82, lệch chủ đề ~0.66)."""
    dim = 16
    vectors: list[list[float]] = []
    for text in texts:
        token_vec = [0.0] * (dim - 1)
        tokens = rag_service.tokenize_text(text or "")
        for token in tokens:
            bucket = int(hashlib.md5(token.encode("utf-8")).hexdigest()[:8], 16) % (dim - 1)
            token_vec[bucket] += 1.0
        tok_norm = math.sqrt(sum(v * v for v in token_vec))
        if tok_norm > 0:
            token_vec = [v / tok_norm for v in token_vec]
        raw = [1.4, *token_vec]
        total_norm = math.sqrt(sum(v * v for v in raw)) or 1.0
        vectors.append([v / total_norm for v in raw])
    return vectors


@pytest.fixture
def isolated_rag_env(tmp_path, monkeypatch):
    """Cô lập thư mục giáo trình tạm, ChromaDB Ephemeral và fake embedding/reranker cho test tích hợp."""
    course_code = "IT2030"
    docs_root = tmp_path / "documents"
    course_dir = docs_root / course_code
    course_dir.mkdir(parents=True, exist_ok=True)
    (course_dir / "GiaoTrinh_KiemThu_PhanMem.txt").write_text(_SAMPLE_RAG_TEXTBOOK, encoding="utf-8")

    monkeypatch.setattr(settings, "documents_dir", str(docs_root))
    reset_document_storage(LocalDocumentStorage())

    collection = chromadb.EphemeralClient().get_or_create_collection(
        name=f"ai_service_test_{uuid.uuid4().hex}",
        metadata={"hnsw:space": "cosine"},
    )
    monkeypatch.setattr(rag_store, "get_chroma_collection", lambda provider=None: collection)
    monkeypatch.setattr(rag_question_generator, "get_chroma_collection", lambda provider=None: collection)
    monkeypatch.setattr(rag_suggest, "get_chroma_collection", lambda provider=None: collection)
    monkeypatch.setattr(rag_store, "embed_texts", _fake_embed_texts)
    monkeypatch.setattr(rag_store, "get_reranker_model", lambda **_kwargs: None)

    rag_service.invalidate_bm25_cache(clear_empty_cache=True)
    try:
        yield course_code
    finally:
        rag_service.invalidate_bm25_cache(clear_empty_cache=True)
        reset_document_storage(None)


@pytest.fixture
def indexed_rag_course(isolated_rag_env):
    """Lập chỉ mục sẵn học phần mẫu trên ChromaDB tạm cho các endpoint phụ thuộc RAG."""
    res = rag_service.index_documents(course_id=isolated_rag_env, force_reindex=True)
    assert res["total_chunks"] >= 2
    return isolated_rag_env


class _FakeAuthResponse:
    def __init__(self, status_code: int, payload: dict | None = None):
        self.status_code = status_code
        self._payload = payload or {}

    def json(self):
        return self._payload

    def raise_for_status(self):
        if self.status_code >= 400:
            raise requests.HTTPError(f"HTTP {self.status_code}")


def _resolve_sample_course_id() -> str:
    docs_root = settings.resolved_documents_dir
    if docs_root.is_dir():
        preferred = ("CNPM", "IT3020", "IT2030", "IT", "SOFTWAREIT")
        for code in preferred:
            d = docs_root / code
            if d.is_dir() and any(f.is_file() for f in d.iterdir()):
                return code
        for d in sorted(docs_root.iterdir()):
            if d.is_dir() and any(f.is_file() for f in d.iterdir()):
                return d.name
    return "IT2030"


def test_health_endpoint():
    response = client.get("/ai/health")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "UP"
    assert data["service"] == "ai-service"
    assert data["gemini_key_configured"] is True
    assert data["groq_key_configured"] is True


def test_clean_oral_query_and_chunking():
    raw_query = "Dạ thưa thầy theo em nghĩ Verification là kiểm tra đặc tả thiết kế ạ"
    cleaned = rag_service.clean_oral_query(raw_query)
    assert "dạ" not in cleaned.lower()
    assert "thưa thầy" not in cleaned.lower()
    assert "Verification" in cleaned

    sample_text = (
        "Verification (Xác minh) là quá trình kiểm tra xem phần mềm có được xây dựng đúng theo tài liệu đặc tả yêu cầu và thiết kế hay không.\n"
        * 6
    )
    chunks = rag_service.chunk_text(sample_text, source_name="sample.txt", course_id="IT2030")
    assert len(chunks) >= 2
    assert all(c["course_id"] == "IT2030" for c in chunks)
    assert all(c["id"].startswith("IT2030::sample.txt_chunk_") for c in chunks)


def test_rag_index_status_and_hybrid_search(isolated_rag_env):
    course_code = isolated_rag_env
    idx_resp = client.post(
        "/ai/rag/index",
        json={"course_id": course_code, "force_reindex": False},
    )
    assert idx_resp.status_code == 200
    idx_data = idx_resp.json()
    assert idx_data["course_id"] == course_code
    assert idx_data["total_files"] >= 1
    assert idx_data["total_chunks"] > 0

    status_resp = client.get("/ai/rag/status", params={"course_id": course_code})
    assert status_resp.status_code == 200
    status_data = status_resp.json()
    assert status_data["status"] == "ready"
    assert status_data["hybrid_bm25_active"] is True

    # Kiểm tra tìm kiếm Hybrid (Dense + BM25 + RRF)
    search_resp = client.post(
        "/ai/rag/search",
        json={
            "course_id": course_code,
            "query_text": "Dạ thưa thầy kiểm thử phần mềm Verification và Validation khác nhau thế nào ạ?",
            "top_k": 3,
            "search_mode": "hybrid",
            "use_rerank": False,
        },
    )
    assert search_resp.status_code == 200
    search_data = search_resp.json()
    assert len(search_data["results"]) > 0
    assert all(r["course_id"] == course_code for r in search_data["results"])
    assert search_data["results"][0]["rrf_score"] > 0

    # Kiểm tra cô lập theo học phần (học phần chưa có tài liệu phải trả về rỗng)
    empty_status = client.get("/ai/rag/status", params={"course_id": "EMPTY_COURSE_999"})
    assert empty_status.status_code == 200
    assert empty_status.json()["total_chunks"] == 0


def test_transcriptions_and_evaluations_contract(indexed_rag_course):
    stt_resp = client.post(
        "/ai/transcriptions",
        json={
            "audio_path": "non_existent_for_mock.wav",
            "question_text": "Trình bày 4 tính chất của lập trình hướng đối tượng (OOP).",
            "rubric_summary": "Đóng gói, Kế thừa, Đa hình, Trừu tượng",
            "stt_provider": "mock",
            "enable_spell_correction": False,
        },
    )
    assert stt_resp.status_code == 200
    stt_data = stt_resp.json()
    assert "raw_transcript" in stt_data
    assert "corrected_transcript" in stt_data

    eval_resp = client.post(
        "/ai/evaluations",
        json={
            "session_id": "test-session-001",
            "course_id": indexed_rag_course,
            "question": "Phân biệt Verification và Validation trong kiểm thử phần mềm.",
            "reference_answer": "Verification kiểm tra sản phẩm có đúng đặc tả không; Validation kiểm tra sản phẩm có đúng nhu cầu khách hàng không.",
            "transcript": "Dạ thưa thầy verification là kiểm tra xem mình làm có đúng tài liệu thiết kế không, còn validation là kiểm tra xem phần mềm có đúng ý người dùng cần không ạ.",
            "rubric": [
                {
                    "criterion_id": "c1",
                    "name": "Định nghĩa Verification",
                    "description": "Nêu được Verification là đối chiếu với đặc tả/thiết kế",
                    "max_score": 4.0,
                },
                {
                    "criterion_id": "c2",
                    "name": "Định nghĩa Validation",
                    "description": "Nêu được Validation là đối chiếu với nhu cầu thực tế của người dùng",
                    "max_score": 4.0,
                },
                {
                    "criterion_id": "c3",
                    "name": "Ví dụ minh họa",
                    "description": "Nêu được ít nhất 1 ví dụ thực tế",
                    "max_score": 2.0,
                },
            ],
            "rag_config": {"enabled": True, "search_mode": "hybrid", "top_k": 3},
            "llm_model": "mock",
        },
    )
    assert eval_resp.status_code == 200
    eval_data = eval_resp.json()
    assert eval_data["max_score"] == 10.0
    assert len(eval_data["criteria"]) == 3
    assert len(eval_data["rag_references"]) > 0
    assert eval_data["total_score"] == round(sum(c["score"] for c in eval_data["criteria"]), 2)


def test_hitl_suggest_reference_answer(indexed_rag_course):
    """Kiểm tra luồng Human-in-the-loop: AI khởi tạo Đáp án mẫu + Tham chiếu RAG + lọc đoạn nhiễu."""
    resp = client.post(
        "/ai/rag/suggest-answer",
        json={
            "course_id": indexed_rag_course,
            "question": "Phân biệt Verification và Validation trong kiểm thử phần mềm.",
            "topic": "Kiểm thử phần mềm",
            "top_k": 3,
            "search_mode": "hybrid",
            "include_rubric": True,
            "llm_model": "mock",
        },
    )
    assert resp.status_code == 200
    data = resp.json()
    assert data["status"] == "ai_draft"
    assert data["answer_style"] == "presentation"
    assert len(data["sample_answer"].strip()) > 20
    assert len(data["suggested_criteria"]) >= 3
    assert abs(sum(c["max_score"] for c in data["suggested_criteria"]) - 10.0) <= 0.1
    assert "Human-in-the-loop" in data["notice"] or "Giảng viên" in data["notice"]

    # Nếu có đoạn RAG, kiểm tra lọc selected_chunk_ids (giảng viên loại bỏ đoạn nhiễu)
    if data["rag_references"]:
        kept_id = data["rag_references"][0]["chunk_id"]
        filtered_resp = client.post(
            "/ai/rag/suggest-answer",
            json={
                "course_id": indexed_rag_course,
                "question": "Phân biệt Verification và Validation trong kiểm thử phần mềm.",
                "top_k": 3,
                "selected_chunk_ids": [kept_id],
                "llm_model": "mock",
            },
        )
        assert filtered_resp.status_code == 200
        filtered_data = filtered_resp.json()
        assert filtered_data["used_chunk_ids"] == [kept_id]


def test_hitl_suggest_reference_answer_styles(indexed_rag_course):
    """Kiểm tra AI sinh đáp án mẫu theo 3 mức độ: short / presentation / detailed."""
    expected_markers = {
        "short": "Trả lời ngắn",
        "presentation": "Trả lời trình bày",
        "detailed": "Trả lời dài",
    }
    answers: dict[str, str] = {}
    for style, marker in expected_markers.items():
        resp = client.post(
            "/ai/rag/suggest-answer",
            json={
                "course_id": indexed_rag_course,
                "question": "Trình bày cơ chế kiểm thử hộp đen và hộp trắng trong phát triển phần mềm.",
                "topic": "Kiểm thử phần mềm",
                "answer_style": style,
                "top_k": 3,
                "llm_model": "mock",
            },
        )
        assert resp.status_code == 200
        data = resp.json()
        assert data["answer_style"] == style
        assert marker in data["sample_answer"]
        answers[style] = data["sample_answer"]

    assert answers["short"] != answers["presentation"]
    assert answers["presentation"] != answers["detailed"]

    invalid_resp = client.post(
        "/ai/rag/suggest-answer",
        json={
            "course_id": "IT2030",
            "question": "Kiểm thử hồi quy là gì?",
            "answer_style": "unknown_style",
            "llm_model": "mock",
        },
    )
    assert invalid_resp.status_code == 422


def test_grading_grounded_error_citations_and_query_isolation():
    """Kiểm tra Mục 3: không dùng transcript sai để query RAG + hậu kiểm error_citations chống ảo giác."""
    from app.services.grading_service import (
        _build_ground_truth_secondary_query,
        _resolve_error_citations,
    )

    sec_query = _build_ground_truth_secondary_query(
        "Verification kiểm tra xây dựng đúng sản phẩm, Validation kiểm tra đúng yêu cầu người dùng.",
        [{"name": "Phân biệt khái niệm", "description": "Nêu đúng Verification vs Validation"}],
    )
    assert sec_query is not None
    assert "Verification" in sec_query
    assert "Phân biệt khái niệm" in sec_query

    fake_chunks = [
        {
            "id": "chunk-1",
            "source": "GiaoTrinh_CNPM.pdf",
            "section_title": "Chương 5: Kiểm thử phần mềm",
            "page_start": 42,
            "page_end": 43,
            "text": "Verification đảm bảo sản phẩm được xây dựng đúng theo đặc tả kỹ thuật.",
        }
    ]
    resolved = _resolve_error_citations(
        [
            {
                "error_type": "incorrect",
                "student_claim": "Verification là kiểm thử với người dùng cuối",
                "correction": "Đó là Validation; Verification kiểm tra theo đặc tả kỹ thuật.",
                "ref_index": 1,
                "evidence_quote": "Verification đảm bảo sản phẩm được xây dựng đúng theo đặc tả kỹ thuật.",
            },
            {
                "error_type": "missing",
                "student_claim": "",
                "correction": "Thiếu ví dụ minh họa.",
                "ref_index": 99,  # Out of range -> phải bị xóa ref_index & quote để chống ảo giác
                "evidence_quote": "Câu trích dẫn bịa đặt",
            },
        ],
        fake_chunks,
    )
    assert len(resolved) == 2
    assert resolved[0].ref_index == 1
    assert resolved[0].source == "GiaoTrinh_CNPM.pdf"
    assert resolved[0].section_title == "Chương 5: Kiểm thử phần mềm"
    assert resolved[0].page_start == 42
    assert resolved[0].page_end == 43
    assert resolved[1].ref_index is None
    assert resolved[1].source == ""
    assert resolved[1].evidence_quote == ""


def test_generate_questions_from_rag(indexed_rag_course):
    """Kiểm tra Mục 2: AI sinh bộ câu hỏi vấn đáp + đáp án mẫu + Rubric từ tài liệu RAG."""
    course_code = indexed_rag_course
    resp = client.post(
        "/ai/questions/generate-from-rag",
        json={
            "course_id": course_code,
            "topic": "Kiểm thử phần mềm",
            "num_questions": 3,
            "difficulty": "mixed",
            "answer_style": "short",
            "include_rubric": True,
            "llm_model": "mock",
        },
    )
    assert resp.status_code == 200
    data = resp.json()
    assert data["total_detected"] == 3
    assert data["error_count"] == 0
    assert len(data["questions"]) == 3
    for q in data["questions"]:
        assert q["ai_generated_answer"] is True
        assert q["ai_generated_rubric"] is True
        assert "Trả lời ngắn" in q["sample_answer"]
        assert abs(q["total_score"] - 10.0) <= 0.1
        assert len(q["source_citations"]) >= 1

    # Học phần chưa lập chỉ mục RAG phải trả 400 rõ ràng
    empty_resp = client.post(
        "/ai/questions/generate-from-rag",
        json={
            "course_id": "COURSE_KHONG_TON_TAI_999",
            "num_questions": 2,
            "llm_model": "mock",
        },
    )
    assert empty_resp.status_code == 400


def test_student_hint_two_levels(indexed_rag_course):
    """Kiểm tra Mục 5: Gợi ý trả lời 2 cấp độ (keywords & outline) cho Sinh viên."""
    kw_resp = client.post(
        "/ai/rag/student-hint",
        json={
            "course_id": indexed_rag_course,
            "question": "Phân biệt Verification và Validation trong kiểm thử phần mềm.",
            "topic": "Kiểm thử phần mềm",
            "rubric": [
                {"name": "Định nghĩa Verification", "description": "Kiểm tra theo đặc tả"},
                {"name": "Định nghĩa Validation", "description": "Kiểm tra nhu cầu người dùng"},
            ],
            "hint_level": "keywords",
            "llm_model": "mock",
        },
    )
    assert kw_resp.status_code == 200
    kw_data = kw_resp.json()
    assert kw_data["hint_level"] == "keywords"
    assert len(kw_data["keywords"]) >= 2
    assert kw_data["outline_steps"] == []

    outline_resp = client.post(
        "/ai/rag/student-hint",
        json={
            "course_id": indexed_rag_course,
            "question": "Phân biệt Verification và Validation trong kiểm thử phần mềm.",
            "topic": "Kiểm thử phần mềm",
            "rubric": [
                {"name": "Định nghĩa Verification", "description": "Kiểm tra theo đặc tả"},
                {"name": "Định nghĩa Validation", "description": "Kiểm tra nhu cầu người dùng"},
            ],
            "hint_level": "outline",
            "llm_model": "mock",
        },
    )
    assert outline_resp.status_code == 200
    outline_data = outline_resp.json()
    assert outline_data["hint_level"] == "outline"
    assert len(outline_data["keywords"]) >= 2
    assert len(outline_data["outline_steps"]) >= 3


def test_rag_chat_assistant_roles(indexed_rag_course):
    """Kiểm tra Trợ lý Chatbot AI kết hợp RAG theo vai trò Sinh viên & Giảng viên."""
    course_code = indexed_rag_course
    student_resp = client.post(
        "/ai/rag/chat",
        json={
            "message": "Giải thích ngắn gọn khái niệm kiểm thử phần mềm.",
            "user_role": "student",
            "course_id": course_code,
            "use_rag": True,
            "in_exam_room": False,
            "llm_model": "mock",
        },
    )
    assert student_resp.status_code == 200
    s_data = student_resp.json()
    assert len(s_data["reply"].strip()) > 10
    assert s_data["used_rag"] is True
    assert len(s_data["citations"]) >= 1

    instructor_resp = client.post(
        "/ai/rag/chat",
        json={
            "message": "Đề xuất 2 câu hỏi phụ về mô hình Thác nước.",
            "user_role": "instructor",
            "course_id": None,
            "use_rag": False,
            "llm_model": "mock",
        },
    )
    assert instructor_resp.status_code == 200
    i_data = instructor_resp.json()
    assert i_data["used_rag"] is False
    assert "giảng viên" in i_data["reply"].lower()


def test_stt_security_auth_and_limits(monkeypatch, tmp_path):
    """Kiểm tra xác thực JWT, phân quyền, path traversal, quota và giới hạn tài nguyên cho STT."""
    monkeypatch.setattr(rag_access, "require_bearer_header", _REAL_REQUIRE_BEARER_HEADER)
    monkeypatch.setattr(rag_access, "require_ai_access", _REAL_REQUIRE_AI_ACCESS)
    monkeypatch.setattr(settings, "audio_dir", str(tmp_path / "audio"))
    (tmp_path / "audio").mkdir(parents=True, exist_ok=True)

    called = {"pipeline": 0, "groq": 0, "gemini_correct": 0}

    def _spy_pipeline(*args, **kwargs):
        called["pipeline"] += 1
        return {
            "raw_transcript": "raw",
            "corrected_transcript": "corrected",
            "duration_seconds": 1.0,
            "stt_model": "mock-stt",
            "correction_model": "disabled",
            "processing_time_ms": 5,
        }

    def _spy_groq(*args, **kwargs):
        called["groq"] += 1
        return "groq text"

    def _spy_correct(*args, **kwargs):
        called["gemini_correct"] += 1
        return "corrected text"

    monkeypatch.setattr(stt_service, "run_transcription_pipeline", _spy_pipeline)
    monkeypatch.setattr(stt_service, "transcribe_with_groq", _spy_groq)
    monkeypatch.setattr(stt_service, "correct_transcript_with_gemini", _spy_correct)

    # 1. Không có JWT -> 401 trên cả 4 endpoint STT & không gọi AI bên ngoài
    assert client.post("/ai/transcriptions", json={"audio_path": "a.wav", "stt_provider": "mock"}).status_code == 401
    assert (
        client.post(
            "/ai/transcriptions/upload",
            files={"file": ("a.webm", b"audio-bytes", "audio/webm")},
            data={"stt_provider": "groq"},
        ).status_code
        == 401
    )
    assert (
        client.post(
            "/ai/transcriptions/upload/stream",
            files={"file": ("a.webm", b"audio-bytes", "audio/webm")},
            data={"course_id": "CNPM", "stt_provider": "groq"},
        ).status_code
        == 401
    )
    assert client.post("/ai/transcriptions/correct", json={"transcript": "xin chao"}).status_code == 401
    assert called == {"pipeline": 0, "groq": 0, "gemini_correct": 0}

    # 2. JWT hết hạn hoặc giả mạo (backend trả 401) -> 401 & không gọi AI bên ngoài
    monkeypatch.setattr(rag_access.requests, "get", lambda *a, **kw: _FakeAuthResponse(401))
    assert (
        client.post(
            "/ai/transcriptions/upload",
            files={"file": ("a.webm", b"audio-bytes", "audio/webm")},
            headers={"Authorization": "Bearer expired-or-forged-token"},
        ).status_code
        == 401
    )
    assert (
        client.post(
            "/ai/transcriptions/correct",
            json={"transcript": "xin chao"},
            headers={"Authorization": "Bearer expired-or-forged-token"},
        ).status_code
        == 401
    )
    assert called == {"pipeline": 0, "groq": 0, "gemini_correct": 0}

    # 3. Sinh viên gọi endpoint đọc file từ máy chủ (/ai/transcriptions) -> 403
    captured_ops: list[str] = []

    def _student_policy(*args, **kwargs):
        op = (kwargs.get("params") or {}).get("operation", "")
        captured_ops.append(op)
        if op == "internal":
            return _FakeAuthResponse(403)
        return _FakeAuthResponse(200, {"role": "student", "userId": "student-1"})

    monkeypatch.setattr(rag_access.requests, "get", _student_policy)
    forbidden_path = client.post(
        "/ai/transcriptions",
        json={"audio_path": "a.wav", "stt_provider": "mock"},
        headers={"Authorization": "Bearer student-token"},
    )
    assert forbidden_path.status_code == 403
    assert captured_ops[-1] == "internal"
    assert called["pipeline"] == 0

    # 4. Internal hợp lệ nhưng đường dẫn nằm ngoài thư mục audio -> 400
    monkeypatch.setattr(
        rag_access.requests,
        "get",
        lambda *a, **kw: _FakeAuthResponse(200, {"role": "internal", "userId": "svc-backend"}),
    )
    traversal = client.post(
        "/ai/transcriptions",
        json={"audio_path": "../../secret.wav", "stt_provider": "mock"},
        headers={"Authorization": "Bearer internal-token"},
    )
    assert traversal.status_code == 400
    assert called["pipeline"] == 0

    # 5. Sinh viên hợp lệ upload audio -> 200 (operation=speech)
    monkeypatch.setattr(rag_access.requests, "get", _student_policy)
    monkeypatch.setattr(settings, "rate_limit_stt_per_minute", 2)
    monkeypatch.setattr(settings, "rate_limit_stt_per_day", 10)
    ok_upload = client.post(
        "/ai/transcriptions/upload",
        files={"file": ("a.webm", b"audio-bytes", "audio/webm")},
        data={"stt_provider": "mock"},
        headers={"Authorization": "Bearer student-token"},
    )
    assert ok_upload.status_code == 200
    assert captured_ops[-1] == "speech"
    assert called["pipeline"] == 1

    # 6. Dùng chung hạn mức giữa /upload và /upload/stream -> lần 2 OK, lần 3 trả 429
    ok_stream = client.post(
        "/ai/transcriptions/upload/stream",
        files={"file": ("a.webm", b"audio-bytes", "audio/webm")},
        data={"course_id": "CNPM", "stt_provider": "mock"},
        headers={"Authorization": "Bearer student-token"},
    )
    assert ok_stream.status_code == 200
    assert called["pipeline"] == 2

    rate_limited = client.post(
        "/ai/transcriptions/upload",
        files={"file": ("a.webm", b"audio-bytes", "audio/webm")},
        data={"stt_provider": "mock"},
        headers={"Authorization": "Bearer student-token"},
    )
    assert rate_limited.status_code == 429
    assert called["pipeline"] == 2

    # 7. Upload vượt quá dung lượng cho phép -> 413 & không gọi pipeline
    rate_limit.reset_rate_limits()
    monkeypatch.setattr(settings, "max_audio_upload_mb", 1)
    oversized = client.post(
        "/ai/transcriptions/upload",
        files={"file": ("huge.webm", b"x" * (1024 * 1024 + 10), "audio/webm")},
        data={"stt_provider": "mock"},
        headers={"Authorization": "Bearer student-token"},
    )
    assert oversized.status_code == 413
    assert called["pipeline"] == 2

    # 8. Thời lượng vượt quá 5 phút -> 400 & không gọi pipeline
    rate_limit.reset_rate_limits()
    monkeypatch.setattr(settings, "max_audio_upload_mb", 25)
    monkeypatch.setattr(stt_service, "get_audio_duration", lambda _path: 301.0)
    too_long = client.post(
        "/ai/transcriptions/upload",
        files={"file": ("long.webm", b"audio-bytes", "audio/webm")},
        data={"stt_provider": "groq"},
        headers={"Authorization": "Bearer student-token"},
    )
    assert too_long.status_code == 400
    assert called["pipeline"] == 2

    # 9. Sửa lỗi vượt 10.000 ký tự -> 422 & không gọi Gemini
    too_many_chars = client.post(
        "/ai/transcriptions/correct",
        json={"transcript": "a" * 10001},
        headers={"Authorization": "Bearer student-token"},
    )
    assert too_many_chars.status_code == 422
    assert called["gemini_correct"] == 0

    # 10. Concurrency limit STT / tài khoản -> 429
    rate_limit.reset_rate_limits()
    monkeypatch.setattr(settings, "max_stt_concurrency_per_user", 2)
    rate_limit.acquire_stt_slot("user:student-1")
    rate_limit.acquire_stt_slot("user:student-1")
    try:
        busy = client.post(
            "/ai/transcriptions/upload",
            files={"file": ("a.webm", b"audio-bytes", "audio/webm")},
            data={"stt_provider": "mock"},
            headers={"Authorization": "Bearer student-token"},
        )
        assert busy.status_code == 429
        assert called["pipeline"] == 2
    finally:
        rate_limit.release_stt_slot("user:student-1")
        rate_limit.release_stt_slot("user:student-1")

    # 11. Backend xác thực ngừng hoạt động -> 503 & không gọi AI bên ngoài
    def _backend_down(*args, **kwargs):
        raise requests.ConnectionError("Backend down")

    monkeypatch.setattr(rag_access.requests, "get", _backend_down)
    down = client.post(
        "/ai/transcriptions/correct",
        json={"transcript": "xin chao"},
        headers={"Authorization": "Bearer student-token"},
    )
    assert down.status_code == 503
    assert called["gemini_correct"] == 0


if __name__ == "__main__":
    print("1/10 Testing /ai/health...")
    test_health_endpoint()
    print("2/10 Testing clean_oral_query & chunk_text...")
    test_clean_oral_query_and_chunking()
    print("3/10 Testing RAG indexing, status & Hybrid Search (IT2030)...")
    test_rag_index_status_and_hybrid_search()
    print("4/10 Testing Transcriptions & Evaluations contract...")
    test_transcriptions_and_evaluations_contract()
    print("5/10 Testing HITL suggest-answer with RAG...")
    test_hitl_suggest_reference_answer()
    print("6/10 Testing HITL suggest-answer 3 styles...")
    test_hitl_suggest_reference_answer_styles()
    print("7/10 Testing Grading grounded error citations...")
    test_grading_grounded_error_citations_and_query_isolation()
    print("8/10 Testing Generate questions from RAG...")
    test_generate_questions_from_rag()
    print("9/10 Testing Student hint two levels...")
    test_student_hint_two_levels()
    print("10/10 Testing RAG Chat assistant roles...")
    test_rag_chat_assistant_roles()
    print("ALL TESTS PASSED SUCCESSFULLY!")


