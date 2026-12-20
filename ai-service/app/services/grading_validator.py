"""Hậu kiểm cấu trúc JSON, quy tắc Rubric và trích dẫn RAG cho kết quả chấm điểm LLM.

Nhiệm vụ:
- `parse_llm_grading_output`: Phân tích chuỗi JSON trực tiếp bằng Pydantic (`model_validate_json`),
  không dùng regex tham lam và không thay thế dấu ngoặc kép cong Unicode toàn cục.
- `validate_against_rubric`: Đảm bảo đủ tiêu chí, không trùng/thừa `criterion_id`,
  và điểm từng tiêu chí nằm đúng trong khoảng `[0, max_score]` (không tự ép điểm).
- `validate_citation_references`: Kiểm tra `ref_index` tồn tại trong danh sách chunk RAG
  và `evidence_quote` thực sự xuất hiện trong nội dung đoạn `[REF-k]` tương ứng.
"""

from __future__ import annotations

import re
from typing import Any

from pydantic import ValidationError

from app.schemas.grading_output import LLMGradingOutput
from app.services.grading_citations import quote_matches_source

_OUTER_FENCE_RE = re.compile(r"^\s*```(?:json)?\s*\n([\s\S]*?)\n```\s*$", re.IGNORECASE)


def strip_markdown_json_fence(raw_text: str) -> str:
    """Chỉ gỡ cặp markdown code fence ngoài cùng (nếu Ollama bọc JSON trong ```json)."""
    cleaned = (raw_text or "").strip()
    match = _OUTER_FENCE_RE.match(cleaned)
    if match:
        return match.group(1).strip()
    return cleaned


def format_pydantic_errors(exc: ValidationError) -> list[str]:
    """Chuyển danh sách lỗi Pydantic thành thông điệp ngắn gọn gửi lại cho LLM."""
    lines: list[str] = []
    for err in exc.errors(include_url=False):
        loc = ".".join(str(part) for part in err.get("loc", ())) or "root"
        msg = str(err.get("msg") or "giá trị không hợp lệ")
        lines.append(f"Trường `{loc}`: {msg}")
    return lines or [str(exc)]


def parse_llm_grading_output(raw_text: str) -> LLMGradingOutput:
    """Parse và validate chuỗi JSON từ LLM bằng Pydantic `model_validate_json`."""
    cleaned = strip_markdown_json_fence(raw_text)
    if not cleaned:
        raise ValueError("Phản hồi JSON từ mô hình chấm điểm bị rỗng.")
    return LLMGradingOutput.model_validate_json(cleaned)


def validate_against_rubric(
    result: LLMGradingOutput,
    rubric_items: list[dict[str, Any]],
) -> None:
    """Kiểm tra kết quả LLM khớp chính xác với danh sách tiêu chí và thang điểm Rubric."""
    expected: dict[str, float] = {
        str(item["criterion_id"]): float(item["max_score"]) for item in rubric_items
    }
    received: set[str] = set()
    errors: list[str] = []

    for criterion in result.criteria:
        cid = criterion.criterion_id.strip()
        if cid in received:
            errors.append(f"Trùng criterion_id `{cid}`.")
            continue
        received.add(cid)

        if cid not in expected:
            errors.append(
                f"Tiêu chí `{cid}` không tồn tại trong Rubric (các mã hợp lệ: {sorted(expected)})."
            )
            continue

        max_score = expected[cid]
        if criterion.score > max_score:
            errors.append(
                f"Điểm tiêu chí `{cid}` là {criterion.score}, vượt quá mức tối đa {max_score}."
            )

    missing = sorted(set(expected) - received)
    if missing:
        errors.append(f"Thiếu đánh giá cho các tiêu chí Rubric: {missing}.")

    if errors:
        raise ValueError("\n".join(errors))


def _normalize_ws(text: str) -> str:
    return " ".join((text or "").split())


def validate_citation_references(
    result: LLMGradingOutput,
    rag_chunks: list[dict[str, Any]],
) -> list[str]:
    """Kiểm tra `ref_index` và `evidence_quote` có khớp với các đoạn `[REF-k]` đã truy xuất."""
    errors: list[str] = []
    max_ref = len(rag_chunks)

    for criterion in result.criteria:
        cid = criterion.criterion_id.strip()
        for idx, cit in enumerate(criterion.error_citations, start=1):
            ref_idx = cit.ref_index
            quote = _normalize_ws(cit.evidence_quote)

            if ref_idx == 0:
                if quote:
                    errors.append(
                        f"Trích dẫn #{idx} của tiêu chí `{cid}` có ref_index=0 nhưng vẫn chứa evidence_quote; "
                        "nếu không có nguồn phù hợp hãy đặt evidence_quote=''."
                    )
                continue

            if ref_idx < 1 or ref_idx > max_ref:
                if max_ref == 0:
                    errors.append(
                        f"Trích dẫn #{idx} của tiêu chí `{cid}` có ref_index={ref_idx} "
                        "nhưng không có đoạn RAG nào; bắt buộc đặt ref_index=0 và evidence_quote=''."
                    )
                else:
                    errors.append(
                        f"Trích dẫn #{idx} của tiêu chí `{cid}` có ref_index={ref_idx} không tồn tại "
                        f"(chỉ hợp lệ từ 1 đến {max_ref}, hoặc 0 nếu không có nguồn phù hợp)."
                    )
                continue

            chunk_text = _normalize_ws(str(rag_chunks[ref_idx - 1].get("text") or ""))
            if not quote:
                errors.append(
                    f"Trích dẫn #{idx} của tiêu chí `{cid}` tham chiếu [REF-{ref_idx}] "
                    "nhưng evidence_quote bị rỗng; hãy trích nguyên văn 1-2 câu từ [REF-k] "
                    "hoặc đặt ref_index=0."
                )
            elif not quote_matches_source(quote, chunk_text):
                errors.append(
                    f"Trích dẫn #{idx} của tiêu chí `{cid}` có evidence_quote không khớp nguyên văn "
                    f"với nội dung đoạn [REF-{ref_idx}]; hãy trích đúng nguyên văn từ [REF-{ref_idx}] "
                    "hoặc đặt ref_index=0 và evidence_quote=''."
                )

    return errors
