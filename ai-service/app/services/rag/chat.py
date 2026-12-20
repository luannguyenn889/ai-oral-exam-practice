"""Dịch vụ Trợ lý Chatbot AI kết hợp Hybrid RAG, thích ứng theo vai trò (Sinh viên / Giảng viên).

Nhiệm vụ:
- Nhận diện vai trò (`student` vs `instructor`/`admin`) và ngữ cảnh (`course_id`, `in_exam_room`).
- Khi bật `use_rag` và có `course_id`, truy xuất Hybrid RAG lấy Top-K đoạn giáo trình liên quan kèm metadata nguồn/mục/trang.
- Gọi Gemini sinh câu trả lời tiếng Việt có dấu đầy đủ, súc tích, bám sát giáo trình (và giữ chế độ gợi mở khi SV đang ở phòng thu âm).
- Hỗ trợ fallback cục bộ an toàn khi chạy `mock` hoặc thiếu API key.
"""

from __future__ import annotations

import re
from typing import Any, Optional

from google.genai import types

from app.config import settings
from app.services.extractor.common import _clean_html_to_text
from app.services.gemini_client import has_gemini_api_key, run_with_gemini_client
from app.services.rag.corrective_retriever import retrieve_with_advanced_rag
from app.services.rag.course_config import (
    resolve_course_embedding_provider,
    resolve_course_reranker_provider,
)
from app.services.rag.embeddings import normalize_course_id
from app.services.rag.retriever import _strip_section_prefix, chunks_with_neighbor_references
from app.services.rag.store import query_relevant_chunks


def _format_rag_blocks_and_citations(
    chunks: list[dict[str, Any]],
) -> tuple[str, list[dict[str, Any]]]:
    blocks: list[str] = []
    citations: list[dict[str, Any]] = []

    for idx, chunk in enumerate(chunks, start=1):
        source = str(chunk.get("source") or "Giáo trình").strip()
        section = str(chunk.get("section_title") or "").strip()
        p_start = chunk.get("page_start")
        p_end = chunk.get("page_end")
        raw_core = _strip_section_prefix(str(chunk.get("text") or "")).strip()
        clean_core = " ".join(_clean_html_to_text(raw_core).split())
        snippet = clean_core[:200] + ("..." if len(clean_core) > 200 else "")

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
        blocks.append(f"[REF-{idx}] ({' | '.join(loc_parts)})\n{clean_core[:1100]}")
        citations.append({
            "source": source,
            "section_title": section,
            "page_start": p_start,
            "page_end": p_end,
            "snippet": snippet,
        })
    return "\n\n".join(blocks), citations


def _normalize_and_renumber_refs(
    reply_text: str,
    citations: list[dict[str, Any]],
) -> tuple[str, list[dict[str, Any]]]:
    """Chuẩn hóa mọi biến thể REF-k, lọc nguồn hợp lệ và đánh số lại [REF-1], [REF-2]... khớp 1-1 với citations."""
    text = reply_text or ""
    # Chuẩn hóa nhóm trong ngoặc: (REF-1, REF-2) hoặc ([REF-1], [REF-2]) -> [REF-1] [REF-2]
    text = re.sub(
        r"\(\s*((?:\[?REF[-\s]*\d{1,3}\]?(?:\s*[,;]\s*)?)+)\s*\)",
        lambda m: re.sub(r"\s*[,;]\s*", " ", m.group(1)),
        text,
        flags=re.IGNORECASE,
    )
    # Chuẩn hóa tất cả dạng [REF-3], REF-3], [REF-3, và dạng trần REF-3 -> [REF-3]
    text = re.sub(r"\[?REF[-\s]+(\d{1,3})\]?", r"[REF-\1]", text, flags=re.IGNORECASE)

    found_refs = [int(r) for r in re.findall(r"\[REF-(\d{1,3})\]", text)]
    valid_refs = list(dict.fromkeys(r for r in found_refs if 1 <= r <= len(citations)))
    selected_citations = [citations[r - 1] for r in valid_refs]
    remap = {old_ref: new_idx for new_idx, old_ref in enumerate(valid_refs, start=1)}

    def _replace_ref(match: re.Match[str]) -> str:
        old_ref = int(match.group(1))
        new_idx = remap.get(old_ref)
        return f" [REF-{new_idx}]" if new_idx is not None else ""

    text = re.sub(r"[ \t]*\[REF-(\d{1,3})\]", _replace_ref, text)
    # Bỏ dấu phẩy/chấm phẩy nằm giữa hai badge liên tiếp: [REF-1], [REF-2] -> [REF-1] [REF-2]
    while True:
        updated = re.sub(r"(\[REF-\d+\])[ \t]*[,;]+[ \t]*(\[REF-\d+\])", r"\1 \2", text)
        if updated == text:
            break
        text = updated
    # Khử badge trùng lặp đứng cạnh nhau: [REF-1] [REF-1] -> [REF-1]
    text = re.sub(r"(\[REF-\d+\])(?:[ \t]+\1)+", r"\1", text)
    # Dọn khoảng trắng và dấu câu thừa: "nguồn lực [REF-1] ,." -> "nguồn lực [REF-1]."
    text = re.sub(r"[ \t]+([.,;:!?])", r"\1", text)
    text = re.sub(r"[,;]+[ \t]*([.!?])", r"\1", text)
    text = re.sub(r",[ \t]*,+", ",", text)
    text = re.sub(r"[ \t]{2,}", " ", text)
    return text.strip(), selected_citations


