"""Unit tests độc lập cho bộ khung đánh giá khoa học `scripts/scientific_eval/`."""

from __future__ import annotations

import sys
from pathlib import Path

AI_SERVICE_ROOT = Path(__file__).resolve().parents[2]
if str(AI_SERVICE_ROOT) not in sys.path:
    sys.path.insert(0, str(AI_SERVICE_ROOT))

from scripts.scientific_eval.dataset import (
    export_grading_sheet,
    load_questions_file,
    stratified_sample,
)
from scripts.scientific_eval.metrics import (
    compute_context_precision,
    compute_context_recall,
    compute_cross_encoder_retrieval_metrics,
    compute_cross_lingual_retrieval_metrics,
    compute_hit_rate_at_k,
    compute_mae,
    compute_mrr_at_k,
    compute_pearson_r,
    compute_qwk,
    compute_rmse,
    evaluate_grading_alignment,
    extract_expected_terms,
)
from scripts.scientific_eval.reporting import generate_markdown_report


def test_retrieval_metrics_basic() -> None:
    expected = ["Waterfall", "thác nước", "đặc tả", "kiểm thử"]
    chunks = [
        "Đoạn nhiễu không liên quan gì đến câu hỏi.",
        "Mô hình Waterfall (thác nước) thực hiện tuần tự từ đặc tả đến thiết kế.",
        "Giai đoạn kiểm thử đơn vị và tích hợp diễn ra sau lập trình.",
    ]
    assert compute_hit_rate_at_k(chunks, expected, k=3) == 1.0
    assert compute_hit_rate_at_k(chunks, expected, k=1) == 0.0
    assert compute_mrr_at_k(chunks, expected, k=3) == 0.5
    assert compute_context_recall(chunks, expected, k=3) == 1.0
    # Với 4 expected terms và ngưỡng 25% (>=1 term): rank 2 (P@2=1/2) & rank 3 (P@3=2/3) -> AP = (0.5 + 2/3)/2 = 0.5833
    assert compute_context_precision(chunks, expected, k=3) == 0.5833
    # Nếu rank 3 hoàn toàn nhiễu -> chỉ rank 2 liên quan -> AP = 1/2 = 0.5
    chunks_noisy_tail = [chunks[0], chunks[1], "Nội dung hoàn toàn ngoài lề về thời tiết."]
    assert compute_context_precision(chunks_noisy_tail, expected, k=3) == 0.5


def test_grading_metrics_perfect_and_offset() -> None:
    y_true = [2.0, 5.0, 7.5, 9.0, 10.0]
    assert compute_mae(y_true, y_true) == 0.0
    assert compute_rmse(y_true, y_true) == 0.0
    assert compute_pearson_r(y_true, y_true)["r"] == 1.0
    assert compute_qwk(y_true, y_true) == 1.0

    y_pred = [2.5, 5.5, 7.0, 8.5, 9.5]
    stats = evaluate_grading_alignment(y_true, y_pred)
    assert stats["mae"] == 0.5
    assert stats["rmse"] == 0.5
    assert stats["pearson_r"] > 0.98
    assert stats["qwk"] > 0.95
    assert stats["within_0_5_pt_rate"] == 1.0


def test_load_52_questions_csv_and_export_sheet(tmp_path: Path) -> None:
    csv_path = AI_SERVICE_ROOT / "data" / "eval" / "cnpm_questions_52.csv"
    items = load_questions_file(csv_path)
    assert len(items) == 52
    assert items[0]["id"] == 1
    assert items[-1]["id"] == 52
    assert len({x["chapter"] for x in items}) == 4
    assert all(len(x["expected_terms"]) >= 2 for x in items)

    sample30 = stratified_sample(items, sample_size=30, seed=42)
    assert len(sample30) == 30
    assert len({x["chapter"] for x in sample30}) == 4

    out_xlsx = export_grading_sheet(items, tmp_path / "sheet.xlsx", sample_size=20)
    assert out_xlsx.exists()


