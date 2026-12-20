"""Các mô hình dữ liệu (Pydantic Schemas) cho phân hệ Quản lý & Truy xuất Giáo trình (RAG).

Nhiệm vụ:
- RagIndexRequest & RagIndexResponse: Khuôn dữ liệu gửi vào và kết quả trả về khi thực hiện quét/lập chỉ mục tài liệu giáo trình của môn học.
- RagSearchRequest: Dữ liệu gửi vào khi tìm kiếm đoạn trích giáo trình (mã môn, câu truy vấn, chế độ hybrid/dense/bm25, top_k, rerank).
- RagChunkResult: Cấu trúc chi tiết của từng đoạn văn bản tìm được (chunk_id, nguồn file, điểm tương đồng Cosine, BM25, RRF).
- RagSearchResponse: Kết quả tìm kiếm tổng hợp kèm chuỗi ngữ cảnh chuẩn bị sẵn cho LLM prompt (formatted_context).
- RagStatusResponse: Báo cáo trạng thái kho tài liệu môn học (số lượng file, số chunk, tình trạng BM25).
"""

from typing import Literal, Optional
from pydantic import BaseModel, Field


ChunkingStrategy = Literal["recursive", "semantic", "legacy"]
RerankerProvider = Literal["minilm", "bge-m3"]


class RagIndexRequest(BaseModel):
    course_id: str = Field(default="default", description="Mã học phần (ví dụ: IT2030)")
    force_reindex: bool = Field(default=False, description="Bắt buộc tạo lại chỉ mục toàn bộ file trong học phần")
    embedding_provider: Optional[Literal["local", "e5-small", "gemini"]] = Field(
        default=None, description="Ghi đè embedding provider ('local', 'e5-small', hoặc 'gemini')"
    )
    chunking_strategy: Optional[ChunkingStrategy] = Field(
        default=None,
        description="Chiến lược chia đoạn: 'recursive' (mặc định), 'semantic', hoặc 'legacy' (cách cũ 600 ký tự)",
    )


class RagIndexResponse(BaseModel):
    course_id: str
    status: str
    total_files: int
    added_or_updated_chunks: int
    removed_chunks: int = 0
    total_chunks: int
    embedding_model: str
    chunking_strategy: str = "recursive"
    warnings: list[str] = Field(default_factory=list)
    files: dict[str, Literal["indexed", "unchanged", "empty", "failed", "stale"]] = Field(default_factory=dict)


class RagIndexJobResponse(BaseModel):
    job_id: str
    course_id: str
    status: Literal["queued", "running", "completed", "failed", "cancelled"]
    phase: str = "queued"
    percent: int = Field(default=0, ge=0, le=100)
    message: str = ""
    current_file: Optional[str] = None
    processed_files: int = 0
    total_files: int = 0
    processed_chunks: int = 0
    total_chunks: int = 0
    embedding_provider: str = "local"
    chunking_strategy: str = "recursive"
    elapsed_seconds: int = 0
    result: Optional[RagIndexResponse] = None
    error: Optional[str] = None


class RagSearchRequest(BaseModel):
    course_id: str = Field(default="default", description="Mã học phần cần tra cứu")
    query_text: str = Field(..., min_length=1, description="Câu hỏi hoặc câu trả lời sinh viên cần tra cứu")
    top_k: int = Field(default=3, ge=1, le=20, description="Số đoạn giáo trình trả về")
    search_mode: Literal["hybrid", "dense", "bm25"] = Field(
        default="hybrid", description="Chế độ tìm kiếm: hybrid (Dense + BM25 + RRF), dense, hoặc bm25"
    )
    score_threshold: Optional[float] = Field(
        default=None, ge=0.0, le=1.0, description="Ngưỡng Cosine Similarity tối thiểu (0..1)"
    )
    use_rerank: bool = Field(default=True, description="Bật tầng Cross-Encoder Reranker")
    embedding_provider: Optional[Literal["local", "e5-small", "gemini"]] = Field(
        default=None, description="Ghi đè embedding provider ('local', 'e5-small', hoặc 'gemini')"
    )
    reranker_provider: Optional[RerankerProvider] = Field(
        default=None, description="Ghi đè reranker ('minilm' hoặc 'bge-m3')"
    )
    expand_neighbors: bool = Field(
        default=False, description="Mở rộng ngữ cảnh sang chunk liền kề cùng mục trong formatted_context"
    )


