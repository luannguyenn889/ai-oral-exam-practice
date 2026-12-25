"""Kiểm thử các nâng cấp Advanced RAG: Conversational Query Rewriting, Query Decomposition,
Corrective RAG (CRAG), Neighbor Expansion trong Chat và Generation Evaluation Metrics.
"""

import sys
from pathlib import Path

AI_SERVICE_ROOT = Path(__file__).resolve().parents[1]
if str(AI_SERVICE_ROOT) not in sys.path:
    sys.path.insert(0, str(AI_SERVICE_ROOT))

from app.services.rag import chat as rag_chat  # noqa: E402
from app.services.rag import corrective_retriever, eval_metrics, generation_eval, query_rewriter  # noqa: E402
from app.services.rag import store as rag_store  # noqa: E402


def test_conversational_query_rewrite_heuristic_and_skip() -> None:
    history = [
        {"role": "user", "content": "Mô hình Agile trong kỹ nghệ phần mềm là gì?"},
        {"role": "assistant", "content": "Agile là phương pháp phát triển phần mềm lặp tăng trưởng."},
    ]

    # Câu hỏi nối tiếp có đại từ 'nó' -> phải viết lại
    assert query_rewriter.needs_conversational_rewrite("Ưu nhược điểm của nó là gì?", history) is True
    rewritten = query_rewriter.rewrite_conversational_query(
        "Ưu nhược điểm của nó là gì?",
        history=history,
        allow_llm=False,
    )
    assert "Agile" in rewritten
    assert "Ưu nhược điểm" in rewritten

    # Câu hỏi độc lập, dài, không phụ thuộc ngữ cảnh -> giữ nguyên
    standalone = "Kiến trúc Microservices khác gì so với Monolithic trong thiết kế hệ thống phân tán?"
    assert query_rewriter.needs_conversational_rewrite(standalone, history) is False
    assert (
        query_rewriter.rewrite_conversational_query(standalone, history=history, allow_llm=False)
        == standalone
    )


def test_query_decomposition_comparison_and_multi_question() -> None:
    vi_parts = query_rewriter.decompose_query(
        "So sánh mô hình Agile và mô hình Waterfall trong thực tế?",
        allow_llm=False,
    )
    assert len(vi_parts) == 3
    assert "Agile" in vi_parts[1]
    assert "Waterfall" in vi_parts[2]

    en_parts = query_rewriter.decompose_query(
        "Compare Scrum and Kanban",
        allow_llm=False,
    )
    assert len(en_parts) == 3
    assert en_parts[1].lower() == "scrum"
    assert en_parts[2].lower() == "kanban"

    multi_q = query_rewriter.decompose_query(
        "Kiểm thử đơn vị là gì? Kiểm thử tích hợp hoạt động ra sao?",
        allow_llm=False,
    )
    assert len(multi_q) == 2


def test_corrective_rag_multi_query_and_retry(monkeypatch) -> None:
    calls: list[dict[str, object]] = []
    rerank_calls: list[list[list[str]]] = []

    class _FakeReranker:
        def predict(self, pairs):
            rerank_calls.append(pairs)
            return [0.85 if "agile" in str(p[1]).lower() else 0.78 for p in pairs]

    monkeypatch.setattr(rag_store, "get_reranker_model", lambda provider=None: _FakeReranker())
    monkeypatch.setattr(corrective_retriever, "_attach_neighbor_context", lambda *args, **kwargs: None)

    def _fake_retriever(**kwargs):
        calls.append(kwargs)
        q = str(kwargs["query_text"]).lower()
        if "waterfall" in q and "agile" not in q:
            return [
                {
                    "id": "c_waterfall",
                    "text": "Waterfall là mô hình tuần tự theo từng pha cố định.",
                    "source": "gt.pdf",
                    "index": 2,
                    "section_title": "2.1 Waterfall",
                    "dense_sim": 0.72,
                }
            ]
        if "agile" in q and "waterfall" not in q:
            return [
                {
                    "id": "c_agile",
                    "text": "Agile nhấn mạnh phản hồi nhanh và phát triển lặp.",
                    "source": "gt.pdf",
                    "index": 5,
                    "section_title": "2.2 Agile",
                    "dense_sim": 0.75,
                }
            ]
        return []

    result = corrective_retriever.retrieve_with_advanced_rag(
        query_text="So sánh Agile và Waterfall",
        course_id="IT3020",
        top_k=4,
        allow_llm=False,
        embedding_provider="local",
        retriever_fn=_fake_retriever,
    )
    ids = {c["id"] for c in result["chunks"]}
    assert ids == {"c_agile", "c_waterfall"}
    assert result["confidence"] == "high"
    assert result["retried"] is False
    # Các truy vấn con KHÔNG chạy rerank hoặc ghép chunk liền kề lặp lại
    assert len(calls) == 3
    assert all(call["use_rerank"] is False for call in calls)
    assert all(call["expand_neighbors"] is False for call in calls)
    # Cross-Encoder Reranker chỉ chạy DUY NHẤT 1 lần sau khi gộp RRF
    assert len(rerank_calls) == 1
    assert len(rerank_calls[0]) == 2


