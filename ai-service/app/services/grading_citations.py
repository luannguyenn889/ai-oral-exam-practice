"""Hỗ trợ chống nhiễu truy xuất RAG và hậu kiểm trích dẫn lỗi (Grounded Error Citations) khi chấm điểm.

Nhiệm vụ:
- `_build_ground_truth_secondary_query`: Tạo truy vấn phụ từ Đáp án mẫu + Rubric thay vì transcript SV.
- `_format_indexed_rag_context`: Đánh mã [REF-1], [REF-2]... kèm tên tài liệu, mục và số trang.
- `_resolve_error_citations`: Hậu kiểm `ref_index` của LLM và gắn metadata thật từ ChromaDB để chống ảo giác.
- `GEMINI_RUBRIC_EVALUATION_SCHEMA`: JSON Schema cho Gemini Structured Output khi chấm bài.
"""

from __future__ import annotations

from typing import Any, Optional
import re
import unicodedata

from app.schemas.eval_schema import ErrorCitation


def _fold_for_quote_match(text: str) -> str:
    """Chuẩn hóa bỏ dấu tiếng Việt, thường hóa và gọn dấu câu để chịu lỗi OCR nhẹ."""
    raw = (text or "").replace("đ", "d").replace("Đ", "D")
    nfd = unicodedata.normalize("NFD", raw)
    no_marks = "".join(ch for ch in nfd if unicodedata.category(ch) != "Mn")
    alnum = re.sub(r"[^a-zA-Z0-9]+", " ", no_marks.lower())
    return " ".join(alnum.split())


def quote_matches_source(quote: str, source_text: str) -> bool:
    """Kiểm tra `quote` xuất hiện trong `source_text` (ưu tiên khớp nguyên văn, fallback bỏ dấu OCR)."""
    q_norm = " ".join((quote or "").split())
    if not q_norm:
        return False
    s_norm = " ".join((source_text or "").split())
    if q_norm in s_norm:
        return True
    q_folded = _fold_for_quote_match(q_norm)
    if len(q_folded) < 6:
        return False
    return q_folded in _fold_for_quote_match(s_norm)

GEMINI_RUBRIC_EVALUATION_SCHEMA = {
    "type": "OBJECT",
    "properties": {
        "summary": {
            "type": "STRING",
            "description": "Nhận xét chung chi tiết về tính logic, độ chính xác kiến thức và cách diễn đạt",
        },
        "criteria": {
            "type": "ARRAY",
            "description": "Kết quả chấm điểm chi tiết cho từng tiêu chí trong Rubric",
            "items": {
                "type": "OBJECT",
                "properties": {
                    "criterion_id": {
                        "type": "STRING",
                        "description": "Mã tiêu chí (giữ nguyên từ danh sách Rubric đầu vào)",
                    },
                    "score": {
                        "type": "NUMBER",
                        "description": "Điểm đạt được của tiêu chí này (không vượt quá max_score)",
                    },
                    "evidence": {
                        "type": "STRING",
                        "description": "Câu hoặc cụm từ trích nguyên văn từ câu trả lời của sinh viên làm bằng chứng",
                    },
                    "missing_or_incorrect": {
                        "type": "ARRAY",
                        "items": {"type": "STRING"},
                        "description": "Danh sách các ý còn thiếu hoặc trả lời sai ở tiêu chí này",
                    },
                    "error_citations": {
                        "type": "ARRAY",
                        "description": (
                            "Danh sách đối chứng chi tiết cho từng ý sinh viên trả lời SAI hoặc THIẾU ở tiêu chí này, "
                            "gắn chỉ số ref_index [REF-k] và câu gốc từ giáo trình RAG"
                        ),
                        "items": {
                            "type": "OBJECT",
                            "properties": {
                                "error_type": {
                                    "type": "STRING",
                                    "enum": ["incorrect", "missing"],
                                    "description": "'incorrect' nếu SV nói sai/nhầm lẫn kiến thức; 'missing' nếu SV bỏ sót ý quan trọng",
                                },
                                "student_claim": {
                                    "type": "STRING",
                                    "description": "Trích nguyên văn mệnh đề SV nói sai từ transcript (để chuỗi rỗng '' nếu error_type='missing')",
                                },
                                "correction": {
                                    "type": "STRING",
                                    "description": "Giải thích ngắn gọn kiến thức đúng cần đính chính hoặc bổ sung",
                                },
                                "ref_index": {
                                    "type": "INTEGER",
                                    "description": "Số thứ tự k của đoạn [REF-k] trong RAG Context chứng minh kiến thức đúng (0 nếu không có đoạn RAG phù hợp)",
                                },
                                "evidence_quote": {
                                    "type": "STRING",
                                    "description": "Trích nguyên văn 1-2 câu gốc từ đoạn [REF-k] trong RAG Context (để rỗng nếu ref_index=0)",
                                },
                            },
                            "required": [
                                "error_type",
                                "student_claim",
                                "correction",
                                "ref_index",
                                "evidence_quote",
                            ],
                        },
                    },
                    "feedback": {
                        "type": "STRING",
                        "description": "Nhận xét ngắn gọn cho tiêu chí này",
                    },
                },
                "required": [
                    "criterion_id",
                    "score",
                    "evidence",
                    "missing_or_incorrect",
                    "error_citations",
                    "feedback",
                ],
            },
        },
        "strengths": {
            "type": "ARRAY",
            "items": {"type": "STRING"},
            "description": "Danh sách 3 điểm mạnh cụ thể",
        },
        "weaknesses": {
            "type": "ARRAY",
            "items": {"type": "STRING"},
            "description": "Danh sách 3 điểm yếu hoặc thiếu sót cụ thể so với giáo trình/tài liệu chuẩn",
        },
        "improvements": {
            "type": "ARRAY",
            "items": {"type": "STRING"},
            "description": "Danh sách 2-3 gợi ý cải thiện để sinh viên đạt điểm tốt hơn",
        },
        "uncertainty_notes": {
            "type": "ARRAY",
            "items": {"type": "STRING"},
            "description": "Ghi chú nếu câu trả lời mơ hồ hoặc cần giảng viên xem lại",
        },
        "needs_human_review": {
            "type": "BOOLEAN",
            "description": "True nếu câu trả lời quá mơ hồ hoặc có mâu thuẫn cần giảng viên chấm lại",
        },
    },
    "required": [
        "summary",
        "criteria",
        "strengths",
        "weaknesses",
        "improvements",
        "uncertainty_notes",
        "needs_human_review",
    ],
}