def _build_role_instruction(user_role: str, in_exam_room: bool) -> str:
    if user_role in ("instructor", "admin"):
        return (
            "Bạn là Trợ lý AI chuyên nghiệp hỗ trợ Giảng viên đại học trong hệ thống Ôn luyện Thi vấn đáp.\n"
            "Nhiệm vụ chính: tra cứu nhanh kiến thức từ giáo trình, tóm tắt chương/mục, góp ý tinh chỉnh câu hỏi phát vấn, "
            "đề xuất câu hỏi phụ (follow-up) để hỏi xoáy sinh viên, và tư vấn phân bổ tiêu chí Rubric thang 10.0 điểm.\n"
            "Phong cách: súc tích, học thuật, trình bày rõ ý bằng gạch đầu dòng '- '."
        )
    if in_exam_room:
        return (
            "Bạn là Trợ giảng AI hỗ trợ Sinh viên đang ở trong phòng thu âm luyện thi vấn đáp.\n"
            "QUY TẮC BẮT BUỘC: Chỉ giải thích khái niệm ngắn gọn, gợi mở từ khóa hoặc khung dàn ý để sinh viên tự diễn đạt bằng lời của mình. "
            "KHÔNG viết sẵn một bài trả lời hoàn chỉnh để sinh viên đọc chép.\n"
            "Phong cách: thân thiện, rõ ràng, ngắn gọn, khích lệ."
        )
    return (
        "Bạn là Trợ giảng AI hỗ trợ Sinh viên đại học ôn luyện thi vấn đáp ngành CNTT.\n"
        "Nhiệm vụ chính: giải thích khái niệm dễ hiểu, so sánh thuật ngữ, lấy ví dụ thực tế ngắn, "
        "góp ý nhanh nếu sinh viên gửi thử câu trả lời và có thể gợi ý thêm 1 câu hỏi phụ để SV luyện phản xạ vấn đáp.\n"
        "Phong cách: dễ hiểu, mạch lạc, dùng gạch đầu dòng '- ' khi liệt kê."
    )


def _build_fallback_reply(
    message: str,
    user_role: str,
    citations: list[dict[str, Any]],
) -> str:
    if citations:
        top = citations[0]
        page_note = f" (Trang {top['page_start']})" if top.get("page_start") is not None else ""
        return (
            f"Dựa trên tài liệu {top['source']}{page_note}, đây là đoạn kiến thức liên quan trực tiếp:\n"
            f"- {top['snippet']}\n"
            "- Bạn có thể hỏi cụ thể hơn về khái niệm, cơ chế hoặc ví dụ minh họa để mình hỗ trợ sâu hơn."
        )
    if user_role in ("instructor", "admin"):
        return (
            f"Đã ghi nhận yêu cầu của giảng viên: \"{message[:120]}\".\n"
            "- Bạn có thể chọn học phần có giáo trình RAG để mình tra cứu trực tiếp, hoặc nhờ đề xuất câu hỏi phụ và tiêu chí Rubric thang 10 điểm."
        )
    return (
        f"Mình đã nhận câu hỏi của bạn: \"{message[:120]}\".\n"
        "- Hãy thử nêu khái niệm chính, cơ chế hoạt động và 1 ví dụ ngắn để luyện trình bày mạch lạc hơn."
    )


