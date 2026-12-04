"""Viết lại truy vấn hội thoại (Conversational Query Rewriting), tách truy vấn (Query Decomposition)
và mở rộng truy vấn phục hồi (Corrective Query Broadening) cho Advanced RAG.

Nhiệm vụ:
- `rewrite_conversational_query`: Kết hợp lịch sử hội thoại để biến câu hỏi nối tiếp ("ưu nhược điểm của nó?")
  thành câu hỏi độc lập rõ nghĩa trước khi truy xuất tài liệu.
- `decompose_query`: Tách câu hỏi so sánh hoặc nhiều vế ("so sánh Agile và Waterfall") thành các truy vấn con
  để tránh kết quả Top-K bị lệch về một khái niệm duy nhất.
- `broaden_query_for_retry`: Tạo truy vấn rộng/tổng quát hơn khi vòng truy xuất đầu tiên (CRAG) yếu hoặc rỗng.
- Toàn bộ hàm đều fail-safe: hoạt động tốt kể cả khi chạy chế độ `mock` hoặc không có `GEMINI_API_KEY`.
"""

from __future__ import annotations

import re
from typing import Optional

from app.config import settings
from app.services.rag.embeddings import clean_oral_query

# Các mẫu đại từ / từ nối cho thấy câu hỏi đang phụ thuộc ngữ cảnh lượt trước
_FOLLOWUP_PATTERNS = (
    r"\b(?:nó|chúng|cái này|cái đó|cái kia|phần này|phần đó|mục này|mục đó)\b",
    r"\b(?:mô hình đó|mô hình này|phương pháp đó|phương pháp này|khái niệm đó|khái niệm này)\b",
    r"\b(?:ở trên|phía trên|vừa nêu|vừa nói|vừa rồi|như trên|tiếp theo|nói rõ hơn|giải thích thêm|ví dụ thêm)\b",
    r"^\s*(?:còn|thế còn|vậy còn|vậy thì|thế thì|ưu nhược điểm|ưu điểm|nhược điểm|ví dụ|tại sao|như thế nào)\b",
    r"\b(?:it|its|they|them|their|this one|that one|above|previous|earlier|elaborate|more examples?)\b",
)
_FOLLOWUP_RE = re.compile("|".join(_FOLLOWUP_PATTERNS), re.IGNORECASE)

# Mẫu nhận diện câu hỏi so sánh / phân biệt hai thực thể
_COMPARE_PATTERNS = (
    re.compile(
        r"(?:so\s+sánh|phân\s+biệt|khác\s+nhau\s+giữa|sự\s+khác\s+biệt\s+giữa|đối\s+chiếu)\s+(.+?)\s+(?:và|với|vs\.?|hay|so\s+với)\s+(.+)",
        re.IGNORECASE,
    ),
    re.compile(
        r"(?:compare|contrast|difference(?:s)?\s+between|distinguish\s+between)\s+(.+?)\s+(?:and|vs\.?|versus|with)\s+(.+)",
        re.IGNORECASE,
    ),
)

_TRAILING_CLAUSE_RE = re.compile(
    r"(?:,\s*|\s+)(?:là\s+gì|như\s+thế\s+nào|ra\s+sao|có\s+gì\s+khác|trong\s+thực\s+tế|và\s+cho\s+ví\s+dụ|kèm\s+ví\s+dụ).*$",
    re.IGNORECASE,
)

_RETRY_STRIP_PATTERNS = (
    r"\b(?:hãy|xin|giúp mình|cho mình hỏi|trình bày chi tiết|giải thích ngắn gọn|tóm tắt nhanh)\b",
    r"\b(?:ưu nhược điểm|so sánh|phân tích|cho ví dụ|ví dụ minh họa|trong thực tế|là gì|như thế nào|tại sao)\b",
    r"\b(?:please|explain|describe|briefly|compare|summarize|what is|how does|give an example)\b",
)
_RETRY_STRIP_RE = re.compile("|".join(_RETRY_STRIP_PATTERNS), re.IGNORECASE)


