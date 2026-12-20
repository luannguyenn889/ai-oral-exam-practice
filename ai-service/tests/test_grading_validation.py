"""Unit tests cho schema LLMGradingOutput và grading_validator."""

from __future__ import annotations

import json

import pytest
from pydantic import ValidationError

from app.services.grading_validator import (
    parse_llm_grading_output,
    validate_against_rubric,
    validate_citation_references,
)

SAMPLE_RUBRIC = [
    {"criterion_id": "C1", "name": "Khái niệm", "max_score": 4.0},
    {"criterion_id": "C2", "name": "Nguyên lý", "max_score": 6.0},
]

SAMPLE_CHUNKS = [
    {
        "id": "chunk-1",
        "source": "MangMayTinh.pdf",
        "text": "UDP là giao thức truyền tải không tin cậy và không thiết lập kết nối trước khi truyền.",
    }
]


def _valid_payload() -> dict:
    return {
        "summary": "Sinh viên hiểu khái niệm cơ bản “UDP” rất rõ ràng.",
        "criteria": [
            {
                "criterion_id": "C1",
                "score": 3.5,
                "evidence": "UDP là giao thức không kết nối",
                "missing_or_incorrect": [],
                "error_citations": [
                    {
                        "error_type": "incorrect",
                        "student_claim": "UDP đảm bảo truyền tin cậy",
                        "correction": "UDP không đảm bảo truyền tin cậy.",
                        "ref_index": 1,
                        "evidence_quote": "UDP là giao thức truyền tải không tin cậy",
                    }
                ],
                "feedback": "Trình bày tốt nhưng nhầm lẫn về tính tin cậy.",
            },
            {
                "criterion_id": "C2",
                "score": 4,
                "evidence": "Ứng dụng trong streaming",
                "missing_or_incorrect": ["Thiếu giải thích header UDP"],
                "error_citations": [],
                "feedback": "Cần bổ sung cấu trúc header.",
            },
        ],
        "strengths": ["Nắm được ứng dụng thực tế"],
        "weaknesses": ["Nhầm đặc tính tin cậy"],
        "improvements": ["Ôn lại so sánh TCP và UDP"],
        "uncertainty_notes": [],
        "needs_human_review": False,
    }


def test_parse_valid_json_preserves_unicode_curly_quotes():
    raw = json.dumps(_valid_payload(), ensure_ascii=False)
    parsed = parse_llm_grading_output(raw)
    assert "“UDP”" in parsed.summary
    assert parsed.criteria[0].score == 3.5
    assert parsed.criteria[1].score == 4.0


def test_parse_strips_outer_markdown_json_fence():
    raw = "```json\n" + json.dumps(_valid_payload(), ensure_ascii=False) + "\n```"
    parsed = parse_llm_grading_output(raw)
    assert len(parsed.criteria) == 2


@pytest.mark.parametrize(
    "bad_raw",
    [
        "",
        "{",
        json.dumps(_valid_payload()) + " " + json.dumps(_valid_payload()),
    ],
)
def test_parse_rejects_broken_or_multi_object_json(bad_raw: str):
    with pytest.raises((ValidationError, ValueError)):
        parse_llm_grading_output(bad_raw)


def test_parse_rejects_string_score_negative_score_and_extra_field():
    payload = _valid_payload()
    payload["criteria"][0]["score"] = "tám điểm"
    with pytest.raises(ValidationError):
        parse_llm_grading_output(json.dumps(payload))

    payload = _valid_payload()
    payload["criteria"][0]["score"] = -1.0
    with pytest.raises(ValidationError):
        parse_llm_grading_output(json.dumps(payload))

    payload = _valid_payload()
    payload["score"] = 7.5  # Extra top-level field forbidden
    with pytest.raises(ValidationError):
        parse_llm_grading_output(json.dumps(payload))


def test_validate_against_rubric_accepts_valid_output():
    parsed = parse_llm_grading_output(json.dumps(_valid_payload(), ensure_ascii=False))
    validate_against_rubric(parsed, SAMPLE_RUBRIC)


