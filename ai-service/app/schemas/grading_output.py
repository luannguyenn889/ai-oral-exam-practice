"""Schema Pydantic cho dữ liệu thô LLM bắt buộc trả về khi chấm điểm vấn đáp.

Tách riêng với `eval_schema.py` (hợp đồng API giữa Angular / Spring Boot / FastAPI)
để kiểm soát chặt chẽ phản hồi JSON từ Gemini / Ollama trước khi quy đổi sang
`EvaluationResponse`.
"""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class LLMErrorCitation(BaseModel):
    model_config = ConfigDict(extra="forbid")

    error_type: Literal["incorrect", "missing"]
    student_claim: str = ""
    correction: str = ""
    ref_index: int = Field(default=0, ge=0)
    evidence_quote: str = ""


class LLMCriterionEvaluation(BaseModel):
    model_config = ConfigDict(extra="forbid")

    criterion_id: str = Field(min_length=1)
    score: float = Field(ge=0, allow_inf_nan=False, strict=True)
    evidence: str = ""
    missing_or_incorrect: list[str] = Field(default_factory=list)
    error_citations: list[LLMErrorCitation] = Field(default_factory=list)
    feedback: str = Field(min_length=1)


class LLMGradingOutput(BaseModel):
    model_config = ConfigDict(extra="forbid")

    summary: str = Field(min_length=1)
    criteria: list[LLMCriterionEvaluation] = Field(min_length=1)
    strengths: list[str] = Field(default_factory=list)
    weaknesses: list[str] = Field(default_factory=list)
    improvements: list[str] = Field(default_factory=list)
    uncertainty_notes: list[str] = Field(default_factory=list)
    needs_human_review: bool = Field(strict=True)


class GradingOutputInvalidError(Exception):
    """Lỗi có kiểm soát khi LLM không trả về kết quả hợp lệ sau tối đa số lần thử."""

    def __init__(
        self,
        message: str,
        *,
        attempts: int,
        validation_errors: list[str],
        code: str = "GRADING_OUTPUT_INVALID",
        retryable: bool = True,
    ) -> None:
        super().__init__(message)
        self.code = code
        self.retryable = retryable
        self.attempts = attempts
        self.validation_errors = validation_errors

    def to_payload(self) -> dict[str, object]:
        return {
            "code": self.code,
            "message": str(self),
            "retryable": self.retryable,
            "attempts": self.attempts,
        }
