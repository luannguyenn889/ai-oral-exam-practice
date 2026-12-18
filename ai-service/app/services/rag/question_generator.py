"""Dịch vụ AI tự động sinh bộ câu hỏi thi vấn đáp dựa trên kho tài liệu giáo trình RAG.

Nhiệm vụ:
- Lấy ngữ cảnh từ kho tài liệu RAG của học phần (Hybrid RAG khi có chủ đề cụ thể,
  hoặc lấy mẫu phân bổ đều trên các đoạn giáo trình khi giảng viên muốn sinh phủ đều tài liệu).
- Gọi Gemini Structured Output sinh danh sách câu hỏi vấn đáp kèm Đáp án mẫu (theo 3 mức độ
  short / presentation / detailed) và Rubric thang 10.0đ.
- Trả về đúng định dạng `QuestionExtractResponse` để tái sử dụng luồng Xem trước, Chỉnh sửa,
  Duyệt và Lưu hàng loạt (Human-in-the-loop) trên Frontend.
"""

from __future__ import annotations

import json
import uuid
from typing import Any, Optional

from google.genai import types

from app.config import settings
from app.schemas.question_import_schema import (
    ExtractedQuestionItem,
    QuestionExtractResponse,
    RubricCriterionItem,
    SourceChunkItem,
)
from app.services.extractor.common import _clean_html_to_text, _generate_tailored_criteria
from app.services.gemini_client import has_gemini_api_key, run_with_gemini_client
from app.services.rag.chroma_client import get_chroma_collection
from app.services.rag.course_config import (
    resolve_course_embedding_provider,
    resolve_course_reranker_provider,
)
from app.services.rag.embeddings import normalize_course_id
from app.services.rag.retriever import _strip_section_prefix
from app.services.rag.chroma_client import get_collection_name
from app.services.rag.index_manifest import active_where
from app.services.rag.store import query_relevant_chunks
from app.services.rag.answer_styles import (
    ANSWER_STYLE_PROFILES,
    DEFAULT_ANSWER_STYLE,
    normalize_answer_style,
    normalize_suggested_criteria as _normalize_suggested_criteria,
)

DIFFICULTY_INSTRUCTIONS: dict[str, str] = {
    "mixed": "Phân bổ độ khó đa dạng gồm cả 'easy' (nhận biết/khái niệm), 'medium' (hiểu cơ chế/so sánh) và 'hard' (vận dụng/phân tích sâu).",
    "easy": "Tất cả câu hỏi ở mức 'easy' (tập trung khái niệm cơ bản, định nghĩa, liệt kê thành phần chính).",
    "medium": "Tất cả câu hỏi ở mức 'medium' (tập trung giải thích cơ chế, so sánh, liên hệ ví dụ thực tế).",
    "hard": "Tất cả câu hỏi ở mức 'hard' (tập trung phân tích tình huống, đánh đổi thiết kế, trường hợp biên, phản biện chuyên sâu).",
}

TIME_LIMIT_BY_DIFFICULTY = {
    "easy": 120,
    "medium": 180,
    "hard": 240,
}


def _needs_accented_title_fallback(title: str, content: str) -> bool:
    """Kiểm tra tổng quát (không hardcode từ vựng): nội dung có dấu tiếng Việt nhưng tiêu đề dài lại thuần ASCII."""
    cleaned_title = (title or "").strip()
    if not cleaned_title:
        return True
    content_has_unicode = any(ord(ch) > 127 for ch in (content or ""))
    title_is_pure_ascii = all(ord(ch) <= 127 for ch in cleaned_title)
    return content_has_unicode and title_is_pure_ascii and len(cleaned_title.split()) >= 4


def _derive_accented_title_from_content(content: str, max_len: int = 110) -> str:
    """Tạo tiêu đề tóm tắt gọn từ nội dung câu hỏi phát vấn khi thiếu tiêu đề có dấu."""
    cleaned = " ".join((content or "").split()).rstrip("?.!;: ")
    if len(cleaned) <= max_len:
        return cleaned
    cut = cleaned[: max_len - 1].rsplit(" ", 1)[0].rstrip(",;:- ")
    return f"{cut}…"


