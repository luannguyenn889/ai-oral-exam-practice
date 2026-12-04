"""Dịch vụ AI tạo Gợi ý trả lời 2 cấp độ cho Sinh viên khi luyện nói (Hint / Guided Outline).

Cấp độ 1 (`keywords`): 4-6 từ khóa / thuật ngữ cốt lõi cần nhắc tới.
Cấp độ 2 (`outline`): Khung dàn ý 3-4 bước dẫn dắt bố cục trình bày miệng
  (Khái niệm -> Cơ chế/Luận điểm -> Ví dụ minh họa), KHÔNG làm lộ nguyên văn đáp án mẫu.
"""

from __future__ import annotations

import json
import re
from typing import Any, Optional

from google.genai import types

from app.config import settings
from app.services.extractor.common import _clean_html_to_text
from app.services.gemini_client import has_gemini_api_key, run_with_gemini_client
from app.services.rag.course_config import resolve_course_embedding_provider
from app.services.rag.embeddings import normalize_course_id
from app.services.rag.store import format_rag_context, query_relevant_chunks

STUDENT_HINT_NOTICE = (
    "Gợi ý chỉ mang tính định hướng giúp bạn tổ chức ý khi luyện nói; "
    "hãy tự diễn đạt bằng lời của mình để đạt điểm cao nhất."
)


def _format_study_location(chunk: dict[str, Any]) -> str:
    source = str(chunk.get("source") or "Giáo trình").strip()
    section = str(chunk.get("section_title") or "").strip()
    p_start = chunk.get("page_start")
    p_end = chunk.get("page_end")
    parts = [source]
    if section:
        parts.append(section)
    if p_start is not None:
        page_label = (
            f"Trang {p_start}-{p_end}"
            if p_end is not None and p_end != p_start
            else f"Trang {p_start}"
        )
        parts.append(page_label)
    return " · ".join(parts)


def _extract_fallback_keywords(
    question: str,
    topic: Optional[str],
    rubric: list[dict[str, str]],
) -> list[str]:
    candidates: list[str] = []
    if topic and topic.strip():
        candidates.append(topic.strip())
    for item in rubric[:4]:
        name = _clean_html_to_text(item.get("name") or "").strip()
        if name:
            # Loại bỏ tiền tố trong ngoặc vuông nếu có
            clean_name = re.sub(r"^\[[^\]]+\]\s*", "", name).strip()
            if clean_name and clean_name not in candidates:
                candidates.append(clean_name)

    # Bổ sung thuật ngữ tiếng Anh/chuyên ngành từ câu hỏi nếu còn ít
    if len(candidates) < 4:
        terms = re.findall(r"\b[A-Za-z][A-Za-z0-9\-/]{2,}\b", question or "")
        for term in terms:
            if term not in candidates:
                candidates.append(term)
            if len(candidates) >= 6:
                break

    if not candidates:
        candidates = ["Khái niệm cốt lõi", "Cơ chế hoạt động", "Ví dụ minh họa"]
    return candidates[:6]


def _build_fallback_hint(
    question: str,
    topic: Optional[str],
    rubric: list[dict[str, str]],
    hint_level: str,
) -> tuple[list[str], list[str]]:
    keywords = _extract_fallback_keywords(question, topic, rubric)
    if hint_level == "keywords":
        return keywords, []

    outline_steps = [
        f"Bước 1 — Mở đầu & Khái niệm: Định nghĩa ngắn gọn trọng tâm câu hỏi ({keywords[0]}).",
    ]
    if rubric:
        for idx, item in enumerate(rubric[:2], start=2):
            name = re.sub(r"^\[[^\]]+\]\s*", "", _clean_html_to_text(item.get("name") or "")).strip()
            if name:
                outline_steps.append(
                    f"Bước {idx} — Luận điểm chính: Giải thích rõ phần '{name}' bằng lời của bạn."
                )
    else:
        outline_steps.append(
            "Bước 2 — Cơ chế / Phân tích: Trình bày nguyên lý hoạt động, đặc điểm hoặc so sánh các khía cạnh chính."
        )
    outline_steps.append(
        f"Bước {len(outline_steps) + 1} — Ví dụ & Kết luận: Nêu 1 ví dụ thực tế ngắn gọn để minh họa cho phần trình bày."
    )
    return keywords, outline_steps


