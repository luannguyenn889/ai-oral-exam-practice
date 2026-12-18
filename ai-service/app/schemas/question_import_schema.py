"""Schema mô hình dữ liệu cho tính năng Bóc tách & Nhập câu hỏi thi vấn đáp hàng loạt."""

from typing import List, Literal, Optional
from pydantic import BaseModel, Field


class RubricCriterionItem(BaseModel):
    name: str = Field(..., description="Tên tiêu chí chấm điểm")
    description: str = Field(..., description="Mô tả hướng dẫn chấm chi tiết cho AI")
    max_score: float = Field(..., description="Điểm tối đa của tiêu chí")


class SourceChunkItem(BaseModel):
    chunk_id: str = Field(default="", description="ID đoạn văn bản trong kho RAG")
    source: str = Field(..., description="Tên file tài liệu nguồn")
    course_id: str = Field(default="", description="Mã học phần")
    index: int = Field(default=0, description="Vị trí đoạn trong tài liệu")
    text: str = Field(default="", description="Nội dung đoạn trích giáo trình RAG")
    section_title: str = Field(default="", description="Tiêu đề chương/mục chứa đoạn trích")
    page_start: Optional[int] = Field(default=None, description="Trang/slide bắt đầu")
    page_end: Optional[int] = Field(default=None, description="Trang/slide kết thúc")
    citation: str = Field(default="", description="Chuỗi trích dẫn hiển thị")
    matched_terms: List[str] = Field(default_factory=list, description="Từ khóa khớp truy vấn")


class ExtractedQuestionItem(BaseModel):
    temp_id: str = Field(..., description="Mã định danh tạm thời ở client")
    code: str = Field(..., description="Mã câu hỏi (VD: Q1, Q1.1)")
    topic: str = Field(default="Chung", description="Chủ đề / Chương kiến thức")
    title: str = Field(..., description="Tiêu đề tóm tắt câu hỏi")
    content: str = Field(..., description="Nội dung câu hỏi phát vấn cho thí sinh")
    sample_answer: str = Field(default="", description="Đáp án mẫu / Reference Answer")
    difficulty: str = Field(default="medium", description="Độ khó: easy, medium, hard")
    time_limit_seconds: int = Field(default=180, description="Thời gian trả lời tối đa (giây)")
    parent_code: Optional[str] = Field(
        default=None,
        description="Mã câu hỏi cha nếu đây là câu hỏi phụ / nhánh hỏi tiếp trong ca thi vấn đáp",
    )
    is_followup: bool = Field(
        default=False,
        description="Đánh dấu câu này là câu hỏi phụ hỏi tiếp theo sau câu cha",
    )
    tags: List[str] = Field(default_factory=list, description="Thẻ phân loại")
    criteria: List[RubricCriterionItem] = Field(
        default_factory=list,
        description="Danh sách tiêu chí Rubric chấm điểm",
    )
    total_score: float = Field(default=10.0, description="Tổng điểm của các tiêu chí Rubric")
    status: str = Field(
        default="valid",
        description="Trạng thái kiểm tra dữ liệu: valid (hợp lệ), warning (cảnh báo), error (lỗi)",
    )
    errors: List[str] = Field(
        default_factory=list,
        description="Danh sách lỗi bắt buộc phải sửa (màu đỏ)",
    )
    warnings: List[str] = Field(
        default_factory=list,
        description="Danh sách cảnh báo cần lưu ý (màu vàng)",
    )
    ai_generated_answer: bool = Field(
        default=False,
        description="True nếu Đáp án mẫu được AI khởi tạo tự động (cần giảng viên rà soát và duyệt)",
    )
    ai_generated_rubric: bool = Field(
        default=False,
        description="True nếu Rubric được AI đề xuất tự động (cần giảng viên rà soát và duyệt)",
    )
    source_citations: List[str] = Field(
        default_factory=list,
        description="Danh sách nguồn giáo trình RAG (tên tài liệu, mục, trang) làm căn cứ sinh câu hỏi",
    )
    source_chunks: List[SourceChunkItem] = Field(
        default_factory=list,
        description="Chi tiết các đoạn trích giáo trình RAG tương ứng để giảng viên xem trước trực tiếp",
    )


class RagQuestionGenerateRequest(BaseModel):
    course_id: str = Field(..., min_length=1, description="Mã học phần có kho giáo trình RAG")
    topic: Optional[str] = Field(
        default=None,
        description="Chủ đề / chương kiến thức muốn tập trung (để trống để sinh trải đều toàn tài liệu)",
    )
    source_files: Optional[List[str]] = Field(
        default=None,
        description="Danh sách tên file tài liệu trong học phần cần dùng làm nguồn (để trống = tất cả)",
    )
    num_questions: int = Field(
        default=5,
        ge=1,
        le=12,
        description="Số lượng câu hỏi vấn đáp cần AI khởi tạo (1-12)",
    )
    difficulty: Literal["mixed", "easy", "medium", "hard"] = Field(
        default="mixed",
        description="Phân bổ độ khó: mixed (kết hợp), easy, medium, hard",
    )
    answer_style: Literal["short", "presentation", "detailed"] = Field(
        default="presentation",
        description="Mức độ đáp án mẫu đi kèm: short, presentation, detailed",
    )
    include_rubric: bool = Field(
        default=True,
        description="Tự động gợi ý Rubric thang 10.0đ cho từng câu hỏi",
    )
    embedding_provider: Optional[Literal["local", "e5-small", "gemini"]] = Field(default=None)
    reranker_provider: Optional[Literal["minilm", "bge-m3"]] = Field(default=None)
    llm_model: Optional[str] = Field(default=None)


class QuestionExtractResponse(BaseModel):
    file_name: str
    total_detected: int
    valid_count: int
    error_count: int
    warning_count: int
    questions: List[ExtractedQuestionItem]