def test_extract_expected_terms_bilingual() -> None:
    terms = extract_expected_terms(
        "Scrum Team gồm những ai?",
        "Scrum Team gồm Product Owner, Scrum Master và Development Team.",
    )
    lowered = [t.lower() for t in terms]
    assert any("scrum" in t for t in lowered)
    assert any("product owner" in t for t in lowered)


def test_cross_lingual_retrieval_metrics_with_mock_embedder() -> None:
    # Mô phỏng đoạn tiếng Anh Sommerville khớp ngữ nghĩa với đáp án tiếng Việt
    chunks = [
        "Irrelevant paragraph about weather.",
        "Software engineering is an engineering discipline concerned with all aspects of software production.",
    ]
    ref_vi = "Công nghệ phần mềm là lĩnh vực kỹ thuật quan tâm đến mọi khía cạnh sản xuất phần mềm."

    def fake_embed(texts: list[str], task: str) -> list[list[float]]:
        vecs = []
        for t in texts:
            if "weather" in t.lower():
                vecs.append([0.0, 1.0])
            else:
                vecs.append([1.0, 0.0])
        return vecs

    res = compute_cross_lingual_retrieval_metrics(
        retrieved_texts=chunks,
        reference_answer=ref_vi,
        expected_terms=["công nghệ", "kỹ thuật"],
        k=2,
        embed_fn=fake_embed,
        chunk_sim_threshold=0.78,
        claim_sim_threshold=0.78,
    )
    assert res["hit_rate"] == 1.0
    assert res["mrr"] == 0.5
    assert res["context_precision"] == 0.5
    assert res["context_recall"] == 1.0


def test_cross_encoder_retrieval_metrics_with_mock_scorer() -> None:
    chunks = [
        "Irrelevant paragraph about weather.",
        "Software engineering is an engineering discipline concerned with all aspects of software production.",
    ]
    ref_vi = "Công nghệ phần mềm là lĩnh vực kỹ thuật. Nó quan tâm đến mọi khía cạnh sản xuất phần mềm."

    def fake_score(pairs: list[tuple[str, str]]) -> list[float]:
        return [-3.0 if "weather" in b.lower() else 2.5 for _, b in pairs]

    res = compute_cross_encoder_retrieval_metrics(
        retrieved_texts=chunks,
        reference_answer=ref_vi,
        k=2,
        score_pairs_fn=fake_score,
    )
    assert res["hit_rate"] == 1.0
    assert res["mrr"] == 0.5
    assert res["context_precision"] == 0.5
    assert res["context_recall"] == 1.0
    assert res["judge"] == "cross_encoder"