def _format_chunk_citation(chunk: dict[str, Any]) -> str:
    source = str(chunk.get("source") or "Giáo trình")
    section = str(chunk.get("section_title") or "").strip()
    p_start = chunk.get("page_start")
    p_end = chunk.get("page_end")
    parts = [source]
    if section:
        parts.append(section)
    if p_start is not None:
        page_str = (
            f"Trang {p_start}-{p_end}"
            if p_end is not None and p_end != p_start
            else f"Trang {p_start}"
        )
        parts.append(page_str)
    return " · ".join(parts)


def _build_source_chunk_item(chunk: dict[str, Any], course_id: str) -> SourceChunkItem:
    body = _strip_section_prefix(str(chunk.get("text") or "")).strip()
    p_start = chunk.get("page_start")
    p_end = chunk.get("page_end")
    return SourceChunkItem(
        chunk_id=str(chunk.get("id") or chunk.get("chunk_id") or ""),
        source=str(chunk.get("source") or "Giáo trình"),
        course_id=str(chunk.get("course_id") or course_id),
        index=int(chunk.get("index", 0) or 0),
        text=body,
        section_title=str(chunk.get("section_title") or "").strip(),
        page_start=int(p_start) if p_start is not None else None,
        page_end=int(p_end) if p_end is not None else None,
        citation=_format_chunk_citation(chunk),
        matched_terms=[str(t) for t in (chunk.get("matched_terms") or []) if str(t).strip()],
    )


def _sample_course_chunks_evenly(
    course_id: str,
    embedding_provider: str,
    source_files: Optional[list[str]],
    limit: int,
) -> list[dict[str, Any]]:
    """Lấy mẫu phân bổ đều các đoạn văn bản từ ChromaDB để câu hỏi trải đều toàn tài liệu."""
    collection = get_chroma_collection(embedding_provider)
    allowed_sources = {s.strip() for s in (source_files or []) if s and s.strip()}
    fetched = collection.get(
        where=active_where(course_id, get_collection_name(embedding_provider), allowed_sources),
        include=["documents", "metadatas"],
    )
    ids = fetched.get("ids") or []
    docs = fetched.get("documents") or []
    metas = fetched.get("metadatas") or []

    all_chunks: list[dict[str, Any]] = []
    for cid, doc, meta in zip(ids, docs, metas):
        meta = meta or {}
        source = str(meta.get("source") or "Không rõ")
        if allowed_sources and source not in allowed_sources:
            continue
        text = str(doc or "").strip()
        if len(text) < 40:
            continue
        all_chunks.append(
            {
                "id": str(cid),
                "text": text,
                "source": source,
                "course_id": course_id,
                "index": int(meta.get("index", 0) or 0),
                "section_title": str(meta.get("section_title") or ""),
                "page_start": meta.get("page_start"),
                "page_end": meta.get("page_end"),
            }
        )

    all_chunks.sort(key=lambda c: (c["source"], c["index"]))
    if len(all_chunks) <= limit:
        return all_chunks

    step = len(all_chunks) / float(limit)
    return [all_chunks[int(i * step)] for i in range(limit)]


def _collect_generation_chunks(
    course_id: str,
    topic: Optional[str],
    source_files: Optional[list[str]],
    num_questions: int,
    embedding_provider: str,
    reranker_provider: str,
) -> list[dict[str, Any]]:
    target_chunks = min(max(6, num_questions * 2), 18)
    allowed_sources = {s.strip() for s in (source_files or []) if s and s.strip()}

    chunks: list[dict[str, Any]] = []
    if topic and topic.strip():
        try:
            retrieved = query_relevant_chunks(
                query_text=topic.strip(),
                course_id=course_id,
                top_k=target_chunks,
                search_mode="hybrid",
                use_rerank=True,
                embedding_provider=embedding_provider,
                reranker_provider=reranker_provider,
                expand_neighbors=False,
                source_files=allowed_sources or None,
            )
            chunks = retrieved[:target_chunks]
        except Exception as exc:
            print(f"[AI-SERVICE] Hybrid RAG failed during question generation: {exc}", flush=True)

    if not topic or not topic.strip():
        sampled = _sample_course_chunks_evenly(
            course_id=course_id,
            embedding_provider=embedding_provider,
            source_files=source_files,
            limit=target_chunks,
        )
        seen_ids = {str(c.get("id") or "") for c in chunks}
        for item in sampled:
            if item["id"] not in seen_ids:
                chunks.append(item)
                seen_ids.add(item["id"])
            if len(chunks) >= target_chunks:
                break

    return chunks


