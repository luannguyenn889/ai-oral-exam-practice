"""Các mô hình dữ liệu (Pydantic Schemas) cho phân hệ Nhận dạng giọng nói (STT).

Nhiệm vụ:
- TranscriptionRequest: Khuôn dữ liệu gửi vào khi yêu cầu phiên âm file âm thanh theo đường dẫn.
- TranscriptionResponse: Cấu trúc kết quả trả về gồm: văn bản thô (raw_transcript), văn bản chuẩn hóa (corrected_transcript), thời lượng, model sử dụng và thời gian xử lý.
- SpellCorrectionRequest: Khuôn dữ liệu gửi vào khi yêu cầu AI sửa chính tả / thuật ngữ CNTT cho đoạn văn bản có sẵn.
- SpellCorrectionResponse: Cấu trúc kết quả trả về của bước sửa chính tả.
"""

from typing import Literal, Optional
from pydantic import BaseModel, Field


SttProviderLiteral = Literal[
    "groq", "faster-whisper", "gemini", "whisper", "phowhisper", "mock"
]


class TranscriptionRequest(BaseModel):
    audio_path: str = Field(..., description="Đường dẫn tới file âm thanh cần nhận dạng")
    question_text: str = Field(default="", description="Nội dung câu hỏi đề thi để định hướng sửa lỗi thuật ngữ")
    rubric_summary: str = Field(default="", description="Tóm tắt các từ khóa/tiêu chí trong Rubric")
    stt_provider: Optional[SttProviderLiteral] = Field(
        default=None,
        description="Bộ nhận dạng giọng nói: groq, faster-whisper (cục bộ miễn phí), gemini, whisper, phowhisper, hoặc mock. Để trống sẽ dùng DEFAULT_STT_PROVIDER.",
    )
    stt_model_name: Optional[str] = Field(
        default=None,
        description="Tên model cụ thể (ví dụ: small/large-v3-turbo cho faster-whisper, whisper-large-v3 cho groq, vinai/PhoWhisper-small cho phowhisper)",
    )
    enable_spell_correction: bool = Field(
        default=True,
        description="Tự động sửa lỗi chính tả và thuật ngữ chuyên ngành CNTT theo ngữ cảnh câu hỏi + rubric",
    )
    correction_model: Optional[str] = Field(
        default=None,
        description="Model LLM dùng để sửa lỗi chính tả (để trống để dùng DEFAULT_LLM_MODEL trong cấu hình)",
    )


class TranscriptionResponse(BaseModel):
    raw_transcript: str
    corrected_transcript: str
    duration_seconds: float
    stt_model: str
    correction_model: str
    processing_time_ms: int


class SpellCorrectionRequest(BaseModel):
    transcript: str = Field(
        ...,
        min_length=1,
        max_length=10000,
        description="Văn bản thô cần sửa lỗi chính tả/thuật ngữ",
    )
    question_text: str = Field(default="", description="Câu hỏi đề thi")
    rubric_summary: str = Field(default="", description="Tóm tắt các tiêu chí Rubric")
    correction_model: Optional[str] = Field(
        default=None,
        description="Model LLM dùng để sửa lỗi chính tả (để trống để dùng DEFAULT_LLM_MODEL trong cấu hình)",
    )


class SpellCorrectionResponse(BaseModel):
    raw_transcript: str
    corrected_transcript: str
    correction_model: str


