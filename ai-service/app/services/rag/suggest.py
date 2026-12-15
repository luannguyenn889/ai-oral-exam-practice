"""Dịch vụ AI hỗ trợ soạn thảo Đáp án mẫu & Rubric từ giáo trình RAG (Human-in-the-loop).

Nhiệm vụ:
- Truy xuất ngữ cảnh giáo trình bằng Hybrid RAG (Dense + BM25 + RRF) theo học phần và nội dung câu hỏi.
- Hỗ trợ giảng viên chọn lọc/loại bỏ các đoạn RAG nhiễu thông qua `selected_chunk_ids`.
- Gọi Gemini sinh bản nháp Đáp án mẫu (và tùy chọn tiêu chí Rubric thang 10.0đ) dạng văn bản thuần.
- Luôn trả về trạng thái `ai_draft` kèm danh sách đoạn trích dẫn giáo trình để giảng viên kiểm tra, chỉnh sửa và duyệt cuối cùng.
"""

from __future__ import annotations

import json
import os
from typing import Any, Optional

from google import genai
from google.genai import types

from app.config import settings
from app.services.extractor.common import (
    _clean_html_to_text,
    _generate_tailored_criteria,
    _generate_tailored_sample_answer,
)
from app.services.gemini_client import has_gemini_api_key, run_with_gemini_client
from app.services.rag.chroma_client import get_chroma_collection
from app.services.rag.course_config import (
    resolve_course_embedding_provider,
    resolve_course_reranker_provider,
)
from app.services.rag.embeddings import (
    clean_oral_query,
    get_active_embedding_name,
    get_active_reranker_name,
    normalize_course_id,
)
from app.services.rag.query_expansion import build_bilingual_query
from app.services.rag.chroma_client import get_collection_name
from app.services.rag.index_manifest import active_where
from app.services.rag.retriever import _attach_neighbor_context, extract_matched_terms, _strip_section_prefix
from app.services.rag.answer_styles import (
    ANSWER_STYLE_PROFILES,
    DEFAULT_ANSWER_STYLE,
    normalize_answer_style,
    normalize_suggested_criteria as _normalize_suggested_criteria,
)
from app.services.rag.store import format_rag_context, query_relevant_chunks

HITL_NOTICE = (
    "Bản nháp do AI khởi tạo dựa trên giáo trình môn học (Hybrid RAG). "
    "Giảng viên giữ toàn quyền rà soát, loại bỏ đoạn RAG nhiễu, chỉnh sửa nội dung "
    "và phê duyệt cuối cùng trước khi dùng làm nguồn đối chiếu chấm thi."
)


def _build_fallback_draft(
    question: str,
    active_chunks: list[dict[str, Any]],
    include_rubric: bool,
    answer_style: str = DEFAULT_ANSWER_STYLE,
) -> tuple[str, list[dict[str, Any]]]:
    """Tạo bản nháp đáp án mẫu từ đoạn RAG hoặc dàn ý học thuật khi chạy mock/thiếu API key."""
    effective_style = normalize_answer_style(answer_style)
    style_label = ANSWER_STYLE_PROFILES[effective_style]["label"]

    if active_chunks:
        snippets: list[tuple[str, str]] = []
        max_chunks = 2 if effective_style == "short" else (3 if effective_style == "presentation" else 4)
        max_len = 130 if effective_style == "short" else (220 if effective_style == "presentation" else 360)
        for chunk in active_chunks[:max_chunks]:
            source = str(chunk.get("source", "Giáo trình"))
            raw_body = _strip_section_prefix(str(chunk.get("text", "")))
            text = _clean_html_to_text(raw_body).strip()
            snippet = " ".join(text.split())
            if len(snippet) > max_len:
                snippet = snippet[: max_len - 3].rsplit(" ", 1)[0] + "..."
            if snippet:
                snippets.append((source, snippet))

        if effective_style == "short":
            lines = [f"[{style_label}] Ý cốt lõi từ giáo trình (chờ giảng viên hiệu đính):"]
            for source, snippet in snippets:
                lines.append(f"- Ý chính ({source}): {snippet}")
        elif effective_style == "detailed":
            lines = [f"[{style_label}] Phân tích chuyên sâu từ giáo trình (chờ giảng viên hiệu đính):"]
            for idx, (source, snippet) in enumerate(snippets, start=1):
                lines.append(f"- Luận điểm {idx} (theo {source}): {snippet}")
            lines.append("- Phân tích ưu/nhược điểm, điều kiện áp dụng và các trường hợp biên liên quan.")
            lines.append("- Ví dụ thực tế và liên hệ mở rộng trong bối cảnh hệ thống thực tiễn.")
        else:
            lines = [f"[{style_label}] Bố cục trình bày vấn đáp (chờ giảng viên hiệu đính):"]
            if snippets:
                lines.append(f"- Khái niệm (theo {snippets[0][0]}): {snippets[0][1]}")
            for source, snippet in snippets[1:]:
                lines.append(f"- Cơ chế / Nguyên lý (theo {source}): {snippet}")
            lines.append("- Ví dụ minh họa ngắn: Liên hệ 1 tình huống cụ thể để trình bày miệng mạch lạc.")
        sample_answer = "\n".join(lines)
    else:
        base_answer = _generate_tailored_sample_answer(question)
        if effective_style == "short":
            short_lines = [line for line in base_answer.splitlines() if line.strip()][:3]
            sample_answer = f"[{style_label}]\n" + "\n".join(short_lines)
        elif effective_style == "detailed":
            sample_answer = (
                f"[{style_label}]\n{base_answer}\n"
                "- Phân tích sâu ưu/nhược điểm, các trường hợp biên và liên hệ mở rộng thực tiễn."
            )
        else:
            sample_answer = f"[{style_label}]\n{base_answer}"

    suggested_criteria: list[dict[str, Any]] = []
    if include_rubric:
        suggested_criteria = [
            {
                "name": c.name,
                "description": c.description,
                "max_score": c.max_score,
            }
            for c in _generate_tailored_criteria(question)
        ]
    return sample_answer, suggested_criteria


