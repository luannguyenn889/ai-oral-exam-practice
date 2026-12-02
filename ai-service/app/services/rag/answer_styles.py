"""Cấu hình 3 mức độ đáp án mẫu (short / presentation / detailed) và chuẩn hóa tiêu chí Rubric.

Dùng chung cho cả:
- `rag.suggest`: AI gợi ý đáp án mẫu & Rubric cho từng câu hỏi.
- `rag.question_generator`: AI sinh bộ câu hỏi vấn đáp từ giáo trình RAG.
"""

from __future__ import annotations

from typing import Any, Optional

from app.services.extractor.common import _clean_html_to_text

DEFAULT_ANSWER_STYLE = "presentation"

ANSWER_STYLE_PROFILES: dict[str, dict[str, str]] = {
    "short": {
        "label": "Trả lời ngắn",
        "schema_desc": (
            "Đáp án mẫu mức Trả lời ngắn bằng văn bản thuần (50-100 từ, 3-5 gạch đầu dòng '- ' "
            "chốt thẳng khái niệm/từ khóa cốt lõi cho câu hỏi kiểm tra nhanh, súc tích, không diễn giải dài, "
            "bám sát giáo trình được cung cấp, tuyệt đối không chứa thẻ HTML)"
        ),
        "prompt_guidance": (
            "- Phong cách: TRẢ LỜI NGẮN (dùng cho câu hỏi kiểm tra nhanh kiến thức cốt lõi).\n"
            "- Độ dài mục tiêu: khoảng 50-100 từ.\n"
            "- Cấu trúc: 3-5 gạch đầu dòng `- ` ngắn gọn, đi thẳng vào định nghĩa/từ khóa trọng tâm, "
            "không viết đoạn văn dài dòng hay mở rộng lan man."
        ),
    },
    "presentation": {
        "label": "Trả lời trình bày",
        "schema_desc": (
            "Đáp án mẫu mức Trả lời trình bày vấn đáp bằng văn bản thuần (130-220 từ, mạch lạc theo bố cục nói: "
            "Khái niệm cốt lõi -> Cơ chế/Nguyên lý hoạt động -> Ví dụ minh họa ngắn, dùng gạch đầu dòng '- ', "
            "phù hợp để sinh viên trình bày miệng trong 2-3 phút, bám sát giáo trình, tuyệt đối không chứa thẻ HTML)"
        ),
        "prompt_guidance": (
            "- Phong cách: TRẢ LỜI TRÌNH BÀY (phù hợp thực tế sinh viên trả lời miệng trong buổi thi vấn đáp).\n"
            "- Độ dài mục tiêu: khoảng 130-220 từ.\n"
            "- Cấu trúc bắt buộc gồm 3 phần mạch lạc theo bố cục nói:\n"
            "  - Khái niệm: Nêu rõ định nghĩa và mục tiêu cốt lõi.\n"
            "  - Cơ chế / Nguyên lý: Giải thích ngắn gọn cách hoạt động hoặc các bước/thành phần chính.\n"
            "  - Ví dụ minh họa: Đưa 1 ví dụ thực tế ngắn, dễ trình bày bằng lời."
        ),
    },
    "detailed": {
        "label": "Trả lời dài",
        "schema_desc": (
            "Đáp án mẫu mức Trả lời dài chuyên sâu bằng văn bản thuần (280-450 từ, phân tích sâu đầy đủ "
            "cơ sở lý thuyết, cơ chế chi tiết, so sánh/ưu-nhược điểm hoặc trường hợp biên và liên hệ mở rộng, "
            "dùng gạch đầu dòng '- ' rõ ý, bám sát giáo trình, tuyệt đối không chứa thẻ HTML)"
        ),
        "prompt_guidance": (
            "- Phong cách: TRẢ LỜI DÀI (phân tích sâu, đầy đủ chi tiết lý thuyết và mở rộng cho câu hỏi khó/chuyên sâu).\n"
            "- Độ dài mục tiêu: khoảng 280-450 từ.\n"
            "- Cấu trúc đầy đủ, chia mục rõ ràng bằng gạch đầu dòng `- `:\n"
            "  - Khái niệm & Cơ sở lý thuyết: Định nghĩa chuẩn học thuật và bối cảnh ra đời/ứng dụng.\n"
            "  - Phân tích cơ chế chi tiết: Trình bày đầy đủ các thành phần, luồng xử lý hoặc quy tắc liên quan.\n"
            "  - Ưu điểm, hạn chế / So sánh hoặc trường hợp biên: Phân tích chiều sâu kỹ thuật.\n"
            "  - Ví dụ thực tế & Liên hệ mở rộng: Minh họa cụ thể và hướng áp dụng/mở rộng."
        ),
    },
}


def normalize_answer_style(answer_style: Optional[str]) -> str:
    key = (answer_style or DEFAULT_ANSWER_STYLE).strip().lower()
    return key if key in ANSWER_STYLE_PROFILES else DEFAULT_ANSWER_STYLE


def normalize_suggested_criteria(raw_criteria: list[dict[str, Any]]) -> list[dict[str, Any]]:
    cleaned: list[dict[str, Any]] = []
    for item in raw_criteria:
        name = _clean_html_to_text(item.get("name") or "")
        desc = _clean_html_to_text(item.get("description") or "")
        try:
            score = round(float(item.get("max_score") or 0.0), 1)
        except (TypeError, ValueError):
            score = 0.0
        if name and score > 0:
            cleaned.append({"name": name, "description": desc, "max_score": score})

    if not cleaned:
        return []

    total = round(sum(c["max_score"] for c in cleaned), 1)
    if total > 0 and abs(total - 10.0) > 0.05:
        for c in cleaned:
            c["max_score"] = round(c["max_score"] * 10.0 / total, 1)
        cleaned[-1]["max_score"] = round(
            max(0.5, 10.0 - sum(c["max_score"] for c in cleaned[:-1])), 1
        )
    return cleaned