def _build_mock_generated_questions(
    course_id: str,
    chunks: list[dict[str, Any]],
    topic: Optional[str],
    num_questions: int,
    difficulty: str,
    answer_style: str,
    include_rubric: bool,
) -> list[ExtractedQuestionItem]:
    diff_cycle = ["easy", "medium", "hard"] if difficulty == "mixed" else [difficulty]
    style_label = ANSWER_STYLE_PROFILES[answer_style]["label"]
    items: list[ExtractedQuestionItem] = []

    for idx in range(num_questions):
        chunk = chunks[idx % len(chunks)]
        raw_body = _strip_section_prefix(str(chunk.get("text") or ""))
        clean_body = " ".join(_clean_html_to_text(raw_body).split())
        snippet = clean_body[:240] + ("..." if len(clean_body) > 240 else "")
        section = str(chunk.get("section_title") or "").strip()
        q_topic = (topic or "").strip() or section or "Nội dung giáo trình"
        q_diff = diff_cycle[idx % len(diff_cycle)]
        citation = _format_chunk_citation(chunk)

        if q_diff == "easy":
            q_title = f"Khái niệm trọng tâm về {q_topic} (Ý {idx + 1})"
            q_content = f"Hãy trình bày khái niệm và các đặc điểm cốt lõi liên quan đến {q_topic} theo tài liệu môn {course_id}."
        elif q_diff == "hard":
            q_title = f"Phân tích chuyên sâu & vận dụng {q_topic} (Ý {idx + 1})"
            q_content = f"Hãy phân tích cơ chế hoạt động, ưu nhược điểm và tình huống vận dụng thực tế của nội dung '{q_topic}'."
        else:
            q_title = f"Giải thích cơ chế và ví dụ về {q_topic} (Ý {idx + 1})"
            q_content = f"Hãy giải thích nguyên lý hoạt động và nêu ví dụ minh họa cho phần kiến thức '{q_topic}'."

        sample_answer = (
            f"[{style_label}] Gợi ý đáp án dựa trên {citation}:\n"
            f"- Trọng tâm kiến thức: {snippet}\n"
            f"- Liên hệ ví dụ minh họa thực tế phù hợp với bối cảnh môn {course_id}."
        )
        criteria = (
            _generate_tailored_criteria(q_content)
            if include_rubric
            else []
        )
        total_score = round(sum(c.max_score for c in criteria), 1) if criteria else 0.0

        items.append(
            ExtractedQuestionItem(
                temp_id=f"rag-gen-{uuid.uuid4().hex[:8]}",
                code=f"Q{idx + 1}",
                topic=q_topic,
                title=q_title,
                content=q_content,
                sample_answer=sample_answer,
                difficulty=q_diff,
                time_limit_seconds=TIME_LIMIT_BY_DIFFICULTY.get(q_diff, 180),
                tags=[course_id, "RAG-Generated"],
                criteria=criteria,
                total_score=total_score,
                status="valid",
                errors=[],
                warnings=[],
                ai_generated_answer=True,
                ai_generated_rubric=include_rubric,
                source_citations=[citation],
                source_chunks=[_build_source_chunk_item(chunk, course_id)],
            )
        )
    return items