def suggest_reference_answer(
    course_id: str,
    question: str,
    topic: Optional[str] = None,
    reference_answer: Optional[str] = None,
    answer_style: Optional[str] = DEFAULT_ANSWER_STYLE,
    top_k: int = 4,
    search_mode: str = "hybrid",
    include_rubric: bool = False,
    selected_chunk_ids: Optional[list[str]] = None,
    embedding_provider: Optional[str] = None,
    reranker_provider: Optional[str] = None,
    llm_model: Optional[str] = None,
) -> dict[str, Any]:
    """Truy xuất RAG và nhờ AI khởi tạo bản nháp Đáp án mẫu (+ tùy chọn Rubric) cho giảng viên duyệt."""
    effective_style = normalize_answer_style(answer_style)
    style_profile = ANSWER_STYLE_PROFILES[effective_style]
    normalized_course = normalize_course_id(course_id)
    effective_provider = resolve_course_embedding_provider(normalized_course, embedding_provider)
    effective_reranker = resolve_course_reranker_provider(normalized_course, reranker_provider)
    active_embedding_model = get_active_embedding_name(effective_provider)
    active_reranker_model = get_active_reranker_name(effective_reranker)
    query_parts = [p.strip() for p in [topic or "", question] if p and p.strip()]
    search_query = " — ".join(query_parts) if query_parts else question
    secondary_ref_query = (
        reference_answer.strip()[:260]
        if isinstance(reference_answer, str) and reference_answer.strip()
        else None
    )

    warnings: list[str] = []
    # 1 & 2. Nếu giảng viên đã chọn tường minh `selected_chunk_ids` (HITL), lấy trực tiếp từ ChromaDB
    # để tiết kiệm thời gian và đảm bảo không rơi mất đoạn giảng viên đã tick
    retrieved_chunks: list[dict[str, Any]] = []
    active_chunks: list[dict[str, Any]] = []

    if selected_chunk_ids is not None:
        requested_ids = [cid.strip() for cid in selected_chunk_ids if cid and cid.strip()]
        if requested_ids:
            try:
                collection = get_chroma_collection(effective_provider)
                fetched = collection.get(
                    ids=requested_ids,
                    where=active_where(normalized_course, get_collection_name(effective_provider)),
                    include=["documents", "metadatas"],
                )
                fetched_map: dict[str, dict[str, Any]] = {}
                for cid, doc, meta in zip(
                    fetched.get("ids") or [],
                    fetched.get("documents") or [],
                    fetched.get("metadatas") or [],
                ):
                    meta = meta or {}
                    fetched_map[str(cid)] = {
                        "id": str(cid),
                        "text": str(doc or ""),
                        "source": str(meta.get("source", "Không rõ")),
                        "course_id": normalized_course,
                        "index": int(meta.get("index", 0) or 0),
                        "section_title": str(meta.get("section_title", "")),
                        "page_start": meta.get("page_start"),
                        "page_end": meta.get("page_end"),
                        "retrieved_by": "HITL selected",
                        "rrf_score": 0.0,
                        "method": "Human-in-the-loop Selected",
                    }
                active_chunks = [fetched_map[cid] for cid in requested_ids if cid in fetched_map]
                if active_chunks:
                    cleaned_sq = clean_oral_query(search_query)
                    bilingual_sq = build_bilingual_query(cleaned_sq)
                    for item in active_chunks:
                        item["matched_terms"] = extract_matched_terms(
                            str(item.get("text") or ""),
                            cleaned_sq,
                            bilingual_sq,
                            secondary_ref_query,
                        )
                    _attach_neighbor_context(active_chunks, normalized_course, effective_provider)
                    retrieved_chunks = list(active_chunks)
            except Exception:
                active_chunks = []

        # Fallback về truy vấn chuẩn nếu không tìm thấy trực tiếp trong ChromaDB (hoặc trong mock test)
        if requested_ids and not active_chunks:
            try:
                retrieved_chunks = query_relevant_chunks(
                    query_text=search_query,
                    course_id=normalized_course,
                    top_k=max(top_k, len(requested_ids)),
                    search_mode=search_mode,
                    use_rerank=True,
                    embedding_provider=effective_provider,
                    reranker_provider=effective_reranker,
                    secondary_query=secondary_ref_query,
                    expand_neighbors=True,
                )
                allowed_ids = set(requested_ids)
                active_chunks = [c for c in retrieved_chunks if str(c.get("id", "")) in allowed_ids]
            except Exception as exc:
                retrieved_chunks = []
                active_chunks = []
                warn_msg = f"Không truy xuất được giáo trình RAG ({exc}); AI chuyển sang biên soạn không có ngữ cảnh giáo trình."
                warnings.append(warn_msg)
                print(f"[AI-SERVICE] {warn_msg}", flush=True)
    else:
        try:
            retrieved_chunks = query_relevant_chunks(
                query_text=search_query,
                course_id=normalized_course,
                top_k=top_k,
                search_mode=search_mode,
                use_rerank=True,
                embedding_provider=effective_provider,
                reranker_provider=effective_reranker,
                secondary_query=secondary_ref_query,
                expand_neighbors=True,
            )
            active_chunks = list(retrieved_chunks)
        except Exception as exc:
            retrieved_chunks = []
            active_chunks = []
            warn_msg = f"Không truy xuất được giáo trình RAG ({exc}); AI chuyển sang biên soạn không có ngữ cảnh giáo trình."
            warnings.append(warn_msg)
            print(f"[AI-SERVICE] {warn_msg}", flush=True)

    used_chunk_ids = [str(c.get("id", "")) for c in active_chunks if c.get("id")]
    rag_context_str = format_rag_context(active_chunks)

    target_model = (llm_model or settings.default_llm_model or "gemini-3.5-flash-lite").strip()

    # Chế độ mock hoặc thiếu API key -> dùng fallback an toàn
    if target_model.lower() == "mock" or not has_gemini_api_key():
        if target_model.lower() != "mock" and not has_gemini_api_key():
            warnings.append("Chưa cấu hình GEMINI_API_KEY khả dụng, đã chuyển sang bản nháp tổng hợp cục bộ.")
        sample_answer, suggested_criteria = _build_fallback_draft(
            question=question,
            active_chunks=active_chunks,
            include_rubric=include_rubric,
            answer_style=effective_style,
        )
        return {
            "course_id": normalized_course,
            "answer_style": effective_style,
            "sample_answer": sample_answer,
            "suggested_criteria": suggested_criteria,
            "rag_references": retrieved_chunks,
            "used_chunk_ids": used_chunk_ids,
            "embedding_provider": effective_provider,
            "embedding_model": active_embedding_model,
            "reranker_provider": effective_reranker,
            "reranker_model": active_reranker_model,
            "llm_model": "mock-fallback" if target_model.lower() != "mock" else "mock",
            "status": "ai_draft",
            "notice": HITL_NOTICE,
            "warnings": warnings,
        }

    # 3. Gọi Gemini Structured Output sinh bản nháp Đáp án mẫu (+ Rubric nếu bật)
    schema_properties: dict[str, Any] = {
        "sample_answer": {
            "type": "STRING",
            "description": style_profile["schema_desc"],
        }
    }
    required_fields = ["sample_answer"]
    if include_rubric:
        schema_properties["suggested_criteria"] = {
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
        required_fields.append("suggested_criteria")

    response_schema = {
        "type": "OBJECT",
        "properties": schema_properties,
        "required": required_fields,
    }

    rag_block = (
        f"NGỮ CẢNH GIÁO TRÌNH ĐƯỢC GIẢNG VIÊN CHỌN (RAG CONTEXT):\n{rag_context_str}\n\n"
        if rag_context_str
        else "(Chưa có đoạn giáo trình RAG nào được chọn; hãy biên soạn đáp án theo chuẩn học thuật chuyên ngành của học phần.)\n\n"
    )
    ref_block = (
        f"ĐÁP ÁN MẪU CỦA GIẢNG VIÊN (NGUỒN CHÍNH — BẮT BUỘC BÁM SÁT KHI CHIA TIÊU CHÍ RUBRIC):\n{reference_answer.strip()}\n\n"
        if reference_answer and reference_answer.strip()
        else ""
    )
    rubric_instruction = (
        "4. Kèm `suggested_criteria` gồm 3-4 tiêu chí chấm điểm rõ ràng bám sát Đáp án mẫu (nếu có) "
        "và ngữ cảnh giáo trình, mỗi tiêu chí nêu rõ các ý bắt buộc phải có và cách chia điểm, tổng `max_score` ĐÚNG BẰNG 10.0.\n"
        if include_rubric
        else ""
    )

    prompt = (
        "Bạn là trợ lý học thuật AI hỗ trợ Giảng viên đại học biên soạn đề thi vấn đáp (mô hình Human-in-the-loop).\n"
        f"Học phần: {normalized_course}\n"
        f"Chủ đề: {topic or 'Chưa ghi rõ'}\n"
        f"Mức độ đáp án yêu cầu: {style_profile['label']} (`{effective_style}`)\n"
        f"Câu hỏi phát vấn:\n{question}\n\n"
        f"{ref_block}"
        f"{rag_block}"
        "YÊU CẦU:\n"
        "1. Soạn bản nháp `sample_answer` chính xác, bám sát các đoạn giáo trình ở trên nếu có, "
        "và TUÂN THỦ NGHIÊM NGẶT mức độ đáp án sau:\n"
        f"{style_profile['prompt_guidance']}\n"
        "2. Trình bày bằng VĂN BẢN THUẦN (xuống dòng bằng `- ` cho từng luận điểm/ý chính), "
        "TUYỆT ĐỐI KHÔNG dùng thẻ HTML (`<ul>`, `<li>`, `<p>`, `<br>`, `<b>`) hoặc cú pháp Markdown đậm/nghiêng (`**`, `##`).\n"
        "3. Không chèn lời chào mở đầu hay giải thích meta ngoài nội dung đáp án.\n"
        f"{rubric_instruction}"
        "5. Chỉ trả về JSON đúng theo schema."
    )

    try:
        response = run_with_gemini_client(
            lambda client: client.models.generate_content(
                model=target_model,
                contents=prompt,
                config=types.GenerateContentConfig(
                    response_mime_type="application/json",
                    response_schema=response_schema,
                    temperature=0.2,
                ),
            )
        )
        parsed = json.loads((response.text or "").strip() or "{}")
        sample_answer = _clean_html_to_text(parsed.get("sample_answer") or "")
        suggested_criteria = (
            _normalize_suggested_criteria(parsed.get("suggested_criteria") or [])
            if include_rubric
            else []
        )
        if not sample_answer:
            sample_answer, fallback_criteria = _build_fallback_draft(
                question=question,
                active_chunks=active_chunks,
                include_rubric=include_rubric,
                answer_style=effective_style,
            )
            if include_rubric and not suggested_criteria:
                suggested_criteria = fallback_criteria

        return {
            "course_id": normalized_course,
            "answer_style": effective_style,
            "sample_answer": sample_answer,
            "suggested_criteria": suggested_criteria,
            "rag_references": retrieved_chunks,
            "used_chunk_ids": used_chunk_ids,
            "embedding_provider": effective_provider,
            "embedding_model": active_embedding_model,
            "reranker_provider": effective_reranker,
            "reranker_model": active_reranker_model,
            "llm_model": target_model,
            "status": "ai_draft",
            "notice": HITL_NOTICE,
            "warnings": warnings,
        }
    except Exception as exc:
        print(f"[AI-SERVICE] Loi suggest_reference_answer ({target_model}): {exc}", flush=True)
        warnings.append(f"LLM gặp sự cố ({exc}), đã chuyển sang bản nháp tổng hợp cục bộ.")
        sample_answer, suggested_criteria = _build_fallback_draft(
            question=question,
            active_chunks=active_chunks,
            include_rubric=include_rubric,
            answer_style=effective_style,
        )
        return {
            "course_id": normalized_course,
            "answer_style": effective_style,
            "sample_answer": sample_answer,
            "suggested_criteria": suggested_criteria,
            "rag_references": retrieved_chunks,
            "used_chunk_ids": used_chunk_ids,
            "embedding_provider": effective_provider,
            "embedding_model": active_embedding_model,
            "reranker_provider": effective_reranker,
            "reranker_model": active_reranker_model,
            "llm_model": f"{target_model} (fallback)",
            "status": "ai_draft",
            "notice": HITL_NOTICE,
            "warnings": warnings,
        }
