"""Gọi LLM chấm điểm (Gemini Structured Output / Ollama JSON) kèm retry có kiểm soát.

Nhiệm vụ:
- `_call_llm_raw`: Tách biệt việc gọi Gemini (giữ nguyên cơ chế xoay vòng API key của
  `gemini_client.py`) và Ollama local.
- `build_retry_prompt`: Xây dựng prompt sửa lỗi cụ thể dựa trên lỗi Pydantic / Rubric /
  trích dẫn RAG của lần trả lời trước.
- `generate_validated_grading`: Thực hiện tối đa `1 + max_retries` lượt gọi trong ngân sách
  thời gian `timeout_seconds`. Chỉ retry đối với lỗi cấu trúc/nghiệp vụ/trích dẫn, không
  retry đối với lỗi API key, quota hay lỗi mạng.
"""

from __future__ import annotations

import time
from typing import Any, Callable, Optional

from google.genai import types
from pydantic import ValidationError

from app.config import settings
from app.schemas.grading_output import GradingOutputInvalidError, LLMGradingOutput
from app.services import stt_service
from app.services.gemini_client import run_with_gemini_client
from app.services.grading_citations import GEMINI_RUBRIC_EVALUATION_SCHEMA
from app.services.grading_validator import (
    format_pydantic_errors,
    parse_llm_grading_output,
    validate_against_rubric,
    validate_citation_references,
)

_MAX_PREV_OUTPUT_CHARS = 3000


def _call_llm_raw(llm_model: str, prompt: str) -> str:
    is_local = "ollama" in llm_model.lower() or llm_model.startswith("gemma3")
    if is_local:
        ollama_model_name = llm_model.split()[0] if " " in llm_model else llm_model
        return stt_service.call_ollama_api(ollama_model_name, prompt, is_json=True)

    response = run_with_gemini_client(
        lambda client: client.models.generate_content(
            model=llm_model,
            contents=prompt,
            config=types.GenerateContentConfig(
                response_mime_type="application/json",
                response_schema=GEMINI_RUBRIC_EVALUATION_SCHEMA,
                temperature=0.1,
            ),
        ),
        missing_key_message="Chưa cấu hình GEMINI_API_KEY / GEMINI_API_KEYS trong file .env để chấm điểm.",
    )
    return (response.text or "").strip()


def build_retry_prompt(
    base_prompt: str,
    previous_raw_output: str,
    errors: list[str],
) -> str:
    """Tạo prompt yêu cầu LLM sửa đúng các lỗi validation của lần sinh trước."""
    bullet_errors = "\n".join(f"- {err}" for err in errors)
    prev_snippet = (previous_raw_output or "").strip()
    if len(prev_snippet) > _MAX_PREV_OUTPUT_CHARS:
        prev_snippet = prev_snippet[:_MAX_PREV_OUTPUT_CHARS] + "\n...(đã cắt bớt)"

    return (
        f"{base_prompt}\n\n"
        "======================================================================\n"
        "PHẢN HỒI SỬA LỖI (BẮT BUỘC KHẮC PHỤC TOÀN BỘ TRƯỚC KHI TRẢ VỀ):\n"
        "Kết quả JSON ở lần chấm trước KHÔNG HỢP LỆ vì các lỗi sau:\n"
        f"{bullet_errors}\n\n"
        "Kết quả lỗi trước đó (chỉ để đối chiếu và sửa):\n"
        f"{prev_snippet}\n\n"
        "Hãy chấm/đánh giá lại cho đúng hoàn toàn với Rubric, JSON schema và các đoạn [REF-k] đã cung cấp.\n"
        "Nếu không có đoạn [REF-k] nào khớp nguyên văn cho lỗi đó thì đặt `ref_index = 0` và `evidence_quote = \"\"`.\n"
        "BẮT BUỘC CHỈ TRẢ VỀ DUY NHẤT 1 ĐỐI TƯỢNG JSON HỢP LỆ.\n"
    )


def generate_validated_grading(
    *,
    llm_model: str,
    prompt: str,
    rubric_items: list[dict[str, Any]],
    rag_chunks: list[dict[str, Any]],
    max_retries: Optional[int] = None,
    timeout_seconds: Optional[float] = None,
    retry_on_invalid_citations: Optional[bool] = None,
    llm_caller: Optional[Callable[[str, str], str]] = None,
) -> tuple[LLMGradingOutput, int]:
    """Gọi LLM và xác thực kết quả bằng Pydantic + Rubric + Trích dẫn RAG kèm retry.

    Trả về `(validated_output, attempts)`.
    """
    effective_max_retries = (
        settings.grading_validation_max_retries if max_retries is None else max(0, max_retries)
    )
    effective_timeout = (
        settings.grading_validation_timeout_seconds
        if timeout_seconds is None
        else max(1.0, float(timeout_seconds))
    )
    effective_citation_retry = (
        settings.grading_retry_on_invalid_citations
        if retry_on_invalid_citations is None
        else bool(retry_on_invalid_citations)
    )
    caller = llm_caller or _call_llm_raw

    max_attempts = 1 + effective_max_retries
    deadline = time.monotonic() + effective_timeout
    current_prompt = prompt
    last_errors: list[str] = []

    for attempt in range(1, max_attempts + 1):
        # Chỉ gọi caller; mọi lỗi API key / quota / 503 / mạng đều propagate ngay.
        raw_text = caller(llm_model, current_prompt)

        errors: list[str] = []
        parsed: Optional[LLMGradingOutput] = None

        try:
            parsed = parse_llm_grading_output(raw_text)
        except ValidationError as exc:
            errors = format_pydantic_errors(exc)
        except ValueError as exc:
            errors = [str(exc)]

        if parsed is not None:
            try:
                validate_against_rubric(parsed, rubric_items)
            except ValueError as exc:
                errors = [line.strip() for line in str(exc).splitlines() if line.strip()]

        if parsed is not None and not errors and effective_citation_retry:
            citation_errors = validate_citation_references(parsed, rag_chunks)
            if citation_errors:
                errors = citation_errors

        if parsed is not None and not errors:
            if attempt > 1:
                print(
                    f"[AI-SERVICE][GRADING-RETRY] Thành công ở lần thử {attempt}/{max_attempts}.",
                    flush=True,
                )
            return parsed, attempt

        last_errors = errors
        print(
            f"[AI-SERVICE][GRADING-VALIDATION] Lần {attempt}/{max_attempts} không hợp lệ: "
            f"{'; '.join(errors)[:300]}",
            flush=True,
        )

        if attempt >= max_attempts:
            break
        if time.monotonic() >= deadline:
            last_errors = last_errors + [
                f"Đã vượt thời gian chờ retry tối đa ({effective_timeout:.0f}s)."
            ]
            break

        current_prompt = build_retry_prompt(prompt, raw_text, errors)

    raise GradingOutputInvalidError(
        "Hệ thống chưa thể hoàn tất đánh giá do phản hồi AI không hợp lệ. Vui lòng thử chấm lại.",
        attempts=attempt,
        validation_errors=last_errors,
    )