def build_ground_truth_secondary_query(
    reference_answer: str,
    rubric_items: list[dict[str, Any]],
) -> Optional[str]:
    """Tạo truy vấn phụ cho RAG từ Đáp án mẫu + Rubric (nguồn chuẩn), không dùng transcript SV."""
    parts: list[str] = []
    if reference_answer and reference_answer.strip():
        parts.append(reference_answer.strip()[:240])
    rubric_snippets: list[str] = []
    for item in rubric_items[:4]:
        name = str(item.get("name") or "").strip()
        desc = str(item.get("description") or "").strip()
        if name:
            rubric_snippets.append(f"{name}: {desc[:80]}" if desc else name)
    if rubric_snippets:
        parts.append(" | ".join(rubric_snippets))
    combined = " — ".join(parts).strip()
    return combined[:360] if combined else None


def format_indexed_rag_context(rag_chunks: list[dict[str, Any]]) -> str:
    """Định dạng ngữ cảnh RAG có gắn mã [REF-1], [REF-2]... kèm tên tài liệu, mục và số trang."""
    if not rag_chunks:
        return ""
    blocks: list[str] = []
    for idx, chunk in enumerate(rag_chunks, start=1):
        source = str(chunk.get("source") or "Không rõ")
        section = str(chunk.get("section_title") or "").strip()
        p_start = chunk.get("page_start")
        p_end = chunk.get("page_end")
        loc_parts = [f"Nguồn: {source}"]
        if section:
            loc_parts.append(f"Mục: {section}")
        if p_start is not None:
            page_label = (
                f"Trang {p_start}-{p_end}"
                if p_end is not None and p_end != p_start
                else f"Trang {p_start}"
            )
            loc_parts.append(page_label)
        text = str(chunk.get("text") or "").strip()
        blocks.append(f"[REF-{idx}] ({' | '.join(loc_parts)})\n{text}")
    return "\n\n".join(blocks)


def resolve_error_citations(
    raw_citations: Any,
    rag_chunks: list[dict[str, Any]],
) -> list[ErrorCitation]:
    """Hậu kiểm & gắn metadata thật từ ChromaDB cho từng ErrorCitation (chống ảo giác nguồn/trang)."""
    if not isinstance(raw_citations, list):
        return []
    resolved: list[ErrorCitation] = []
    for item in raw_citations:
        if not isinstance(item, dict):
            continue
        raw_type = str(item.get("error_type") or "incorrect").strip().lower()
        error_type = "missing" if raw_type == "missing" else "incorrect"
        student_claim = str(item.get("student_claim") or "").strip()
        correction = str(item.get("correction") or "").strip()
        evidence_quote = str(item.get("evidence_quote") or "").strip()
        if not correction and not student_claim:
            continue

        ref_idx_val: Optional[int] = None
        try:
            parsed_idx = int(item.get("ref_index") or 0)
            if 1 <= parsed_idx <= len(rag_chunks):
                ref_idx_val = parsed_idx
        except (TypeError, ValueError):
            ref_idx_val = None

        chunk_id: Optional[str] = None
        source = ""
        section_title = ""
        page_start: Optional[int] = None
        page_end: Optional[int] = None
        if ref_idx_val is not None:
            matched_chunk = rag_chunks[ref_idx_val - 1]
            source_text = " ".join(str(matched_chunk.get("text") or "").split())
            evidence_quote = " ".join(evidence_quote.split())
            if not quote_matches_source(evidence_quote, source_text):
                ref_idx_val = None

        if ref_idx_val is not None:
            matched_chunk = rag_chunks[ref_idx_val - 1]
            chunk_id = str(matched_chunk.get("id") or "") or None
            source = str(matched_chunk.get("source") or "Không rõ")
            section_title = str(matched_chunk.get("section_title") or "").strip()
            page_start = matched_chunk.get("page_start")
            page_end = matched_chunk.get("page_end")
        else:
            evidence_quote = ""

        resolved.append(
            ErrorCitation(
                error_type=error_type,
                student_claim=student_claim if error_type == "incorrect" else "",
                correction=correction,
                ref_index=ref_idx_val,
                chunk_id=chunk_id,
                source=source,
                section_title=section_title,
                page_start=page_start,
                page_end=page_end,
                evidence_quote=evidence_quote,
            )
        )
    return resolved