def test_grading_service_decomposes_comparison_and_reranks_once(monkeypatch) -> None:
    from app.schemas.eval_schema import EvaluationRequest, RagConfig
    from app.services import grading_service, rag_service

    calls: list[dict[str, object]] = []
    rerank_calls: list[int] = []

    class _FakeReranker:
        def predict(self, pairs):
            rerank_calls.append(len(pairs))
            return [0.90 - 0.05 * i for i in range(len(pairs))]

    def _fake_query_relevant_chunks(**kwargs):
        calls.append(kwargs)
        q = str(kwargs["query_text"]).lower()
        if "waterfall" in q and "agile" not in q:
            return [
                {
                    "id": "g_wf",
                    "text": "Waterfall là mô hình phát triển tuần tự.",
                    "source": "se.pdf",
                    "index": 1,
                    "section_title": "1.1 Waterfall",
                    "dense_sim": 0.82,
                }
            ]
        if "agile" in q and "waterfall" not in q:
            return [
                {
                    "id": "g_ag",
                    "text": "Agile ưu tiên vòng lặp ngắn và phản hồi nhanh.",
                    "source": "se.pdf",
                    "index": 4,
                    "section_title": "1.2 Agile",
                    "dense_sim": 0.84,
                }
            ]
        return []

    monkeypatch.setattr(rag_service, "query_relevant_chunks", _fake_query_relevant_chunks)
    monkeypatch.setattr(rag_store, "get_reranker_model", lambda provider=None: _FakeReranker())
    monkeypatch.setattr(grading_service, "_attach_neighbor_context", lambda *args, **kwargs: None)

    req = EvaluationRequest(
        course_id="IT3020",
        question="So sánh Agile và Waterfall",
        reference_answer="Agile linh hoạt theo sprint, Waterfall tuần tự từng pha.",
        transcript="Agile làm theo từng vòng lặp ngắn còn Waterfall làm tuần tự.",
        rag_config=RagConfig(enabled=True, top_k=3, use_rerank=True, expand_neighbors=True),
        llm_model="mock",
    )
    resp = grading_service.evaluate_oral_answer(req)

    assert len(calls) == 3
    assert all(call["use_rerank"] is False for call in calls)
    assert all(call["expand_neighbors"] is False for call in calls)
    assert bool(calls[0]["secondary_query"]) is True
    assert calls[1]["secondary_query"] is None
    assert calls[2]["secondary_query"] is None
    assert rerank_calls == [2]
    assert {r.chunk_id for r in resp.rag_references} == {"g_ag", "g_wf"}


def test_corrective_rag_retries_when_round_one_empty() -> None:
    seen_queries: list[str] = []

    def _fake_retriever(**kwargs):
        q = str(kwargs["query_text"])
        seen_queries.append(q)
        # Vòng 1 chứa từ thừa 'hãy giải thích ngắn gọn ... là gì' -> giả lập không ra kết quả
        if "giải thích ngắn gọn" in q.lower():
            return []
        return [
            {
                "id": "c_scrum",
                "text": "Scrum gồm Product Owner, Scrum Master và Development Team.",
                "source": "gt.pdf",
                "index": 10,
                "section_title": "3.1 Scrum",
                "dense_sim": 0.68,
            }
        ]

    result = corrective_retriever.retrieve_with_advanced_rag(
        query_text="Hãy giải thích ngắn gọn Scrum Master là gì?",
        course_id="IT3020",
        top_k=4,
        allow_llm=False,
        embedding_provider="local",
        retriever_fn=_fake_retriever,
    )
    assert result["retried"] is True
    assert len(seen_queries) == 2
    assert len(result["chunks"]) == 1
    assert result["chunks"][0]["id"] == "c_scrum"
    assert result["confidence"] == "high"


