"""Mở rộng truy vấn song ngữ tổng quát (Domain-agnostic Bilingual Query Expansion) cho kho tài liệu đa ngành.

Nhiệm vụ:
- Hoàn toàn không phụ thuộc từ điển cứng của bất kỳ ngành nghề cụ thể nào (dùng được cho CNTT, Y khoa,
  Luật, Kinh tế, Khoa học tự nhiên, sách báo tổng quát...).
- Tự động nhận diện ngôn ngữ thực tế trong kho tài liệu học phần (`detect_corpus_languages`) để chỉ
  kích hoạt dịch song ngữ khi ngôn ngữ câu hỏi khác với ngôn ngữ có trong kho tài liệu (tránh tốn
  latency/quota LLM khi kho tài liệu và câu hỏi cùng một ngôn ngữ).
- Hỗ trợ hai chiều Việt -> Anh và Anh -> Việt thông qua LLM tổng quát có bộ nhớ đệm LRU (fail-safe).
"""

from __future__ import annotations

from functools import lru_cache
import re
from typing import Any, Optional

from app.config import settings

_VIETNAMESE_DIACRITIC_RE = re.compile(
    r"[àáạảãâầấậẩẫăằắặẳẵèéẹẻẽêềếệểễìíịỉĩòóọỏõôồốộổỗơờớợởỡùúụủũưừứựửữỳýỵỷỹđ]",
    re.IGNORECASE,
)
_ASCII_WORD_RE = re.compile(r"\b[A-Za-z]{3,}\b")


def has_vietnamese(text: str) -> bool:
    """Kiểm tra nhanh văn bản có chứa dấu tiếng Việt hay không."""
    return bool(_VIETNAMESE_DIACRITIC_RE.search(text or ""))


def detect_query_language(query: str) -> str:
    """Phân loại sơ bộ ngôn ngữ truy vấn ('vi' hoặc 'en')."""
    return "vi" if has_vietnamese(query) else "en"


def detect_corpus_languages(
    docs: list[dict[str, Any]],
    sample_size: int = 24,
) -> set[str]:
    """Lấy mẫu nhanh các chunk trong kho tài liệu để xác định kho có tiếng Việt ('vi') và/hoặc tiếng Anh ('en')."""
    if not docs:
        return set()
    total = len(docs)
    step = max(1, total // max(1, sample_size))
    sampled = docs[::step][:sample_size]

    langs: set[str] = set()
    for doc in sampled:
        text = str(doc.get("text") or "")
        if not text:
            continue
        vi_hits = len(_VIETNAMESE_DIACRITIC_RE.findall(text))
        if vi_hits >= 3:
            langs.add("vi")
        elif len(_ASCII_WORD_RE.findall(text)) >= 6:
            langs.add("en")
        if len(langs) == 2:
            break
    return langs


@lru_cache(maxsize=512)
def _llm_translate_search_query(cleaned_query: str, target_lang: str) -> str:
    """Dịch nhanh truy vấn tìm kiếm sang ngôn ngữ đích (tổng quát mọi lĩnh vực, có cache LRU)."""
    try:
        from app.services.gemini_client import has_gemini_api_key, run_with_gemini_client
        from google.genai import types

        if not has_gemini_api_key():
            return ""
        target_name = "English" if target_lang == "en" else "Vietnamese"
        prompt = (
            f"Translate the following search query (from any academic, technical, business, legal, medical, "
            f"or general domain) into a concise {target_name} search query for document retrieval. "
            f"Keep all domain terminology, formulas, and proper nouns accurate. "
            f"Output ONLY the translated query (max 30 words), with no explanation or quotes:\n"
            f"{cleaned_query}"
        )
        response = run_with_gemini_client(
            lambda client: client.models.generate_content(
                model=settings.default_llm_model or "gemini-3.5-flash-lite",
                contents=prompt,
                config=types.GenerateContentConfig(
                    temperature=0.0,
                    max_output_tokens=80,
                ),
            )
        )
        translated = re.sub(r"\s+", " ", (response.text or "")).strip().strip("\"'`")
        if len(translated) < 3 or len(translated) > 260:
            return ""
        return translated
    except Exception:
        return ""


def build_bilingual_query(
    query: str,
    corpus_languages: Optional[set[str]] = None,
    use_llm: Optional[bool] = None,
) -> str:
    """Sinh truy vấn song ngữ (Việt <-> Anh) tổng quát cho mọi lĩnh vực tài liệu.

    - Nếu `corpus_languages` được cung cấp và kho tài liệu KHÔNG có ngôn ngữ đích tương ứng,
      trả về chuỗi rỗng ngay lập tức (không gọi LLM thừa).
    - Hoàn toàn fail-safe: trả về chuỗi rỗng nếu tắt tính năng hoặc không có API key.
    """
    if not query or not query.strip():
        return ""
    if not getattr(settings, "rag_bilingual_expansion_enabled", True):
        return ""

    allow_llm = (
        use_llm
        if use_llm is not None
        else bool(getattr(settings, "rag_llm_query_expansion_enabled", True))
    )
    if not allow_llm:
        return ""

    cleaned = re.sub(r"\s+", " ", query).strip()
    query_lang = detect_query_language(cleaned)
    target_lang = "en" if query_lang == "vi" else "vi"

    if corpus_languages is not None and corpus_languages and target_lang not in corpus_languages:
        return ""

    translated = _llm_translate_search_query(cleaned, target_lang)
    if not translated or translated.lower() == cleaned.lower():
        return ""
    return translated