def needs_conversational_rewrite(
    query: str,
    history: Optional[list[dict[str, str]]] = None,
) -> bool:
    """Kiểm tra nhanh câu hỏi có cần viết lại theo lịch sử hội thoại hay không."""
    clean = (query or "").strip()
    if not clean or not history:
        return False
    has_prior_context = any((item.get("content") or "").strip() for item in history)
    if not has_prior_context:
        return False
    if _FOLLOWUP_RE.search(clean):
        return True
    # Câu hỏi quá ngắn (<= 5 từ) trong hội thoại đang diễn ra thường phụ thuộc ngữ cảnh
    words = re.findall(r"[0-9A-Za-zÀ-ỹ]+", clean)
    return len(words) <= 5


def _heuristic_rewrite_with_history(
    query: str,
    history: list[dict[str, str]],
) -> str:
    """Fallback không cần LLM: ghép chủ đề gần nhất từ lịch sử người dùng vào câu hỏi nối tiếp."""
    last_user_msg = ""
    for item in reversed(history):
        if item.get("role") == "user":
            content = re.sub(r"\s+", " ", str(item.get("content") or "")).strip()
            if content and content.lower() != query.lower():
                last_user_msg = content[:160]
                break
    if not last_user_msg:
        return query
    topic = re.sub(r"[?!.:;]+$", "", last_user_msg).strip()
    combined = f"{topic} — {query}" if topic else query
    return combined[:260]


def rewrite_conversational_query(
    query: str,
    history: Optional[list[dict[str, str]]] = None,
    allow_llm: bool = True,
    llm_model: Optional[str] = None,
) -> str:
    """Viết lại câu hỏi nối tiếp thành truy vấn độc lập dựa trên lịch sử hội thoại gần nhất."""
    clean = re.sub(r"\s+", " ", (query or "")).strip()
    if not clean or not history or not needs_conversational_rewrite(clean, history):
        return clean

    recent = history[-4:]
    if allow_llm:
        try:
            from app.services.gemini_client import has_gemini_api_key, run_with_gemini_client
            from google.genai import types

            if has_gemini_api_key():
                convo_lines: list[str] = []
                for item in recent:
                    role = "User" if item.get("role") == "user" else "Assistant"
                    text = re.sub(r"\s+", " ", str(item.get("content") or "")).strip()[:300]
                    if text:
                        convo_lines.append(f"{role}: {text}")
                if convo_lines:
                    prompt = (
                        "Rewrite the user's latest message into a standalone, self-contained search query "
                        "for retrieving textbook passages. Resolve pronouns/references using the conversation "
                        "history, keep the original language and technical terms, and do NOT answer the question.\n"
                        "Output ONLY the rewritten query (max 35 words), with no quotes or explanation.\n\n"
                        "Conversation history:\n"
                        + "\n".join(convo_lines)
                        + f"\n\nLatest user message: {clean}"
                    )
                    target = (llm_model or settings.default_llm_model or "gemini-2.5-flash").strip()
                    response = run_with_gemini_client(
                        lambda client: client.models.generate_content(
                            model=target,
                            contents=prompt,
                            config=types.GenerateContentConfig(
                                temperature=0.0,
                                max_output_tokens=90,
                            ),
                        )
                    )
                    rewritten = re.sub(r"\s+", " ", (response.text or "")).strip().strip("\"'`")
                    if 4 <= len(rewritten) <= 280:
                        return rewritten
        except Exception:
            pass

    return _heuristic_rewrite_with_history(clean, recent)


def _clean_entity_phrase(raw: str) -> str:
    cleaned = _TRAILING_CLAUSE_RE.sub("", raw or "")
    cleaned = re.sub(r"[?!.:;]+$", "", cleaned).strip(" ,;-")
    cleaned = re.sub(r"\s+", " ", cleaned)
    return cleaned