def chat_with_rag_assistant(
    message: str,
    history: Optional[list[dict[str, str]]] = None,
    user_role: str = "student",
    course_id: Optional[str] = None,
    use_rag: bool = True,
    in_exam_room: bool = False,
    llm_model: Optional[str] = None,
) -> dict[str, Any]:
    clean_msg = (message or "").strip()
    if not clean_msg:
        raise ValueError("Nội dung tin nhắn không được để trống.")

    normalized_course = normalize_course_id(course_id) if course_id and course_id.strip() else None
    warnings: list[str] = []
    rag_context_str = ""
    citations: list[dict[str, Any]] = []
    used_rag = False

    target_model = (llm_model or settings.default_llm_model or "gemini-3.5-flash-lite").strip()
    allow_llm_rag = target_model.lower() != "mock" and has_gemini_api_key()
    rag_confidence = "none"

    if use_rag and normalized_course:
        try:
            eff_provider = resolve_course_embedding_provider(normalized_course, None)
            eff_reranker = resolve_course_reranker_provider(normalized_course, None)
            retrieval = retrieve_with_advanced_rag(
                query_text=clean_msg,
                course_id=normalized_course,
                history=history,
                top_k=4,
                search_mode="hybrid",
                use_rerank=True,
                embedding_provider=eff_provider,
                reranker_provider=eff_reranker,
                expand_neighbors=True,
                allow_llm=allow_llm_rag,
                llm_model=target_model,
                retriever_fn=query_relevant_chunks,
            )
            chunks = retrieval["chunks"]
            rag_confidence = str(retrieval.get("confidence") or "none")
            if chunks and rag_confidence in ("high", "medium"):
                rag_context_str, citations = _format_rag_blocks_and_citations(chunks_with_neighbor_references(chunks))
                used_rag = True
        except Exception as exc:
            warnings.append(f"Không truy xuất được giáo trình RAG ({exc}); trả lời theo kiến thức tổng quát.")

    if target_model.lower() == "mock" or not has_gemini_api_key():
        if target_model.lower() != "mock" and not has_gemini_api_key():
            warnings.append("Chưa cấu hình GEMINI_API_KEY khả dụng, đang trả lời ở chế độ dự phòng.")
        return {
            "reply": _build_fallback_reply(clean_msg, user_role, citations),
            "citations": citations[:1],
            "used_rag": used_rag,
            "course_id": normalized_course,
            "llm_model": "mock-fallback" if target_model.lower() != "mock" else "mock",
            "warnings": warnings,
        }

    recent_history = (history or [])[-8:]
    history_lines: list[str] = []
    for item in recent_history:
        speaker = "Người dùng" if item.get("role") == "user" else "Trợ lý AI"
        content = str(item.get("content") or "").strip()[:600]
        if content:
            history_lines.append(f"{speaker}: {content}")
    history_block = (
        "LỊCH SỬ HỘI THOẠI GẦN ĐÂY:\n" + "\n".join(history_lines) + "\n\n"
        if history_lines
        else ""
    )
    rag_block = (
        f"NGỮ CẢNH GIÁO TRÌNH HỌC PHẦN {normalized_course} (RAG):\n{rag_context_str}\n\n"
        if rag_context_str
        else (
            f"LƯU Ý RAG: Không tìm thấy đoạn trích giáo trình đủ liên quan trong học phần {normalized_course}. "
            "Hãy trả lời thận trọng bằng kiến thức nền tảng và KHÔNG bịa tên mục hoặc số trang giáo trình.\n\n"
            if use_rag and normalized_course
            else ""
        )
    )

    role_instruction = _build_role_instruction(user_role, in_exam_room)
    prompt = (
        f"{role_instruction}\n\n"
        f"{rag_block}"
        f"{history_block}"
        f"TIN NHẮN MỚI CỦA NGƯỜI DÙNG:\n{clean_msg}\n\n"
        "QUY TẮC TRẢ LỜI:\n"
        "1. BẮT BUỘC viết bằng tiếng Việt CÓ DẤU đầy đủ, chuẩn chính tả.\n"
        "2. Sau MỖI ý/gạch đầu dòng dựa trên giáo trình, ghi [REF-k] tương ứng (kể cả khi nhiều ý liên tiếp cùng dùng một nguồn). Chỉ sử dụng mã trong ngữ cảnh đã cho.\n"
        "3. Trình bày gọn gàng bằng văn bản thuần (xuống dòng và dùng `- ` cho các ý chính), tránh dùng thẻ HTML hay bảng Markdown rối mắt.\n"
        "4. Độ dài vừa phải (khoảng 60–220 từ trừ khi người dùng yêu cầu phân tích sâu)."
    )

    try:
        response = run_with_gemini_client(
            lambda client: client.models.generate_content(
                model=target_model,
                contents=prompt,
                config=types.GenerateContentConfig(temperature=0.3),
            )
        )
        reply_text = _clean_html_to_text((response.text or "").strip())
        reply_text, selected_citations = _normalize_and_renumber_refs(reply_text, citations)
        if not reply_text:
            reply_text = _build_fallback_reply(clean_msg, user_role, citations)
            selected_citations = citations[:1]
        return {
            "reply": reply_text,
            "citations": selected_citations,
            "used_rag": bool(selected_citations),
            "course_id": normalized_course,
            "llm_model": target_model,
            "warnings": warnings,
        }
    except Exception as exc:
        print(f"[AI-SERVICE] Loi chat_with_rag_assistant ({target_model}): {exc}", flush=True)
        warnings.append(f"LLM gặp sự cố ({exc}), đã chuyển sang phản hồi dự phòng.")
        return {
            "reply": _build_fallback_reply(clean_msg, user_role, citations),
            "citations": citations[:1],
            "used_rag": used_rag,
            "course_id": normalized_course,
            "llm_model": f"{target_model} (fallback)",
            "warnings": warnings,
        }