def test_chat_uses_expanded_text_and_history_rewrite(monkeypatch) -> None:
    captured_kwargs: list[dict[str, object]] = []

    def _fake_query_relevant_chunks(**kwargs):
        captured_kwargs.append(kwargs)
        return [
            {
                "id": "c1",
                "text": "[2.1 Agile]\nAgile phát triển phần mềm theo từng vòng lặp ngắn.",
                "neighbor_references": [
                    {"id": "c0", "source": "Sommerville.pdf", "page_start": 41,
                     "text": "Đoạn trước bổ sung ngữ cảnh về quy trình linh hoạt."},
                    {"id": "c2", "source": "Sommerville.pdf", "page_start": 44,
                     "text": "Đoạn sau giải thích ưu điểm thích ứng thay đổi yêu cầu."},
                ],
                "source": "Sommerville.pdf",
                "section_title": "2.1 Agile",
                "page_start": 42,
                "page_end": 43,
                "dense_sim": 0.90,
            }
        ]

    monkeypatch.setattr(rag_chat, "query_relevant_chunks", _fake_query_relevant_chunks)

    blocks, citations = rag_chat._format_rag_blocks_and_citations(
        rag_chat.chunks_with_neighbor_references(_fake_query_relevant_chunks(query_text="test"))
    )
    assert "Đoạn trước bổ sung ngữ cảnh" in blocks
    assert "Đoạn sau giải thích ưu điểm" in blocks
    assert "Đoạn trước bổ sung ngữ cảnh" not in citations[0]["snippet"]
    assert citations[1]["page_start"] == 41
    assert citations[2]["page_start"] == 44

    captured_kwargs.clear()
    res = rag_chat.chat_with_rag_assistant(
        message="Ưu nhược điểm của nó là gì?",
        history=[{"role": "user", "content": "Mô hình Agile là gì?"}],
        course_id="IT3020",
        use_rag=True,
        llm_model="mock",
    )
    assert res["used_rag"] is True
    assert len(res["citations"]) == 1
    assert captured_kwargs[0]["expand_neighbors"] is True
    assert captured_kwargs[0]["top_k"] == 4
    assert "Agile" in str(captured_kwargs[0]["query_text"])


def test_generation_eval_metrics_and_end_to_end() -> None:
    contexts = [
        "Mô hình Waterfall tiến hành tuần tự từ phân tích yêu cầu, thiết kế, cài đặt đến kiểm thử.",
        "Mô hình Agile chia dự án thành các Sprint ngắn và khuyến khích phản hồi liên tục từ khách hàng.",
    ]
    grounded_answer = (
        "Waterfall thực hiện tuần tự từ phân tích yêu cầu, thiết kế, cài đặt đến kiểm thử. "
        "Ngược lại, Agile chia dự án thành các Sprint ngắn và nhận phản hồi liên tục từ khách hàng."
    )
    hallucinated_answer = (
        "Bóng đá châu Âu có giải vô địch diễn ra bốn năm một lần với nhiều đội tuyển tham dự."
    )

    faith_good = eval_metrics.compute_faithfulness(grounded_answer, contexts)
    faith_bad = eval_metrics.compute_faithfulness(hallucinated_answer, contexts)
    assert faith_good >= 0.8
    assert faith_bad == 0.0

    rel_good = generation_eval.compute_answer_relevance(
        "So sánh Waterfall và Agile",
        grounded_answer,
        expected_terms=["Waterfall", "Agile", "Sprint"],
    )
    rel_bad = generation_eval.compute_answer_relevance(
        "So sánh Waterfall và Agile",
        hallucinated_answer,
        expected_terms=["Waterfall", "Agile", "Sprint"],
    )
    assert rel_good >= 0.85
    assert rel_bad < 0.2

    util = eval_metrics.compute_context_utilization(grounded_answer, contexts)
    assert util == 1.0

    report = eval_metrics.evaluate_rag_end_to_end(
        cases=[{"query": "So sánh Waterfall và Agile", "expected_terms": ["Waterfall", "Agile"]}],
        pipeline=lambda q: {
            "reply": grounded_answer,
            "chunks": [{"text": contexts[0]}, {"text": contexts[1]}],
        },
        k=2,
    )
    assert report["total_cases"] == 1
    assert report["recall_at_k"] == 1.0
    assert report["faithfulness"] >= 0.8
    assert report["answer_relevance"] >= 0.8
    assert report["context_utilization"] == 1.0