def test_report_generation_with_charts(tmp_path: Path) -> None:
    retrieval = {
        "course_id": "CNPM",
        "top_k": 5,
        "summary": {
            "dense": {"n_questions": 52, "context_recall": 0.72, "context_precision": 0.68, "hit_rate_at_k": 0.85, "mrr_at_k": 0.71, "noise_rate_at_k": 0.04, "faithfulness": 0.81},
            "bm25": {"n_questions": 52, "context_recall": 0.66, "context_precision": 0.61, "hit_rate_at_k": 0.79, "mrr_at_k": 0.65, "noise_rate_at_k": 0.08, "faithfulness": 0.77},
            "hybrid": {"n_questions": 52, "context_recall": 0.86, "context_precision": 0.82, "hit_rate_at_k": 0.94, "mrr_at_k": 0.84, "noise_rate_at_k": 0.02, "faithfulness": 0.91},
        },
    }
    chunk = {
        "sample_size": 30,
        "chars_per_token": 4.0,
        "tokenizer_source": "test",
        "results": [
            {"chunk_size_tokens": 256, "overlap_tokens": 38, "total_chunks": 1200, "context_recall": 0.74, "context_precision": 0.79, "hit_rate_at_k": 0.87, "mrr_at_k": 0.76, "mae": 0.82},
            {"chunk_size_tokens": 512, "overlap_tokens": 77, "total_chunks": 620, "context_recall": 0.88, "context_precision": 0.84, "hit_rate_at_k": 0.95, "mrr_at_k": 0.86, "mae": 0.51},
            {"chunk_size_tokens": 768, "overlap_tokens": 115, "total_chunks": 430, "context_recall": 0.85, "context_precision": 0.77, "hit_rate_at_k": 0.93, "mrr_at_k": 0.80, "mae": 0.64},
            {"chunk_size_tokens": 1024, "overlap_tokens": 154, "total_chunks": 320, "context_recall": 0.80, "context_precision": 0.70, "hit_rate_at_k": 0.90, "mrr_at_k": 0.73, "mae": 0.79},
        ],
    }
    grading = {
        "llm_model": "gemini-3.5-flash-lite",
        "use_rag": True,
        "summary": {"n_samples": 4, "mae": 0.5, "rmse": 0.5, "pearson_r": 0.98, "pearson_p_value": 0.001, "qwk": 0.95, "within_0_5_pt_rate": 0.75, "within_1_0_pt_rate": 1.0},
        "details": [
            {"lecturer_score": 2.5, "ai_score": 3.0},
            {"lecturer_score": 5.5, "ai_score": 5.0},
            {"lecturer_score": 7.5, "ai_score": 8.0},
            {"lecturer_score": 9.0, "ai_score": 8.5},
        ],
    }
    report = generate_markdown_report(tmp_path, retrieval_data=retrieval, chunk_data=chunk, grading_data=grading)
    assert report.exists()
    assert (tmp_path / "fig1_retrieval_comparison.png").exists()
    assert (tmp_path / "fig2_chunk_size_ablation.png").exists()
    assert (tmp_path / "fig3_ai_vs_lecturer_scatter.png").exists()


def test_bloom_classification_and_chart(tmp_path: Path) -> None:
    from scripts.scientific_eval.dataset import classify_bloom_level

    assert classify_bloom_level("Công nghệ phần mềm là gì?").startswith("1.")
    assert classify_bloom_level("Trình bày mục đích của thiết kế kiến trúc").startswith("2.")
    assert classify_bloom_level("Hãy cho ví dụ về yêu cầu chức năng").startswith("3.")
    assert classify_bloom_level("Phân biệt yêu cầu chức năng và phi chức năng").startswith("4.")
    assert classify_bloom_level("Nêu ưu điểm và hạn chế của mô hình Thác nước").startswith("5.")

    items = [
        {"id": 1, "question": "Công nghệ phần mềm là gì?"},
        {"id": 2, "question": "Phân biệt yêu cầu chức năng và phi chức năng"},
    ]
    retrieval = {
        "course_id": "CNPM",
        "top_k": 5,
        "summary": {
            "dense": {"n_questions": 2, "context_recall": 0.4, "context_precision": 0.5, "hit_rate_at_k": 0.5, "mrr_at_k": 0.5, "noise_rate_at_k": 0.0, "faithfulness": 0.8},
            "hybrid": {"n_questions": 2, "context_recall": 0.8, "context_precision": 0.8, "hit_rate_at_k": 1.0, "mrr_at_k": 0.9, "noise_rate_at_k": 0.0, "faithfulness": 0.95},
        },
        "details": {
            "dense": [
                {"id": 1, "context_recall": 0.5, "context_precision": 0.5, "hit_rate": 1.0, "mrr": 1.0, "faithfulness": 0.8},
                {"id": 2, "context_recall": 0.3, "context_precision": 0.5, "hit_rate": 0.0, "mrr": 0.0, "faithfulness": 0.8},
            ],
            "hybrid": [
                {"id": 1, "context_recall": 0.7, "context_precision": 0.8, "hit_rate": 1.0, "mrr": 1.0, "faithfulness": 0.95},
                {"id": 2, "context_recall": 0.9, "context_precision": 0.8, "hit_rate": 1.0, "mrr": 0.8, "faithfulness": 0.95},
            ],
        },
    }
    report = generate_markdown_report(tmp_path, retrieval_data=retrieval, benchmark_items=items)
    assert report.exists()
    assert (tmp_path / "bloom_analysis.json").exists()
    assert (tmp_path / "fig4_bloom_level_analysis.png").exists()