class RagChunkResult(BaseModel):
    chunk_id: str
    source: str
    course_id: str
    index: int
    text: str
    retrieved_by: str
    dense_sim: Optional[float] = None
    bm25_score: Optional[float] = None
    rrf_score: float = 0.0
    rerank_score: Optional[float] = None
    method: str = "Hybrid RRF"
    page_start: Optional[int] = None
    page_end: Optional[int] = None
    start_offset: Optional[int] = None
    end_offset: Optional[int] = None
    matched_terms: list[str] = Field(default_factory=list)


class RagSearchResponse(BaseModel):
    course_id: str
    query_text: str
    cleaned_query: str
    search_mode: str
    top_k: int
    results: list[RagChunkResult]
    formatted_context: str


class RagStatusResponse(BaseModel):
    configured_embedding_provider: Optional[str] = None
    configured_chunking_strategy: Optional[ChunkingStrategy] = None
    course_id: str
    status: str
    storage_backend: str = "local"
    total_chunks: int
    total_files: int
    files: list[str]
    embedding_provider: str = "e5-small"
    embedding_model: str
    reranker_provider: str = "bge-m3"
    reranker_model: str
    chunking_strategy: str = "recursive"
    hybrid_bm25_active: bool
    reranker_enabled_by_default: bool = True
    needs_reindex: bool = False
    outdated_chunks: int = 0
    warnings: list[str] = Field(default_factory=list)
    search_modes_available: list[str]
    features: list[str]
    error: Optional[str] = None


class CourseRagConfigUpdateRequest(BaseModel):
    embedding_provider: Optional[Literal["local", "e5-small", "gemini"]] = Field(
        default=None, description="Nhà cung cấp embedding mặc định áp dụng cho học phần"
    )
    chunking_strategy: Optional[ChunkingStrategy] = Field(
        default=None, description="Chiến lược chia đoạn mặc định áp dụng cho học phần"
    )
    reranker_provider: Optional[RerankerProvider] = Field(
        default=None, description="Mô hình Cross-Encoder Rerank mặc định ('minilm' hoặc 'bge-m3')"
    )


class CourseRagConfigResponse(BaseModel):
    course_id: str
    embedding_provider: str
    chunking_strategy: str
    embedding_model: str
    reranker_provider: str = "minilm"
    reranker_model: str = ""


class SuggestedRubricCriterion(BaseModel):
    name: str = Field(..., description="Tên tiêu chí Rubric đề xuất")
    description: str = Field(default="", description="Hướng dẫn chấm chi tiết cho AI")
    max_score: float = Field(..., gt=0, le=10.0, description="Điểm tối đa của tiêu chí")


AnswerStyle = Literal["short", "presentation", "detailed"]


class RagSuggestAnswerRequest(BaseModel):
    course_id: str = Field(default="default", description="Mã học phần dùng để truy xuất giáo trình RAG")
    question: str = Field(..., min_length=3, description="Nội dung câu hỏi phát vấn")
    topic: Optional[str] = Field(default=None, description="Chủ đề / chương kiến thức của câu hỏi")
    reference_answer: Optional[str] = Field(
        default=None,
        description="Đáp án mẫu giảng viên đã soạn (nếu có) để AI bám sát khi đề xuất tiêu chí Rubric",
    )
    answer_style: AnswerStyle = Field(
        default="presentation",
        description=(
            "Mức độ/phong cách đáp án mẫu: 'short' (Trả lời ngắn - chốt ý cốt lõi), "
            "'presentation' (Trả lời trình bày - bố cục nói: khái niệm -> cơ chế -> ví dụ ngắn), "
            "'detailed' (Trả lời dài - phân tích sâu lý thuyết và mở rộng)"
        ),
    )
    top_k: int = Field(default=4, ge=1, le=10, description="Số đoạn giáo trình RAG cần truy xuất")
    search_mode: Literal["hybrid", "dense", "bm25"] = Field(
        default="hybrid", description="Chế độ truy xuất RAG"
    )
    include_rubric: bool = Field(
        default=False, description="Bật để AI gợi ý thêm danh sách tiêu chí Rubric thang 10.0đ"
    )
    selected_chunk_ids: Optional[list[str]] = Field(
        default=None,
        description="Danh sách chunk_id được giảng viên chọn giữ lại (Human-in-the-loop lọc nhiễu RAG)",
    )
    embedding_provider: Optional[Literal["local", "e5-small", "gemini"]] = Field(
        default=None,
        description="Ghi đè embedding provider; mặc định tự động lấy theo cấu hình đã lưu của học phần",
    )
    reranker_provider: Optional[RerankerProvider] = Field(
        default=None,
        description="Ghi đè mô hình rerank ('minilm' hoặc 'bge-m3'); mặc định lấy theo cấu hình học phần",
    )
    llm_model: Optional[str] = Field(
        default=None, description="Ghi đè mô hình LLM (hỗ trợ 'mock' khi kiểm thử)"
    )