def generate_questions_from_rag(
    course_id: str,
    topic: Optional[str] = None,
    source_files: Optional[list[str]] = None,
    num_questions: int = 5,
    difficulty: str = "mixed",
    answer_style: str = DEFAULT_ANSWER_STYLE,
    include_rubric: bool = True,
    embedding_provider: Optional[str] = None,
    reranker_provider: Optional[str] = None,
    llm_model: Optional[str] = None,
) -> QuestionExtractResponse:
    """Sinh bộ câu hỏi vấn đáp + đáp án mẫu + Rubric từ kho tài liệu RAG của học phần."""
    normalized_course = normalize_course_id(course_id)
    effective_style = normalize_answer_style(answer_style)
    style_profile = ANSWER_STYLE_PROFILES[effective_style]
    effective_difficulty = difficulty if difficulty in DIFFICULTY_INSTRUCTIONS else "mixed"
    effective_provider = resolve_course_embedding_provider(normalized_course, embedding_provider)
    effective_reranker = resolve_course_reranker_provider(normalized_course, reranker_provider)

    chunks = _collect_generation_chunks(
        course_id=normalized_course,
        topic=topic,
        source_files=source_files,
        num_questions=num_questions,
        embedding_provider=effective_provider,
        reranker_provider=effective_reranker,
    )
    if not chunks:
        if topic and topic.strip():
            raise ValueError("Không tìm thấy đoạn giáo trình phù hợp với chủ đề và phạm vi tài liệu đã chọn.")
        raise ValueError(
            f"Học phần '{normalized_course}' chưa có tài liệu giáo trình nào được lập chỉ mục RAG "
            "(hoặc không tìm thấy đoạn phù hợp với các file đã chọn). Vui lòng tải lên và lập chỉ mục tài liệu trước."
        )

    num_questions = min(num_questions, len(chunks))
    source_summary = (
        ", ".join(source_files)
        if source_files
        else f"Kho giáo trình RAG ({normalized_course})"
    )
    target_model = (llm_model or settings.default_llm_model or "gemini-3.5-flash-lite").strip()

    if target_model.lower() == "mock" or not has_gemini_api_key():
        questions = _build_mock_generated_questions(
            course_id=normalized_course,
            chunks=chunks,
            topic=topic,
            num_questions=num_questions,
            difficulty=effective_difficulty,
            answer_style=effective_style,
            include_rubric=include_rubric,
        )
        return QuestionExtractResponse(
            file_name=source_summary,
            total_detected=len(questions),
            valid_count=len(questions),
            error_count=0,
            warning_count=0,
            questions=questions,
        )

    context_blocks = []
    for idx, chunk in enumerate(chunks, start=1):
        citation = _format_chunk_citation(chunk)
        body = _strip_section_prefix(str(chunk.get("text") or "")).strip()
        context_blocks.append(f"[CHUNK-{idx}] ({citation})\n{body[:900]}")
    context_text = "\n\n".join(context_blocks)

    question_item_props: dict[str, Any] = {
        "topic": {"type": "STRING", "description": "Chủ đề / chương kiến thức ngắn gọn (tiếng Việt có dấu đầy đủ, giữ nguyên thuật ngữ tiếng Anh chuyên ngành)"},
        "title": {"type": "STRING", "description": "Tiêu đề tóm tắt câu hỏi bằng tiếng Việt CÓ DẤU ĐẦY ĐỦ (dưới 120 ký tự, không viết tiếng Việt không dấu)"},
        "content": {"type": "STRING", "description": "Nội dung câu hỏi phát vấn rõ ràng cho sinh viên bằng tiếng Việt có dấu đầy đủ"},
        "sample_answer": {"type": "STRING", "description": style_profile["schema_desc"]},
        "difficulty": {
            "type": "STRING",
            "enum": ["easy", "medium", "hard"],
        },
        "tags": {"type": "ARRAY", "items": {"type": "STRING"}},
        "chunk_indices": {
            "type": "ARRAY",
            "items": {"type": "INTEGER"},
            "description": "Danh sách số thứ tự k của [CHUNK-k] được dùng làm căn cứ sinh câu hỏi này",
        },
    }
    required_item_fields = [
        "topic",
        "title",
        "content",
        "sample_answer",
        "difficulty",
        "tags",
        "chunk_indices",
    ]
    if include_rubric:
        question_item_props["criteria"] = {
            "type": "ARRAY",
            "description": "3-4 tiêu chí Rubric bám sát đáp án mẫu, tổng max_score đúng bằng 10.0",
            "items": {
                "type": "OBJECT",
                "properties": {
                    "name": {"type": "STRING"},
                    "description": {"type": "STRING"},
                    "max_score": {"type": "NUMBER"},
                },
                "required": ["name", "description", "max_score"],
            },
        }
        required_item_fields.append("criteria")

    response_schema = {
        "type": "OBJECT",
        "properties": {
            "questions": {
                "type": "ARRAY",
                "items": {
                    "type": "OBJECT",
                    "properties": question_item_props,
                    "required": required_item_fields,
                },
            }
        },
        "required": ["questions"],
    }

    topic_line = f"Chủ đề trọng tâm giảng viên yêu cầu: {topic.strip()}\n" if topic and topic.strip() else "Chủ đề: Trải đều các nội dung quan trọng trong tài liệu.\n"
    rubric_line = (
        "5. Mỗi câu hỏi bắt buộc có `criteria` gồm 3-4 tiêu chí chấm điểm rõ ràng, tổng `max_score` đúng bằng 10.0.\n"
        if include_rubric
        else ""
    )

    prompt = (
        "Bạn là giảng viên đại học giàu kinh nghiệm biên soạn ngân hàng câu hỏi thi vấn đáp (Human-in-the-loop).\n"
        f"Học phần: {normalized_course}\n"
        f"{topic_line}"
        f"Số lượng câu hỏi cần sinh: ĐÚNG {num_questions} câu hỏi khác nhau, không trùng lặp ý.\n"
        f"Yêu cầu độ khó: {DIFFICULTY_INSTRUCTIONS[effective_difficulty]}\n\n"
        f"NGỮ CẢNH TÀI LIỆU GIÁO TRÌNH (RAG):\n{context_text}\n\n"
        "YÊU CẦU BIÊN SOẠN:\n"
        "1. Mọi câu hỏi và đáp án mẫu BẮT BUỘC bám sát nội dung trong các [CHUNK-k] ở trên, không bịa kiến thức ngoài giáo trình.\n"
        "2. Câu hỏi phải mang tính chất VẤN ĐÁP (yêu cầu sinh viên giải thích, trình bày, so sánh, phân tích, lấy ví dụ) — không tạo câu hỏi trắc nghiệm A/B/C/D.\n"
        "3. Đáp án mẫu (`sample_answer`) phải tuân thủ nghiêm ngặt mức độ sau:\n"
        f"{style_profile['prompt_guidance']}\n"
        "   Trình bày bằng văn bản thuần (`- `), TUYỆT ĐỐI KHÔNG dùng HTML hay Markdown (`**`, `##`).\n"
        "4. Gắn đúng danh sách `chunk_indices` (chỉ số số nguyên 1..N của các [CHUNK-k] đã dùng) cho từng câu hỏi.\n"
        f"{rubric_line}"
        "6. Ngôn ngữ: BẮT BUỘC viết bằng tiếng Việt CÓ DẤU ĐẦY ĐỦ cho tất cả các trường (`topic`, `title`, `content`, `sample_answer`, `criteria`), TUYỆT ĐỐI KHÔNG viết tiếng Việt không dấu; giữ nguyên các thuật ngữ chuyên ngành tiếng Anh (như Agile, Scrum, Waterfall, MVC, API...).\n"
        "7. Chỉ trả về JSON hợp lệ đúng theo schema."
    )

    try:
        response = run_with_gemini_client(
            lambda client: client.models.generate_content(
                model=target_model,
                contents=prompt,
                config=types.GenerateContentConfig(
                    response_mime_type="application/json",
                    response_schema=response_schema,
                    temperature=0.35,
                ),
            )
        )
        parsed = json.loads((response.text or "").strip() or "{}")
        raw_questions = parsed.get("questions") or []
    except Exception as exc:
        print(f"[AI-SERVICE] Loi generate_questions_from_rag ({target_model}): {exc}", flush=True)
        questions = _build_mock_generated_questions(
            course_id=normalized_course,
            chunks=chunks,
            topic=topic,
            num_questions=num_questions,
            difficulty=effective_difficulty,
            answer_style=effective_style,
            include_rubric=include_rubric,
        )
        for q in questions:
            q.warnings.append(f"LLM gặp sự cố ({exc}), đã chuyển sang bản nháp tổng hợp cục bộ.")
        return QuestionExtractResponse(
            file_name=source_summary,
            total_detected=len(questions),
            valid_count=len(questions),
            error_count=0,
            warning_count=len(questions),
            questions=questions,
        )

    validated_questions: list[ExtractedQuestionItem] = []
    seen_contents: set[str] = set()
    for raw_q in raw_questions:
        if not isinstance(raw_q, dict):
            continue
        content = _clean_html_to_text(raw_q.get("content") or "").strip()
        title = _clean_html_to_text(raw_q.get("title") or "").strip()
        if _needs_accented_title_fallback(title, content):
            title = _derive_accented_title_from_content(content)
        if not content:
            continue
        dedup_key = " ".join(content.lower().split())
        if dedup_key in seen_contents:
            continue
        seen_contents.add(dedup_key)

        sample_answer = _clean_html_to_text(raw_q.get("sample_answer") or "").strip()
        q_topic = _clean_html_to_text(raw_q.get("topic") or "").strip() or (topic or "Chung")
        raw_diff = str(raw_q.get("difficulty") or "medium").strip().lower()
        q_diff = raw_diff if raw_diff in ("easy", "medium", "hard") else "medium"
        if effective_difficulty != "mixed":
            q_diff = effective_difficulty

        citations: list[str] = []
        source_chunks: list[SourceChunkItem] = []
        for c_idx in raw_q.get("chunk_indices") or []:
            try:
                pos = int(c_idx)
                if 1 <= pos <= len(chunks):
                    target_chunk = chunks[pos - 1]
                    cit_str = _format_chunk_citation(target_chunk)
                    if cit_str not in citations:
                        citations.append(cit_str)
                        source_chunks.append(_build_source_chunk_item(target_chunk, normalized_course))
            except (TypeError, ValueError):
                continue
        if not citations:
            continue

        criteria_items: list[RubricCriterionItem] = []
        if include_rubric:
            norm_crit = _normalize_suggested_criteria(raw_q.get("criteria") or [])
            if not norm_crit:
                criteria_items = _generate_tailored_criteria(content)
            else:
                criteria_items = [
                    RubricCriterionItem(
                        name=c["name"],
                        description=c["description"],
                        max_score=c["max_score"],
                    )
                    for c in norm_crit
                ]

        total_score = round(sum(c.max_score for c in criteria_items), 1) if criteria_items else 0.0
        tags = [str(t).strip() for t in (raw_q.get("tags") or []) if str(t).strip()]
        if not tags:
            tags = [normalized_course]

        warnings: list[str] = []
        if not sample_answer:
            warnings.append("Chưa có đáp án mẫu; giảng viên cần bổ sung trước khi lưu.")
        if include_rubric and abs(total_score - 10.0) > 0.1:
            warnings.append(f"Tổng điểm Rubric hiện là {total_score}/10.0đ.")

        idx_num = len(validated_questions) + 1
        validated_questions.append(
            ExtractedQuestionItem(
                temp_id=f"rag-gen-{uuid.uuid4().hex[:8]}",
                code=f"Q{idx_num}",
                topic=q_topic,
                title=title,
                content=content,
                sample_answer=sample_answer,
                difficulty=q_diff,
                time_limit_seconds=TIME_LIMIT_BY_DIFFICULTY.get(q_diff, 180),
                tags=tags,
                criteria=criteria_items,
                total_score=total_score,
                status="warning" if warnings else "valid",
                errors=[],
                warnings=warnings,
                ai_generated_answer=True,
                ai_generated_rubric=include_rubric,
                source_citations=citations,
                source_chunks=source_chunks,
            )
        )
        if len(validated_questions) >= num_questions:
            break

    if not validated_questions:
        validated_questions = _build_mock_generated_questions(
            course_id=normalized_course,
            chunks=chunks,
            topic=topic,
            num_questions=num_questions,
            difficulty=effective_difficulty,
            answer_style=effective_style,
            include_rubric=include_rubric,
        )

    valid_count = sum(1 for q in validated_questions if q.status == "valid")
    warning_count = sum(1 for q in validated_questions if q.status == "warning")
    error_count = sum(1 for q in validated_questions if q.status == "error")

    return QuestionExtractResponse(
        file_name=source_summary,
        total_detected=len(validated_questions),
        valid_count=valid_count,
        error_count=error_count,
        warning_count=warning_count,
        questions=validated_questions,
    )
