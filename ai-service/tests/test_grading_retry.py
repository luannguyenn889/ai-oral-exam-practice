"""Unit tests cho cơ chế retry có kiểm soát của grading_llm và error handling ở router."""

from __future__ import annotations

import json

import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.schemas.grading_output import GradingOutputInvalidError
from app.services import grading_service
from app.services.grading_llm import generate_validated_grading

SAMPLE_RUBRIC = [
    {"criterion_id": "C1", "name": "Khái niệm", "max_score": 4.0},
    {"criterion_id": "C2", "name": "Nguyên lý", "max_score": 6.0},
]

SAMPLE_CHUNKS = [
    {
        "id": "chunk-1",
        "source": "MangMayTinh.pdf",
        "text": "UDP là giao thức truyền tải không tin cậy và không thiết lập kết nối.",
    }
]


def _make_payload(
    *,
    c1_score: float = 3.0,
    c2_score: float = 5.0,
    include_c2: bool = True,
    ref_index: int = 1,
    evidence_quote: str = "UDP là giao thức truyền tải không tin cậy",
) -> dict:
    criteria = [
        {
            "criterion_id": "C1",
            "score": c1_score,
            "evidence": "UDP không kết nối",
            "missing_or_incorrect": [],
            "error_citations": [
                {
                    "error_type": "incorrect",
                    "student_claim": "UDP tin cậy",
                    "correction": "UDP không tin cậy",
                    "ref_index": ref_index,
                    "evidence_quote": evidence_quote,
                }
            ],
            "feedback": "Nhận xét C1.",
        }
    ]
    if include_c2:
        criteria.append(
            {
                "criterion_id": "C2",
                "score": c2_score,
                "evidence": "Ví dụ streaming",
                "missing_or_incorrect": [],
                "error_citations": [],
                "feedback": "Nhận xét C2.",
            }
        )
    return {
        "summary": "Tóm tắt bài làm.",
        "criteria": criteria,
        "strengths": ["Rõ ràng"],
        "weaknesses": ["Nhầm khái niệm"],
        "improvements": ["Xem lại giáo trình"],
        "uncertainty_notes": [],
        "needs_human_review": False,
    }


def test_retry_recovers_from_rubric_overflow_and_missing_criterion():
    responses = [
        json.dumps(_make_payload(c1_score=5.0, include_c2=False), ensure_ascii=False),
        json.dumps(_make_payload(c1_score=3.0, c2_score=5.0), ensure_ascii=False),
    ]
    prompts_seen: list[str] = []

    def fake_caller(_model: str, prompt: str) -> str:
        prompts_seen.append(prompt)
        return responses[len(prompts_seen) - 1]

    result, attempts = generate_validated_grading(
        llm_model="gemini-3.5-flash-lite",
        prompt="Base prompt",
        rubric_items=SAMPLE_RUBRIC,
        rag_chunks=SAMPLE_CHUNKS,
        max_retries=2,
        llm_caller=fake_caller,
    )
    assert attempts == 2
    assert result.criteria[0].score == 3.0
    assert result.criteria[1].score == 5.0
    assert "PHẢN HỒI SỬA LỖI" in prompts_seen[1]
    assert "C1" in prompts_seen[1] and "C2" in prompts_seen[1]


def test_retry_recovers_from_invalid_citation_when_enabled():
    responses = [
        json.dumps(
            _make_payload(ref_index=9, evidence_quote="Trích dẫn bịa đặt"),
            ensure_ascii=False,
        ),
        json.dumps(
            _make_payload(
                ref_index=1,
                evidence_quote="UDP là giao thức truyền tải không tin cậy",
            ),
            ensure_ascii=False,
        ),
    ]
    prompts_seen: list[str] = []

    def fake_caller(_model: str, prompt: str) -> str:
        prompts_seen.append(prompt)
        return responses[len(prompts_seen) - 1]

    result, attempts = generate_validated_grading(
        llm_model="gemini-3.5-flash-lite",
        prompt="Base prompt",
        rubric_items=SAMPLE_RUBRIC,
        rag_chunks=SAMPLE_CHUNKS,
        max_retries=2,
        retry_on_invalid_citations=True,
        llm_caller=fake_caller,
    )
    assert attempts == 2
    assert result.criteria[0].error_citations[0].ref_index == 1
    assert "ref_index=9" in prompts_seen[1]


def test_retry_exhaustion_raises_controlled_error():
    call_count = 0

    def always_bad_citation(_model: str, _prompt: str) -> str:
        nonlocal call_count
        call_count += 1
        return json.dumps(
            _make_payload(ref_index=1, evidence_quote="Không tồn tại trong chunk"),
            ensure_ascii=False,
        )

    with pytest.raises(GradingOutputInvalidError) as exc_info:
        generate_validated_grading(
            llm_model="gemini-3.5-flash-lite",
            prompt="Base prompt",
            rubric_items=SAMPLE_RUBRIC,
            rag_chunks=SAMPLE_CHUNKS,
            max_retries=2,
            retry_on_invalid_citations=True,
            llm_caller=always_bad_citation,
        )

    err = exc_info.value
    assert call_count == 3
    assert err.code == "GRADING_OUTPUT_INVALID"
    assert err.attempts == 3
    assert err.retryable is True


def test_provider_error_does_not_trigger_validation_retry():
    call_count = 0

    def quota_error(_model: str, _prompt: str) -> str:
        nonlocal call_count
        call_count += 1
        raise RuntimeError("429 RESOURCE_EXHAUSTED")

    with pytest.raises(RuntimeError, match="429"):
        generate_validated_grading(
            llm_model="gemini-3.5-flash-lite",
            prompt="Base prompt",
            rubric_items=SAMPLE_RUBRIC,
            rag_chunks=SAMPLE_CHUNKS,
            max_retries=2,
            llm_caller=quota_error,
        )

    assert call_count == 1


def test_evaluations_endpoint_returns_502_on_grading_output_invalid(monkeypatch):
    def fake_evaluate(_request, on_progress=None):
        raise GradingOutputInvalidError(
            "Hệ thống chưa thể hoàn tất đánh giá.",
            attempts=3,
            validation_errors=["Sai trích dẫn"],
        )

    monkeypatch.setattr(grading_service, "evaluate_oral_answer", fake_evaluate)
    client = TestClient(app)
    resp = client.post(
        "/ai/evaluations",
        json={
            "course_id": "IT2030",
            "question": "UDP là gì?",
            "transcript": "UDP là giao thức truyền tải.",
            "rubric": [{"criterion_id": "C1", "name": "Khái niệm", "max_score": 10.0}],
            "rag_config": {"enabled": False},
            "llm_model": "gemini-3.5-flash-lite",
        },
    )
    assert resp.status_code == 502
    assert resp.json() == {
        "code": "GRADING_OUTPUT_INVALID",
        "message": "Hệ thống chưa thể hoàn tất đánh giá.",
        "retryable": True,
        "attempts": 3,
    }