class RagSuggestAnswerResponse(BaseModel):
    course_id: str
    answer_style: AnswerStyle = "presentation"
    sample_answer: str
    suggested_criteria: list[SuggestedRubricCriterion] = Field(default_factory=list)
    rag_references: list[RagChunkResult] = Field(default_factory=list)
    used_chunk_ids: list[str] = Field(default_factory=list)
    embedding_provider: str = "e5-small"
    embedding_model: str = ""
    reranker_provider: str = "bge-m3"
    reranker_model: str = ""
    llm_model: str
    status: Literal["ai_draft"] = "ai_draft"
    notice: str
    warnings: list[str] = Field(default_factory=list)


HintLevel = Literal["keywords", "outline"]


class StudentHintRubricItem(BaseModel):
    name: str
    description: str = ""


class StudentHintRequest(BaseModel):
    course_id: str = Field(default="default", description="Mã học phần")
    question: str = Field(..., min_length=3, description="Nội dung câu hỏi phát vấn")
    topic: Optional[str] = Field(default=None, description="Chủ đề câu hỏi")
    reference_answer: Optional[str] = Field(
        default=None,
        description="Đáp án mẫu (chỉ dùng phía server để rút trích từ khóa/dàn ý, không trả nguyên văn cho SV)",
    )
    rubric: list[StudentHintRubricItem] = Field(default_factory=list)
    hint_level: HintLevel = Field(
        default="keywords",
        description="'keywords' (Gợi ý nhẹ: từ khóa cốt lõi) hoặc 'outline' (Gợi ý vừa: dàn ý các bước nói)",
    )
    llm_model: Optional[str] = Field(default=None)


class StudentHintResponse(BaseModel):
    course_id: str
    hint_level: HintLevel
    keywords: list[str] = Field(default_factory=list)
    outline_steps: list[str] = Field(default_factory=list)
    study_references: list[str] = Field(
        default_factory=list,
        description="Vị trí tài liệu (tên file, mục, trang) để SV tự ôn lại khi chưa có đáp án mẫu",
    )
    notice: str
    llm_model: str
    warnings: list[str] = Field(default_factory=list)


ChatRole = Literal["student", "instructor", "admin"]


class ChatMessageItem(BaseModel):
    role: Literal["user", "assistant"]
    content: str = Field(..., min_length=1, max_length=3000)


class RagChatRequest(BaseModel):
    message: str = Field(..., min_length=1, max_length=3000, description="Tin nhắn mới của người dùng")
    history: list[ChatMessageItem] = Field(
        default_factory=list,
        description="Lịch sử hội thoại gần nhất (tối đa 8 lượt)",
    )
    user_role: ChatRole = Field(
        default="student",
        description="Vai trò người dùng để điều chỉnh phong cách trợ lý ('student' hoặc 'instructor')",
    )
    course_id: Optional[str] = Field(
        default=None,
        description="Mã học phần để tra cứu kho giáo trình RAG (để trống nếu hỏi tự do)",
    )
    use_rag: bool = Field(default=True, description="Bật tra cứu kho giáo trình RAG")
    in_exam_room: bool = Field(
        default=False,
        description="True nếu SV đang ở phòng thu âm luyện nói (chế độ chỉ gợi mở, không giải hộ)",
    )
    llm_model: Optional[str] = Field(default=None)


class RagChatCitation(BaseModel):
    source: str
    section_title: str = ""
    page_start: Optional[int] = None
    page_end: Optional[int] = None
    snippet: str = ""


class RagChatResponse(BaseModel):
    reply: str
    citations: list[RagChatCitation] = Field(default_factory=list)
    used_rag: bool = False
    course_id: Optional[str] = None
    llm_model: str
    warnings: list[str] = Field(default_factory=list)




class OcrWordBox(BaseModel):
    text: str
    x: float = Field(ge=0, le=1)
    y: float = Field(ge=0, le=1)
    w: float = Field(ge=0, le=1)
    h: float = Field(ge=0, le=1)
    confidence: float = -1
    block: int = 0
    paragraph: int = 0
    line: int = 0


class OcrPageLayoutResponse(BaseModel):
    page: int = Field(ge=1)
    type: Literal["ocr"] = "ocr"
    version: int = 1
    rotation: int = 0
    image_width: int = Field(gt=0)
    image_height: int = Field(gt=0)
    language: str = ""
    cached: bool = False
    words: list[OcrWordBox] = Field(default_factory=list)