def test_validate_against_rubric_detects_missing_duplicate_unknown_and_overflow():
    payload = _valid_payload()
    payload["criteria"] = [
        payload["criteria"][0],
        {**payload["criteria"][0], "score": 5.0},  # duplicate + overflow (max 4.0)
        {**payload["criteria"][1], "criterion_id": "C_FAKE"},  # unknown, C2 missing
    ]
    parsed = parse_llm_grading_output(json.dumps(payload, ensure_ascii=False))
    with pytest.raises(ValueError) as exc_info:
        validate_against_rubric(parsed, SAMPLE_RUBRIC)
    msg = str(exc_info.value)
    assert "Trùng criterion_id `C1`" in msg
    assert "C_FAKE" in msg
    assert "Thiếu đánh giá" in msg
    assert "C2" in msg


def test_validate_citation_references_valid_and_invalid():
    valid = parse_llm_grading_output(json.dumps(_valid_payload(), ensure_ascii=False))
    assert validate_citation_references(valid, SAMPLE_CHUNKS) == []

    # Out-of-range ref_index
    payload_oor = _valid_payload()
    payload_oor["criteria"][0]["error_citations"][0]["ref_index"] = 5
    parsed_oor = parse_llm_grading_output(json.dumps(payload_oor, ensure_ascii=False))
    errs_oor = validate_citation_references(parsed_oor, SAMPLE_CHUNKS)
    assert len(errs_oor) == 1
    assert "ref_index=5" in errs_oor[0]

    # Fabricated evidence_quote not in chunk
    payload_bad_quote = _valid_payload()
    payload_bad_quote["criteria"][0]["error_citations"][0]["evidence_quote"] = (
        "Câu trích dẫn hoàn toàn bịa đặt."
    )
    parsed_bad_quote = parse_llm_grading_output(json.dumps(payload_bad_quote, ensure_ascii=False))
    errs_quote = validate_citation_references(parsed_bad_quote, SAMPLE_CHUNKS)
    assert len(errs_quote) == 1
    assert "không khớp nguyên văn" in errs_quote[0]

    # ref_index=0 with non-empty quote
    payload_orphan = _valid_payload()
    payload_orphan["criteria"][0]["error_citations"][0]["ref_index"] = 0
    parsed_orphan = parse_llm_grading_output(json.dumps(payload_orphan, ensure_ascii=False))
    errs_orphan = validate_citation_references(parsed_orphan, SAMPLE_CHUNKS)
    assert len(errs_orphan) == 1
    assert "ref_index=0" in errs_orphan[0]


def test_validate_citation_tolerates_vietnamese_ocr_diacritics():
    ocr_chunks = [
        {
            "id": "ocr-1",
            "source": "GiaoTrinh_CNPM.pdf",
            "text": "Giáo trình này trình bay những van dé cơ bản sau đây của kỹ nghệ phan mém.",
        }
    ]
    payload = _valid_payload()
    payload["criteria"][0]["error_citations"][0]["evidence_quote"] = (
        "Giáo trình này trình bày những vấn đề cơ bản sau đây của kỹ nghệ phần mềm."
    )
    parsed = parse_llm_grading_output(json.dumps(payload, ensure_ascii=False))
    assert validate_citation_references(parsed, ocr_chunks) == []


def test_chat_normalize_and_renumber_inline_refs():
    from app.services.rag.chat import _normalize_and_renumber_refs

    citations = [
        {"source": "Doc.pdf", "page_start": 189},
        {"source": "Doc.pdf", "page_start": 230},
        {"source": "Doc.pdf", "page_start": 190},
    ]
    raw = (
        "- Đối tượng: Các môđun mã lệnh hoặc mã nguồn [REF-1], REF-3.\n"
        "- Ràng buộc: Thiếu nguồn lực, [REF-9].\n"
        "- Tổng hợp: Kết hợp (REF-3, REF-1) ,."
    )
    cleaned, selected = _normalize_and_renumber_refs(raw, citations)
    assert "REF-3" not in cleaned
    assert "REF-9" not in cleaned
    assert ",." not in cleaned
    # Only refs 1 and 3 were valid -> renumbered to [REF-1] and [REF-2]
    assert len(selected) == 2
    assert selected[0]["page_start"] == 189
    assert selected[1]["page_start"] == 190
    assert "mã nguồn [REF-1] [REF-2]." in cleaned
    assert "Thiếu nguồn lực." in cleaned
    assert "Kết hợp [REF-2] [REF-1]." in cleaned


