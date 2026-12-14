"""Các mô hình dữ liệu (Pydantic Schemas) cho phân hệ Text-to-Speech (Edge TTS)."""

from typing import Optional

from pydantic import BaseModel, Field


class TtsVoiceOption(BaseModel):
    id: str = Field(..., description="Mã giọng đọc Edge TTS (ví dụ: vi-VN-HoaiMyNeural)")
    label: str = Field(..., description="Tên hiển thị thân thiện cho giao diện")
    gender: str = Field(..., description="Giới tính giọng đọc (Female / Male)")
    locale: str = Field(..., description="Ngôn ngữ/vùng miền (vi-VN)")


class TtsVoicesResponse(BaseModel):
    default_voice: str
    voices: list[TtsVoiceOption]


class TtsSynthesizeRequest(BaseModel):
    text: str = Field(
        ...,
        min_length=1,
        max_length=3000,
        description="Nội dung văn bản tiếng Việt cần chuyển thành giọng nói",
    )
    voice: Optional[str] = Field(
        default=None,
        description="Mã giọng đọc Edge TTS (mặc định theo DEFAULT_TTS_VOICE)",
    )
    rate: Optional[str] = Field(
        default=None,
        description="Tốc độ đọc theo định dạng Edge TTS (ví dụ: '+0%', '+10%', '-10%')",
    )