def generate_student_hint(
    course_id: str,
    question: str,
    topic: Optional[str] = None,
    reference_answer: Optional[str] = None,
    rubric: Optional[list[dict[str, str]]] = None,
    hint_level: str = "keywords",
    llm_model: Optional[str] = None,
) -> dict[str, Any]:
    normalized_course = normalize_course_id(course_id)
    effective_level = "outline" if hint_level == "outline" else "keywords"
    rubric_list = rubric or []
    warnings: list[str] = []

    target_model = (llm_model or settings.default_llm_model or "gemini-3.5-flash-lite").strip()
    if target_model.lower() == "mock" or not has_gemini_api_key():
        if target_model.lower() != "mock" and not has_gemini_api_key():
            warnings.append("Chưa cấu hình GEMINI_API_KEY khả dụng, đã chuyển sang gợi ý tổng hợp cục bộ.")
        keywords, outline_steps = _build_fallback_hint(
            question=question,
            topic=topic,
            rubric=rubric_list,
            hint_level=effective_level,
        )
        return {
            "course_id": normalized_course,
            "hint_level": effective_level,
            "keywords": keywords,
            "outline_steps": outline_steps,
            "study_references": [],
            "notice": STUDENT_HINT_NOTICE,
            "llm_model": "mock-fallback" if target_model.lower() != "mock" else "mock",
            "warnings": warnings,
        }

    # Nếu chưa có đáp án mẫu, truy xuất nhanh RAG để lấy ngữ cảnh học thuật
    rag_context_str = ""
    study_references: list[str] = []
    if not (reference_answer and reference_answer.strip()):
        try:
            eff_provider = resolve_course_embedding_provider(normalized_course, None)
            chunks = query_relevant_chunks(
                query_text=question,
                course_id=normalized_course,
                top_k=3,
                search_mode="hybrid",
                use_rerank=False,
                embedding_provider=eff_provider,
                expand_neighbors=False,
            )
            rag_context_str = format_rag_context(chunks)
            for c in chunks:
                loc = _format_study_location(c)
                if loc not in study_references:
                    study_references.append(loc)
        except Exception:
            rag_context_str = ""
            study_references = []

    rubric_text = "\n".join(
        f"- {item.get('name', '')}: {item.get('description', '')}"
        for item in rubric_list
        if item.get("name")
    )
    ref_text = (reference_answer or "").strip()[:1200]

    schema_props: dict[str, Any] = {
        "keywords": {
            "type": "ARRAY",
            "items": {"type": "STRING"},
            "description": (
                "4-6 từ khóa hoặc cụm thuật ngữ cốt lõi (mỗi cụm 1-5 từ) bằng tiếng Việt CÓ DẤU đầy đủ "
                "(ví dụ: 'Mô hình Thác nước', 'Trình tự tuần tự'), tuyệt đối không viết tiếng Việt không dấu hoặc cả câu đáp án."
            ),
        }
    }
    required_fields = ["keywords"]
    if effective_level == "outline":
        schema_props["outline_steps"] = {
            "type": "ARRAY",
            "items": {"type": "STRING"},
            "description": (
                "3-4 bước dàn ý bằng tiếng Việt CÓ DẤU đầy đủ dẫn dắt cách trả lời miệng theo bố cục: "
                "Khái niệm -> Cơ chế/Luận điểm chính -> Ví dụ minh họa. "
                "Viết dạng câu hỏi/gợi mở ngắn, KHÔNG tiết lộ nguyên văn nội dung đáp án."
            ),
        }
        required_fields.append("outline_steps")

    response_schema = {
        "type": "OBJECT",
        "properties": schema_props,
        "required": required_fields,
    }

    level_instruction = (
        "Chỉ sinh `keywords` gồm 4-6 từ khóa/thuật ngữ cốt lõi ngắn gọn."
        if effective_level == "keywords"
        else "Sinh cả `keywords` (4-6 từ khóa) VÀ `outline_steps` (3-4 bước dàn ý gợi mở theo bố cục nói miệng)."
    )

    prompt = (
        "Bạn là trợ giảng AI hỗ trợ Sinh viên ôn luyện thi vấn đáp.\n"
        f"Học phần: {normalized_course}\n"
        f"Chủ đề: {topic or 'Chưa ghi rõ'}\n"
        f"Câu hỏi phát vấn:\n{question}\n\n"
        + (f"Tiêu chí Rubric:\n{rubric_text}\n\n" if rubric_text else "")
        + (f"Nguồn tham khảo nội bộ (KHÔNG ĐƯỢC CHÉP NGUYÊN VĂN CHO SV):\n{ref_text}\n\n" if ref_text else "")
        + (f"Ngữ cảnh giáo trình (RAG):\n{rag_context_str}\n\n" if rag_context_str else "")
        + "YÊU CẦU:\n"
        + f"1. {level_instruction}\n"
        + "2. QUAN TRỌNG: Không làm lộ toàn bộ đáp án mẫu, không viết thành đoạn văn hoàn chỉnh để SV đọc vẹt; "
        + "chỉ đưa ra từ khóa và khung gợi mở để SV tự diễn đạt bằng lời của mình.\n"
        + "3. BẮT BUỘC viết bằng tiếng Việt CÓ DẤU đầy đủ, chuẩn chính tả (ví dụ: 'Mô hình Thác nước', 'Ưu nhược điểm'), tuyệt đối không viết tiếng Việt không dấu; không dùng HTML hay Markdown (**).\n"
        + "4. Chỉ trả về JSON đúng theo schema."
    )

    try:
        response = run_with_gemini_client(
            lambda client: client.models.generate_content(
                model=target_model,
                contents=prompt,
                config=types.GenerateContentConfig(
                    response_mime_type="application/json",
                    response_schema=response_schema,
                    temperature=0.25,
                ),
            )
        )
        parsed = json.loads((response.text or "").strip() or "{}")
        keywords = [
            _clean_html_to_text(str(k)).strip()
            for k in (parsed.get("keywords") or [])
            if str(k).strip()
        ][:6]
        outline_steps = (
            [
                _clean_html_to_text(str(s)).strip()
                for s in (parsed.get("outline_steps") or [])
                if str(s).strip()
            ][:5]
            if effective_level == "outline"
            else []
        )
        if not keywords or (effective_level == "outline" and not outline_steps):
            fb_kw, fb_outline = _build_fallback_hint(
                question=question,
                topic=topic,
                rubric=rubric_list,
                hint_level=effective_level,
            )
            keywords = keywords or fb_kw
            if effective_level == "outline":
                outline_steps = outline_steps or fb_outline

        return {
            "course_id": normalized_course,
            "hint_level": effective_level,
            "keywords": keywords,
            "outline_steps": outline_steps,
            "study_references": study_references,
            "notice": STUDENT_HINT_NOTICE,
            "llm_model": target_model,
            "warnings": warnings,
        }
    except Exception as exc:
        print(f"[AI-SERVICE] Loi generate_student_hint ({target_model}): {exc}", flush=True)
        warnings.append(f"LLM gặp sự cố ({exc}), đã chuyển sang gợi ý tổng hợp cục bộ.")
        keywords, outline_steps = _build_fallback_hint(
            question=question,
            topic=topic,
            rubric=rubric_list,
            hint_level=effective_level,
        )
        return {
            "course_id": normalized_course,
            "hint_level": effective_level,
            "keywords": keywords,
            "outline_steps": outline_steps,
            "study_references": study_references,
            "notice": STUDENT_HINT_NOTICE,
            "llm_model": f"{target_model} (fallback)",
            "warnings": warnings,
        }