def decompose_query(
    query: str,
    max_sub_queries: int = 3,
    allow_llm: bool = False,
    llm_model: Optional[str] = None,
) -> list[str]:
    """Tách câu hỏi so sánh hoặc đa ý thành danh sách truy vấn con (luôn giữ câu gốc ở đầu nếu cần).

    Ưu tiên tách bằng luật regex (0ms latency, hoạt động offline). Chỉ gọi LLM khi `allow_llm=True`
    và câu hỏi dài/phức tạp chưa tách được bằng regex.
    """
    clean = re.sub(r"\s+", " ", (query or "")).strip()
    if not clean:
        return []

    sub_queries: list[str] = []
    for pattern in _COMPARE_PATTERNS:
        m = pattern.search(clean)
        if m:
            left = _clean_entity_phrase(m.group(1))
            right = _clean_entity_phrase(m.group(2))
            if len(left) >= 2 and len(right) >= 2 and left.lower() != right.lower():
                sub_queries = [clean, left, right]
                return sub_queries[: max(1, max_sub_queries)]

    # Tách các câu hỏi có nhiều câu rõ rệt (ví dụ: "A là gì? B hoạt động ra sao?")
    question_parts = [
        re.sub(r"\s+", " ", part).strip()
        for part in re.split(r"[?;]+", clean)
        if len(part.strip()) >= 8
    ]
    if len(question_parts) >= 2:
        deduped: list[str] = []
        seen: set[str] = set()
        for part in question_parts:
            key = part.lower()
            if key not in seen:
                seen.add(key)
                deduped.append(part)
        if len(deduped) >= 2:
            return deduped[: max(1, max_sub_queries)]

    if allow_llm and len(clean) >= 70:
        try:
            from app.services.gemini_client import has_gemini_api_key, run_with_gemini_client
            from google.genai import types

            if has_gemini_api_key():
                prompt = (
                    "If the following academic question asks about 2 or more distinct concepts/sub-questions, "
                    "split it into 2 to 3 concise search queries (one per line, no numbering or bullets) "
                    "in the same language. If it is already a single focused question, return ONLY the original query.\n"
                    f"Question: {clean}"
                )
                target = (llm_model or settings.default_llm_model or "gemini-2.5-flash").strip()
                response = run_with_gemini_client(
                    lambda client: client.models.generate_content(
                        model=target,
                        contents=prompt,
                        config=types.GenerateContentConfig(
                            temperature=0.0,
                            max_output_tokens=120,
                        ),
                    )
                )
                lines = [
                    re.sub(r"^[\-\*\d\.\)\s]+", "", ln).strip().strip("\"'`")
                    for ln in (response.text or "").splitlines()
                ]
                valid = [ln for ln in lines if 4 <= len(ln) <= 200]
                if len(valid) >= 2:
                    return valid[: max(1, max_sub_queries)]
        except Exception:
            pass

    return [clean]


def broaden_query_for_retry(
    query: str,
    allow_llm: bool = True,
    llm_model: Optional[str] = None,
) -> str:
    """Tạo truy vấn rộng/tổng quát hơn cho vòng thử lại Corrective RAG (CRAG)."""
    clean = re.sub(r"\s+", " ", (query or "")).strip()
    if not clean:
        return ""

    if allow_llm:
        try:
            from app.services.gemini_client import has_gemini_api_key, run_with_gemini_client
            from google.genai import types

            if has_gemini_api_key():
                prompt = (
                    "The previous textbook search for this query returned no strong matches. "
                    "Rewrite it into a broader, keyword-focused academic search query (include core technical terms "
                    "or standard synonyms, keep it concise under 20 words). Output ONLY the search query:\n"
                    f"{clean}"
                )
                target = (llm_model or settings.default_llm_model or "gemini-2.5-flash").strip()
                response = run_with_gemini_client(
                    lambda client: client.models.generate_content(
                        model=target,
                        contents=prompt,
                        config=types.GenerateContentConfig(
                            temperature=0.1,
                            max_output_tokens=60,
                        ),
                    )
                )
                broadened = re.sub(r"\s+", " ", (response.text or "")).strip().strip("\"'`")
                if 3 <= len(broadened) <= 200 and broadened.lower() != clean.lower():
                    return broadened
        except Exception:
            pass

    # Fallback cục bộ: lược bỏ từ ngữ giao tiếp/hỏi đáp, giữ lại từ khóa cốt lõi
    stripped = _RETRY_STRIP_RE.sub(" ", clean_oral_query(clean))
    stripped = re.sub(r"[?!.,:;]+", " ", stripped)
    stripped = re.sub(r"\s+", " ", stripped).strip()
    if len(stripped) >= 3 and stripped.lower() != clean.lower():
        return stripped
    return clean
